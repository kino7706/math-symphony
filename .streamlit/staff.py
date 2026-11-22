# -*- coding: utf-8 -*-
"""结果区「生成乐谱」：根据实际音符序列渲染高音谱号五线谱，可逐个点亮演奏。"""
import json

_HTML = """<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:transparent;overflow:hidden;
  font-family:"Helvetica Neue","Microsoft YaHei",sans-serif;}
.sw{background:#1a0b33;border:1px solid rgba(247,240,221,.16);border-radius:4px;
  padding:11px 14px 9px;}
.sh{display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;}
.st{font-size:10px;letter-spacing:.22em;color:rgba(247,240,221,.62);text-transform:uppercase;}
.sp{cursor:pointer;border:1px solid rgba(247,240,221,.45);background:transparent;
  color:#f7f0dd;font-size:11px;letter-spacing:.16em;padding:6px 13px;border-radius:2px;}
.sp:hover{background:rgba(247,240,221,.12);}
.sscroll{overflow-x:auto;overflow-y:hidden;}
.sscroll::-webkit-scrollbar{height:6px;}
.sscroll::-webkit-scrollbar-thumb{background:rgba(247,240,221,.28);border-radius:3px;}
.ssvg{display:block;min-width:100%;height:116px;}
.stf{stroke:#f7f0dd;stroke-opacity:.42;stroke-width:1;}
.clef{fill:#f7f0dd;fill-opacity:.92;font-size:60px;
  font-family:"Cambria Math","Segoe UI Symbol",serif;}
.ledger{stroke:#f7f0dd;stroke-opacity:.6;stroke-width:1;}
.barline{stroke:#f7f0dd;stroke-opacity:.5;stroke-width:1;}
.ng{opacity:0;transform-box:fill-box;transform-origin:center;transform:scale(.3);
  transition:opacity .3s ease,transform .32s cubic-bezier(.2,.85,.3,1.4);}
.ng.show{opacity:1;transform:scale(1);}
.head{stroke:#f7f0dd;stroke-width:1;transition:fill .15s,stroke .15s;}
.stem{stroke:#f7f0dd;stroke-width:1.2;transition:stroke .15s;}
.flag{fill:none;stroke:#f7f0dd;stroke-width:1.2;transition:stroke .15s;}
.ng.play .head{fill:#ff7a45!important;stroke:#ff7a45;}
.ng.play .stem,.ng.play .flag{stroke:#ff7a45!important;}
.empty{color:rgba(247,240,221,.5);font-size:12px;letter-spacing:.1em;padding:30px 0;text-align:center;}
</style></head><body>
<div class="sw">
  <div class="sh">
    <span class="st">Generated Score · 生成乐谱</span>
    <button class="sp" id="playBtn">▶ 演奏乐谱</button>
  </div>
  <div class="sscroll" id="sc">
    __SVG__
  </div>
</div>
<script>
var notes = __NOTES__;
var groups = document.querySelectorAll('.ng');
var sc = document.getElementById('sc');
// 入场：音符逐个从左到右浮现
[].forEach.call(groups, function (g, i) {
  setTimeout(function () { g.classList.add('show'); }, 120 + i * 85);
});
// 自动滚动到当前音符
function scrollTo(i) {
  var g = groups[i]; if (!g || !sc) return;
  var r = g.getBoundingClientRect(), sr = sc.getBoundingClientRect();
  sc.scrollLeft += (r.left + r.width / 2) - (sr.left + sr.width / 2);
}
var ac = null, playing = false, timers = [];
var btn = document.getElementById('playBtn');
function stop() {
  playing = false; if (btn) btn.textContent = '▶ 演奏乐谱';
  timers.forEach(clearTimeout); timers = [];
  [].forEach.call(groups, function (g) { g.classList.remove('play'); });
}
btn.addEventListener('click', function () {
  if (playing) { stop(); return; }
  try {
    ac = ac || new (window.AudioContext || window.webkitAudioContext)();
    if (ac.state === 'suspended') ac.resume();
  } catch (e) {}
  playing = true; btn.textContent = '❚❚ 停止';
  notes.forEach(function (n, i) {
    var tm = setTimeout(function () {
      [].forEach.call(groups, function (g) { g.classList.remove('play'); });
      if (groups[i]) { groups[i].classList.add('play'); scrollTo(i); }
      if (ac) {
        var f = 440 * Math.pow(2, (n.midi - 69) / 12);
        var o = ac.createOscillator(), g2 = ac.createGain();
        o.type = 'triangle'; o.frequency.value = f;
        o.connect(g2); g2.connect(ac.destination);
        var now = ac.currentTime, d = Math.max(0.18, n.dur);
        g2.gain.setValueAtTime(0, now);
        g2.gain.linearRampToValueAtTime(0.18, now + 0.012);
        g2.gain.exponentialRampToValueAtTime(0.001, now + d);
        o.start(now); o.stop(now + d + 0.05);
      }
    }, n.start * 1000);
    timers.push(tm);
  });
  var last = notes.length ? (notes[notes.length - 1].start + notes[notes.length - 1].dur) : 0;
  timers.push(setTimeout(stop, last * 1000 + 700));
});
</script></body></html>"""


def _build_svg(seq):
    seq = seq[:56]
    if not seq:
        return '<div class="empty">这段音乐没有可显示的音符</div>'

    clef_w = 50
    gap = 21
    pad_r = 22
    width = clef_w + len(seq) * gap + pad_r
    height = 124
    sp = 9                       # 五线谱线间距
    line_bottom = 86            # 第一线（最下方）y

    lines = []
    for i in range(5):
        y = line_bottom - i * sp
        lines.append(
            '<line class="stf" x1="%d" y1="%d" x2="%d" y2="%d"/>'
            % (clef_w - 8, y, width - 10, y))
    clef = '<text class="clef" x="3" y="%d">&#119070;</text>' % (line_bottom - 2)

    parts = []
    for i, n in enumerate(seq):
        midi = int(n.get('midi', 60))
        dur = float(n.get('dur', 0.2))
        p = round((midi - 60) / 2)          # 谱表位置：C4=0（下加一线）
        cx = clef_w + 10 + i * gap
        cy = line_bottom - (p - 2) * (sp / 2.0)

        hollow = dur >= 0.5                  # 二分音符空心
        head_fill = 'none' if hollow else '#f7f0dd'
        stem_down = midi >= 71              # B4 及以上符干向下

        head = ('<ellipse class="head" cx="%d" cy="%.1f" rx="5.2" ry="3.6" '
                'fill="%s" transform="rotate(-18 %d %.1f)"/>'
                % (cx, cy, head_fill, cx, cy))

        if stem_down:
            sx = cx - 5; sy = cy; ey = cy + 3 * sp
        else:
            sx = cx + 5; sy = cy; ey = cy - 3 * sp
        stem = '<line class="stem" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (sx, sy, sx, ey)

        flag = ''
        if 0 < dur < 0.28:
            if stem_down:
                flag = '<path class="flag" d="M%d %.1f q 6 -4 2 -12"/>' % (sx, ey)
            else:
                flag = '<path class="flag" d="M%d %.1f q 6 4 2 12"/>' % (sx, ey)

        ledger = ''
        if p <= 0:
            for k in range(0, p - 1, -1):
                ly = line_bottom - (k - 2) * (sp / 2.0)
                ledger += ('<line class="ledger" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>'
                           % (cx - 7, ly, cx + 7, ly))
        if p >= 10:
            for k in range(10, p + 1):
                ly = line_bottom - (k - 2) * (sp / 2.0)
                ledger += ('<line class="ledger" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>'
                           % (cx - 7, ly, cx + 7, ly))

        parts.append('<g class="ng" data-i="%d">%s%s%s%s</g>'
                     % (i, ledger, head, stem, flag))

    # 末尾小节线
    end_x = width - 12
    parts.append('<line class="barline" x1="%d" y1="%d" x2="%d" y2="%d"/>'
                 % (end_x, line_bottom, end_x, line_bottom - 4 * sp))

    svg = ('<svg class="ssvg" viewBox="0 0 %d %d" preserveAspectRatio="xMinYMid meet">'
           % (width, height))
    svg += ''.join(lines) + clef + ''.join(parts) + '</svg>'
    return svg


def build(seq):
    svg = _build_svg(seq)
    return (_HTML.replace("__SVG__", svg)
                 .replace("__NOTES__", json.dumps(seq[:56])))
