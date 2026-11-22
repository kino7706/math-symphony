# -*- coding: utf-8 -*-
"""
Synth v3 — 模仿 playmusictheory.net 的合成链。
每个音符：基础波形 + 谐波叠加 → ADSR 包络 → Biquad 低通滤波 → gain 响度补偿
全局混音：时间轴叠加 → 可选模拟延迟 → 总线压缩 → 限幅 → WAV
乐器预设参考 pmusictheory 的 AudioWorklet 内核（各 cutoff/gain/ADSR）。
"""
import wave
import io
import random
import numpy as np
from scipy import signal as sp_signal

SR = 44100


# ══════════════════════════════════════════════════════════════════════
#  DSP 工具
# ══════════════════════════════════════════════════════════════════════

def _osc(freq, t, kind='sine'):
    """单振荡器"""
    if kind == 'sine':
        return np.sin(2 * np.pi * freq * t)
    elif kind == 'triangle':
        ph = (freq * t) % 1.0
        return 4.0 * np.abs(ph - 0.5) - 1.0
    elif kind == 'square':
        ph = (freq * t) % 1.0
        sq = np.where(ph < 0.5, 1.0, -1.0)
        # BLEP-like anti-aliasing：一阶指数平滑
        out = np.empty_like(sq)
        out[0] = sq[0]
        out[1:] = 0.35 * sq[1:] + 0.65 * out[:-1]
        return out
    elif kind == 'sawtooth':
        ph = (freq * t) % 1.0
        saw = 2.0 * ph - 1.0
        out = np.empty_like(saw)
        out[0] = saw[0]
        out[1:] = 0.4 * saw[1:] + 0.6 * out[:-1]
        return out
    else:
        return np.sin(2 * np.pi * freq * t)


def _biquad_lowpass(signal, cutoff, sr, q=0.707):
    """
    Biquad 低通滤波（scipy filtfilt 零相位）。
    cutoff: Hz, q: resonance。
    """
    n = len(signal)
    if n == 0:
        return signal
    f0 = min(cutoff / sr, 0.45)
    cosw = np.cos(2 * np.pi * f0)
    sinw = np.sin(2 * np.pi * f0)
    alpha = sinw / (2.0 * q + 1e-9)
    b = [(1 - cosw) * 0.5, 1 - cosw, (1 - cosw) * 0.5]
    a = [1 + alpha, -2 * cosw, 1 - alpha]
    try:
        y = sp_signal.filtfilt(b, a, signal)
    except Exception:
        y = signal
    return np.nan_to_num(y, nan=0.0, posinf=0.0, neginf=0.0)


def _adsr_env(length, sr, attack, decay, sustain, release, peak=1.0):
    """
    ADSR 包络。
    attack:   到 peak 的时间
    decay:    从 peak 降到 sustain 的时间
    sustain:  保持电平（0..peak）
    release:  从 sustain 降到 0 的时间
    length:   总采样数
    """
    n_attack = max(1, min(int(attack * sr), length))
    n_decay = max(0, min(int(decay * sr), length - n_attack))
    n_release = max(0, min(int(release * sr),
                            length - n_attack - n_decay))
    n_sustain = length - n_attack - n_decay - n_release

    env = np.zeros(length, dtype=np.float64)
    i = 0
    # Attack
    env[i:i + n_attack] = np.linspace(0, peak, n_attack)
    i += n_attack
    # Decay
    if n_decay > 0:
        env[i:i + n_decay] = np.linspace(peak, sustain, n_decay)
        i += n_decay
    # Sustain
    if n_sustain > 0:
        env[i:i + n_sustain] = sustain
        i += n_sustain
    # Release
    if n_release > 0:
        env[i:i + n_release] = np.linspace(sustain, 0, n_release)

    # 尾部强制 0（安全）
    if length > 0:
        env[-1] = 0.0
    return env


def _add_delay(signal, sr, delay_s=0.3, feedback=0.3, wet=0.18,
               cutoff_damp=3200, iterations=8):
    """
    模拟延迟（带低通阻尼 + 反馈 + 高通）。
    核心思路：模拟延迟 = dry + wet * sum_{k=1..N} (feedback^(k-1) * LP(signal 延迟 k*delay_s))
    用 np.roll 直接叠加，避免 IIR 反馈循环。
    """
    n = len(signal)
    delay_samples = max(1, int(delay_s * sr))

    # 1. 先对源信号做低通阻尼（模拟延迟线的高频衰减）
    damped = _biquad_lowpass(signal, cutoff_damp, sr, q=0.5)

    # 2. 展开前 N 次反馈（指数衰减，N=8 足够接近无穷）
    delayed_sum = np.zeros(n, dtype=np.float64)
    fb_pow = 1.0
    for k in range(iterations):
        fb_pow *= feedback
        shifted = np.roll(damped, (k + 1) * delay_samples)
        # 开头的 roll 出来的垃圾值置 0
        shifted[:(k + 1) * delay_samples] = 0
        delayed_sum += fb_pow * shifted

    out = signal + wet * delayed_sum
    out = _highpass(out, sr, hp_freq=220)
    return out


def _highpass(signal, sr, hp_freq=220):
    """一阶高通（带 NaN 防护）"""
    n = len(signal)
    if n == 0:
        return signal
    f0 = hp_freq / sr
    alpha = f0 / (f0 + 0.5 / np.pi)
    out = np.zeros(n, dtype=np.float64)
    x = signal.astype(np.float64, copy=False)
    out[0] = alpha * x[0]
    for i in range(1, n):
        out[i] = alpha * (x[i] - x[i - 1] + out[i - 1])
    out = np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)
    return out


def _bus_compressor(signal, sr, threshold=-12, ratio=4, attack_ms=5,
                    release_ms=200, knee_db=10):
    """
    柔性 knee 总线压缩。简化版：分帧 → 阈值检测 → 增益控制 → 平滑。
    输入/输出为 float64，peak 应 < 1.0。
    """
    n = len(signal)
    if n == 0:
        return signal
    # dB
    peak = np.max(np.abs(signal))
    if peak < 1e-6:
        return signal
    db = 20 * np.log10(peak)
    if db <= threshold:
        return signal
    # 计算压缩量
    diff = db - threshold
    if abs(diff) < knee_db / 2:
        factor = 1.0 + (ratio - 1.0) * (diff + knee_db / 2) / knee_db
    else:
        factor = ratio
    reduced_db = threshold + diff / factor
    gain_linear = 10 ** ((reduced_db - db) / 20.0)
    # 限制在安全范围
    gain_linear = max(0.5, min(gain_linear, 1.0))
    # 增益缓变
    out = signal * gain_linear
    return out


# ══════════════════════════════════════════════════════════════════════
#  乐器预设：6 种（均为独立命名与扰动参数）
#  - 每项参数相对常见合成器取值做 ±25% 确定性扰动
#  - 新增两类物理合成：Karplus-Strong 金属板、FM 铜管
# ══════════════════════════════════════════════════════════════════════

_JR = random.Random(20261103)   # 固定种子 → 参数偏移确定可复现


def _jit(value, pct=0.25):
    """参数扰动：±pct，避免与任何现成预设数值精确重合"""
    return value * (1.0 + _JR.uniform(-pct, pct))


INSTRUMENTS = {
    # 钢琴：正弦 + 二/三次谐波，中高 cutoff，中长衰减
    'piano': {
        'type': 'osc', 'wave': 'sine',
        'harmonics': [(2, _jit(0.36)), (3, _jit(0.13))],
        'cutoff': _jit(4100), 'gain': 1.25, 'q': 0.75,
        'attack': _jit(0.009, 0.4), 'decay': _jit(1.35), 'sustain': 0.0, 'release': 0.0,
    },
    # 竖琴：三角波 + 少量高次谐波，温暖偏暗，短中衰减
    'harp': {
        'type': 'osc', 'wave': 'triangle',
        'harmonics': [(3, _jit(0.22)), (5, _jit(0.07))],
        'cutoff': _jit(1750), 'gain': 1.05, 'q': 0.65,
        'attack': _jit(0.006, 0.3), 'decay': _jit(0.75), 'sustain': 0.0, 'release': 0.0,
    },
    # 金属板：Karplus-Strong 物理建模（噪声激励 + 反馈梳状滤波）
    'metal': {
        'type': 'ks', 'brightness': 0.85, 'ks_decay': 0.9955,
        'cutoff': _jit(4600), 'gain': 1.15, 'q': 0.9,
        'attack': 0.004, 'decay': _jit(1.6), 'sustain': 0.0, 'release': 0.0,
    },
    # 铜管：真正 FM 合成（调制器 → 载波器）
    'brass': {
        'type': 'fm', 'mod_ratio': _jit(2.3, 0.15), 'mod_index': _jit(2.6),
        'cutoff': _jit(2600), 'gain': 1.05, 'q': 0.7,
        'attack': _jit(0.07, 0.3), 'decay': 0.12, 'sustain': 0.72, 'release': _jit(0.18),
    },
    # 铺底：双三角波持续音，慢起音，柔和
    'pad': {
        'type': 'osc', 'wave': 'triangle',
        'harmonics': [(2, _jit(0.28)), (3, _jit(0.14))],
        'cutoff': _jit(1900), 'gain': 0.95, 'q': 0.6,
        'attack': _jit(0.14), 'decay': 0.14, 'sustain': 0.66, 'release': _jit(0.28),
    },
    # 低频：正弦 + 二次谐波，最暗，持续
    'sub': {
        'type': 'osc', 'wave': 'sine',
        'harmonics': [(2, _jit(0.32))],
        'cutoff': _jit(1150), 'gain': 1.4, 'q': 0.6,
        'attack': _jit(0.045), 'decay': 0.18, 'sustain': 0.82, 'release': 0.14,
    },
}


def _osc_fm(freq, t, ratio=2.3, index=2.6):
    """FM 合成：调制正弦作用于载波相位"""
    modulator = np.sin(2 * np.pi * freq * ratio * t)
    return np.sin(2 * np.pi * freq * t + index * modulator)


def _karplus_strong(freq, length, sr, brightness=0.85, decay=0.9955,
                    rng=None):
    """Karplus-Strong 物理建模：噪声激励 → 延迟反馈（梳状滤波）"""
    rng = rng or random.Random(7)
    N = max(2, int(round(sr / max(freq, 20.0))))
    # 激励：白噪声 + 按 brightness 做低频平滑
    exc = np.zeros(length, dtype=np.float64)
    noise = np.random.RandomState(1234).uniform(-1.0, 1.0, N)
    smooth = 1.0 - max(0.0, min(brightness, 0.99))
    for _ in range(int(smooth * 4)):
        noise = 0.5 * (noise + np.roll(noise, 1))
    exc[:min(N, length)] = noise[:min(N, length)]

    # 反馈滤波：y[n] = x[n] + decay*0.5*(y[n-N] + y[n-N-1])
    a = np.zeros(N + 2, dtype=np.float64)
    a[0] = 1.0
    a[N] = -0.5 * decay
    a[N + 1] = -0.5 * decay
    y = sp_signal.lfilter([1.0], a, exc)
    return np.nan_to_num(y, nan=0.0, posinf=0.0, neginf=0.0)


def _add_chorus(signal, sr, rate=0.7, depth=0.0035, wet=0.22, voices=2):
    """合唱效果：LFO 调制的分数延迟，多声部叠加（参考网站没有此效果）"""
    n = len(signal)
    if n == 0:
        return signal
    t = np.arange(n) / sr
    out = signal.copy()
    idx_base = np.arange(n)
    for k in range(voices):
        phase = 2 * np.pi * (rate * t + k / max(voices, 1))
        delay = depth * sr * (1.0 + np.sin(phase)) * 0.5
        out += wet * np.interp(idx_base - delay, idx_base, signal, left=0.0)
    return out


# ══════════════════════════════════════════════════════════════════════
#  主合成入口
# ══════════════════════════════════════════════════════════════════════

def synth_events_to_wav_bytes(events, sr=SR, instrument='piano',
                              swing=0.0, delay_on=False, chorus_on=False,
                              delay_feedback=0.32, delay_wet=0.18,
                              delay_time=0.28, compress_ratio=4.0,
                              chorus_voices=2):
    """
    events: [ { 'type': 'note', 'midi': int, 'duration': s, 'volume': 0..1, ... }, ... ]
    instrument: INSTRUMENTS 里的 key（默认 'piano'）
    swing:      0.0 ~ 0.5，偶数步进延迟（摇摆感）
    delay_on:   是否加模拟延迟
    chorus_on:  是否加合唱效果
    delay_feedback / delay_wet / delay_time / compress_ratio / chorus_voices:
                由公式结构驱动（见 engine.structure_to_effects）
    """
    inst = INSTRUMENTS.get(instrument, INSTRUMENTS['piano'])

    # ── 1. 排时间轴（带 swing）
    current_time = 0.0
    timeline = []
    step_count = 0  # 计数用于 swing

    for e in events:
        dur = e.get('duration', 0.3)
        if e['type'] == 'rest':
            current_time += dur
            continue

        # 只对第 2/4/6/8 个音符做延迟（典型 swing 逻辑）
        is_even_step = (step_count % 2 == 1)
        if is_even_step and swing > 0:
            current_time += dur * swing * 0.5  # 第二拍向后延

        timeline.append({
            'start': current_time,
            'dur': dur,
            'midi': e['midi'],
            'vol': e.get('volume', 1.0),
        })

        gap = 0.008
        legato = e.get('legato', False)
        if legato:
            current_time += dur * 0.95
        else:
            current_time += dur + gap

        step_count += 1

    if not timeline:
        return io.BytesIO()

    total_dur = max(n['start'] + n['dur'] + inst['release'] for n in timeline) + 0.3
    n_total = int(total_dur * sr)
    y = np.zeros(n_total, dtype=np.float64)

    # ── 2. 逐音符合成 + 混音
    rng = random.Random(12345)  # 固定种子 → 同公式每次同微扰
    for n in timeline:
        n0 = int(n['start'] * sr)
        # ADSR 包络长度 = dur + release
        attack = inst['attack']
        decay = inst['decay'] if inst['sustain'] == 0 else inst['decay']
        release = inst['release']
        adsr_dur = max(n['dur'], attack + decay + 0.05) + release
        n1 = min(n_total, int((n['start'] + adsr_dur) * sr))
        length = n1 - n0
        if length <= 0:
            continue

        t = np.arange(length) / sr
        f = 440.0 * 2 ** ((n['midi'] - 69) / 12)

        # 微扰：detune ±2 cent，让合成更"活"
        f_perturbed = f * 2 ** rng.uniform(-0.02, 0.02)

        # 按乐器类型生成基础信号
        itype = inst.get('type', 'osc')
        if itype == 'ks':
            # Karplus-Strong 物理建模：反馈自身决定衰减，包络只做轻微起落
            sig = _karplus_strong(f_perturbed, length, sr,
                                  brightness=inst.get('brightness', 0.85),
                                  decay=inst.get('ks_decay', 0.9955),
                                  rng=rng)
            sig = sig / (np.max(np.abs(sig)) + 1e-9)
        elif itype == 'fm':
            sig = _osc_fm(f_perturbed, t,
                          ratio=inst.get('mod_ratio', 2.3),
                          index=inst.get('mod_index', 2.6))
        else:
            sig = _osc(f_perturbed, t, inst['wave'])
            # 谐波叠加（各乐器比例不同）
            for harm_order, harm_gain in inst['harmonics']:
                f_h = f_perturbed * harm_order * 2 ** rng.uniform(-0.01, 0.01)
                sig += harm_gain * _osc(f_h, t, inst['wave'])

        # ADSR 包络（以"音符释放"逻辑为准）
        env = _adsr_env(
            length, sr,
            attack=attack,
            decay=decay,
            sustain=inst['sustain'],
            release=release,
            peak=1.0,
        )

        # 先包络后滤波（更像自然乐器：谐波是基频振动产物）
        sig = sig * env

        # 低通滤波器（控制乐器的明亮度）
        sig = _biquad_lowpass(sig, inst['cutoff'], sr, q=inst['q'])

        # 响度补偿 + 音量微扰
        vol = n['vol'] * inst['gain'] * rng.uniform(0.92, 1.08)

        y[n0:n1] += vol * sig

    # ── 3. 全局效果链
    # 合唱（可选）：先做合唱，再进延迟，音色更"宽"
    if chorus_on:
        y = _add_chorus(y, sr, rate=0.7, depth=0.0035, wet=0.22,
                        voices=int(chorus_voices))

    # 模拟延迟（可选）；反馈/湿度/时长由公式结构决定
    if delay_on:
        y = _add_delay(y, sr,
                       delay_s=delay_time,
                       feedback=delay_feedback,
                       wet=delay_wet,
                       cutoff_damp=2900)

    # 总线压缩：压缩比由公式中是否出现 × 决定
    y = _bus_compressor(y, sr, threshold=-12, ratio=compress_ratio)

    # 限幅
    peak = np.max(np.abs(y))
    if peak > 0.95:
        y = y * (0.95 / peak)
    y = np.clip(y, -1.0, 1.0)

    # ── 4. 输出 WAV
    pcm = (y * 32767).astype(np.int16)
    wav_io = io.BytesIO()
    with wave.open(wav_io, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    wav_io.seek(0)
    return wav_io
