# -*- coding: utf-8 -*-
"""
AST → 音符事件流 v2。

新增：
- 调式量化（SCALES 字典）：把任意 MIDI 音高 snap 到指定调式的音
- 乐器预设传递：engine 负责生成事件，但乐器选择由 synth 层应用（更灵活）

保留：运算符波形映射 + 深度防乱 + 多段串联状态 S
"""
import random

# ── 9 种调式（半音间距列表） ──────────────────────────────────────────
SCALES = {
    'Major':            [0, 2, 4, 5, 7, 9, 11],
    'Minor':            [0, 2, 3, 5, 7, 8, 10],
    'Harmonic minor':   [0, 2, 3, 5, 7, 8, 11],
    'Major pentatonic': [0, 2, 4, 7, 9],
    'Minor pentatonic': [0, 3, 5, 7, 10],
    'Blues':            [0, 3, 5, 6, 7, 10],
    'Dorian':           [0, 2, 3, 5, 7, 9, 10],
    'Phrygian':         [0, 1, 3, 5, 7, 8, 10],
    'Lydian':           [0, 2, 4, 6, 7, 9, 11],
    'Mixolydian':       [0, 2, 4, 5, 7, 9, 10],
}

# ── 运算符决定的基础音高偏移（半音） ──────────────────────────────────
OP_DELTA = {'+': 2, '-': -2, '−': -2, '×': 3, '÷': -3}

# ── 运算符决定的响度 ──────────────────────────────────────────────────
OP_VOLUME = {'+': 0.6, '-': 0.45, '−': 0.45, '×': 0.8, '÷': 0.45}

# ↓ 深度嵌套防乱
def render_tree(tree, S=0, depth=0):
    t = tree[0]
    d = tree[1]

    skip_note = (depth > 3 and random.random() < 0.3)

    if t == 'num':
        val = tree[2]
        if skip_note:
            return [{'type': 'rest', 'duration': 0.08}], S
        duration = 0.25 if val >= 1 else 0.18
        return [{'type': 'note',
                 'midi': 72 + S - 12 * d,
                 'duration': duration}], S

    if t == 'var':
        v = tree[2]
        if skip_note:
            return [{'type': 'rest', 'duration': 0.1}], S
        note_map = {'a': 60, 'b': 62, 'c': 64, 'd': 65, 'e': 67, 'f': 69, 'g': 71}
        lv = v.lower()
        if lv in note_map:
            base = note_map[lv]
        elif 'a' <= lv <= 'z':
            # a-z 依次对应自然音阶，超出 g 的字母进入下一组音阶
            _scale = (0, 2, 4, 5, 7, 9, 11)
            idx = ord(lv) - ord('a')
            base = 60 + 12 * (idx // 7) + _scale[idx % 7]
        else:
            base = 60
        midi = base + S - 12 * d
        return [{'type': 'note', 'midi': midi, 'duration': 0.22}], S

    if t == 'rest':
        return [{'type': 'rest', 'duration': tree[2]}], S

    if t == 'elem':
        return render_tree(tree[3], S, depth)

    if t == 'mat':
        events, S_run = [], S
        for row_idx, row in enumerate(tree[3]):
            if row_idx > 0:
                events.append({'type': 'rest', 'duration': 0.1})
            base = S_run + 3
            last_S = base
            for col_idx, elem in enumerate(row):
                ev, last_S = render_tree(elem, base + col_idx, depth + 1)
                for e in ev:
                    if e['type'] == 'note':
                        e['duration'] = 0.15
                events.extend(ev)
            if row:
                S_run = last_S
        return events, S_run

    if t == 'sum':
        kind, sub, sup, body = tree[2], tree[3], tree[4], tree[5]
        events = []
        if sub:
            ev, S = render_tree(sub, S, depth + 1); events.extend(ev)
        if sup:
            ev, S = render_tree(sup, S, depth + 1); events.extend(ev)
        body_ev, S = render_tree(body, S, depth + 1)
        for e in body_ev:
            if e['type'] == 'note':
                e['duration'] *= 1.3
        return events + body_ev, S

    if t == 'seq':
        events, S_run = [], S
        for node in tree[2]:
            ev, S_run = render_tree(node, S_run, depth)
            events.extend(ev)
        return events, S_run

    if t == 'det':
        body_ev, S = render_tree(tree[2], S, depth)
        for e in body_ev:
            if e['type'] == 'note':
                e['legato'] = True
        return body_ev, S

    if t == 'star':
        # 伴随符号 A*：音高上移 2 个半音，与 A 区分
        ev, S2 = render_tree(tree[2], S, depth)
        for e in ev:
            if e['type'] == 'note':
                e['midi'] += 2
                e['volume'] = 0.75
        return ev, S2

    if t == 'neg':
        ev, S2 = render_tree(tree[2], S, depth)
        for e in ev:
            if e['type'] == 'note':
                e['volume'] = 0.45
        return ev, S2

    if t == 'bin':
        op, left, right = tree[2], tree[3], tree[4]
        volume = OP_VOLUME.get(op, 0.6)
        dS = OP_DELTA.get(op, 0)
        left_ev, S = render_tree(left, S, depth)
        right_ev, S = render_tree(right, S + dS, depth)
        for e in left_ev + right_ev:
            if e['type'] == 'note':
                e['volume'] = volume
        return left_ev + right_ev, S

    if t == 'pow':
        base, exp = tree[2], tree[3]
        base_ev, Sb = render_tree(base, S, depth)
        sign = 1
        if exp[0] == 'neg':
            # 负指数（如 a^-1）按反向八度位移处理
            sign = -1
            exp = exp[2]
        if exp[0] == 'num':
            k = (-1 if exp[2] == 0.5 else min(exp[2], 1)) * sign
            _, S2 = render_tree(exp, Sb + 12 * k, depth + 1)
        else:
            _, S2 = render_tree(exp, Sb, depth + 1)
        return base_ev, S2

    if t == 'sub':
        base_ev, Sb = render_tree(tree[2], S, depth)
        sub_ev, S2 = render_tree(tree[3], Sb, depth)
        return base_ev + sub_ev, S2

    return [], S


# ── 调式量化工具 ──────────────────────────────────────────────────────

def quantize_midi(midi, root=60, scale_name='Major'):
    """
    把任意 MIDI 音高 snap 到指定 root+scale 的最接近音。
    root: C=60（C4），A=57（A3）等
    scale_name: SCALES 里的 key，或 None → 不量化
    """
    if scale_name is None:
        return midi
    intervals = SCALES.get(scale_name, SCALES['Major'])
    # 把 midi 对 root 取模
    semitone = (midi - root) % 12
    # 找最接近的 interval
    best = intervals[0]
    best_dist = 99
    for iv in intervals:
        d = min(abs(iv - semitone), 12 - abs(iv - semitone))
        if d < best_dist:
            best_dist = d
            best = iv
    return midi - (semitone - best)


# ── 结构特征分析（供效果链使用） ─────────────────────────────────────

def analyze_structure(tree, depth=0, stats=None):
    """
    遍历 AST，统计：最大嵌套深度、节点数、矩阵维度、运算符集合。
    返回 dict：
      max_depth    最大嵌套深度
      nodes        节点总数
      matrix_dims  [(行, 列), ...]
      ops          出现过的二元运算符列表
    """
    if stats is None:
        stats = {'max_depth': 0, 'nodes': 0, 'matrix_dims': [], 'ops': set()}

    if not tree:
        return stats

    stats['nodes'] += 1
    stats['max_depth'] = max(stats['max_depth'], depth)

    t = tree[0]

    if t in ('num', 'var', 'rest'):
        pass

    elif t == 'bin':
        stats['ops'].add(tree[2])
        analyze_structure(tree[3], depth + 1, stats)
        analyze_structure(tree[4], depth + 1, stats)

    elif t == 'mat':
        rows = len(tree[3])
        cols = max((len(r) for r in tree[3]), default=0)
        stats['matrix_dims'].append((rows, cols))
        for row in tree[3]:
            for elem in row:
                analyze_structure(elem, depth + 1, stats)

    elif t == 'sum':
        # ('sum', depth, kind, sub, sup, body)
        for idx in (3, 4, 5):
            node = tree[idx]
            if node:
                analyze_structure(node, depth + 1, stats)

    elif t == 'pow':
        analyze_structure(tree[2], depth + 1, stats)
        analyze_structure(tree[3], depth + 1, stats)

    elif t == 'sub':
        analyze_structure(tree[2], depth + 1, stats)
        analyze_structure(tree[3], depth + 1, stats)

    elif t == 'det':
        analyze_structure(tree[2], depth + 1, stats)

    elif t == 'seq':
        for node in tree[2]:
            analyze_structure(node, depth + 1, stats)

    elif t == 'elem':
        analyze_structure(tree[3], depth + 1, stats)

    return stats


def merge_structure_stats(stats_list):
    """合并多段公式的结构统计"""
    merged = {'max_depth': 0, 'nodes': 0, 'matrix_dims': [], 'ops': set()}
    for s in stats_list:
        merged['max_depth'] = max(merged['max_depth'], s['max_depth'])
        merged['nodes'] += s['nodes']
        merged['matrix_dims'].extend(s['matrix_dims'])
        merged['ops'] |= set(s['ops'])
    merged['ops'] = sorted(merged['ops'])
    return merged


def structure_to_effects(stats):
    """
    数学结构 → 音频效果参数（本系统独有的映射，普通合成器没有）。
      嵌套越深      → 延迟反馈更强、回声更长、合唱声部更多（"越深越空"）
      出现 ×        → 压缩比更高（"乘法越挤"）
      出现 +        → 延迟时间拉长（"加法越广"）
      矩阵行数 ≥ 2  → 额外增加中声部密度（以合唱声部数体现）
    """
    depth = min(int(stats.get('max_depth', 0)), 6)
    ops = set(stats.get('ops', []))
    multi_row = any(r >= 2 and c >= 2 for r, c in stats.get('matrix_dims', []))

    fx = {
        'delay_feedback': round(0.16 + depth * 0.055, 3),   # 0.16 ~ 0.49
        'delay_wet':      round(0.12 + depth * 0.028, 3),   # 0.12 ~ 0.29
        'delay_time':     round(0.22 + depth * 0.015, 3),   # 0.22 ~ 0.31
        'compress_ratio': 6.0 if '×' in ops else 4.0,
        'chorus_voices':  4 if multi_row else (3 if depth >= 3 else 2),
    }
    if '+' in ops:
        fx['delay_time'] = round(fx['delay_time'] * 1.35, 3)
        fx['delay_wet'] = round(fx['delay_wet'] * 1.2, 3)
    return fx
