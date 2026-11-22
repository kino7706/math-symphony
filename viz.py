# -*- coding: utf-8 -*-
"""结果区可视化：钢琴键飞入 + 实时波形跳动。"""
import base64
import functools

_HTML = """<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8"><style>
html, body { margin:0; padding:0; background:#1a0b33; overflow:hidden;
  font-family:"Segoe UI","Microsoft YaHei",sans-serif; }
.wrap { position:relative; width:100%; height:230px; background:#1a0b33;
  border:1px solid rgba(247,240,221,.16); border-radius:4px; overflow:hidden; }
.cv { position:absolute; left:0; right:0; top:0; height:132px; width:100%; }
.keys { position:absolute; left:2.5%; right:2.5%; bottom:12px; height:74px;
  display:flex; gap:2px; }
.wk { position:relative; flex:1; background:#f7f0dd; border-radius:0 0 3px 3px;
  box-shadow:0 3px 0 #2c0a55, inset 0 -8px 12px rgba(44,10,85,.12);
  transform-origin:top center; animation:flyIn .62s cubic-bezier(.2,.9,.25,1) both; }
.wk.on { background:#ff7a45; box-shadow:0 3px 0 #2c0a55, 0 0 14px rgba(255,122,69,.55); }
.bk { position:absolute; top:0; width:3.1%; height:46px; background:#241640;
  border-radius:0 0 3px 3px; box-shadow:0 2px 0 #0d0620;
  animation:flyIn .62s cubic-bezier(.2,.9,.25,1) both; }
.bk.on { background:#ff7a45; }
@keyframes flyIn {
  0%   { transform:translateY(70px) scaleY(.4); opacity:0; }
  60%  { opacity:1; }
  100% { transform:translateY(0) scaleY(1); opacity:1; } }
.btn { position:absolute; right:14px; top:12px; z-index:5; cursor:pointer;
  border:1px solid rgba(247,240,221,.45); background:transparent; color:#f7f0dd;
  font-size:11px; letter-spacing:.16em; padding:6px 12px; border-radius:2px; }
.btn:hover { background:rgba(247,240,221,.12); }
.tag { position:absolute; left:14px; top:14px; color:rgba(247,240,221,.55);
  font-size:10px; letter-spacing:.22em; }
</style></head><body>
<div class="wrap">
  <canvas class="cv" id="cv"></canvas>
  <div class="tag">LIVE WAVEFORM · 实时波形</div>
  <button class="btn" id="play">▶ 播放</button>
  <div class="keys" id="keys"></div>
</div>
<script>
(function () {
  var src = "__WAV__";
  var cv = document.getElementById('cv'), c = cv.getContext('2d');
  var keysEl = document.getElementById('keys');
  var btn = document.getElementById('play');
  var whites = [], blacks = [];

  // 白键 14 个
  for (var i = 0; i < 14; i++) {
    var k = document.createElement('div');
    k.className = 'wk';
    k.style.animationDelay = (140 + i * 42) + 'ms';
    keysEl.appendChild(k);
    whites.push(k);
  }
  // 黑键：在白键缝隙上方
  [0, 1, 3, 4, 5, 7, 8, 10, 11, 12].forEach(function (i) {
    var b = document.createElement('div');
    b.className = 'bk';
    b.style.left = ((i + 1) / 14 * 100 - 1.55) + '%';
    b.style.animationDelay = (320 + i * 34) + 'ms';
    keysEl.appendChild(b);
    blacks.push(b);
  });

  var dpr = Math.min(2, window.devicePixelRatio || 1);
  function fit() {
    cv.width = cv.clientWidth * dpr;
    cv.height = cv.clientHeight * dpr;
  }
  fit();
  window.addEventListener('resize', fit);

  var audio = new Audio(src);
  audio.loop = false;
  var actx = null, analyser = null, srcNode = null, td = null, fd = null;
  var playing = false, phase = 0, litAt = 0, litKey = -1;

  btn.addEventListener('click', function () {
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      if (actx.state === 'suspended') actx.resume();
      if (!srcNode) {
        srcNode = actx.createMediaElementSource(audio);
        analyser = actx.createAnalyser();
        analyser.fftSize = 1024;
        srcNode.connect(analyser);
        analyser.connect(actx.destination);
        td = new Uint8Array(analyser.fftSize);
        fd = new Uint8Array(analyser.frequencyBinCount);
      }
      if (audio.paused) {
        playing = true;
        audio.play();
        btn.textContent = '❚❚ 暂停';
      } else {
        playing = false;
        audio.pause();
        btn.textContent = '▶ 播放';
      }
    } catch (e) { audio.play(); }
  });
  audio.addEventListener('ended', function () {
    playing = false;
    btn.textContent = '▶ 播放';
  });

  function light(idx) {
    var now = Date.now();
    if (idx === litKey && now - litAt < 110) return;
    litKey = idx; litAt = now;
    whites.forEach(function (w, i) { w.classList.toggle('on', i === idx); });
    blacks.forEach(function (b) { b.classList.remove('on'); });
  }

  function draw() {
    requestAnimationFrame(draw);
    var w = cv.width, h = cv.height;
    c.clearRect(0, 0, w, h);

    // 网格
    c.strokeStyle = 'rgba(247,240,221,.07)';
    c.lineWidth = 1;
    for (var gx = 0; gx <= w; gx += w / 16) {
      c.beginPath(); c.moveTo(gx, 0); c.lineTo(gx, h); c.stroke();
    }
    c.beginPath(); c.moveTo(0, h / 2); c.lineTo(w, h / 2); c.stroke();

    phase += 0.05;
    var amp = h * 0.28, n = 140, i, x, y, v;
    c.beginPath();
    c.strokeStyle = '#ff7a45';
    c.lineWidth = 2.2 * dpr;
    c.shadowColor = 'rgba(255,122,69,.5)';
    c.shadowBlur = 10 * dpr;

    if (playing && analyser) {
      analyser.getByteTimeDomainData(td);
      var peak = 0, pi = 0;
      for (i = 0; i < td.length; i++) {
        var d = Math.abs(td[i] - 128);
        if (d > peak) { peak = d; pi = i; }
      }
      for (i = 0; i <= n; i++) {
        v = td[Math.floor(i / n * (td.length - 1))] / 128 - 1;
        x = i / n * w;
        y = h / 2 + v * amp * 1.5;
        i ? c.lineTo(x, y) : c.moveTo(x, y);
      }
      // 频谱峰值 → 点亮琴键
      if (actx) {
        analyser.getByteFrequencyData(fd);
        var bi = 0, bv = 0;
        for (i = 1; i < fd.length; i++) if (fd[i] > bv) { bv = fd[i]; bi = i; }
        var freq = bi * actx.sampleRate / analyser.fftSize;
        if (freq > 60) {
          var midi = Math.round(69 + 12 * Math.log(freq / 440) / Math.LN2);
          light(((midi % 14) + 14) % 14);
        }
      }
    } else {
      var f = 2.6 + Math.sin(phase * .31) * .9;
      for (i = 0; i <= n; i++) {
        var e = 0.45 + 1.4 * Math.exp(-Math.pow((i / n - (0.5 + 0.42 * Math.sin(phase * .5))) / .16, 2));
        v = Math.sin(i / n * Math.PI * 2 * f + phase) * e;
        x = i / n * w;
        y = h / 2 + v * amp;
        i ? c.lineTo(x, y) : c.moveTo(x, y);
      }
      if (Math.floor(phase * 10) % 6 === 0) {
        light(Math.floor((Math.sin(phase * .7) * .5 + .5) * 13.99));
      }
    }
    c.stroke();
    c.shadowBlur = 0;
  }
  draw();
})();
</script></body></html>"""


@functools.lru_cache(maxsize=8)
def _wav_b64(wav_bytes):
    return base64.b64encode(wav_bytes).decode()


def build(wav_bytes):
    return _HTML.replace("__WAV__", "data:audio/wav;base64," + _wav_b64(wav_bytes))
