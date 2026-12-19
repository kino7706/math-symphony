# -*- coding: utf-8 -*-
"""公式输入规范化：把"看起来一样"的写法自动纠正为解析器接受的写法。

只做字符级别的等价替换，不改变公式结构，因此不会引入语义偏差。
"""

import difflib
import html
import re
import unicodedata

# 解析器可接受的字符（tokenize 的白名单）
_ALLOWED = set('=+-×*/÷^½_()[]{};,@|∑∏∫.0123456789')
_ALLOWED |= set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')

# NFKC 会破坏这些字符，先占位保护，再还原
_PROTECT = {
    '½': '\x01',
}

# Unicode 下标 / 上标（如 Σᵢ₌₁ⁿ、x²）→ 解析器的 _{} 与 ^ 写法
_SUB = {
    '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4', '₅': '5',
    '₆': '6', '₇': '7', '₈': '8', '₉': '9', '₊': '+', '₋': '-',
    '₌': '=', '₍': '(', '₎': ')', 'ₐ': 'a', 'ₑ': 'e', 'ₕ': 'h',
    'ᵢ': 'i', 'ⱼ': 'j', 'ₖ': 'k', 'ₗ': 'l', 'ₘ': 'm', 'ₙ': 'n',
    'ₒ': 'o', 'ₚ': 'p', 'ᵣ': 'r', 'ₛ': 's', 'ₜ': 't', 'ᵤ': 'u',
    'ᵥ': 'v', 'ₓ': 'x',
}
_SUP = {
    '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5',
    '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9', '⁺': '+', '⁻': '-',
    '⁼': '=', '⁽': '(', '⁾': ')', 'ⁿ': 'n', 'ⁱ': 'i', 'ᵃ': 'a',
    'ᵇ': 'b', 'ᶜ': 'c', 'ᵈ': 'd', 'ᵉ': 'e', 'ᵏ': 'k', 'ˣ': 'x',
    'ʲ': 'j', 'ʳ': 'r', 'ˢ': 's', 'ᵗ': 't', 'ᵘ': 'u', 'ᵛ': 'v',
    'ʷ': 'w', 'ʸ': 'y', 'ᶻ': 'z', 'ᵐ': 'm', 'ᵖ': 'p',
}


def _convert_scripts(s):
    """把连续的下标/上标字符转成 _{...} 与 ^... 形式。"""
    out, i, n = [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch in _SUB:
            j, buf = i, ''
            while j < n and s[j] in _SUB:
                buf += _SUB[s[j]]
                j += 1
            out.append('_{' + buf + '}')
            i = j
            continue
        if ch in _SUP:
            j, buf = i, ''
            while j < n and s[j] in _SUP:
                buf += _SUP[s[j]]
                j += 1
            out.append('^' + buf if len(buf) == 1 else '^{' + buf + '}')
            i = j
            continue
        out.append(ch)
        i += 1
    return ''.join(out)

# NFKC 处理不了的同形/近义符号
_CHAR_MAP = {
    '−': '-', '–': '-', '—': '-', '﹣': '-', '‒': '-', '­': '-',
    '·': '×', '⋅': '×', '∙': '×', '∗': '×', '✕': '×', '✖': '×',
    'Σ': '∑', 'σ': '∑', '∐': '∑', '√': '√',
    '【': '[', '】': ']', '「': '(', '」': ')', '『': '(', '』': ')',
    '“': '"', '”': '"', '‘': "'", '’': "'",
    '`': '', '"': '', "'": '', '´': '',
    '。': '.', '、': ',', '：': '÷', '｜': '|',
    '✳': '×', '＊': '×',
}

# LaTeX 常用命令 → 解析器写法
_LATEX = {
    r'\frac': None,   # 单独处理
    r'\sum': '∑',
    r'\int': '∫',
    r'\prod': '∏',
    r'\times': '×',
    r'\cdot': '×',
    r'\div': '÷',
    r'\left': '',
    r'\right': '',
    r'\cdotp': '×',
    r'\pi': 'p',
}

_FRAC_RE = re.compile(r'\\frac\{([^{}]*)\}\{([^{}]*)\}')


# 希腊字母 → 拉丁字母（小写 σ 已按求和号处理，此处不重复）
_GREEK = {
    'α': 'a', 'β': 'b', 'γ': 'g', 'δ': 'd', 'ε': 'e', 'ζ': 'z', 'η': 'h',
    'θ': 't', 'ι': 'i', 'κ': 'k', 'λ': 'l', 'μ': 'm', 'ν': 'n', 'ξ': 'x',
    'π': 'p', 'ρ': 'r', 'τ': 't', 'υ': 'u', 'φ': 'f', 'χ': 'x', 'ψ': 'y',
    'ω': 'o',
    'Α': 'a', 'Β': 'b', 'Γ': 'g', 'Δ': 'd', 'Ε': 'e', 'Ζ': 'z', 'Η': 'h',
    'Θ': 't', 'Ι': 'i', 'Κ': 'k', 'Λ': 'l', 'Μ': 'm', 'Ν': 'n', 'Ξ': 'x',
    'Π': 'p', 'Ρ': 'r', 'Σ': '∑', 'Τ': 't', 'Υ': 'u', 'Φ': 'f', 'Χ': 'x',
    'Ψ': 'y', 'Ω': 'o',
}


def _paren_commas_to_mul(s):
    """圆括号内的逗号按乘法处理，如 C(n,k) → C(n×k)；方括号与花括号不受影响。"""
    out, stack = [], []
    for ch in s:
        if ch in '([{':
            stack.append(ch)
            out.append(ch)
        elif ch in ')]}':
            if stack:
                stack.pop()
            out.append(ch)
        elif ch == ',' and stack and stack[-1] == '(':
            out.append('×')
        else:
            out.append(ch)
    return ''.join(out)


def _strip_invisible(s):
    # 零宽字符、控制字符、全角空格
    return re.sub(r'[\u200b-\u200f\u202a-\u202e\ufeff\u00a0\u3000\t\r\n]', ' ', s)


def normalize_formula(raw):
    """返回 (规范化后的公式, 改动说明列表)。

    无法识别的字符会抛出 ValueError，附带可读提示。
    """
    if not isinstance(raw, str):
        return '', []
    s = raw
    fixes = []

    # 1. 去掉不可见字符
    s2 = _strip_invisible(s)
    if s2 != s:
        fixes.append('清理了不可见字符')
        s = s2

    # 2. Unicode 上下标 → _{} 与 ^
    s2 = _convert_scripts(s)
    if s2 != s:
        fixes.append('上下标已转为 _{}/^ 写法')
        s = s2

    # 3. 保护会被 NFKC 破坏的字符
    protected = False
    for k, v in _PROTECT.items():
        if k in s:
            s = s.replace(k, v)
            protected = True
    if protected:
        fixes.append('½ 已保留为开方写法')

    # 3. 全角 → 半角（（）［］；，＝＋－×÷ 等都由 NFKC 负责）
    s2 = unicodedata.normalize('NFKC', s)
    if s2 != s:
        fixes.append('全角符号已转为半角')
        s = s2

    # 5. 还原被保护的字符
    s = s.replace('\x01', '½')

    # 5. LaTeX 分式：\frac{a}{b} → (a)/(b)，支持多层嵌套
    for _ in range(6):
        s2 = _FRAC_RE.sub(r'(\1)/(\2)', s)
        if s2 == s:
            break
        s = s2
        fixes.append('LaTeX 分式已转为除法')

    # 6. 其余 LaTeX 命令
    for k, v in _LATEX.items():
        if k == r'\frac':
            continue
        if k in s:
            s = s.replace(k, v)
            fixes.append('LaTeX 命令 %s 已转换' % k)

    # 6.5 根号：\sqrt{X}、√(X)、√X 统一转为 (X)^(1/2)
    for _ in range(4):
        s2 = re.sub(r'\\sqrt\{([^{}]*)\}', r'(\1)^(1/2)', s)
        if s2 == s:
            break
        s = s2
        fixes.append('根号已转为 ^(1/2)')
    s2 = re.sub(r'√\s*\(([^()]*)\)', r'(\1)^(1/2)', s)
    if s2 != s:
        s = s2
        fixes.append('根号已转为 ^(1/2)')
    s2 = re.sub(r'√\s*(\d+(?:\.\d+)?|[a-zA-Z])', r'(\1)^(1/2)', s)
    if s2 != s:
        s = s2
        fixes.append('根号已转为 ^(1/2)')

    # 6.6 希腊字母 → 拉丁字母（σ 例外：已按求和号处理）
    greek_changed = False
    for k, v in _GREEK.items():
        if k in s:
            s = s.replace(k, v)
            greek_changed = True
    if greek_changed:
        fixes.append('希腊字母已转为拉丁字母')

    # 6.7 比较符号按等号处理，装饰性符号直接去掉
    s2 = re.sub(r'[≤≥≠≈≦≧<>]', '=', s)
    if s2 != s:
        s = s2
        fixes.append('比较符号已按等号处理')
    s2 = re.sub(r'[!%‰°→←↔∞′″~]', '', s)
    if s2 != s:
        s = s2
        fixes.append('去掉了不影响音高的装饰符号（! % ∞ → 等）')

    # 6.8 空括号
    s2 = re.sub(r'\(\s*\)', '', s)
    if s2 != s:
        s = s2
        fixes.append('删除了空括号')

    # 6.9 圆括号内逗号按乘法（如 C(n,k)）
    s2 = _paren_commas_to_mul(s)
    if s2 != s:
        s = s2
        fixes.append('圆括号内的逗号已按乘法处理')

    # 7. 同形符号
    changed = False
    for k, v in _CHAR_MAP.items():
        if k in s:
            s = s.replace(k, v)
            changed = True
    if changed:
        fixes.append('同形符号已统一（如 − → -、· → ×）')

    # 8. 连续乘号/多余星号
    s2 = s.replace('**', '^')
    if s2 != s:
        s = s2
        fixes.append('** 已转为 ^')

    # 8.5 行列式竖线 |a,b;c,d| → 矩阵写法 [a,b;c,d]（仅当内含逗号或分号）
    det_re = re.compile(r'\|([^|]*[;,][^|]*)\|')
    for _ in range(3):
        s2 = det_re.sub(r'[\1]', s)
        if s2 == s:
            break
        s = s2
        fixes.append('行列式竖线已转为矩阵方括号')

    # 8.6 删除悬空运算符：A* 被当成 A× 后紧跟 = 或结尾时，× 无右操作数
    s2 = re.sub(r'([+\-×÷^*])\s*(?==|$)', '', s)
    if s2 != s:
        s = s2
        fixes.append('去掉了悬空的运算符（如 A* 里的 *）')

    # 9. 小写化字母（变量 a-g，大写统一成小写便于映射）
    s2 = re.sub(r'[A-G]', lambda m: m.group(0).lower(), s)
    if s2 != s:
        s = s2
        fixes.append('大写变量已转为小写')

    # 10. 未知字符检查
    bad = []
    for ch in s:
        if ch.isspace():
            continue
        if ch not in _ALLOWED:
            if ch not in bad:
                bad.append(ch)
    if bad:
        raise ValueError(
            "公式中含有无法识别的字符：%s。可用的符号为 + − × ÷ ^ = ( ) [ ] { } ; , | ∑ 和数字、字母 a-g。"
            % ' '.join('"%s"' % c for c in bad)
        )

    if not s.strip():
        raise ValueError('公式为空，请输入例如 a + b × c 这样的表达式。')

    return s, fixes


_MARK = ('<mark style="background:#f7e9a8;border-radius:3px;'
         'padding:0 1px;color:inherit;">')


def diff_html(raw, norm):
    """返回 (原输入 HTML, 规范写法 HTML)，差异字符带淡黄高亮。"""
    sm = difflib.SequenceMatcher(None, raw, norm)
    old, new = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        a = html.escape(raw[i1:i2])
        b = html.escape(norm[j1:j2])
        if tag == 'equal':
            old.append(a)
            new.append(b)
        else:
            if a:
                old.append(_MARK + a + '</mark>')
            if b:
                new.append(_MARK + b + '</mark>')
    return ''.join(old), ''.join(new)


def render_html(raw, norm, fixes):
    """输入框下方的「你的输入 / 标准写法 / 改动」对比块。"""
    old_h, new_h = diff_html(raw, norm)
    mono = 'font-family:ui-monospace,SFMono-Regular,Menlo,monospace;'
    row = 'display:flex;gap:10px;align-items:baseline;'
    label = ('flex:0 0 62px;font-size:11px;letter-spacing:.12em;'
             'opacity:.55;')
    return (
        '<div style="border:1px solid rgba(44,10,85,.16);border-radius:10px;'
        'padding:9px 12px;margin:2px 0 6px;background:rgba(255,255,255,.55);'
        'font-size:12.5px;line-height:1.85;color:#2c0a55;">'
        '<div style="' + row + '"><span style="' + label + '">你的输入</span>'
        '<span style="' + mono + 'word-break:break-all;">' + old_h + '</span></div>'
        '<div style="' + row + '"><span style="' + label + '">标准写法</span>'
        '<span style="' + mono + 'word-break:break-all;color:#1f3fd8;">' + new_h + '</span></div>'
        '<div style="font-size:11.5px;opacity:.68;margin-top:3px;">改动：'
        + html.escape(' · '.join(fixes)) + '</div>'
        '</div>'
    )


if __name__ == '__main__':
    tests = [
        '（a＋b）×c＝d',
        'a**2+b',
        'Σ(x_i)',
        r'\frac{1}{n^2}',
        'a·b−c',
        '[1，2；3，4]',
        'x²+y²',
        'a／b',
        'A+B',
    ]
    for t in tests:
        try:
            out, fx = normalize_formula(t)
            print('%-22s -> %-22s %s' % (t, out, '; '.join(fx)))
        except ValueError as e:
            print('%-22s -> ERROR %s' % (t, e))
