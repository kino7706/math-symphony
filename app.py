# -*- coding: utf-8 -*-
"""
Streamlit 前端 v4：工作台式布局 + 深色印刷质感
左栏公式与音色，右栏形态控制，结果区实时波形 / 试听 / 导出。
"""
import io
import os
import wave

import numpy as np
import streamlit as st
import streamlit.components.v1 as components
import viz
import staff
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, pth):
    pth = pth if os.path.isabs(pth) else os.path.join(HERE, pth)
    if not os.path.exists(pth):
        raise FileNotFoundError(f"缺少文件: {pth}")
    spec = importlib.util.spec_from_file_location(name, pth)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ep = load('expr_parser', 'expr_parser.py')
eng = load('engine', 'engine.py')
syn = load('synth', 'synth.py')
hero = load('hero', 'hero.py')
nm = load('normalize', 'normalize.py')

st.set_page_config(page_title="数理交响", page_icon="🎵", layout="wide")

# ── 主题：米白纸底 / 墨色文字 / 深色区块 ─────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;400&display=swap');

.stApp {
  background-color: #f2ece0;
  background-image:
    radial-gradient(58% 40% at 14% 0%, rgba(141,111,208,.14) 0%, rgba(141,111,208,0) 62%),
    radial-gradient(46% 46% at 94% 6%, rgba(58,96,200,.10) 0%, rgba(58,96,200,0) 60%),
    radial-gradient(rgba(23,19,43,.055) 1px, transparent 1.5px);
  background-size: 100% 100%, 100% 100%, 22px 22px;
}
[data-testid="stHeader"] { display: none; }
[data-testid="stToolbar"] { display: none !important; }
[data-testid="stDecoration"] { display: none; }
#MainMenu, footer { display: none; }
.block-container { padding-top: 0 !important; padding-bottom: 4rem; max-width: 1380px; }

h1, h2, h3 { font-family: "Noto Serif SC","SimSun","Songti SC",serif !important;
  font-weight: 400 !important; letter-spacing: .02em; color: #17132b; }
p, label, span, div { font-family: "Segoe UI","Microsoft YaHei","PingFang SC",sans-serif; }

/* 版块：不用卡片，用横向细线分隔，像杂志分栏 */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: transparent;
  border: none !important;
  border-top: 1px solid rgba(23,19,43,.32) !important;
  border-radius: 0;
  box-shadow: none;
  padding-top: 12px;
}
.k { font-family: "Helvetica Neue", Arial, sans-serif !important; font-size: 10px !important;
  letter-spacing: .3em; color: rgba(23,19,43,.55); margin: 0 0 12px 0;
  display: flex; align-items: baseline; gap: 12px; text-transform: uppercase; }
.k b { font-family: "Noto Serif SC","SimSun",serif; font-size: clamp(26px,2.4vw,36px);
  line-height: .9; font-weight: 300; letter-spacing: 0; color: #17132b; }

/* 输入：像一句被放大的公式，而不是表单 */
[data-testid="stTextInput"], [data-testid="stTextInput"] * {
  background-color: transparent !important; box-shadow: none !important;
}
[data-testid="stTextInput"] > div, [data-testid="stTextInput"] > div > div {
  border: none !important;
}
[data-testid="stTextInput"] input {
  background: transparent; border: none; border-bottom: 1px solid rgba(23,19,43,.3);
  border-radius: 0; color: #17132b; padding: 6px 0 12px;
  font-family: "Cambria Math","Times New Roman",serif;
  font-size: clamp(20px, 2vw, 32px);
}
[data-testid="stTextInput"] input:focus { border-bottom-color: #5b3d9e; box-shadow: none; }
[data-testid="stTextInput"] label { letter-spacing: .1em; color: rgba(23,19,43,.6);
  font-size: 10px; text-transform: uppercase; }

/* 下拉：只用一条底线，去掉白色表单块 */
[data-testid="stSelectbox"] > div > div,
[data-baseweb="select"] > div {
  background: transparent !important; border: none !important;
  border-bottom: 1px solid rgba(23,19,43,.3) !important; border-radius: 0 !important;
}
[data-testid="stTextInputRootElement"], [data-baseweb="input"], [data-baseweb="base-input"] {
  background: transparent !important; box-shadow: none !important;
}
[data-baseweb="input"] {
  border: none !important; border-bottom: 1px solid rgba(23,19,43,.3) !important;
  border-radius: 0 !important;
}

/* 按钮 */
.stButton > button, [data-testid="stDownloadButton"] > button {
  border-radius: 999px; border: 1px solid rgba(23,19,43,.32);
  background: transparent; color: #17132b; letter-spacing: .2em;
  padding: .62rem 1.4rem; transition: background .2s, border-color .2s, color .2s;
}
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
  background: rgba(23,19,43,.06); border-color: #17132b; color: #17132b;
}
.stButton > button[kind="primary"] { background: #17132b; border-color: #17132b; color: #f7f1e3; }
.stButton > button[kind="primary"]:hover { background: #2c2450; border-color: #2c2450; color: #fff; }

/* 标签页 / 展开器 / 指标 */
[data-testid="stTabs"] button { letter-spacing: .24em; font-size: 11px; text-transform: uppercase; }
[data-testid="stTabs"] button[aria-selected="true"] { color: #5b3d9e; }
[data-testid="stExpander"] {
  border: 1px solid rgba(23,19,43,.12); border-radius: 12px; background: #fffdf8;
}
[data-testid="stMetricValue"] { font-family: "Noto Serif SC",serif;
  font-size: clamp(38px, 3.4vw, 56px) !important; line-height: 1; color: #5b3d9e; }
[data-testid="stMetricLabel"] { letter-spacing: .18em; font-size: 10px !important;
  text-transform: uppercase; color: rgba(23,19,43,.5); }
hr { border: none; border-top: 1px solid rgba(23,19,43,.12); }

/* 结果：整幅深色条带，大字数字 */
.res-band { background: #2c0a55; color: #f7f0dd; padding: 22px 26px 8px;
  margin: 4px 0 14px; box-shadow: 7px 8px 0 rgba(23,19,43,.16); }
.res-top { display: flex; justify-content: space-between;
  font-family: "Helvetica Neue", Arial, sans-serif; font-size: 9px;
  letter-spacing: .3em; opacity: .62; }
.res-nums { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px;
  margin: 16px 0 12px; }
.res-nums b { display: block; font-family: "Noto Serif SC","SimSun",serif;
  font-weight: 300; font-size: clamp(34px, 3.6vw, 58px); line-height: 1;
  color: #f7f0dd; }
.res-nums span { display: block; margin-top: 7px;
  font-family: "Helvetica Neue", Arial, sans-serif; font-size: 9px;
  letter-spacing: .26em; opacity: .68; }
.res-band .wf { margin-bottom: 2px; background: transparent; height: 132px; }

/* 波形：卡片里的深色区块 */
.wf { display: block; width: 100%; height: 148px; margin: 4px 0 10px;
  border-radius: 10px; background: #101830; }
.hint-card { border: 1px dashed rgba(23,19,43,.2); border-radius: 14px;
  padding: 26px 22px; color: rgba(23,19,43,.5); font-size: 13px; letter-spacing: .06em;
  background: rgba(255,255,255,.5); }

/* 实验图表：深色区块，和浅底形成对比 */
[data-testid="stImage"] { background: #0f1730;
  border: 1px solid rgba(91,61,158,.35); padding: 14px 16px;
  border-radius: 12px; max-width: 1080px; margin: 10px auto;
  box-shadow: 0 18px 40px rgba(40,25,80,.18); }
[data-testid="stImage"] img { border-radius: 4px; }
.fig-cap { max-width: 1020px; margin: 0 auto 2px; text-align: right;
  font-family: "Helvetica Neue", Arial, sans-serif; font-size: 10px;
  letter-spacing: .26em; color: rgba(91,61,158,.65); }
h2.sec { font-family: "Noto Serif SC","SimSun","Songti SC",serif !important;
  font-weight: 400 !important; font-size: clamp(28px, 2.6vw, 40px);
  letter-spacing: .03em; color: #17132b !important; margin: 2px 0 4px; }

/* ── 印刷语言：控件统一为奶油底 + 墨线 + 深紫硬阴影 ──────────────── */
.stButton > button, [data-testid="stDownloadButton"] > button {
  border-radius: 2px !important; border: 1px solid #17132b !important;
  background: #f7f0dd !important; color: #17132b !important;
  box-shadow: 3px 4px 0 rgba(44,10,85,.92);
  font-family: "Helvetica Neue", Arial, sans-serif !important;
  letter-spacing: .22em !important; font-size: 11px !important;
  text-transform: uppercase;
  transition: transform .16s ease, box-shadow .16s ease, background .16s; }
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
  background: #fffaf0 !important; color: #17132b !important;
  transform: translate(-1px,-1px); box-shadow: 5px 6px 0 rgba(44,10,85,.92); }
.stButton > button:active, [data-testid="stDownloadButton"] > button:active {
  transform: translate(2px,3px); box-shadow: 1px 1px 0 rgba(44,10,85,.92); }
.stButton > button[kind="primary"] {
  background: #ff6a3c !important; border-color: #2c0a55 !important;
  color: #1a0b33 !important; box-shadow: 3px 4px 0 #2c0a55; }
.stButton > button[kind="primary"]:hover {
  background: #ff8055 !important; color: #1a0b33 !important; }

/* 滑块：细墨轨 + 珊瑚滑块 */
[data-testid="stSlider"] [role="slider"] {
  background: #ff6a3c !important; border: 1px solid #2c0a55 !important;
  border-radius: 2px !important; box-shadow: 2px 2px 0 #2c0a55;
  width: 14px !important; height: 14px !important; }
[data-testid="stSlider"] [data-testid="stSliderTickBar"] { display: none; }
[data-testid="stSlider"] [data-baseweb="slider"] div { border-radius: 0 !important; }
[data-testid="stSlider"] [data-testid="stThumbValue"] {
  font-family: "Noto Serif SC",serif !important; color: #2c0a55 !important; }

/* 展开器 / 提示 / 图表框 */
[data-testid="stExpander"] {
  border-radius: 0 !important; border: 1px solid rgba(23,19,43,.28) !important;
  background: #f7f0dd !important;
  box-shadow: 4px 5px 0 rgba(44,10,85,.14); }
[data-testid="stExpander"] summary { letter-spacing: .12em; }
[data-testid="stAlert"] {
  border-radius: 0 !important; border: 1px solid rgba(23,19,43,.22) !important;
  border-left: 3px solid #ff6a3c !important; background: #f7f0dd !important; }
[data-testid="stImage"] {
  border-radius: 0 !important; border: 1px solid #17132b;
  background: #f7f0dd; box-shadow: 7px 8px 0 #2c0a55; padding: 10px; }
[data-testid="stImage"] img { border-radius: 0 !important; }

/* 标签、提示文字统一为小号疏排大写 */
[data-testid="stWidgetLabel"] p, .stSlider label, .stCheckbox label,
.stToggle label {
  font-family: "Helvetica Neue", Arial, sans-serif !important;
  font-size: 10px !important; letter-spacing: .18em !important;
  text-transform: uppercase; color: rgba(23,19,43,.72) !important; }
[data-testid="stCaptionContainer"], .stCaption {
  font-family: "Helvetica Neue", Arial, sans-serif !important;
  letter-spacing: .1em; color: rgba(23,19,43,.55) !important; }
.fig-cap { color: rgba(23,19,43,.55); }
</style>
""", unsafe_allow_html=True)


def waveform_svg(data, width=1000, height=140):
    """把 WAV 采样压成镜像波形，返回内联 SVG。"""
    with wave.open(io.BytesIO(data), "rb") as f:
        channels, sampwidth, nframes = f.getnchannels(), f.getsampwidth(), f.getnframes()
        raw = f.readframes(nframes)
    if sampwidth != 2 or not raw:
        return ""
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    if channels > 1:
        arr = arr.reshape(-1, channels).mean(axis=1)
    if arr.size == 0:
        return ""
    buckets = 420
    step = max(1, arr.size // buckets)
    env = np.abs(arr[:step * buckets]).reshape(-1, step).max(axis=1)
    peak = float(env.max()) or 1.0
    env = env / peak
    mid = height / 2
    top, bottom = [], []
    for i, v in enumerate(env):
        x = i * width / max(1, env.size - 1)
        amp = max(1.2, float(v) * height * 0.46)
        top.append(f"{x:.1f},{mid - amp:.1f}")
        bottom.append(f"{x:.1f},{mid + amp:.1f}")
    d = "M" + " L".join(top) + " L" + " L".join(reversed(bottom)) + " Z"
    return (
        f'<svg class="wf" viewBox="0 0 {width} {height}" preserveAspectRatio="none">'
        '<defs><linearGradient id="wfg" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#6a4aa8" stop-opacity=".55"/>'
        '<stop offset=".5" stop-color="#b9a3ef" stop-opacity=".75"/>'
        '<stop offset="1" stop-color="#f6eedd" stop-opacity=".5"/>'
        '</linearGradient></defs>'
        f'<path d="{d}" fill="url(#wfg)"/>'
        f'<line x1="0" y1="{mid}" x2="{width}" y2="{mid}" stroke="rgba(230,220,255,.18)" stroke-width="1"/>'
        '</svg>'
    )


# ── 首屏封面 ────────────────────────────────────────────────────────
if os.path.exists(os.path.join(HERE, 'assets', 'layers', 'cloud_big.png')):
    components.html(hero.build_hero(), height=770, scrolling=False)
else:
    st.title("数理交响")

def _concat_wav(chunks):
    """把多段 WAV 字节流首尾拼接成一段（要求采样参数一致）。"""
    chunks = [c for c in chunks if c]
    if not chunks:
        return b''
    if len(chunks) == 1:
        return chunks[0]
    out = io.BytesIO()
    with wave.open(io.BytesIO(chunks[0]), 'rb') as w0:
        params = w0.getparams()
    with wave.open(out, 'wb') as wo:
        wo.setparams(params)
        for c in chunks:
            with wave.open(io.BytesIO(c), 'rb') as wi:
                wo.writeframes(wi.readframes(wi.getnframes()))
    return out.getvalue()


def _finalize_result(events, stats, fx, audio_bytes, label, swing_v,
                     delay_v, chorus_v):
    """把合并后的事件序列写入 session_state，供结果区渲染。"""
    seq, t_cur = [], 0.0
    for e in events:
        if e['type'] == 'note':
            seq.append({
                'midi': int(e['midi']),
                'start': round(t_cur, 3),
                'dur': round(float(e.get('duration', 0.2)), 3),
            })
        t_cur += float(e.get('duration', 0.2))

    st.session_state['result'] = {
        'wav': audio_bytes,
        'svg': waveform_svg(audio_bytes),
        'stats': stats,
        'fx': fx,
        'notes': len([e for e in events if e['type'] == 'note']),
        'rests': len([e for e in events if e['type'] == 'rest']),
        'duration': sum(e.get('duration', 0) for e in events),
        'instrument': label,
        'swing': swing_v,
        'delay': delay_v,
        'chorus': chorus_v,
        'seq': seq,
    }
    try:
        with open(os.path.join(HERE, "output.wav"), "wb") as f:
            f.write(audio_bytes)
    except OSError:
        pass


INSTR_LABELS = {
    'piano': '钢琴 Piano',
    'harp':  '竖琴 Harp',
    'metal': '金属板 Metal',
    'brass': '铜管 Brass',
    'pad':   '铺底 Pad',
    'sub':   '低频 Sub',
}

SCALE_LABELS = {
    'Major':            '大调 Major',
    'Minor':            '小调 Minor',
    'Harmonic minor':   '和声小调',
    'Major pentatonic': '大五声音阶',
    'Minor pentatonic': '小五声音阶',
    'Blues':            '布鲁斯',
    'Dorian':           '多利亚',
    'Phrygian':         '弗里几亚',
    'Lydian':           '利底亚',
    'Mixolydian':       '混合利底亚',
}

tab_gen = st.container()
tab_lab = st.container()

with tab_gen:
    left, right = st.columns([1.9, 1], gap="large")

    with left:
        with st.container(border=True):
            st.markdown('<p class="k"><b>01</b>FORMULA</p>', unsafe_allow_html=True)
            formula = st.text_input(
                "输入公式",
                value="[1, 2; 3, 4] + ∑(x^2)",
                help="支持矩阵、求和、微积分、函数嵌套",
            )
            st.caption("支持矩阵 `[1,2;3,4]`、求和 `∑(x^2)`、分式、幂与嵌套函数。全角符号、`−`、`·`、`Σ`、`**`、`\\frac{}{}` 会自动纠正。")

            mt_mode = st.toggle("多轨模式", value=False,
                                help="多行公式按顺序演奏，每轨可独立设置乐器与倍速")
            tracks = []
            if mt_mode:
                if 'mt_count' not in st.session_state:
                    st.session_state['mt_count'] = 2
                mc1, mc2 = st.columns(2)
                with mc1:
                    if st.button("＋ 添加一轨", use_container_width=True):
                        if st.session_state['mt_count'] < 4:
                            st.session_state['mt_count'] += 1
                with mc2:
                    if st.button("－ 删除一轨", use_container_width=True):
                        if st.session_state['mt_count'] > 1:
                            st.session_state['mt_count'] -= 1

                defaults = [
                    '[a, b, c; d, e, f] + ∑(g^2)',
                    '∑ᵢ₌₁ⁿ i² = n(n+1)(2n+1)/6',
                    '-(a-3)(a+1)=0',
                    '(a + b) × (c - d) + e ÷ f',
                ]
                st.caption("每轨的乐器与倍速独立生效；调式、和弦与效果为全局设置。")
                for i in range(st.session_state['mt_count']):
                    with st.container(border=True):
                        st.markdown('<p class="k"><b>TRACK %d</b></p>' % (i + 1),
                                    unsafe_allow_html=True)
                        f_i = st.text_input(
                            "公式", value=defaults[i % len(defaults)],
                            key="mt_f%d" % i, label_visibility="collapsed")
                        tc1, tc2 = st.columns([1.2, 1])
                        with tc1:
                            ins_i = st.selectbox(
                                "乐器", options=list(INSTR_LABELS.keys()),
                                format_func=lambda x: INSTR_LABELS[x],
                                key="mt_i%d" % i, label_visibility="collapsed")
                        with tc2:
                            den_i = st.slider(
                                "倍速", 0.5, 1.8, 1.0, 0.1,
                                key="mt_d%d" % i, label_visibility="collapsed")
                    tracks.append({'formula': f_i, 'instrument': ins_i,
                                   'density': den_i})

        with st.container(border=True):
            st.markdown('<p class="k"><b>02</b>INSTRUMENT</p>', unsafe_allow_html=True)
            instrument = st.selectbox(
                "乐器预设",
                options=list(INSTR_LABELS.keys()),
                format_func=lambda x: INSTR_LABELS[x],
                index=0,
                help="每种乐器有独立的波形、谐波叠加、低通滤波与 ADSR 包络",
            )
            c1, c2 = st.columns(2)
            with c1:
                scale_name = st.selectbox(
                    "调式量化",
                    options=[None] + list(SCALE_LABELS.keys()),
                    format_func=lambda x: "不量化" if x is None else SCALE_LABELS[x],
                    index=0,
                )
            with c2:
                root_note = st.selectbox(
                    "调性根音",
                    options=['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'],
                    index=0,
                )

    with right:
        with st.container(border=True):
            st.markdown('<p class="k"><b>03</b>SHAPE</p>', unsafe_allow_html=True)
            density = st.slider("时值倍率", 0.5, 1.8, 1.0, 0.1,
                                help="越小音符越密集短促，越大越舒展")
            swing = st.slider("Swing 摇摆", 0.0, 0.5, 0.0, 0.05,
                              help="偶数音符后延，产生爵士 / 放克感")
            harmony_shift = st.slider("和弦八度偏移", -2, 2, 0, 1,
                                      help="仅在开启“三和弦叠加”时生效")
            t1, t2 = st.columns(2)
            with t1:
                delay_on = st.toggle("模拟延迟", False)
                chord_mode = st.toggle("三和弦叠加", False)
            with t2:
                chorus_on = st.toggle("合唱 Chorus", False)
                auto_keys = st.toggle("调式量化", value=(scale_name is not None),
                                      help="把音高吸附到上方所选调式，需先选调式")

        generate = st.button("生成音频", type="primary", use_container_width=True)

    # ── 生成逻辑 ────────────────────────────────────────────────
    if generate and mt_mode and not any(t['formula'].strip() for t in tracks):
        st.warning("多轨模式下请至少填写一轨公式。")
    elif generate and mt_mode:
        try:
            wav_parts, all_events, stat_list = [], [], []
            for tr in tracks:
                f_txt = tr['formula'].strip()
                if not f_txt:
                    continue
                fc, fixes = nm.normalize_formula(f_txt)
                if fixes:
                    st.markdown(nm.render_html(f_txt, fc, fixes),
                                unsafe_allow_html=True)
                parts_ast = ep.parse(fc)
                ev, S = [], 0
                for part in parts_ast:
                    for node in part:
                        e_i, S = eng.render_tree(node, S)
                        ev.extend(e_i)

                dens = float(tr['density'])
                if dens != 1.0:
                    for e in ev:
                        if e['type'] == 'note':
                            e['duration'] = max(0.06, e['duration'] * dens)
                        elif e['type'] == 'rest':
                            e['duration'] = max(0.03, e['duration'] * dens)

                if auto_keys and scale_name is not None:
                    root_map = {'C': 60, 'C#': 61, 'D': 62, 'D#': 63, 'E': 64,
                                'F': 65, 'F#': 66, 'G': 67, 'G#': 68, 'A': 69,
                                'A#': 70, 'B': 71}
                    root = root_map.get(root_note, 60)
                    for e in ev:
                        if e['type'] == 'note':
                            e['midi'] = eng.quantize_midi(e['midi'], root, scale_name)

                if chord_mode:
                    ce = []
                    for e in ev:
                        if e['type'] == 'note':
                            ce.append(e)
                            for interval, vol_mult in [(4, 0.7), (7, 0.6)]:
                                ne = dict(e)
                                ne['midi'] = e['midi'] + interval + harmony_shift * 12
                                ne['volume'] = e.get('volume', 1.0) * vol_mult
                                ce.append(ne)
                        else:
                            ce.append(e)
                    ev = ce

                total_i = sum(e.get('duration', 0) for e in ev)
                if total_i > 24:
                    kept, acc = [], 0.0
                    for e in ev:
                        if acc >= 24:
                            break
                        kept.append(e)
                        acc += e.get('duration', 0)
                    ev = kept

                st_i = eng.merge_structure_stats([
                    eng.analyze_structure(node)
                    for part in parts_ast for node in part
                ])
                fx_i = eng.structure_to_effects(st_i)
                stat_list.append(st_i)

                with st.spinner("正在合成第 %d 轨…" % (len(wav_parts) + 1)):
                    wav_i = syn.synth_events_to_wav_bytes(
                        ev,
                        instrument=tr['instrument'],
                        swing=swing,
                        delay_on=delay_on,
                        chorus_on=chorus_on,
                        delay_feedback=fx_i['delay_feedback'],
                        delay_wet=fx_i['delay_wet'],
                        delay_time=fx_i['delay_time'],
                        compress_ratio=fx_i['compress_ratio'],
                        chorus_voices=fx_i['chorus_voices'],
                    )
                wav_parts.append(wav_i.getvalue())
                all_events.extend(ev)

            if not wav_parts:
                st.warning("没有可演奏的内容。")
            else:
                audio_bytes = _concat_wav(wav_parts)
                stats = eng.merge_structure_stats(stat_list)
                fx = eng.structure_to_effects(stats)
                _finalize_result(all_events, stats, fx, audio_bytes,
                                 "多轨", swing, delay_on, chorus_on)
        except Exception as exc:
            st.session_state['result'] = None
            st.error(f"生成失败：{exc}")
            import traceback
            with st.expander("错误详情"):
                st.code(traceback.format_exc())
    elif generate and not formula.strip():
        st.warning("请先输入一个公式，例如 \\frac{1}{n^2}。")
    elif generate:
        try:
            formula_clean, fixes = nm.normalize_formula(formula)
            if fixes:
                st.markdown(nm.render_html(formula, formula_clean, fixes),
                            unsafe_allow_html=True)
            ast_parts = ep.parse(formula_clean)
            events, S = [], 0
            for part in ast_parts:
                for st_node in part:
                    ev, S = eng.render_tree(st_node, S)
                    events.extend(ev)

            if density != 1.0:
                for e in events:
                    if e['type'] == 'note':
                        e['duration'] = max(0.06, e['duration'] * density)
                    elif e['type'] == 'rest':
                        e['duration'] = max(0.03, e['duration'] * density)

            if auto_keys and scale_name is not None:
                root_map = {'C': 60, 'C#': 61, 'D': 62, 'D#': 63, 'E': 64,
                            'F': 65, 'F#': 66, 'G': 67, 'G#': 68, 'A': 69,
                            'A#': 70, 'B': 71}
                root = root_map.get(root_note, 60)
                for e in events:
                    if e['type'] == 'note':
                        e['midi'] = eng.quantize_midi(e['midi'], root, scale_name)

            if chord_mode:
                chord_events = []
                for e in events:
                    if e['type'] == 'note':
                        chord_events.append(e)
                        for interval, vol_mult in [(4, 0.7), (7, 0.6)]:
                            ne = dict(e)
                            ne['midi'] = e['midi'] + interval + harmony_shift * 12
                            ne['volume'] = e.get('volume', 1.0) * vol_mult
                            chord_events.append(ne)
                    else:
                        chord_events.append(e)
                events = chord_events

            total = sum(e.get('duration', 0) for e in events)
            if total > 24:
                kept, acc = [], 0.0
                for e in events:
                    if acc >= 24:
                        break
                    kept.append(e)
                    acc += e.get('duration', 0)
                events = kept
                st.caption("输出已截断至 24 秒，避免等待过久。")

            struct_stats = eng.merge_structure_stats([
                eng.analyze_structure(node)
                for part in ast_parts for node in part
            ])
            fx = eng.structure_to_effects(struct_stats)

            with st.spinner("正在合成音频…"):
                wav_io = syn.synth_events_to_wav_bytes(
                    events,
                    instrument=instrument,
                    swing=swing,
                    delay_on=delay_on,
                    chorus_on=chorus_on,
                    delay_feedback=fx['delay_feedback'],
                    delay_wet=fx['delay_wet'],
                    delay_time=fx['delay_time'],
                    compress_ratio=fx['compress_ratio'],
                    chorus_voices=fx['chorus_voices'],
                )
            audio_bytes = wav_io.getvalue()

            # 提取音符序列（带绝对起始时间），用于结果区乐谱渲染
            seq = []
            t_cur = 0.0
            for e in events:
                if e['type'] == 'note':
                    seq.append({
                        'midi': int(e['midi']),
                        'start': round(t_cur, 3),
                        'dur': round(float(e.get('duration', 0.2)), 3),
                    })
                t_cur += float(e.get('duration', 0.2))

            st.session_state['result'] = {
                'wav': audio_bytes,
                'svg': waveform_svg(audio_bytes),
                'stats': struct_stats,
                'fx': fx,
                'notes': len([e for e in events if e['type'] == 'note']),
                'rests': len([e for e in events if e['type'] == 'rest']),
                'duration': sum(e.get('duration', 0) for e in events),
                'instrument': instrument,
                'swing': swing,
                'delay': delay_on,
                'chorus': chorus_on,
                'seq': seq,
            }
            try:
                with open(os.path.join(HERE, "output.wav"), "wb") as f:
                    f.write(audio_bytes)
            except OSError:
                pass
        except Exception as exc:
            st.session_state['result'] = None
            st.error(f"生成失败：{exc}")
            import traceback
            with st.expander("错误详情"):
                st.code(traceback.format_exc())

    # ── 结果区：整幅深色条带 ─────────────────────────────────────
    res = st.session_state.get('result')
    st.write("")
    if res:
        band = (
            '<div class="res-band">'
            '<div class="res-top"><span>04 / RESULT</span><span>LIVE WAVEFORM · AUDIO</span></div>'
            '<div class="res-nums">'
            '<div><b>' + str(res['notes']) + '</b><span>音符 NOTES</span></div>'
            '<div><b>' + str(res['rests']) + '</b><span>休止 RESTS</span></div>'
            '<div><b>' + ("%.1fs" % res['duration']) + '</b><span>时长 LENGTH</span></div>'
            '<div><b>' + str(res['stats']['nodes']) + '</b><span>节点 NODES</span></div>'
            '</div></div>'
        )
        st.markdown(band, unsafe_allow_html=True)

        components.html(viz.build(res['wav']), height=244, scrolling=False)

        components.html(staff.build(res.get('seq', [])), height=185, scrolling=False)

        p1, p2 = st.columns([1.6, 1])
        with p1:
            st.audio(res['wav'], format="audio/wav")
        with p2:
            st.download_button(
                "下载 WAV",
                data=res['wav'],
                file_name="math_symphony.wav",
                mime="audio/wav",
                use_container_width=True,
            )

        with st.expander("结构特征 → 效果映射"):
            dims = res['stats']['matrix_dims']
            dims_str = " · ".join(f"{r}×{c}" for r, c in dims) if dims else "—"
            fx = res['fx']
            st.caption(
                f"最大嵌套深度 {res['stats']['max_depth']} · "
                f"运算符 {' '.join(res['stats']['ops']) or '无'} · "
                f"矩阵 {dims_str} · "
                f"延迟反馈 {fx['delay_feedback']:.3f} · 湿度 {fx['delay_wet']:.3f} · "
                f"时长 {fx['delay_time']:.3f}s · 压缩 {fx['compress_ratio']:.1f}:1 · "
                f"合唱 {fx['chorus_voices']} 声部"
            )
            st.caption("规则：嵌套越深 → 回声越长、声部越多；出现 × → 压缩更紧；出现 + → 延音更长。")
    else:
        with st.container(border=True):
            st.markdown('<p class="k"><b>04</b>RESULT</p>', unsafe_allow_html=True)
            st.markdown(
                '<div class="hint-card">生成后，这里会出现实时波形、试听与下载。<br>'
                '先在上方输入公式，再点「生成音频」。</div>',
                unsafe_allow_html=True,
            )

with tab_lab:
    st.markdown('<p class="k">RESEARCH · FIGURE 01</p>', unsafe_allow_html=True)
    st.markdown('<h2 class="sec">公式结构复杂度 与 音乐张力</h2>', unsafe_allow_html=True)
    st.caption(
        "验证假设：AST 嵌套深度越大，生成音乐的张力（音高跨度、音符密度）越高。"
    )
    chart_path = os.path.join(HERE, 'experiment_chart.png')
    if os.path.exists(chart_path):
        st.markdown('<p class="fig-cap">AST DEPTH vs PITCH RANGE</p>', unsafe_allow_html=True)
        st.image(chart_path, use_column_width=True)
    else:
        st.warning("请先运行 `python analysis.py` 生成实验图表。")
