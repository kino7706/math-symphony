# -*- coding: utf-8 -*-
"""首屏：杂志封面式版面（1400×760 比例），蓝底网点 + 云海 + 电线杆 + 印刷质感。"""
import base64
import functools
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYER_DIR = os.path.join(HERE, "assets", "layers")

# 右下条码：12 根竖条的宽度与高度
_BARS = [(3, 46), (2, 40), (4, 48), (2, 36), (3, 44), (2, 30),
         (4, 46), (3, 38), (2, 44), (3, 34), (2, 46), (4, 40)]


def _img_b64(name):
    try:
        data = open(os.path.join(LAYER_DIR, name), "rb").read()
    except OSError:
        return ""
    return "data:image/png;base64," + base64.b64encode(data).decode()


_FAR = [("c1", 566, 42, 200, ".96"), ("c3", 560, 252, 172, ".9"),
        ("c4", 430, 332, 160, ".88"), ("c3", 40, 470, 240, ".8"),
        ("c4", 1072, 296, 140, ".62"), ("c3", 958, 468, 172, ".72"),
        ("c4", 306, 196, 118, ".55"), ("c3", 176, 468, 190, ".75"),
        ("c4", 690, 148, 128, ".58"), ("c4", 200, 92, 96, ".42"),
        ("c3", 1024, 502, 190, ".72")]


def _build_farclouds(srcs):
    key = {"c1": "cloud_1.png", "c3": "cloud_3.png", "c4": "cloud_4.png"}
    return "".join(
        '<img src="%s" style="left:%.2f%%;top:%.2f%%;width:%.2f%%;opacity:%s" alt="">'
        % (srcs[key[k]], x / 14.0, y / 7.7, w / 14.0, o)
        for k, x, y, w, o in _FAR)


def _build_score():
    x0, x1, y0, amp, per = 300, 1040, 210, 30, 340
    paths = []
    for i in range(5):
        pts = []
        for x in range(x0, x1 + 1, 15):
            y = y0 + i * 9 + amp * math.sin((x - x0) / per * 2 * math.pi)
            pts.append("%d,%.1f" % (x, y))
        paths.append("M" + " L".join(pts))
    notes = []
    for nx, off in [(395, 2), (500, 0), (610, 3), (700, 1), (800, 2)]:
        ny = y0 + off * 9 + amp * math.sin((nx - x0) / per * 2 * math.pi)
        notes.append(
            '<ellipse cx="%d" cy="%.1f" rx="6.4" ry="4.8" fill="#0a0d18"/>'
            '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#0a0d18" '
            'stroke-width="1.4"/>' % (nx, ny, nx + 6, ny, nx + 6, ny - 30))
    return ('<svg class="score" viewBox="0 0 1400 770" preserveAspectRatio="none" '
            'aria-hidden="true"><g fill="none" stroke="#0a0d18" stroke-opacity=".7" '
            'stroke-width="1.15">%s</g><g>%s</g></svg>'
            % ("".join('<path d="%s"/>' % p for p in paths), "".join(notes)))


def _build_staffroll():
    """左下角浮动乐谱：低音谱号 + 五线谱，音符随演奏逐个流出。"""
    notes = [
        (80, 50, 261.63), (136, 46, 293.66), (192, 42, 329.63),
        (248, 36, 392.00), (304, 32, 440.00), (360, 36, 392.00),
        (416, 42, 329.63), (472, 50, 261.63),
    ]
    lines = "".join(
        '<line x1="46" y1="%d" x2="548" y2="%d"/>' % (28 + i * 8, 28 + i * 8)
        for i in range(5))
    ns = "".join(
        '<g class="note" data-f="%.2f">'
        '<ellipse cx="%d" cy="%d" rx="5.2" ry="3.6" '
        'transform="rotate(-18 %d %d)"/>'
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke-width="1.3"/></g>'
        % (f, x, y, x, y, x + 5, y, x + 5, y - 26)
        for x, y, f in notes)
    return ('<div class="staffroll" aria-hidden="true">'
            '<svg viewBox="0 0 560 82" preserveAspectRatio="none">'
            '<g class="stfl" fill="none" stroke="#f7f0dd" stroke-opacity=".5" '
            'stroke-width="1" stroke-linecap="round">%s</g>'
            '<text x="5" y="57" '
            'font-family="Cambria Math,Segoe UI Symbol,serif" '
            'font-size="40" fill="#f7f0dd" fill-opacity=".92">&#119074;</text>'
            '<g class="snotes" fill="#f7f0dd" stroke="#f7f0dd">%s</g>'
            '<path class="slur" d="M78 24 Q300 2 524 24" fill="none" '
            'stroke="#f7f0dd" stroke-opacity=".85" stroke-width="1.3" '
            'stroke-linecap="round"/></svg></div>' % (lines, ns))


def _build_deco():
    ticks = "".join(
        '<line x1="10" y1="%d" x2="%d" y2="%d"/>' % (y, 17 if y % 60 else 22, y)
        for y in range(60, 701, 12))
    return ('<svg class="deco" viewBox="0 0 1400 770" preserveAspectRatio="none" '
            'aria-hidden="true">'
            '<g stroke="#f7f0dd" stroke-opacity=".4" stroke-width="1" fill="none">'
            '<path d="M22 46V22h26"/><path d="M1378 46V22h-26"/>'
            '<path d="M22 700v22h26"/><path d="M1378 700v22h-26"/></g>'
            '<g stroke="#f7f0dd" stroke-opacity=".22" stroke-width="1">%s</g>'
            '<g stroke="#f7f0dd" stroke-opacity=".45" fill="none">'
            '<circle cx="1352" cy="702" r="9"/><path d="M1338 702h28M1352 688v28"/></g>'
            '<circle cx="648" cy="118" r="54" fill="none" stroke="#ff7a45" '
            'stroke-opacity=".5" stroke-width="1.1"/>'
            '<circle cx="648" cy="118" r="2.4" fill="#ff7a45" fill-opacity=".8"/>'
            '<text x="648" y="200" text-anchor="middle" fill="#f7f0dd" '
            'fill-opacity=".45" font-family="Georgia,serif" font-size="11" '
            'letter-spacing=".18em">&#952; / 04</text>'
            '<text x="300" y="238" fill="#f7f0dd" fill-opacity=".5" '
            'font-family="Georgia,serif" font-size="11" letter-spacing=".08em">'
            '&#402;(x) = A &#183; sin(&#969;t + &#966;)</text></svg>' % ticks)


@functools.lru_cache(maxsize=1)
def build_hero():
    srcs = {name: _img_b64(name) for name in
            ("cloud_big.png", "pole.png", "cloud_1.png", "cloud_3.png", "cloud_4.png")}
    bars = "".join(
        '<i style="width:%dpx;height:%dpx"></i>' % (w, h) for w, h in _BARS
    )
    return (_TEMPLATE
            .replace("__SCORE__", _build_score())
            .replace("__STAFF__", _build_staffroll())
            .replace("__DECO__", _build_deco())
            .replace("__FAR__", _build_farclouds(srcs))
            .replace("__CLOUD__", srcs["cloud_big.png"])
            .replace("__POLE__", srcs["pole.png"])
            .replace("__BARS__", bars))


_TEMPLATE = """<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8"><style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;400&display=swap');
html, body { margin:0; padding:0; height:100%; background:#2c0a55; overflow:hidden; }

/* 画布：宽度自适应，高度铺满嵌入框；尺寸以 1400×760 为基准换算成 % 与 vw。 */
.cover { position:relative; width:100%; height:100%; min-height:760px; overflow:hidden;
  background:linear-gradient(158deg,#1f3fd8 0%,#2434b4 46%,#2c0a55 100%);
  font-family:"Segoe UI","Microsoft YaHei",sans-serif; }

/* 网点：多层不同间距 + 遮罩做出密度渐变，深靛蓝印刷。 */
.halftone, .grain { position:absolute; inset:0; width:100%; height:100%;
  pointer-events:none; }
.ht-a, .ht-b, .ht-c, .ht-hi { position:absolute; inset:0; width:100%; height:100%;
  pointer-events:none; z-index:11; mix-blend-mode:multiply; }
.ht-a { opacity:.6;
  -webkit-mask-image:radial-gradient(56% 62% at 20% 84%,#000 0%,transparent 80%);
  mask-image:radial-gradient(56% 62% at 20% 84%,#000 0%,transparent 80%); }
.ht-b { opacity:.46;
  -webkit-mask-image:radial-gradient(60% 66% at 88% 16%,#000 0%,transparent 82%);
  mask-image:radial-gradient(60% 66% at 88% 16%,#000 0%,transparent 82%); }
.ht-c { opacity:.28;
  -webkit-mask-image:linear-gradient(180deg,#000 0%,transparent 74%);
  mask-image:linear-gradient(180deg,#000 0%,transparent 74%); }
.ht-hi { opacity:.34; mix-blend-mode:screen;
  -webkit-mask-image:radial-gradient(50% 58% at 30% 18%,#000 0%,transparent 78%);
  mask-image:radial-gradient(50% 58% at 30% 18%,#000 0%,transparent 78%); }
.grain { z-index:12; mix-blend-mode:overlay; opacity:.45; }

/* 朱红竖块 / 深紫底块 */
.cblock { position:absolute; right:0; top:0; width:8.43%; height:100%; z-index:6;
  background-color:#e94f2f;
  background-image:radial-gradient(rgba(60,10,0,.14) 1px,transparent 1.5px);
  background-size:2.5px 2.5px;
  box-shadow:inset 2px 0 0 rgba(247,240,221,.85); }
.pblock { position:absolute; left:0; bottom:0; width:30.71%; height:37.63%;
  background:#2c0a55; z-index:2; }

/* 线缆切割：与电线杆同坐标系，色带两边正好贴在两根电线上。
   用三层圆点 + 渐变遮罩代替实色，越靠近下沿点越大越密。 */
.wirecut { position:absolute; right:-1.14%; top:-9.21%; height:118.42%;
  aspect-ratio:1 / 1; z-index:4; pointer-events:none;
  clip-path:polygon(0 84.8%, 100% 8%, 100% 100%, 0 100%); }
.wirecut i { position:absolute; inset:0; }
.wd-a { background-image:radial-gradient(circle, #2c0a55 1.6px, transparent 1.9px);
  background-size:6px 6px;
  -webkit-mask-image:linear-gradient(144deg, transparent 0%, rgba(0,0,0,.55) 16%, #000 45%);
          mask-image:linear-gradient(144deg, transparent 0%, rgba(0,0,0,.55) 16%, #000 45%); }
.wd-b { background-image:radial-gradient(circle, #2c0a55 3.2px, transparent 3.6px);
  background-size:10px 10px;
  -webkit-mask-image:linear-gradient(144deg, transparent 30%, #000 68%);
          mask-image:linear-gradient(144deg, transparent 30%, #000 68%); }
.wd-c { background-image:radial-gradient(circle, #2c0a55 6.4px, transparent 6.9px);
  background-size:16px 16px;
  -webkit-mask-image:linear-gradient(144deg, transparent 58%, #000 92%);
          mask-image:linear-gradient(144deg, transparent 58%, #000 92%); }

/* 中景云片：多组独立云营造纵深，随鼠标轻微横移。 */
.farclouds { position:absolute; inset:0; z-index:5; pointer-events:none;
  translate:calc(var(--mx,0) * 3px) calc(var(--my,0) * 2px); }
.farclouds img { position:absolute; display:block; }

/* 黑色波浪五线谱：浮在云与电线之上，文字之下。 */
.score { position:absolute; inset:0; width:100%; height:100%; z-index:17;
  pointer-events:none;
  translate:calc(var(--mx,0) * -2px) calc(var(--my,0) * -1.5px); }

/* 印刷装饰：四角裁切线、边缘刻度、套准标记、角注。 */
.deco { position:absolute; inset:0; width:100%; height:100%; z-index:18;
  pointer-events:none; }

/* 电线可拨动：与电线同坐标，鼠标靠近时该线发光并振动。 */
.strings { position:absolute; right:-1.14%; top:-9.21%; height:118.42%;
  aspect-ratio:1/1; z-index:10; pointer-events:none; }
.strings svg { display:block; width:100%; height:100%; }
.strings line { stroke:#f7f0dd; stroke-width:2; opacity:0;
  vector-effect:non-scaling-stroke; }
.strings line.on { animation:strum .75s ease-out; }
@keyframes strum {
  0%   { opacity:.85; transform:translateX(0); }
  12%  { transform:translateX(3px); }
  28%  { transform:translateX(-2.4px); }
  45%  { transform:translateX(1.6px); }
  62%  { transform:translateX(-1px); }
  80%  { transform:translateX(.5px); }
  100% { opacity:0; transform:translateX(0); } }

/* 样张卡可拖动 */
.spec { touch-action:none; }

/* 长按曝光：整幅转双色印刷 */
.riso { position:fixed; inset:0; z-index:60; pointer-events:none; opacity:0;
  background:linear-gradient(160deg,#ff6a3c 0%,#e94f2f 45%,#2c0a55 100%);
  mix-blend-mode:multiply; transition:opacity .3s ease; }
body.riso .riso { opacity:.85; }
body.riso .cover { filter:grayscale(1) contrast(1.12); }
body.flash .cover::after { content:""; position:absolute; inset:0; z-index:70;
  background:#fff; pointer-events:none; animation:flashOut .34s ease-out forwards; }
@keyframes flashOut { 0%{opacity:.7} 100%{opacity:0} }

/* 开场：背景 → 云与电线杆 → 文字与细节 */
@keyframes bgIn { from { opacity:0 } to { opacity:1 } }
@keyframes fadeUp {
  from { opacity:0; filter:blur(8px); }
  to   { opacity:1; filter:blur(0); } }
.cover { animation:bgIn .8s ease-out both; }
.cbig { animation:fadeUp 1s ease-out .35s both; }
.wirecut { animation:fadeUp 1s ease-out .5s both; }
.farclouds { animation:fadeUp 1s ease-out .55s both; }
.pole { animation:fadeUp 1.1s ease-out .8s both; }
.score { animation:fadeUp 1s ease-out 1.05s both; }

/* 左下角浮动乐谱：低音谱号 + 五线谱，音符随演奏逐个流出 */
.staffroll { position:absolute; left:2.5%; bottom:13.2%; width:36%; z-index:25;
  pointer-events:none; opacity:0;
  animation:fadeUp .9s ease-out 1.15s both;
  translate:calc(var(--mx,0) * -3px) calc(var(--my,0) * -2px); }
.staffroll svg { display:block; width:100%; height:auto; overflow:visible;
  filter:drop-shadow(.1vw .14vw 0 rgba(44,10,85,.85)); }
.staffroll .note { opacity:0; transform-box:fill-box; transform-origin:center;
  transform:scale(.25) translateY(-5px);
  transition:opacity .3s ease, transform .32s cubic-bezier(.2,.85,.3,1.4); }
.staffroll .note.on { opacity:1; transform:scale(1) translateY(0); }
.staffroll .note.on ellipse { fill:#e9ff5c; }
.staffroll .note.on line { stroke:#e9ff5c; }
.staffroll .note.play ellipse { fill:#ff7a45; }
.staffroll .note.play line { stroke:#ff7a45; }
.staffroll .slur { stroke-dasharray:0; stroke-dashoffset:0;
  transition:stroke-dashoffset 1.15s ease-out; }
.mast { animation:fadeUp .9s ease-out 1.15s both; }
.lines .item { animation:fadeUp .7s ease-out both; }
.lines .item:nth-child(1) { animation-delay:1.3s; }
.lines .item:nth-child(2) { animation-delay:1.42s; }
.lines .item:nth-child(3) { animation-delay:1.54s; }
.spec { animation:fadeUp .8s ease-out 1.5s both; }
.quote { animation:fadeUp .8s ease-out 1.65s both; }
.vert { animation:fadeUp .8s ease-out 1.75s both; }
.scope { animation:fadeUp .9s ease-out 1.85s both; }
.micro, .big01, .bigword { animation:fadeUp .9s ease-out 1.9s both; }
.deco { animation:fadeUp .9s ease-out 1.95s both; }
.foot, .barcode { animation:fadeUp .8s ease-out 2.05s both; }


/* 云海与电线杆：独立透明图层，云层原位小幅漂浮。 */
/* 云层贴底对齐：窄屏时整幅等比缩小时，云底硬边落在画布外，不会露出平切边。 */
.cbig { position:absolute; left:6.86%; bottom:-4.16%; width:80.71%; z-index:5;
  pointer-events:none; }
.cbig img { display:block; width:100%;
  filter:contrast(1.05) saturate(.9) drop-shadow(.64vw .79vw 0 rgba(44,10,85,.9));
  animation:cloudFloat 28s ease-in-out infinite alternate; }
@keyframes cloudFloat {
  from { transform:translate3d(-.32vw,.21vw,0) scale(1.004); }
  to   { transform:translate3d(.36vw,-.29vw,0) scale(1); } }
.pole { position:absolute; right:-1.14%; top:-9.21%; height:118.42%; z-index:9;
  translate:calc(var(--mx,0) * 3px) calc(var(--my,0) * 2px); }
.pole img { display:block; height:100%; width:auto;
  filter:contrast(1.04) brightness(.98); }

/* 刊名 */
.mast { position:absolute; left:3.71%; top:5.26%; z-index:20;
  translate:calc(var(--mx,0) * -4px) calc(var(--my,0) * -3px); }
.kick { font-family:"Helvetica Neue",Arial,sans-serif; font-size:.64vw;
  letter-spacing:.4em; color:#d8c6ff; }
.mast h1 { margin:.86vw 0 0; font-family:"Noto Serif SC","SimSun",serif;
  font-weight:400; font-size:9vw; line-height:.94; letter-spacing:-.01em;
  color:#f7f0dd; white-space:nowrap; }
.mast h1 span { display:inline-block; text-shadow:.64vw .79vw 0 #2c0a55; }
.mast h1 .coral { color:#ff6a3c; }
.mast h1 .outline { color:transparent; -webkit-text-stroke:2px #f7f0dd;
  text-shadow:none; }
.mast h1 .fill { background-image:url('__CLOUD__'); background-size:54.3vw auto;
  background-position:34% 62%; -webkit-background-clip:text; background-clip:text;
  color:transparent; -webkit-text-stroke:1.2px rgba(247,240,221,.55);
  text-shadow:none; }
.mrule { width:22.71%; height:1px; background:rgba(247,240,221,.55);
  margin:1vw 0 .71vw; }
.sub { font-family:"Helvetica Neue",Arial,sans-serif; font-size:.64vw;
  letter-spacing:.42em; color:rgba(247,240,221,.82); }

/* 三组导读 */
.lines { position:absolute; left:3.86%; top:35.26%; width:25.71%; z-index:20;
  translate:calc(var(--mx,0) * -6px) calc(var(--my,0) * -4px); }
.item { border-top:1px solid rgba(247,240,221,.4); padding:.57vw 0 .71vw;
  display:flex; gap:.93vw; }
.item:first-child { border-top:2px solid #f7f0dd; }
.no { font-family:"Helvetica Neue",Arial,sans-serif; font-size:.71vw;
  letter-spacing:.2em; color:#e9ff5c; padding-top:.21vw; }
.e { font-family:"Helvetica Neue",Arial,sans-serif; font-size:.5vw;
  letter-spacing:.32em; color:#d8c6ff; margin-bottom:.21vw; }
.t { font-family:"Noto Serif SC","SimSun",serif; font-size:1.57vw;
  color:#f7f0dd; letter-spacing:.05em; line-height:1.2; }
.d { font-family:"Helvetica Neue",Arial,sans-serif; font-size:.71vw;
  color:rgba(247,240,221,.6); margin-top:.36vw; letter-spacing:.05em; }

/* 引言 */
.quote { position:absolute; left:53%; top:33.68%; width:23.57%; z-index:20;
  font-family:"Noto Serif SC","SimSun",serif; font-size:2.43vw; line-height:1.36;
  color:#f7f0dd; text-shadow:.43vw .57vw 0 #2c0a55;
  translate:calc(var(--mx,0) * -8px) calc(var(--my,0) * -5px); }
.quote .src { font-family:"Helvetica Neue",Arial,sans-serif; font-size:.57vw;
  letter-spacing:.34em; color:rgba(247,240,221,.72); margin-top:1vw;
  padding-top:.71vw; border-top:1px solid rgba(247,240,221,.4);
  text-shadow:none; }

/* 样张卡 */
.spec { position:absolute; left:56.43%; top:5.79%; width:15.14%;
  padding:.5vw .5vw 1.71vw; background:#f7f0dd; transform:rotate(-1.8deg);
  box-shadow:.64vw .79vw 0 #2c0a55; z-index:21;
  translate:calc(var(--mx,0) * -10px) calc(var(--my,0) * -7px); }
.spec img { display:block; width:100%; height:8.71vw; object-fit:cover;
  object-position:24% 72%; filter:contrast(1.06) saturate(.9); }
.spec span { position:absolute; left:.57vw; bottom:.36vw;
  font-family:"Helvetica Neue",Arial,sans-serif; font-size:.54vw;
  letter-spacing:.22em; color:#1d1b3a; }

/* 竖排大标题 / 竖排小字 / 微缩注记 */
.vert { position:absolute; right:9.57%; top:25.79%; writing-mode:vertical-rl;
  font-family:"Noto Serif SC","SimSun",serif; font-size:3.29vw;
  letter-spacing:.14em; color:#f7f0dd; z-index:20;
  text-shadow:.5vw .64vw 0 #2c0a55;
  translate:calc(var(--mx,0) * -5px) calc(var(--my,0) * -4px); }
.lvert { position:absolute; left:.86%; top:27.63%; writing-mode:vertical-rl;
  font-family:"Helvetica Neue",Arial,sans-serif; font-size:.5vw;
  letter-spacing:.46em; color:rgba(247,240,221,.55); z-index:20; }
.micro { position:absolute; left:3.14%; bottom:7.63%; width:12.29%; z-index:8;
  font-family:"Helvetica Neue",Arial,sans-serif; font-size:.5vw; line-height:1.95;
  letter-spacing:.08em; color:rgba(247,240,221,.5); text-align:justify; }

.bigword { position:absolute; left:-.57%; bottom:-3.16%; z-index:6;
  font-family:"Helvetica Neue",Arial,sans-serif; font-size:19.3vw; font-weight:700;
  letter-spacing:.02em; color:transparent; -webkit-text-stroke:2px rgba(247,240,221,.16);
  pointer-events:none; }
.big01 { position:absolute; left:1%; bottom:7.63%; z-index:7;
  font-family:"Noto Serif SC",serif; font-size:21.4vw; line-height:1;
  color:transparent; -webkit-text-stroke:2px rgba(247,240,221,.26);
  pointer-events:none; }

.barcode { position:absolute; right:2.14%; bottom:7.89%; display:flex; gap:2px;
  align-items:flex-end; z-index:22; }
.barcode i { display:block; background:#f7f0dd; }
.foot { position:absolute; left:0; right:0; bottom:0; height:42px; display:flex;
  justify-content:space-between; align-items:center; padding:0 2.86%; z-index:24;
  background:#f7f0dd; color:#1d1b3a;
  font-family:"Helvetica Neue",Arial,sans-serif; font-size:.64vw;
  letter-spacing:.3em; border-top:1px solid rgba(23,19,43,.45);
  background-image:radial-gradient(rgba(30,20,10,.1) 1px,transparent 1.5px);
  background-size:3px 3px; }
.frame { position:absolute; inset:1%; border:1px solid rgba(247,240,221,.32);
  z-index:23; pointer-events:none; }

/* ── 中部示波器：随鼠标调制的实时波形，点击定格 ───────────────── */
.scope { position:absolute; left:3%; right:10%; top:40%; height:150px; z-index:13;
  pointer-events:none; opacity:calc(1 - var(--sp,0) * .9); }
.scope svg { position:absolute; inset:0; width:100%; height:100%; overflow:visible; }
.scope .grid { position:absolute; inset:0; pointer-events:none;
  background-image:
    repeating-linear-gradient(90deg,
      rgba(247,240,221,.07) 0 1px, transparent 1px 60px),
    repeating-linear-gradient(0deg,
      rgba(247,240,221,.05) 0 1px, transparent 1px 30px);
  -webkit-mask-image:linear-gradient(90deg, transparent 0, #000 10%, #000 90%, transparent 100%);
  mask-image:linear-gradient(90deg, transparent 0, #000 10%, #000 90%, transparent 100%); }
.scope .ticks { position:absolute; left:0; right:0; top:50%; height:9px;
  margin-top:-4.5px;
  background:repeating-linear-gradient(90deg,
    rgba(247,240,221,.26) 0 1px, transparent 1px 26px); }
.scope path { fill:none; vector-effect:non-scaling-stroke; }
.trace-glow { stroke:#ff7a45; stroke-width:8px; opacity:.22; }
.trace { stroke:#ff7a45; stroke-width:2.4px; opacity:1; }
.trace-echo { stroke:#ff7a45; stroke-width:1.2px; opacity:.3; }
.axis { stroke:rgba(247,240,221,.22); stroke-width:1px; stroke-dasharray:2 5; }
.scan line { stroke:#e9ff5c; stroke-width:.9px; opacity:.45; }
.scan circle { fill:#e9ff5c; opacity:.9; }
.scope.hold .trace { stroke:#e9ff5c; opacity:1; }
.scope.hold .trace-glow { stroke:#e9ff5c; opacity:.3; }
.scope.hold .trace-echo { stroke:#e9ff5c; opacity:.45; }
.edge { position:absolute; bottom:-6px; font-family:"Helvetica Neue",Arial,sans-serif;
  font-size:.5vw; letter-spacing:.22em; color:rgba(247,240,221,.42); }
.readout { position:absolute; right:4%; top:calc(50% + 12px);
  display:flex; align-items:baseline; gap:.5vw;
  font-family:"Helvetica Neue",Arial,sans-serif; color:#f7f0dd; }
.readout .rk { font-size:.5vw; letter-spacing:.28em; color:#d8c6ff; }
.readout b { font-size:1.02vw; font-weight:300; line-height:1;
  font-variant-numeric:tabular-nums; }
.readout i { font-style:normal; font-size:.47vw; letter-spacing:.18em;
  color:rgba(247,240,221,.6); }
.readout .rh { font-size:.47vw; letter-spacing:.16em;
  color:rgba(247,240,221,.45); margin-left:.45vw; }

/* 滚动联动：下滑时各层以不同速度让位，并压暗一层。 */
.shade { position:absolute; inset:0; z-index:19; pointer-events:none;
  background:linear-gradient(180deg, rgba(8,6,32,.55) 0%,
    rgba(8,6,32,.12) 62%, rgba(8,6,32,0) 100%);
  opacity:calc(var(--sp,0) * .65); }
.mast  { transform:translateY(calc(var(--sp,0) * -26px)); }
.lines { transform:translateY(calc(var(--sp,0) * -16px)); }
.quote { transform:translateY(calc(var(--sp,0) * -10px)); }
.spec  { transform:translateY(calc(var(--sp,0) * -22px)) rotate(-1.8deg); }
.vert  { transform:translateY(calc(var(--sp,0) * -8px)); }
.cbig  { transform:translateY(calc(var(--sp,0) * 18px)); }
.pole  { transform:translateY(calc(var(--sp,0) * 10px)); }

/* 点击云海升起的音符 */
.note-pop { position:absolute; z-index:26; pointer-events:none;
  font-family:"Cambria Math","Times New Roman",serif; font-size:1.8vw;
  color:#f7f0dd; text-shadow:.14vw .18vw 0 #2c0a55;
  transform:translate(-50%,-50%); animation:noteUp 1.4s ease-out forwards; }
@keyframes noteUp {
  0%   { opacity:0; transform:translate(-50%,-50%) scale(.6); }
  18%  { opacity:1; }
  100% { opacity:0; transform:translate(-50%,-180%) scale(1.2); } }

@media (prefers-reduced-motion: reduce) {
  .cbig img { animation:none; }
  .note-pop { display:none; }
  .staffroll { opacity:1; }
  .staffroll .note { opacity:1; transform:none; }
  .staffroll .slur { stroke-dashoffset:0; }
  .cover, .cbig, .wirecut, .farclouds, .pole, .score, .staffroll, .mast,
  .lines .item, .spec, .quote, .vert, .scope, .micro, .big01, .bigword,
  .deco, .foot, .barcode { animation:none; }
}

/* 窄屏：改成竖版海报，隐藏次要注记，云与电线杆重新定位。 */
@media (max-width: 900px) {
  .mast { left:7%; top:6.5%; max-width:86%; }
  .mast h1 { font-size:min(14vw, 62px); }
  .kick, .sub { font-size:9px; letter-spacing:.24em; }
  .sub { font-size:8px; line-height:1.7; letter-spacing:.16em; }
  .spec, .vert, .bigword, .big01, .micro, .lvert, .deco, .barcode,
  .score { display:none; }
  .scope { left:6%; right:6%; top:19%; height:120px; }
  .scope .edge, .scope .readout { display:none; }
  .staffroll { left:5%; bottom:8.5%; width:64%; padding:7px 9px;
    background:rgba(26,11,51,.62); border-radius:3px; }
  .lines { left:8%; top:40%; width:84%; }
  .lines .item { padding:8px 0 10px; gap:10px; }
  .lines .no { font-size:10px; padding-top:2px; }
  .lines .e { font-size:8px; margin-bottom:3px; }
  .lines .t { font-size:19px; }
  .lines .d { display:none; }
  .quote { left:8%; top:66%; width:84%; font-size:20px; line-height:1.4;
    text-shadow:3px 4px 0 #2c0a55; }
  .quote .src { font-size:8px; margin-top:10px; padding-top:8px;
    letter-spacing:.2em; }
  .cbig { left:-16%; width:132%; bottom:-6%; }
  .pole, .strings { height:100%; top:-2%; right:-30%; }
  .foot { font-size:8px; padding:0 4%; letter-spacing:.1em; }
  .wirecut { opacity:.9; }
}

</style></head>
<body>
<div class="cover">
  <div class="pblock"></div>
  <div class="cblock"></div>

  <div class="wirecut">
    <i class="wd-a"></i><i class="wd-b"></i><i class="wd-c"></i>
  </div>

  <div class="cbig"><img src="__CLOUD__" alt=""></div>
  <div class="farclouds">__FAR__</div>
  <div class="pole"><img src="__POLE__" alt=""></div>

  __SCORE__
  __STAFF__
  __DECO__

  <div class="strings">
    <svg viewBox="0 0 1024 1024" preserveAspectRatio="none" aria-hidden="true">
      <line x1="0" y1="719" x2="971" y2="0"/>
      <line x1="0" y1="868" x2="1024" y2="82"/>
      <line x1="28" y1="1024" x2="1024" y2="366"/>
    </svg>
  </div>

  <svg class="ht-a" viewBox="0 0 1400 760" preserveAspectRatio="none">
    <defs><pattern id="h1" width="3" height="3" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="#071033"/></pattern></defs>
    <rect width="1400" height="760" fill="url(#h1)"/>
  </svg>
  <svg class="ht-b" viewBox="0 0 1400 760" preserveAspectRatio="none">
    <defs><pattern id="h2" width="6" height="6" patternUnits="userSpaceOnUse">
      <circle cx="3" cy="3" r="1.65" fill="#071033"/></pattern></defs>
    <rect width="1400" height="760" fill="url(#h2)"/>
  </svg>
  <svg class="ht-c" viewBox="0 0 1400 760" preserveAspectRatio="none">
    <defs><pattern id="h3" width="11" height="11" patternUnits="userSpaceOnUse">
      <circle cx="5.5" cy="5.5" r="2.7" fill="#071033"/></pattern></defs>
    <rect width="1400" height="760" fill="url(#h3)"/>
  </svg>
  <svg class="ht-hi" viewBox="0 0 1400 760" preserveAspectRatio="none">
    <defs><pattern id="h4" width="6" height="6" patternUnits="userSpaceOnUse">
      <circle cx="3" cy="3" r="1.5" fill="#f7f0dd"/></pattern></defs>
    <rect width="1400" height="760" fill="url(#h4)"/>
  </svg>
  <svg class="grain" viewBox="0 0 1400 760" preserveAspectRatio="none">
    <filter id="gr"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2"
      stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter>
    <rect width="1400" height="760" filter="url(#gr)"/>
  </svg>

  <div class="shade"></div>

  <div class="scope">
    <svg viewBox="0 0 1400 150" preserveAspectRatio="none" aria-hidden="true">
      <line class="axis" x1="0" y1="75" x2="1400" y2="75"/>
      <path class="trace-echo" d=""/>
      <path class="trace-glow" d=""/>
      <path class="trace" d=""/>
      <g class="scan">
        <line x1="700" y1="16" x2="700" y2="134"/>
        <circle cx="700" cy="75" r="2.6"/>
      </g>
    </svg>
    <div class="grid"></div>
    <div class="ticks"></div>
    <div class="edge" style="left:0">0.00 s</div>
    <div class="edge" style="right:0">1.40 s</div>
    <div class="readout">
      <span class="rk">SIGNAL</span>
      <b id="roF">3.42</b><i>Hz</i>
      <b id="roA">.62</b><i>AMP</i>
      <b id="roP">128</b><i>°</i>
      <span class="rh">点击定格</span>
    </div>
  </div>

  <div class="mast">
    <div class="kick">MATH SYMPHONY — VOL.03 / 2026</div>
    <h1><span>数</span><span class="fill">理</span><span class="coral">交</span><span class="outline">响</span></h1>
    <div class="mrule"></div>
    <div class="sub">MATHEMATICAL SONIFICATION — 公式 · 结构 · 声音</div>
  </div>

  <div class="lines">
    <div class="item"><div class="no">01</div><div>
      <div class="e">PARSE</div><div class="t">公式解析</div>
      <div class="d">把表达式拆成结构树，读出嵌套与运算</div></div></div>
    <div class="item"><div class="no">02</div><div>
      <div class="e">MAP</div><div class="t">音色映射</div>
      <div class="d">每个节点对应一种音色、力度与位置</div></div></div>
    <div class="item"><div class="no">03</div><div>
      <div class="e">PLAY</div><div class="t">乐句生成</div>
      <div class="d">点击云海落下音符，听见公式的声音</div></div></div>
  </div>

  <div class="quote">公式即乐谱，<br>云海即声场。<div class="src">FIELD NOTES / 实验手记</div></div>

  <div class="spec"><img src="__CLOUD__" alt=""><span>SPECIMEN 04 / 云海切片</span></div>
  <div class="vert">把公式听成音乐</div>
  <div class="lvert">MATH SYMPHONY — FORMULA TO SOUND — 2026</div>
  <div class="micro">公式被解析为抽象语法树，节点决定音高、时值与音色；根节点是主音，嵌套是延迟，矩阵是空间。每一次点击，都是一次从符号到声音的翻译。</div>
  <div class="bigword">MUSIC</div>
  <div class="big01">01</div>
  <div class="barcode">__BARS__</div>
  <div class="frame"></div>
  <div class="foot"><span>FORMULA → AST → TIMBRE → PHRASE</span>
    <span>数理交响 · INTERACTIVE EXPERIMENT</span><span>¥ 0.00</span></div>
</div>
<div class="riso"></div>
<script>
(function () {
  var cover = document.querySelector('.cover');
  var root = document.documentElement;
  if (!cover) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var tx = 0, ty = 0, cx = 0, cy = 0;
  var tmx = 0.5, tmy = 0.5, mx = 0.5, my = 0.5;
  var phase = 0, hold = false, sp = 0, targetSp = 0, wheelSp = 0;
  var lastText = 0, running = false;

  var scope = document.querySelector('.scope');
  var trace = document.querySelector('.trace');
  var glow = document.querySelector('.trace-glow');
  var echo = document.querySelector('.trace-echo');
  var scanLine = document.querySelector('.scan line');
  var scanDot = document.querySelector('.scan circle');
  var roF = document.getElementById('roF');
  var roA = document.getElementById('roA');
  var roP = document.getElementById('roP');

  // 取本 iframe 在父页面中的位置，换算滚动进度；跨域时退回滚轮累计。
  var frameEl = null;
  try { frameEl = window.frameElement; } catch (e) { frameEl = null; }

  function progress() {
    if (!frameEl) return -1;
    try {
      var r = frameEl.getBoundingClientRect();
      if (!r || !r.height) return -1;
      if (r.bottom < 0) return 1;
      return Math.max(0, Math.min(1, -r.top / r.height));
    } catch (e) { frameEl = null; return -1; }
  }

  function pointMove(e) {
    var r = cover.getBoundingClientRect();
    tx = ((e.clientX - r.left) / r.width - 0.5) * 2;
    ty = ((e.clientY - r.top) / r.height - 0.5) * 2;
    tmx = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
    tmy = Math.max(0, Math.min(1, (e.clientY - r.top) / r.height));
  }
  cover.addEventListener('mousemove', pointMove);
  // 触屏：手指滑动同样驱动波峰与视差（passive 保证页面仍可滚动）
  cover.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'mouse') return;
    pointMove(e);
  }, { passive: true });
  cover.addEventListener('mouseleave', function () { tx = 0; ty = 0; });

  cover.addEventListener('wheel', function (e) {
    if (frameEl) return;
    wheelSp = Math.max(0, Math.min(1, wheelSp + e.deltaY / 700));
  }, { passive: true });

  cover.addEventListener('click', function (e) {
    if (e.target.closest('.mast, .lines, .quote, .spec, .vert, .foot, .readout')) return;
    var r = cover.getBoundingClientRect();
    var x = e.clientX - r.left, y = e.clientY - r.top;
    if (y < r.height * 0.18) return;
    hold = !hold;
    scope.classList.toggle('hold', hold);
    var pool = '♪♫♩∫π∑Δ∞';
    var n = document.createElement('span');
    n.className = 'note-pop';
    n.textContent = pool.charAt(Math.floor(Math.random() * pool.length));
    n.style.left = x + 'px';
    n.style.top = y + 'px';
    cover.appendChild(n);
    window.setTimeout(function () { n.remove(); }, 1400);
    tone(523.25, .4, .1);
  });

  // ---- 拨弦：鼠标靠近电线即振动并发声 ----
  var ac = null;
  function tone(freq, dur, vol) {
    try {
      ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      if (ac.state === 'suspended') ac.resume();
      var o = ac.createOscillator(), g = ac.createGain();
      o.type = 'triangle';
      o.frequency.value = freq;
      g.gain.setValueAtTime(0.0001, ac.currentTime);
      g.gain.exponentialRampToValueAtTime(vol || .16, ac.currentTime + .012);
      g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + dur);
      o.connect(g); g.connect(ac.destination);
      o.start(); o.stop(ac.currentTime + dur + .03);
    } catch (err) {}
  }

  var strSvg = document.querySelector('.strings svg');
  var strLines = document.querySelectorAll('.strings line');
  var strDef = [
    { n: 53.5, c: 577.9, f: 392.00 },
    { n: 52.5, c: 688.4, f: 329.63 },
    { n: 56.5, c: 869.4, f: 261.63 }
  ];
  var strLast = [0, 0, 0];

  cover.addEventListener('mousemove', function (e) {
    if (!strSvg || !strLines.length) return;
    var r = strSvg.getBoundingClientRect();
    if (!r.width) return;
    var px = (e.clientX - r.left) / r.width * 1024;
    var py = (e.clientY - r.top) / r.height * 1024;
    var now = Date.now();
    for (var i = 0; i < strDef.length; i++) {
      var t = strDef[i].n * Math.PI / 180;
      var dist = Math.abs(px * Math.cos(t) + py * Math.sin(t) - strDef[i].c);
      if (dist < 9 && now - strLast[i] > 900) {
        strLast[i] = now;
        var ln = strLines[i];
        ln.classList.remove('on');
        void ln.getBoundingClientRect();
        ln.classList.add('on');
        tone(strDef[i].f, .55);
      }
    }
  });

  // ---- 左下角乐谱：音符逐个出现并同步发声 ----
  var staff = document.querySelector('.staffroll');
  var staffNotes = staff ? staff.querySelectorAll('.note') : [];
  var slurEl = staff ? staff.querySelector('.slur') : null;
  var staffT = null, staffIdx = 0, audioReady = false;
  function slurHide() {
    if (!slurEl) return;
    try {
      var len = slurEl.getTotalLength() || 1;
      slurEl.style.strokeDasharray = len;
      slurEl.style.strokeDashoffset = len;
    } catch (e) {}
  }
  function staffReset() {
    for (var i = 0; i < staffNotes.length; i++)
      staffNotes[i].classList.remove('on', 'play');
    slurHide();
    staffIdx = 0;
  }
  function staffStep() {
    if (staffIdx >= staffNotes.length) {
      return;
    }
    var n = staffNotes[staffIdx];
    n.classList.add('on');
    if (staffIdx === 2 && slurEl) slurEl.style.strokeDashoffset = '0';
    n.classList.add('play');
    (function (el) { window.setTimeout(function () { el.classList.remove('play'); }, 220); })(n);
    if (audioReady) tone(parseFloat(n.getAttribute('data-f')), .5, .12);
    staffIdx++;
    staffT = window.setTimeout(staffStep, 430);
  }
  function startStaff() {
    if (!staff || reduce) return;
    clearTimeout(staffT);
    staffReset();
    staffT = window.setTimeout(staffStep, 200);
  }
  function unlockAudio() {
    if (audioReady) return;
    try {
      ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      if (ac.state === 'suspended') ac.resume();
      audioReady = true;
    } catch (e) {}
    startStaff();
  }
  cover.addEventListener('pointerdown', unlockAudio);
  window.addEventListener('keydown', unlockAudio);
  slurHide();

  // ---- 样张卡拖动 ----
  var spec = document.querySelector('.spec');
  var drag = false, dsx = 0, dsy = 0;
  function endDrag() {
    if (!drag) return;
    drag = false;
    spec.style.cursor = 'grab';
    spec.style.transition = 'transform .6s cubic-bezier(.2,.85,.25,1)';
    spec.style.transform = 'rotate(-1.8deg) translate(0,0)';
    window.setTimeout(function () {
      spec.style.transition = '';
      spec.style.zIndex = '';
    }, 640);
  }
  if (spec) {
    spec.style.cursor = 'grab';
    spec.addEventListener('pointerdown', function (e) {
      drag = true; dsx = e.clientX; dsy = e.clientY;
      spec.style.transition = 'none';
      spec.style.zIndex = 30;
      spec.style.cursor = 'grabbing';
      try { spec.setPointerCapture(e.pointerId); } catch (err) {}
      e.preventDefault();
    });
    spec.addEventListener('pointermove', function (e) {
      if (!drag) return;
      var dx = e.clientX - dsx, dy = e.clientY - dsy;
      spec.style.transform = 'rotate(' + (-1.8 + dx * .05) + 'deg) translate('
        + dx + 'px,' + dy + 'px)';
    });
    spec.addEventListener('pointerup', endDrag);
    spec.addEventListener('pointercancel', endDrag);
  }

  // ---- 长按曝光：整幅转双色印刷 ----
  var pressT = null, risoOn = false;
  cover.addEventListener('pointerdown', function (e) {
    if (e.target.closest('.spec')) return;
    clearTimeout(pressT);
    pressT = window.setTimeout(function () {
      risoOn = true;
      document.body.classList.add('flash');
      window.setTimeout(function () { document.body.classList.remove('flash'); }, 360);
      document.body.classList.add('riso');
    }, 520);
  });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (ev) {
    cover.addEventListener(ev, function () {
      clearTimeout(pressT);
      if (risoOn) {
        risoOn = false;
        document.body.classList.remove('riso');
      }
    });
  });

  function render(ts) {
    // 视差
    cx += (tx - cx) * 0.06;
    cy += (ty - cy) * 0.06;
    root.style.setProperty('--mx', cx.toFixed(4));
    root.style.setProperty('--my', cy.toFixed(4));
    mx += (tmx - mx) * 0.08;
    my += (tmy - my) * 0.08;

    // 滚动进度（页面下滑时封面各层错动、压暗）
    var fp = progress();
    targetSp = fp >= 0 ? fp : wheelSp;
    sp += (targetSp - sp) * 0.12;
    if (Math.abs(targetSp - sp) < 0.0008) sp = targetSp;
    cover.style.setProperty('--sp', sp.toFixed(4));

    if (reduce) {
      phase = 1.1;
    } else if (!hold) {
      phase += 0.022 + mx * 0.04;
    }

    var f = 1.5 + mx * 3.6;                              // 屏内周期数
    var base = (6 + my * 16) * (1 - sp * 0.55);          // 振幅
    var d1 = '', d2 = '', i, x, y, y2, env;

    for (i = 0; i <= 120; i++) {
      x = i / 120;
      // 光标附近鼓起的包络，像探针扫过纸面
      env = 0.5 + 1.55 * Math.exp(-Math.pow((x - mx) / 0.13, 2));
      y = 75 + base * env * Math.sin(x * Math.PI * 2 * f + phase);
      d1 += (i ? ' L' : 'M') + (x * 1400).toFixed(1) + ',' + y.toFixed(1);
      y2 = 75 + base * env * 0.72 * Math.sin(x * Math.PI * 2 * f + phase - 0.9);
      d2 += (i ? ' L' : 'M') + (x * 1400).toFixed(1) + ',' + y2.toFixed(1);
    }
    trace.setAttribute('d', d1);
    glow.setAttribute('d', d1);
    echo.setAttribute('d', d2);

    var sx = mx * 1400;
    var sy = 75 + base * 2.05 * Math.sin(mx * Math.PI * 2 * f + phase);
    scanLine.setAttribute('x1', sx);
    scanLine.setAttribute('x2', sx);
    scanDot.setAttribute('cx', sx);
    scanDot.setAttribute('cy', sy);

    if (ts - lastText > 90) {
      lastText = ts;
      roF.textContent = (f * 1.35).toFixed(2);
      roA.textContent = Math.min(1, base * 2.05 / 42).toFixed(2);
      roP.textContent = Math.round((phase * 57.2958 % 360 + 360) % 360);
    }
    return fp < 0.99;
  }

  function loop(ts) {
    if (render(ts)) {
      requestAnimationFrame(loop);
    } else {
      running = false;
    }
  }
  function start() {
    if (running) return;
    running = true;
    requestAnimationFrame(loop);
  }

  start();
  window.addEventListener('mousemove', start);
  window.setInterval(start, 600);
})();
</script>
</body></html>"""
