
/* ═══════════════ 녹음 (웹 마이크) ═══════════════ */
var rec = { i: -1, mr: null, chunks: [], started: 0, timer: null, uiTimer: null, stream: null, mime: '', audio: null };
var player = $('player');
var filePick = $('filePick');
var pickFor = -1;
var activeCard = -1;
var audioLoading = {};
var audioMimeApplied = false;

function recMeta(i){
  var raw = store.get(ametaKey(i));
  if (!raw) return null;
  try { var o = JSON.parse(raw); if (o && (o.time || o.size)) return o; } catch(e){}
  return null;
}
function getAudio(i){ return store.get(audioKey(i)) || null; }

function micOK(){
  return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);
}
function pickMime(){
  var list = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];
  for (var i = 0; i < list.length; i++){
    try { if (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(list[i])) return list[i]; } catch(e){}
  }
  return '';
}

function toggleRecord(i){
  if (!canEdit(i)){ toast('내 카드에서만 녹음할 수 있어요.', 3000); return; }
  if (rec.mr && rec.i === i){ stopRec(); return; }
  if (rec.mr) stopRec();
  startRec(i);
}

/* ── 녹음 소리 '마른 소리' 처리 ──
   통화용 가공(에코 제거·소음 억제·자동 음량)을 끈 원음 마이크에는 방 울림(리버브) 꼬리와
   배경 잡음이 그대로 담긴다. 그래서 녹음 직전에 ① 고역통과(70Hz)로 방 웅웅거림을 걷고
   ② 익스팬더(게이트)로 최근 가장 큰 소리보다 16dB 넘게 작아진 부분(울림 꼬리·배경)을
   빠르게 더 작게 만든다. AudioWorklet 을 쓰고, 안 되면 ScriptProcessor → 원음 순으로 물러난다. */
var DRY_HP_HZ = 70;
var DRY_THR_REL_DB = -16;     /* 기준(최근 가장 큰 소리)보다 이만큼 작아지면 감쇠 시작 */
var DRY_EXPAND = 2.5;         /* 기준 아래 1dB 마다 2.5dB 더 내림 */
var DRY_MIN_GAIN_DB = -44;    /* 최대 감쇠 */
var DRY_HOLD_MS = 20;         /* 닫기 전에 잠깐 참음 */
var DRY_ENV_UP_MS = 3, DRY_ENV_DN_MS = 60;
var DRY_GAIN_UP_MS = 2, DRY_GAIN_DN_MS = 90;
var DRY_REF_TAU_S = 6, DRY_REF_FLOOR_DB = -34, DRY_THR_ABS_DB = -56;
var DRY_WORKLET_SRC = [
  'class RecDryProcessor extends AudioWorkletProcessor {',
  '  constructor(){',
  '    super();',
  '    var sr = sampleRate;',
  '    this.env = 0; this.ref = 0; this.gain = 1; this.hold = 0;',
  '    this.aEnvUp = 1 - Math.exp(-1 / (sr * 0.003));',
  '    this.aEnvDn = 1 - Math.exp(-1 / (sr * 0.060));',
  '    this.aRefDn = Math.exp(-1 / (sr * 6));',
  '    this.aGainUp = 1 - Math.exp(-1 / (sr * 0.002));',
  '    this.aGainDn = 1 - Math.exp(-1 / (sr * 0.090));',
  '    this.holdN = Math.round(sr * 0.020);',
  '    this.thrRel = Math.pow(10, -16 / 20);',
  '    this.expand = 2.5;',
  '    this.minGain = Math.pow(10, -44 / 20);',
  '    this.refFloor = Math.pow(10, -34 / 20);',
  '    this.thrAbs = Math.pow(10, -56 / 20);',
  '  }',
  '  process(inputs, outputs){',
  '    var inp = inputs[0] || [], out = outputs[0] || [];',
  '    var n = out[0] ? out[0].length : 128;',
  '    if (!inp[0] || !inp[0].length){ for (var o = 0; o < out.length; o++) out[o].fill(0); return true; }',
  '    for (var i = 0; i < n; i++){',
  '      var peak = 0;',
  '      for (var c = 0; c < inp.length; c++){ var v = inp[c][i]; if (v < 0) v = -v; if (v > peak) peak = v; }',
  '      this.env += (peak - this.env) * (peak > this.env ? this.aEnvUp : this.aEnvDn);',
  '      if (this.env > this.ref) this.ref = this.env;',
  '      else { this.ref *= this.aRefDn; if (this.ref < this.refFloor) this.ref = this.refFloor; }',
  '      var thr = this.ref * this.thrRel; if (thr < this.thrAbs) thr = this.thrAbs;',
  '      var target = 1;',
  '      if (this.env >= thr){ this.hold = this.holdN; }',
  '      else if (this.hold > 0){ this.hold--; }',
  '      else {',
  '        var below = 20 * Math.log10((this.env + 1e-9) / thr);',
  '        var gdb = below * this.expand; if (gdb < -44) gdb = -44;',
  '        target = Math.pow(10, gdb / 20); if (target < this.minGain) target = this.minGain;',
  '      }',
  '      this.gain += (target - this.gain) * (target > this.gain ? this.aGainUp : this.aGainDn);',
  '      var g = this.gain;',
  '      for (var c2 = 0; c2 < out.length; c2++) out[c2][i] = (inp[c2] || inp[0])[i] * g;',
  '    }',
  '    return true;',
  '  }',
  '}',
  "registerProcessor('rec-dry', RecDryProcessor);"
].join('\n');

function closeActx(ctx){
  try { if (ctx && ctx.state !== 'closed' && ctx.close) { var p = ctx.close(); if (p && p.catch) p.catch(function(){}); } } catch(e){}
}
function releaseRecAudio(a){
  if (!a) return;
  try { if (a.mic) a.mic.getTracks().forEach(function(t){ try { t.stop(); } catch(e){} }); } catch(e){}
  try { if (a.stream) a.stream.getTracks().forEach(function(t){ try { t.stop(); } catch(e){} }); } catch(e){}
  try { if (a.nodes) a.nodes.forEach(function(n){ try { if (n.disconnect) n.disconnect(); } catch(e){} }); } catch(e){}
  closeActx(a.ctx);
}
function makeDryScriptProcessor(ctx){
  var sp = ctx.createScriptProcessor(2048, 1, 1);
  var sr = ctx.sampleRate || 48000;
  var aEnvUp = 1 - Math.exp(-1000 / (sr * DRY_ENV_UP_MS));
  var aEnvDn = 1 - Math.exp(-1000 / (sr * DRY_ENV_DN_MS));
  var aRefDn = Math.exp(-1 / (sr * DRY_REF_TAU_S));
  var aGainUp = 1 - Math.exp(-1000 / (sr * DRY_GAIN_UP_MS));
  var aGainDn = 1 - Math.exp(-1000 / (sr * DRY_GAIN_DN_MS));
  var holdN = Math.round(sr * DRY_HOLD_MS / 1000);
  var thrRel = Math.pow(10, DRY_THR_REL_DB / 20);
  var minGain = Math.pow(10, DRY_MIN_GAIN_DB / 20);
  var refFloor = Math.pow(10, DRY_REF_FLOOR_DB / 20);
  var thrAbs = Math.pow(10, DRY_THR_ABS_DB / 20);
  var env = 0, ref = 0, gain = 1, hold = 0;
  sp.onaudioprocess = function(ev){
    var inp = ev.inputBuffer.getChannelData(0);
    var out = ev.outputBuffer.getChannelData(0);
    for (var i = 0; i < inp.length; i++){
      var v = inp[i], pk = v < 0 ? -v : v;
      env += (pk - env) * (pk > env ? aEnvUp : aEnvDn);
      if (env > ref) ref = env;
      else { ref *= aRefDn; if (ref < refFloor) ref = refFloor; }
      var thr = ref * thrRel; if (thr < thrAbs) thr = thrAbs;
      var target = 1;
      if (env >= thr) hold = holdN;
      else if (hold > 0) hold--;
      else {
        var below = 20 * Math.log10((env + 1e-9) / thr);
        var gdb = below * DRY_EXPAND; if (gdb < DRY_MIN_GAIN_DB) gdb = DRY_MIN_GAIN_DB;
        target = Math.pow(10, gdb / 20); if (target < minGain) target = minGain;
      }
      gain += (target - gain) * (target > gain ? aGainUp : aGainDn);
      out[i] = v * gain;
    }
  };
  return sp;
}
function buildDryStream(micStream, actx){
  function rawFallback(){
    closeActx(actx);
    return { stream: micStream, mic: micStream, ctx: null, nodes: [] };
  }
  if (!actx) return Promise.resolve(rawFallback());
  var src, hp, dest;
  try {
    src = actx.createMediaStreamSource(micStream);
    hp = actx.createBiquadFilter();
    hp.type = 'highpass'; hp.frequency.value = DRY_HP_HZ; hp.Q.value = 0.707;
    try {
      dest = new MediaStreamAudioDestinationNode(actx, { channelCount: 1, channelCountMode: 'explicit', channelInterpretation: 'speakers' });
    } catch(e){
      dest = actx.createMediaStreamDestination();
      try { dest.channelCount = 1; dest.channelCountMode = 'explicit'; } catch(e2){}
    }
  } catch(e){ return Promise.resolve(rawFallback()); }
  function run(node){
    try {
      src.connect(hp); hp.connect(node); node.connect(dest);
      return { stream: dest.stream, mic: micStream, ctx: actx, nodes: [src, hp, node] };
    } catch(e){
      try { src.disconnect(); hp.disconnect(); node.disconnect(); } catch(e2){}
      return rawFallback();
    }
  }
  function scriptPath(){
    try { return run(makeDryScriptProcessor(actx)); } catch(e){ return rawFallback(); }
  }
  var wake = Promise.resolve();
  try { if (actx.state === 'suspended' && actx.resume) wake = actx.resume().catch(function(){}); } catch(e){}
  return wake.then(function(){
    if (!(actx.audioWorklet && actx.audioWorklet.addModule && window.AudioWorkletNode && window.Blob && window.URL && window.URL.createObjectURL)) return scriptPath();
    var url = null;
    try { url = URL.createObjectURL(new Blob([DRY_WORKLET_SRC], { type: 'application/javascript' })); } catch(e){ return scriptPath(); }
    return actx.audioWorklet.addModule(url).then(function(){
      try { URL.revokeObjectURL(url); } catch(e){}
      var node = null;
      try {
        node = new AudioWorkletNode(actx, 'rec-dry', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1], channelCount: 1, channelCountMode: 'explicit', channelInterpretation: 'speakers' });
      } catch(e){ return scriptPath(); }
      return run(node);
    }, function(){
      try { URL.revokeObjectURL(url); } catch(e){}
      return scriptPath();
    });
  }, function(){ return scriptPath(); });
}

function startRec(i){
  if (!micOK()){
    flashMsg(i, '이 브라우저에서는 바로 녹음이 안 돼요. 파일을 골라 주세요.', false);
    openFilePicker(i);
    return;
  }
  var c = cards[i];
  if (!c) return;
  /* 녹음 중에 스피커로 나오는 소리(녹음 재생·시범 영상)가 마이크로 다시 들어가지 않게 먼저 멈춘다 */
  try { if (player && !player.paused) player.pause(); } catch(e){}
  try { if (demoVid && !demoVid.paused) demoVid.pause(); } catch(e){}
  /* 악기 원음 그대로 담기: 통화용 음성 가공(에코 제거·소음 억제·자동 음량 조절)을 끈다.
     Chromium 안드로이드는 echoCancellation:{exact:false} 일 때 가공 없는 마이크 경로를 고른다.
     모르는 브라우저가 거절하면 한 단계씩 물러난다: exact → plain false → {audio:true}. */
  var micExact = { audio: { echoCancellation: { exact: false }, noiseSuppression: { exact: false }, autoGainControl: { exact: false }, channelCount: { ideal: 1 }, sampleRate: { ideal: 48000 } } };
  var micPlain = { audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: { ideal: 1 }, sampleRate: { ideal: 48000 } } };
  function micRetryPlain(err){
    var n = err && err.name;
    return n === 'OverconstrainedError' || n === 'TypeError' || n === 'NotSupportedError';
  }
  /* 사용자 누름(제스처) 안에서 AudioContext 를 만들어 둔다 — 모바일 자동재생 정책 */
  var actx = null;
  try {
    var AC = window.AudioContext || window.webkitAudioContext;
    if (AC){ try { actx = new AC({ sampleRate: 48000, latencyHint: 'interactive' }); } catch(e){ try { actx = new AC(); } catch(e2){ actx = null; } } }
  } catch(e){ actx = null; }
  navigator.mediaDevices.getUserMedia(micExact).catch(function(err){
    if (!micRetryPlain(err)) throw err;
    return navigator.mediaDevices.getUserMedia(micPlain);
  }).catch(function(err){
    if (!micRetryPlain(err)) throw err;
    return navigator.mediaDevices.getUserMedia({ audio: true });
  }).then(function(stream){
    return buildDryStream(stream, actx).then(function(dry){
      var mime = pickMime();
      var opts = { audioBitsPerSecond: 96000 };
      if (mime) opts.mimeType = mime;
      var mr = null;
      try { mr = new MediaRecorder(dry.stream, opts); } catch(e){ try { mr = new MediaRecorder(dry.stream); } catch(e2){ mr = null; } }
      if (!mr){
        releaseRecAudio(dry);
        flashMsg(i, '녹음을 시작하지 못했어요. 파일에서 골라 주세요.', false);
        openFilePicker(i);
        return;
      }
      rec = { i: i, mr: mr, chunks: [], started: Date.now(), timer: null, uiTimer: null, stream: dry.stream, mime: mr.mimeType || mime || 'audio/webm', audio: dry };
      mr.ondataavailable = function(ev){ if (ev.data && ev.data.size) rec.chunks.push(ev.data); };
      mr.onstop = function(){ finishRec(); };
      try { mr.start(); } catch(e){
        releaseRecAudio(dry);
        flashMsg(i, '녹음을 시작하지 못했어요.', false);
        return;
      }
      c.recBtn.classList.add('recording');
      c.recBtn.querySelector('span').textContent = '■ 녹음 중… 0:00 · 누르면 저장';
      rec.timer = setTimeout(function(){ if (rec.mr) stopRec(); }, REC_MAX_MS);
      rec.uiTimer = setInterval(tickRecUI, 250);
      flashMsg(i, '녹음 중이에요. 버튼을 다시 누르면 저장합니다.', true);
    });
  }).catch(function(err){
    closeActx(actx);
    var denied = err && (err.name === 'NotAllowedError' || err.name === 'SecurityError' || err.name === 'NotReadableError');
    flashMsg(i, denied ? '마이크를 쓸 수 없어 파일에서 고르게 할게요.' : '녹음을 시작하지 못했어요. 파일에서 골라 주세요.', false);
    openFilePicker(i);
  });
}

function tickRecUI(){
  if (!rec.mr) return;
  var s = Math.floor((Date.now() - rec.started) / 1000);
  var c = cards[rec.i];
  if (c && c.recBtn) c.recBtn.querySelector('span').textContent = '■ 녹음 중… ' + fmtDur(s) + ' · 누르면 저장';
}

function stopRec(){
  if (!rec.mr) return;
  try { rec.mr.stop(); } catch(e){}
  clearTimeout(rec.timer);
  clearInterval(rec.uiTimer);
  if (rec.audio && rec.audio.mic) rec.audio.mic.getTracks().forEach(function(t){ try { t.stop(); } catch(e){} });
  if (rec.stream) rec.stream.getTracks().forEach(function(t){ try { t.stop(); } catch(e){} });
}

function finishRec(){
  var i = rec.i, chunks = rec.chunks.slice(0), mime = rec.mime || 'audio/webm';
  var audio = rec.audio || null;
  rec = { i: -1, mr: null, chunks: [], started: 0, timer: null, uiTimer: null, stream: null, mime: '', audio: null };
  if (audio) releaseRecAudio(audio);
  var c = cards[i];
  if (c && c.recBtn){
    c.recBtn.classList.remove('recording');
    c.recBtn.querySelector('span').textContent = '녹음';
  }
  if (!chunks.length) return;
  var blob = new Blob(chunks, { type: mime });
  if (blob.size > MAX_BYTES){
    flashMsg(i, '녹음이 너무 길어요(' + fmtKB(blob.size) + ' / ' + MAX_LABEL + '). 45초 안쪽으로 다시 해 주세요.', false);
    return;
  }
  var fr = new FileReader();
  fr.onload = function(){ saveAudioData(i, String(fr.result), blob.size); };
  fr.onerror = function(){ flashMsg(i, '녹음을 저장하지 못했어요. 다시 해 보세요.', false); };
  fr.readAsDataURL(blob);
}

function saveAudioData(i, dataURL, bytes){
  store.set(audioKey(i), dataURL);
  store.set(ametaKey(i), JSON.stringify({ time: new Date().toISOString(), size: bytes }));
  var c = cards[i];
  if (c){
    c.audioSrc = dataURL;
    c.durTotal = 0;
    c.dur.textContent = '0:00';
    c.fill.style.width = '0%';
  }
  if (activeCard === i){ player.pause(); activeCard = -1; }
  paintAudio(i);
  updateLedger();
  flashMsg(i, '녹음을 저장했어요. 친구들도 들을 수 있어요.', true);
}

function openFilePicker(i){
  pickFor = i;
  try { filePick.value = ''; } catch(e){}
  filePick.click();
}
filePick.addEventListener('change', function(){
  var f = filePick.files && filePick.files[0];
  var i = pickFor;
  pickFor = -1;
  try { filePick.value = ''; } catch(e){}
  if (!f || i < 0) return;
  handleAudioFile(i, f);
});
function handleAudioFile(i, f){
  if (!canEdit(i)) return;
  var type = (f.type || '').toLowerCase();
  if (type && type.indexOf('audio/') !== 0){
    flashMsg(i, '소리 파일만 올릴 수 있어요.', false);
    return;
  }
  if (f.size > MAX_BYTES){
    flashMsg(i, '녹음이 너무 커요. ' + fmtKB(f.size) + ' / ' + MAX_LABEL + ' · 40초 안쪽으로 짧게 해 주세요.', false);
    return;
  }
  var reader = new FileReader();
  reader.onerror = function(){ flashMsg(i, '파일을 읽지 못했어요. 다시 해 보세요.', false); };
  reader.onload = function(){
    var data = String(reader.result || '');
    if (data.indexOf('data:audio/') !== 0){
      flashMsg(i, '소리 파일만 올릴 수 있어요.', false);
      return;
    }
    saveAudioData(i, data, f.size);
  };
  reader.readAsDataURL(f);
}

function deleteAudio(i){
  if (!canEdit(i)) return;
  store.del(audioKey(i));
  store.del(ametaKey(i));
  var c = cards[i];
  if (c){ c.audioSrc = ''; c.durTotal = 0; c.dur.textContent = '0:00'; c.fill.style.width = '0%'; }
  if (player.dataset.i === String(i)){
    player.pause();
    player.removeAttribute('src');
    player.dataset.i = '';
    activeCard = -1;
  }
  paintAudio(i);
  updateLedger();
  flashMsg(i, '녹음을 지웠어요.', true);
}

function paintAudio(i){
  var c = cards[i];
  if (!c) return;
  var meta = recMeta(i);
  var data = getAudio(i);
  if (!meta && !data){
    c.empty.hidden = false;
    c.has.hidden = true;
    c.rec.hidden = !canEdit(i);
    c.fill.style.width = '0%';
    c.durTotal = 0;
    c.dur.textContent = '0:00';
    c.size.textContent = '';
    if (activeCard === i){ player.pause(); activeCard = -1; }
    syncIcons();
    return;
  }
  c.rec.hidden = false;
  c.empty.hidden = true;
  c.has.hidden = false;
  c.when.textContent = (meta && meta.time ? fmtWhen(meta.time) + ' 녹음' : '녹음 있음');
  c.size.textContent = meta && meta.size ? fmtKB(meta.size) : (data ? fmtKB(dataBytes(data)) : '');
  if (meta && meta.dur){
    c.durTotal = meta.dur;
    if (activeCard !== i) c.dur.textContent = fmtDur(meta.dur);
  } else if (data){
    if (c.audioSrc !== data){ c.audioSrc = data; c.durTotal = 0; }
    if (!c.durTotal) probeDuration(i, data, c);
  }
  if (activeCard !== i) c.fill.style.width = '0%';
  syncIcons();
}

function probeDuration(i, src, c){
  if (document.readyState !== 'complete'){
    window.addEventListener('load', function(){ probeDuration(i, src, c); }, { once: true });
    return;
  }
  try {
    var t = new Audio();
    t.preload = 'metadata';
    t.addEventListener('loadedmetadata', function(){
      if (isFinite(t.duration) && t.duration > 0){
        c.durTotal = t.duration;
        if (activeCard !== i) c.dur.textContent = fmtDur(t.duration);
      }
      t.src = '';
    });
    t.addEventListener('error', function(){ t.src = ''; });
    t.src = src;
  } catch(e){}
}

function syncIcons(){
  for (var i = 0; i < PER; i++){
    var c = cards[i];
    if (!c) continue;
    var playing = (activeCard === i && !player.paused && !player.ended);
    var ip = c.play.querySelector('.ico-play');
    var iz = c.play.querySelector('.ico-pause');
    if (ip) ip.style.display = playing ? 'none' : '';
    if (iz) iz.style.display = playing ? '' : 'none';
    c.play.setAttribute('aria-label', playing ? '녹음 멈춤' : '녹음 재생');
  }
}

function togglePlay(i){
  if (rec.mr){ flashMsg(i, '녹음 중에는 재생할 수 없어요. 녹음을 먼저 멈춰 주세요.', false); return; }
  var data = getAudio(i);
  if (!data){
    if (audioLoading[i]) return;
    audioLoading[i] = true;
    flashMsg(i, '녹음을 받아오는 중…', true);
    fetch(TABLE + '?select=value&key=eq.' + encodeURIComponent(audioKey(i)), { headers: hdr(), cache: 'no-store' })
      .then(function(r){ return r.ok ? r.json() : []; })
      .then(function(rows){
        audioLoading[i] = false;
        if (rows && rows[0] && rows[0].value){
          memStore[audioKey(i)] = rows[0].value;
          paintAudio(i);
          togglePlay(i);
        } else {
          flashMsg(i, '녹음을 찾지 못했어요. 새로고침해 보세요.', false);
        }
      })
      .catch(function(){ audioLoading[i] = false; flashMsg(i, '녹음을 받아오지 못했어요.', false); });
    return;
  }
  if (activeCard === i && !player.paused){ player.pause(); return; }
  if (player.dataset.i !== String(i) || !player.src){
    player.src = data;
    player.dataset.i = String(i);
  }
  activeCard = i;
  var p = player.play();
  if (p && p.catch) p.catch(function(){
    flashMsg(i, '이 녹음을 재생할 수 없어요. 다시 녹음해 주세요.', false);
    activeCard = -1;
    paintAudio(i);
  });
  syncIcons();
}
player.addEventListener('play', syncIcons);
player.addEventListener('pause', function(){ syncIcons(); });
player.addEventListener('ended', function(){
  if (activeCard >= 0){
    var c = cards[activeCard];
    if (c) c.fill.style.width = '0%';
  }
  activeCard = -1;
  syncIcons();
});
player.addEventListener('timeupdate', function(){
  var i = parseInt(player.dataset.i || '-1', 10);
  if (i < 0 || !cards[i]) return;
  var c = cards[i];
  var d = player.duration || c.durTotal || 0;
  if (d > 0){
    c.fill.style.width = Math.min(100, (player.currentTime / d) * 100) + '%';
    c.dur.textContent = fmtDur(d);
  }
});

/* ═══════════════ 선생님 평가 도장 ═══════════════ */
function badgeById(id){
  for (var b = 0; b < BADGES.length; b++) if (BADGES[b].id === id) return BADGES[b];
  return null;
}
function paintEval(i){
  var c = cards[i];
  if (!c) return;
  var cur = store.get(evalBadgeKey(i, weekKeys[0])) || '';
  var b = badgeById(cur);
  if (b && !isTeacher()){
    if (c.markId !== b.id){
      c.mark.innerHTML = stampSvg(b.id);
      c.mark.setAttribute('data-badge', b.id);
      c.mark.style.setProperty('--rot', b.rot);
      c.markId = b.id;
    }
    c.mark.setAttribute('aria-label', '선생님 평가: ' + b.text);
    c.mark.hidden = false;
    c.mark.style.pointerEvents = 'none';
  } else if (b && isTeacher()){
    if (c.markId !== b.id){
      c.mark.innerHTML = stampSvg(b.id);
      c.mark.setAttribute('data-badge', b.id);
      c.mark.style.setProperty('--rot', b.rot);
      c.markId = b.id;
    }
    c.mark.setAttribute('aria-label', '선생님 평가: ' + b.text + '. 눌러서 고치기');
    c.mark.hidden = false;
    c.mark.style.pointerEvents = '';
  } else {
    c.mark.hidden = true;
    c.markId = '';
    c.mark.textContent = '';
    c.mark.removeAttribute('data-badge');
    c.mark.removeAttribute('aria-label');
  }
  var note = store.get(evalNoteKey(i, weekKeys[0])) || '';
  if (note){
    c.memoTx.textContent = note;
    c.memo.hidden = false;
  } else {
    c.memoTx.textContent = '';
    c.memo.hidden = true;
  }
  /* 도장이 있을 때만 이름 줄 오른쪽에 도장 자리를 비워 둔다(없으면 이름이 넓게 보이도록) */
  c.root.classList.toggle('hasmark', !c.mark.hidden);
}

var evalModal = $('evalModal');
var evalGrid = $('evalGrid');
var evalTitle = $('evalTitle');
var evalSub = $('evalSub');
var evalNoteIn = $('evalNote');
var evalCount = $('evalCount');
var evalClear = $('evalClear');
var evalSave = $('evalSave');
var evalCancel = $('evalCancel');
var evalCloseBtn = $('evalClose');
var sheetFor = -1, sheetBadge = '', evalTrigger = null;

function buildEvalGrid(){
  evalGrid.textContent = '';
  BADGES.forEach(function(bd){
    var btn = el('button', 'ebadge');
    btn.type = 'button';
    btn.setAttribute('data-badge', bd.id);
    btn.setAttribute('aria-label', bd.text + ' 도장');
    var em = el('span', 'em');
    em.innerHTML = stampSvg(bd.id);
    btn.appendChild(em);
    btn.appendChild(el('span', 'tx', bd.text));
    btn.addEventListener('click', function(){ pickSheetBadge(bd.id); });
    evalGrid.appendChild(btn);
  });
}
function pickSheetBadge(id){
  sheetBadge = (sheetBadge === id) ? '' : id;
  paintSheetBadges();
}
function paintSheetBadges(){
  var kids = evalGrid.children;
  for (var k = 0; k < kids.length; k++){
    var on = !!sheetBadge && kids[k].getAttribute('data-badge') === sheetBadge;
    kids[k].classList.toggle('on', on);
    kids[k].setAttribute('aria-pressed', on ? 'true' : 'false');
  }
  evalClear.hidden = !sheetBadge;
}
function openEval(i){
  if (!isTeacher()){ toast('선생님만 평가 도장을 찍을 수 있어요.', 2600); return; }
  if (i < 0 || !cards[i]) return;
  sheetFor = i;
  evalTrigger = cards[i].evalBtn;
  var cur = store.get(evalBadgeKey(i, weekKeys[0])) || '';
  sheetBadge = badgeById(cur) ? cur : '';
  evalTitle.textContent = nameOf(i);
  evalSub.textContent = (weekDates[0].getMonth()+1) + '월 ' + weekDates[0].getDate() + '일 ~ ' +
    (weekDates[6].getMonth()+1) + '월 ' + weekDates[6].getDate() + '일 · ' + relText();
  var note = store.get(evalNoteKey(i, weekKeys[0])) || '';
  evalNoteIn.value = note.slice(0, MAX_NOTE);
  fitEvalNote();
  evalCount.textContent = evalNoteIn.value.length + '/' + MAX_NOTE;
  paintSheetBadges();
  evalModal.hidden = false;
  fitEvalNote();                       /* 시트가 보인 뒤 높이를 맞춘다 */
  var kids = evalGrid.children, target = null;
  for (var k = 0; k < kids.length; k++) if (kids[k].classList.contains('on')){ target = kids[k]; break; }
  try { (target || kids[0] || evalCloseBtn).focus({ preventScroll: true }); } catch(e){}
}
function closeEval(){
  if (evalModal.hidden) return;
  evalModal.hidden = true;
  sheetFor = -1;
  if (evalTrigger && !evalTrigger.hidden){ try { evalTrigger.focus({ preventScroll: true }); } catch(e){} }
  evalTrigger = null;
}
function saveEval(){
  var i = sheetFor;
  if (i < 0) return;
  var bk = evalBadgeKey(i, weekKeys[0]), nk = evalNoteKey(i, weekKeys[0]);
  var prev = store.get(bk) || '';
  var note = String(evalNoteIn.value || '').trim().slice(0, MAX_NOTE);
  if (sheetBadge) store.set(bk, sheetBadge); else store.del(bk);
  if (note) store.set(nk, note); else store.del(nk);
  var b = badgeById(sheetBadge);
  closeEval();
  paintCard(i);
  if (monthOn) paintMonth();
  if (b) toast(prev !== sheetBadge ? b.short + ' 도장을 찍었어요.' : '평가를 저장했어요.', 2400);
  else if (prev) toast('평가 도장을 지웠어요.', 2200);
  else toast('한마디를 저장했어요.', 1800);
}
evalSave.addEventListener('click', saveEval);
evalCancel.addEventListener('click', closeEval);
evalCloseBtn.addEventListener('click', closeEval);
evalModal.addEventListener('click', function(ev){ if (ev.target === evalModal) closeEval(); });
evalClear.addEventListener('click', function(){ sheetBadge = ''; paintSheetBadges(); });
function fitEvalNote(){ fitGrow(evalNoteIn); }
evalNoteIn.addEventListener('input', function(){
  var v = evalNoteIn.value.slice(0, MAX_NOTE);
  if (evalNoteIn.value !== v) evalNoteIn.value = v;
  fitEvalNote();
  evalCount.textContent = v.length + '/' + MAX_NOTE;
});
evalNoteIn.addEventListener('keydown', function(ev){
  if (ev.key === 'Enter'){ ev.preventDefault(); saveEval(); }
});
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !evalModal.hidden){ ev.preventDefault(); closeEval(); }
});

/* ═══════════════ 시범 연주 ═══════════════ */
var demoBody = $('demoBody');
var demoVidBtn = $('demoVid');
var demoFileBtn = $('demoFileBtn');
var videoFormOpen = false;
var filesFormOpen = false;
var titleEditOpen = false;
var filesBusy = false;
var vidBusy = false;
var videoDelArmed = false;
var videoDelTimer = null;
var lbState = null;
var videoOpen = false;
/* 올린 영상이 있는데 사용자가 직접 접었는지 — 그 반에 머무는 동안만 기억한다(반을 바꾸면 다시 펼친다) */
var videoOwnCollapsed = false;
var demoVid = null;
var demoPos = 0;
var demoPlaying = false;
var DEMO_META = '1과 연습 1-1 · 한 박씩 고르게 · 0:29';
var DEMO_DEFAULT_CLS = 'A';   /* 기본 영상(demo.m4a)은 A반에만 */
var DEMO_BUCKET = 'demo-videos';
var DEMO_MAX_BYTES = 50 * 1024 * 1024;
var DEMO_MAX_LABEL = '50MB';
var DEMO_MAX_FILES = 10;        /* 반별 자료(PDF·사진)는 10개까지 */

function demoGet(k){ var v = store.get(clsPrefix() + k); return v === null ? '' : String(v).trim(); }
function isHttp(u){ return /^https?:\/\//i.test(u); }

/* 도구 단추 이름: 여닫는 동안에는 「닫기」 */
function extLabel(btn, open, full){
  btn.textContent = open ? '닫기' : full;
}

function paintDemo(isTap){
  if (!demoBody) return;
  if (demoVid){
    if (videoOpen) demoPos = demoVid.currentTime || 0;
    demoPlaying = videoOpen && !demoVid.paused && !demoVid.ended;
    try { demoVid.pause(); } catch(e){}
    demoVid = null;
  }
  demoBody.textContent = '';

  var eyebrow = $('demoEyebrow');
  if (eyebrow) eyebrow.textContent = '이번 주 시범 연주 · ' + clsName();

  var savedUrl = demoGet('demo:url');
  var savedTitle = demoGet('demo:title');
  var vidUrl = demoGet('demo:videoUrl');
  var vidTitle = demoGet('demo:videoTitle');
  var hasOwn = isHttp(vidUrl);
  var noVideo = !hasOwn && cls !== DEMO_DEFAULT_CLS;   /* B·C반은 올린 영상만 */
  if (noVideo) videoOpen = false;
  /* 그 반에 올린 영상이 있으면 처음 열거나 반을 바꿨을 때부터 플레이어를 펼쳐 보여 준다(자동 재생은 안 함) */
  else if (hasOwn && !videoOwnCollapsed) videoOpen = true;
  var metaText = hasOwn ? (vidTitle || '올린 영상') : DEMO_META;
  var fileList = demoFilesRead();

  if (noVideo){
    var none = el('div', 'demo-empty');
    none.appendChild(el('p', 'demo-empty-main', '아직 ' + clsName() + ' 시범 연주 영상이 올라오지 않았어요.'));
    none.appendChild(el('p', 'demo-empty-sub', isTeacher()
      ? '‘🎬 영상 올리기’ 버튼으로 영상을 올려 주세요.'
      : '선생님이 영상을 올리면 여기에서 볼 수 있어요.'));
    demoBody.appendChild(none);
  } else {
  var card = el('button', 'demo-play');
  card.type = 'button';
  card.setAttribute('aria-expanded', videoOpen ? 'true' : 'false');
  var ic = el('span', 'dp-ico', '▶');
  ic.setAttribute('aria-hidden', 'true');
  var tx = el('span', 'dp-tx');
  /* 제목은 한 줄로 —「보기」를 붙이면 큰 글자·좁은 화면에서 두부 줄로 꺾인다 */
  var main = el('span', 'dp-main', '이번 주 시범 연주');
  tx.appendChild(main);
  var sub = el('span', 'dp-sub');
  if (hasOwn){
    /* 「올린 영상」 배지는 제목 줄이 아니라 부제 줄 맨 앞에 — 제목이 한 줄로 서게 */
    sub.appendChild(el('span', 'demo-badge', '올린 영상'));
    sub.appendChild(document.createTextNode(metaText));
  } else {
    sub.textContent = metaText;
  }
  tx.appendChild(sub);
  var chev = el('span', 'dp-chev', '▾');
  chev.setAttribute('aria-hidden', 'true');
  card.appendChild(ic); card.appendChild(tx); card.appendChild(chev);
  card.addEventListener('click', function(){
    if (videoOpen){ videoOpen = false; videoOwnCollapsed = true; demoPos = 0; demoPlaying = false; paintDemo(false); }
    else {
      videoOpen = true;
      videoOwnCollapsed = false;
      paintDemo(true);
      if (demoVid){ var p0 = demoVid.play(); if (p0 && p0.catch) p0.catch(function(){}); }
    }
  });
  demoBody.appendChild(card);
  }

  if (videoOpen){
    var stage = el('div', 'demo-stage');
    var v = document.createElement('video');
    v.setAttribute('playsinline', '');
    v.playsInline = true;
    v.controls = true;
    v.preload = 'metadata';
    if (hasOwn){
      v.src = vidUrl;
      v.setAttribute('aria-label', '이번 주 시범 연주 영상' + (vidTitle ? ' · ' + vidTitle : ''));
    } else {
      v.poster = 'demo-poster.jpg';
      v.src = 'demo.m4a';
      v.setAttribute('aria-label', '이번 주 시범 연주 영상 · 1과 연습 1-1');
    }
    var note = el('p', 'demo-note', '');
    note.hidden = true;
    v.addEventListener('loadedmetadata', function(){
      note.hidden = true;
      if (demoPos > 0.05 && demoPos < (v.duration || 0) - 0.2){ try { v.currentTime = demoPos; } catch(e){} }
      if (isTap || demoPlaying){ var p = v.play(); if (p && p.catch) p.catch(function(){}); }
    });
    v.addEventListener('error', function(){
      if (hasOwn){
        note.textContent = '올린 영상을 재생할 수 없어요. 휴대폰에서 재생되는 MP4(H.264) 영상으로 다시 올려 주세요.';
        note.hidden = false;
        return;
      }
      if (!v.getAttribute('data-fb')){
        v.setAttribute('data-fb', '1');
        note.textContent = '영상을 여는 중이에요…';
        note.hidden = false;
        loadDemoFallback(function(){
          if (!window.DEMO_VIDEO_SRC){
            note.textContent = '영상을 불러오지 못했어요. ↻ 새로고침을 눌러 다시 해 보세요.';
            return;
          }
          v.src = window.DEMO_VIDEO_SRC;
          v.load();
          var p = v.play(); if (p && p.catch) p.catch(function(){});
        });
        return;
      }
      note.textContent = '영상을 불러오지 못했어요. ↻ 새로고침을 눌러 다시 해 보세요.';
      note.hidden = false;
    });
    stage.appendChild(v);
    demoBody.appendChild(stage);
    demoBody.appendChild(note);
    demoVid = v;
  }

  /* 선생님: 올린 영상의 제목 수정·영상 삭제를 폼 밖에 바로 둔다 */
  if (hasOwn && isTeacher()){
    demoBody.appendChild(videoToolsBox());
    if (titleEditOpen) renderTitleForm(vidTitle);
  } else if (titleEditOpen){
    titleEditOpen = false;
  }

  /* 이번 주 과제 설명 (학생·선생님 모두) — 없으면 학생 화면에는 아무것도 그리지 않는다 */
  renderDemoDesc();

  /* 반별 자료(PDF·사진) — 없으면 칸을 그리지 않는다 */
  var filesBox = demoFilesBox(fileList);
  if (filesBox) demoBody.appendChild(filesBox);
  if (isHttp(savedUrl)){
    var a = document.createElement('a');
    a.className = 'demo-ext-link';
    a.href = savedUrl;
    a.target = '_blank';
    a.rel = 'noopener';
    a.textContent = '↗ ' + (savedTitle || '외부 링크 열기');
    demoBody.appendChild(a);
  }
  if (demoVidBtn){
    extLabel(demoVidBtn, videoFormOpen, '🎬 영상 올리기');
    demoVidBtn.setAttribute('aria-expanded', videoFormOpen ? 'true' : 'false');
    demoVidBtn.setAttribute('aria-label', videoFormOpen ? '영상 올리기 닫기' : '이번 주 시범 연주 영상 올리기');
    demoVidBtn.hidden = !isTeacher();
  }
  if (demoFileBtn){
    extLabel(demoFileBtn, filesFormOpen, '📎 PDF/사진 올리기');
    demoFileBtn.setAttribute('aria-expanded', filesFormOpen ? 'true' : 'false');
    demoFileBtn.setAttribute('aria-label', filesFormOpen ? 'PDF·사진 올리기 닫기' : '이번 주 시범 연주 PDF·사진 올리기');
    demoFileBtn.hidden = !isTeacher();
  }
  if (filesFormOpen) renderFilesForm(fileList);
  if (videoFormOpen) renderVideoForm();
}
/* ═══════════════ 이번 주 과제 설명 (c:{반}:demo:desc) ═══════════════ */
var descOpen = false;
var DEMO_DESC_MAX = 120;

function demoDesc(){ return demoGet('demo:desc'); }

function renderDemoDesc(){
  var d = demoDesc();
  /* 고치는 중에는 입력칸만 (같은 글이 두 번 보이지 않게) */
  if (isTeacher() && descOpen){
    demoBody.appendChild(demoDescForm());
    fitGrow(document.getElementById('demoDescIn'));
    return;
  }
  if (d){
    var box = el('div', 'demo-desc');
    box.id = 'demoDescBox';
    box.appendChild(el('p', 'demo-desc-label', '이번 주 과제'));
    var tx = el('p', 'demo-desc-tx', d);
    tx.id = 'demoDescTx';
    box.appendChild(tx);
    if (isTeacher() && !descOpen){
      var tools = el('div', 'demo-desc-tools');
      var ed = el('button', 'demo-desc-edit', descOpen ? '닫기' : '✎ 과제 설명 고치기');
      ed.type = 'button';
      ed.id = 'demoDescEdit';
      ed.setAttribute('aria-expanded', descOpen ? 'true' : 'false');
      ed.addEventListener('click', function(){
        descOpen = !descOpen;
        if (descOpen){ videoFormOpen = false; filesFormOpen = false; titleEditOpen = false; }
        paintDemo(false);
      });
      tools.appendChild(ed);
      box.appendChild(tools);
    }
    demoBody.appendChild(box);
  } else if (isTeacher()){
    var add = el('button', 'demo-desc-add', '✎ 이번 주 과제 설명 적기');
    add.type = 'button';
    add.id = 'demoDescAdd';
    add.addEventListener('click', function(){
      descOpen = true;
      videoFormOpen = false; filesFormOpen = false; titleEditOpen = false;
      paintDemo(false);
    });
    demoBody.appendChild(add);
  }
}

function demoDescForm(){
  var form = el('div', 'demo-form');
  form.appendChild(el('p', 'demo-lead', '이번 주 ' + clsName() +
    ' 과제를 적어 두면 학생 수첩의 시범 연주 칸에도 함께 보입니다. (선생님만 · ' + DEMO_DESC_MAX + '자까지)'));

  var ta = document.createElement('textarea');
  ta.className = 'demo-desc-in';
  ta.id = 'demoDescIn';
  ta.maxLength = DEMO_DESC_MAX;
  ta.rows = 2;
  ta.autocomplete = 'off';
  ta.placeholder = '예: 이번 주는 코드 전환 50번, 하루 20분씩 연습해 오세요.';
  ta.value = demoDesc();
  ta.setAttribute('aria-label', '이번 주 ' + clsName() + ' 과제 설명');

  var cnt = el('p', 'demo-desc-cnt', '');
  cnt.id = 'demoDescCnt';
  function paintCnt(){ cnt.textContent = String(ta.value.length) + '/' + DEMO_DESC_MAX; }
  paintCnt();
  fitGrow(ta);
  ta.addEventListener('input', function(){
    if (ta.value.length > DEMO_DESC_MAX) ta.value = ta.value.slice(0, DEMO_DESC_MAX);
    paintCnt();
    fitGrow(ta);
  });

  var btns = el('div', 'demo-desc-btns');
  var ok = el('button', 'tbtn primary', '저장');
  ok.type = 'button';
  ok.id = 'demoDescSave';
  var clear = el('button', 'tbtn', '지우기');
  clear.type = 'button';
  clear.id = 'demoDescClear';
  clear.hidden = !demoDesc();
  var cancel = el('button', 'tbtn', '닫기');
  cancel.type = 'button';
  cancel.id = 'demoDescCancel';
  btns.appendChild(clear); btns.appendChild(ok); btns.appendChild(cancel);

  form.appendChild(ta); form.appendChild(cnt); form.appendChild(btns);

  ok.addEventListener('click', function(){
    var v = String(ta.value || '').replace(/[\s]+$/, '');
    v = v.slice(0, DEMO_DESC_MAX);
    if (v) store.set(clsPrefix() + 'demo:desc', v);
    else store.del(clsPrefix() + 'demo:desc');
    descOpen = false;
    paintDemo(false);
    toast(v ? '이번 주 과제 설명을 적었어요.' : '과제 설명을 비웠어요.', 2800);
  });
  clear.addEventListener('click', function(){
    store.del(clsPrefix() + 'demo:desc');
    descOpen = false;
    paintDemo(false);
    toast('과제 설명을 지웠어요.', 2400);
  });
  cancel.addEventListener('click', function(){ descOpen = false; paintDemo(false); });

  return form;
}

function loadDemoFallback(cb){
  if (window.DEMO_VIDEO_SRC){ cb(); return; }
  var s = document.createElement('script');
  s.src = 'demo-video.js';
  s.onload = function(){ cb(); };
  s.onerror = function(){ cb(); };
  document.head.appendChild(s);
}

/* ── 선생님: 시범 연주 영상 직접 올리기 (Supabase Storage) ── */
if (demoVidBtn) demoVidBtn.addEventListener('click', function(){
  videoFormOpen = !videoFormOpen;
  if (videoFormOpen){ filesFormOpen = false; titleEditOpen = false; descOpen = false; }
  paintDemo(false);
});

/* ── 선생님: 반별 자료(PDF·사진) 올리기 ── */
if (demoFileBtn) demoFileBtn.addEventListener('click', function(){
  filesFormOpen = !filesFormOpen;
  if (filesFormOpen){ videoFormOpen = false; titleEditOpen = false; descOpen = false; }
  paintDemo(false);
});

function renderVideoForm(){
  var form = el('div', 'demo-form');
  form.appendChild(el('p', 'demo-lead', '이번 주 ' + clsName() +
    ' 시범 연주를 한곳에서 올리고 고칠 수 있어요. 휴대폰 영상 파일을 올리거나, 유튜브·구글 드라이브 영상 링크를 붙여 두세요. (선생님만)'));

  /* ── 1) 영상 파일 올리기 ── */
  var secFile = el('section', 'demo-sec');
  secFile.appendChild(el('p', 'demo-sec-label', '영상 파일 올리기'));

  var f1 = el('label', 'demo-field');
  f1.appendChild(el('span', 'demo-flabel', '파일'));
  var fi = document.createElement('input');
  fi.className = 'demo-input demo-file';
  fi.type = 'file';
  fi.accept = 'video/*';
  fi.id = 'demoVidFile';
  f1.appendChild(fi);
  secFile.appendChild(f1);
  secFile.appendChild(el('p', 'demo-hint', '휴대폰에 있는 영상을 올립니다 · ' + DEMO_MAX_LABEL + '까지'));

  var f2 = el('label', 'demo-field');
  f2.appendChild(el('span', 'demo-flabel', '제목'));
  var ti = document.createElement('input');
  ti.className = 'demo-input';
  ti.type = 'text';
  ti.maxLength = 60;
  ti.autocomplete = 'off';
  ti.placeholder = '예: 2과 연습 · 아르페지오';
  ti.value = demoGet('demo:videoTitle');
  ti.id = 'demoVidTitle';
  f2.appendChild(ti);
  secFile.appendChild(f2);

  var err = el('p', 'demo-err', '');
  err.hidden = true;
  err.id = 'demoVidErr';
  var prog = el('p', 'demo-prog', '');
  prog.hidden = true;
  prog.id = 'demoVidProg';

  var btnRow = el('div', 'demo-form-btns one');
  var ok = el('button', 'tbtn primary', '올리기');
  ok.type = 'button';
  ok.id = 'demoVidUpload';
  btnRow.appendChild(ok);
  secFile.appendChild(err);
  secFile.appendChild(prog);
  secFile.appendChild(btnRow);

  var cur = demoGet('demo:videoUrl');
  if (isHttp(cur)){
    var cbox = el('div', 'demo-cur');
    cbox.id = 'demoVidCur';
    cbox.appendChild(document.createTextNode('지금 올린 영상: '));
    cbox.appendChild(el('b', '', demoGet('demo:videoTitle') || '올린 영상'));
    secFile.appendChild(cbox);
    var reset = el('button', 'demo-reset', '올린 영상 지우기');
    reset.type = 'button';
    reset.id = 'demoVidReset';
    var armed = false, t = null;
    reset.addEventListener('click', function(){
      if (!armed){
        armed = true;
        reset.classList.add('armed');
        reset.textContent = '한 번 더 누르면 지워요';
        clearTimeout(t);
        t = setTimeout(function(){
          armed = false;
          reset.classList.remove('armed');
          reset.textContent = '올린 영상 지우기';
        }, 4000);
        return;
      }
      clearTimeout(t);
      resetDemoVideo(cur);
    });
    secFile.appendChild(reset);
  }
  form.appendChild(secFile);

  /* ── 2) 영상 링크 (유튜브·구글 드라이브 등) ── */
  var secLink = el('section', 'demo-sec');
  secLink.appendChild(el('p', 'demo-sec-label', '영상 링크 붙여넣기'));

  var f3 = el('label', 'demo-field');
  f3.appendChild(el('span', 'demo-flabel', '링크'));
  var ui = document.createElement('input');
  ui.className = 'demo-input';
  ui.type = 'url';
  ui.inputMode = 'url';
  ui.autocomplete = 'off';
  ui.spellcheck = false;
  ui.placeholder = 'https://youtu.be/...';
  ui.value = demoGet('demo:url');
  ui.id = 'demoLinkUrl';
  f3.appendChild(ui);
  secLink.appendChild(f3);

  var f4 = el('label', 'demo-field');
  f4.appendChild(el('span', 'demo-flabel', '제목'));
  var li = document.createElement('input');
  li.className = 'demo-input';
  li.type = 'text';
  li.maxLength = 60;
  li.autocomplete = 'off';
  li.placeholder = '예: 12월 2주 · 코드 전환';
  li.value = demoGet('demo:title');
  li.id = 'demoLinkTitle';
  f4.appendChild(li);
  secLink.appendChild(f4);
  secLink.appendChild(el('p', 'demo-hint', '유튜브·구글 드라이브 같은 영상 주소를 붙여 넣으면 학생 수첩에 「열기」 링크로 보입니다.'));

  var lerr = el('p', 'demo-err', '');
  lerr.hidden = true;
  lerr.id = 'demoLinkErr';
  secLink.appendChild(lerr);

  var lbtns = el('div', 'demo-form-btns');
  var lok = el('button', 'tbtn primary', '링크 저장');
  lok.type = 'button';
  lok.id = 'demoLinkSave';
  var ldel = el('button', 'tbtn', '링크 지우기');
  ldel.type = 'button';
  ldel.id = 'demoLinkDel';
  ldel.hidden = !isHttp(demoGet('demo:url'));
  lbtns.appendChild(lok);
  lbtns.appendChild(ldel);
  secLink.appendChild(lbtns);
  form.appendChild(secLink);

  /* ── 닫기 ── */
  var foot = el('div', 'demo-form-btns one');
  var cancel = el('button', 'tbtn', '닫기');
  cancel.type = 'button';
  cancel.id = 'demoVidClose';
  foot.appendChild(cancel);
  form.appendChild(foot);

  cancel.addEventListener('click', function(){ videoFormOpen = false; paintDemo(false); });

  /* 링크 저장 */
  function normUrl(raw){
    var url = String(raw || '').trim();
    if (url && !isHttp(url) && /^[\w.-]+\.[a-z]{2,}(?:[/?#]|$)/i.test(url)) url = 'https://' + url;
    return isHttp(url) ? url : '';
  }
  lok.addEventListener('click', function(){
    var raw = ui.value.trim();
    var ttl = li.value.trim();
    if (!raw && !ttl){
      store.del(clsPrefix() + 'demo:url');
      store.del(clsPrefix() + 'demo:title');
      lerr.hidden = true;
      ldel.hidden = true;
      ui.value = ''; li.value = '';
      paintDemo(false);
      toast('영상 링크를 지웠어요.', 2400);
      return;
    }
    var url = normUrl(raw);
    if (!url){
      lerr.textContent = '링크는 https:// 또는 http:// 로 시작하는 주소를 붙여 주세요.';
      lerr.hidden = false;
      return;
    }
    lerr.hidden = true;
    store.set(clsPrefix() + 'demo:url', url);
    store.set(clsPrefix() + 'demo:title', ttl);
    videoFormOpen = false;
    paintDemo(false);
    toast('영상 링크를 저장했어요.', 2800);
  });
  /* 링크 지우기: 두 번 눌러 확인 */
  var lArmed = false, lT = null;
  ldel.addEventListener('click', function(){
    if (!lArmed){
      lArmed = true;
      ldel.classList.add('armed');
      ldel.textContent = '한 번 더 누르면 지워요';
      clearTimeout(lT);
      lT = setTimeout(function(){
        lArmed = false;
        ldel.classList.remove('armed');
        ldel.textContent = '링크 지우기';
      }, 4000);
      return;
    }
    clearTimeout(lT);
    store.del(clsPrefix() + 'demo:url');
    store.del(clsPrefix() + 'demo:title');
    ui.value = ''; li.value = '';
    ldel.hidden = true;
    paintDemo(false);
    toast('영상 링크를 지웠어요.', 2400);
  });

  ok.addEventListener('click', function(){
    if (vidBusy) return;
    var f = fi.files && fi.files[0];
    if (!f){ err.textContent = '올릴 영상 파일을 골라 주세요.'; err.hidden = false; return; }
    if (f.type && f.type.indexOf('video/') !== 0 && !/\.(mp4|mov|m4v|webm|ogv|3gp|avi|mkv)$/i.test(f.name || '')){
      err.textContent = '영상 파일만 올릴 수 있어요.';
      err.hidden = false;
      return;
    }
    if (f.size > DEMO_MAX_BYTES){
      err.textContent = '영상이 너무 커요 (' + fmtKB(f.size) + ' / ' + DEMO_MAX_LABEL + '). 짧게 나눠 올려 주세요.';
      err.hidden = false;
      return;
    }
    err.hidden = true;
    var title = ti.value.trim().slice(0, 60) || String(f.name || '').replace(/\.[^.]+$/, '');
    vidBusy = true;
    ok.disabled = true;
    ok.textContent = '올리는 중…';
    prog.hidden = false;
    prog.textContent = '올리는 중… 0%';
    uploadDemoVideo(f, title, function(pct){
      prog.textContent = '올리는 중… ' + pct + '%';
      ok.textContent = '올리는 중… ' + pct + '%';
    }, function(publicUrl){
      vidBusy = false;
      setDemoVideo(publicUrl, title);
    }, function(msg){
      vidBusy = false;
      ok.disabled = false;
      ok.textContent = '올리기';
      prog.hidden = true;
      err.textContent = msg;
      err.hidden = false;
    });
  });

  demoBody.appendChild(form);
}

function demoFileExt(name){
  var m = /\.([a-z0-9]{2,5})$/i.exec(String(name || ''));
  var ext = m ? m[1].toLowerCase() : 'mp4';
  if (/^(mp4|mov|m4v|webm|ogv|3gp|avi|mkv)$/.test(ext)) return ext;
  return 'mp4';
}

function uploadDemoVideo(file, title, onProg, onDone, onFail){
  var path = cls + '/' + Date.now() + '.' + demoFileExt(file.name);
  var upUrl = SUPA_URL + '/storage/v1/object/' + DEMO_BUCKET + '/' + path;
  var pubUrl = SUPA_URL + '/storage/v1/object/public/' + DEMO_BUCKET + '/' + path;
  var xhr = new XMLHttpRequest();
  xhr.open('POST', upUrl, true);
  xhr.timeout = 180000;
  xhr.setRequestHeader('apikey', SUPA_KEY);
  xhr.setRequestHeader('Authorization', 'Bearer ' + SUPA_KEY);
  xhr.setRequestHeader('Content-Type', file.type || 'video/mp4');
  xhr.setRequestHeader('cache-control', 'max-age=3600');
  xhr.setRequestHeader('x-upsert', 'true');
  xhr.upload.onprogress = function(ev){
    if (ev.lengthComputable && ev.total > 0) onProg(Math.min(100, Math.round(ev.loaded / ev.total * 100)));
  };
  xhr.onload = function(){
    if (xhr.status >= 200 && xhr.status < 300) onDone(pubUrl);
    else onFail('올리지 못했어요 (HTTP ' + xhr.status + '). 잠시 뒤 다시 해 주세요.');
  };
  xhr.onerror = function(){ onFail('연결이 끊겨 올리지 못했어요. 다시 해 보세요.'); };
  xhr.ontimeout = function(){ onFail('시간이 너무 오래 걸려 올리지 못했어요. 영상을 짧게 나눠 다시 해 주세요.'); };
  xhr.send(file);
}

function deleteDemoObject(url){
  if (!isHttp(url)) return;
  var marker = '/object/public/' + DEMO_BUCKET + '/';
  var at = url.indexOf(marker);
  if (at < 0) return;
  var path = url.slice(at + marker.length);
  if (!path) return;
  fetch(SUPA_URL + '/storage/v1/object/' + DEMO_BUCKET + '/' + path, {
    method: 'DELETE', headers: hdr()
  }).catch(function(){});
}

function setDemoVideo(publicUrl, title){
  var old = demoGet('demo:videoUrl');
  store.set(clsPrefix() + 'demo:videoUrl', publicUrl);
  store.set(clsPrefix() + 'demo:videoTitle', title || '');
  if (isHttp(old) && old !== publicUrl) deleteDemoObject(old);
  videoFormOpen = false;
  videoOpen = true;
  videoOwnCollapsed = false;
  demoPos = 0;
  paintDemo(true);
  toast('시범 연주 영상을 올렸어요.', 3200);
}

function resetDemoVideo(url){
  store.del(clsPrefix() + 'demo:videoUrl');
  store.del(clsPrefix() + 'demo:videoTitle');
  deleteDemoObject(url);
  videoFormOpen = false;
  videoOpen = false;
  videoOwnCollapsed = false;
  demoPos = 0;
  paintDemo(false);
  toast('기본 영상으로 되돌렸어요.', 2800);
}

/* ═══════════════ 선생님: 올린 영상 제목 수정 · 영상 삭제 ═══════════════ */
function videoToolsBox(){
  var box = el('div', 'demo-vtools');

  var edit = el('button', 'vt-btn', '제목 수정');
  edit.type = 'button';
  edit.id = 'demoTitleEdit';
  edit.setAttribute('aria-expanded', titleEditOpen ? 'true' : 'false');
  edit.addEventListener('click', function(){
    titleEditOpen = !titleEditOpen;
    if (titleEditOpen){ videoFormOpen = false; filesFormOpen = false; }
    paintDemo(false);
  });
  box.appendChild(edit);

  var del = el('button', 'vt-btn del' + (videoDelArmed ? ' armed' : ''), videoDelArmed ? '정말 삭제할까요?' : '영상 삭제');
  del.type = 'button';
  del.id = 'demoVideoDel';
  del.addEventListener('click', function(){
    if (!videoDelArmed){
      videoDelArmed = true;
      del.classList.add('armed');
      del.textContent = '정말 삭제할까요?';
      clearTimeout(videoDelTimer);
      videoDelTimer = setTimeout(function(){
        videoDelArmed = false;
        var b = $('demoVideoDel');
        if (b){ b.classList.remove('armed'); b.textContent = '영상 삭제'; }
      }, 4000);
      return;
    }
    clearTimeout(videoDelTimer);
    videoDelArmed = false;
    deleteDemoVideo();
  });
  box.appendChild(del);

  return box;
}

function renderTitleForm(vidTitle){
  var form = el('div', 'demo-form');
  form.appendChild(el('p', 'demo-lead', '이번 주 ' + clsName() + ' 영상 제목을 고쳐 주세요. (선생님만)'));

  var f1 = el('label', 'demo-field');
  f1.appendChild(el('span', 'demo-flabel', '제목'));
  var ti = document.createElement('input');
  ti.className = 'demo-input';
  ti.type = 'text';
  ti.maxLength = 60;
  ti.autocomplete = 'off';
  ti.placeholder = '예: 2과 연습 · 아르페지오';
  ti.value = vidTitle || '';
  ti.id = 'demoTitleIn';
  f1.appendChild(ti);

  var btnRow = el('div', 'demo-form-btns');
  var ok = el('button', 'tbtn primary', '저장');
  ok.type = 'button';
  ok.id = 'demoTitleSave';
  var cancel = el('button', 'tbtn', '취소');
  cancel.type = 'button';
  btnRow.appendChild(ok); btnRow.appendChild(cancel);

  form.appendChild(f1); form.appendChild(btnRow);
  demoBody.appendChild(form);

  ok.addEventListener('click', function(){
    var t = ti.value.trim().slice(0, 60);
    store.set(clsPrefix() + 'demo:videoTitle', t);
    titleEditOpen = false;
    paintDemo(false);
    toast(t ? '영상 제목을 바꿨어요.' : '영상 제목을 지웠어요.', 2400);
  });
  cancel.addEventListener('click', function(){ titleEditOpen = false; paintDemo(false); });
  ti.addEventListener('keydown', function(ev){ if (ev.key === 'Enter'){ ev.preventDefault(); ok.click(); } });
}

function deleteDemoVideo(){
  var url = demoGet('demo:videoUrl');
  store.del(clsPrefix() + 'demo:videoUrl');
  store.del(clsPrefix() + 'demo:videoTitle');
  if (isHttp(url)) deleteDemoObject(url);
  videoOpen = false;
  videoOwnCollapsed = false;
  demoPos = 0;
  demoPlaying = false;
  titleEditOpen = false;
  videoFormOpen = false;
  videoDelArmed = false;
  clearTimeout(videoDelTimer);
  paintDemo(false);
  toast('올린 영상을 지웠어요.', 2800);
}

/* ═══════════════ 반별 자료: 악보 PDF · 사진 ═══════════════ */
function demoFilesRead(){
  var raw = demoGet('demo:files');
  if (!raw) return [];
  var arr;
  try { arr = JSON.parse(raw); } catch(e){ return []; }
  if (!arr || typeof arr.length !== 'number') return [];
  var out = [];
  for (var i = 0; i < arr.length && out.length < DEMO_MAX_FILES; i++){
    var it = arr[i];
    if (!it || !isHttp(it.url)) continue;
    out.push({
      url: String(it.url),
      name: String(it.name || ''),
      kind: (it.kind === 'pdf') ? 'pdf' : (it.kind === 'link' ? 'link' : 'image'),
      size: +it.size || 0,
      at: +it.at || 0
    });
  }
  return out;
}

function demoFilesSave(list){
  if (!list || !list.length){ store.del(clsPrefix() + 'demo:files'); return; }
  store.set(clsPrefix() + 'demo:files', JSON.stringify(list.slice(0, DEMO_MAX_FILES)));
}

function docKindOf(file){
  var t = String((file && file.type) || '').toLowerCase();
  var n = String((file && file.name) || '').toLowerCase();
  if (t === 'application/pdf' || /\.pdf$/.test(n)) return 'pdf';
  if (t.indexOf('image/') === 0 || /\.(jpe?g|png|webp|gif|bmp|avif|heic|heif)$/.test(n)) return 'image';
  return '';
}

function docExtOf(name, kind){
  var m = /\.([a-z0-9]{2,5})$/i.exec(String(name || ''));
  var ext = m ? m[1].toLowerCase() : '';
  if (/^(pdf|jpe?g|png|webp|gif|bmp|avif|heic|heif)$/.test(ext)) return ext === 'jpeg' ? 'jpg' : ext;
  return kind === 'pdf' ? 'pdf' : 'jpg';
}

function docPrettyName(file, kind){
  var n = String((file && file.name) || '').replace(/[\\/:*?"<>|]/g, ' ').trim();
  if (!n) n = (kind === 'pdf') ? '자료.pdf' : '사진';
  if (n.length > 80) n = n.slice(0, 76) + (kind === 'pdf' ? '.pdf' : '');
  return n;
}

function demoFilesBox(list){
  if (!list.length) return null;
  var wrap = el('div', 'df-wrap');
  wrap.appendChild(el('p', 'df-label', '이번 주 자료 · ' + list.length + '개'));
  var grid = el('div', 'df-grid');
  for (var i = 0; i < list.length; i++) grid.appendChild(demoFileCard(list[i], i, list));
  wrap.appendChild(grid);
  return wrap;
}

function demoFileCard(it, idx, list){
  var isPdf = (it.kind === 'pdf');
  var isLink = (it.kind === 'link');
  var name = it.name || (isLink ? '자료 링크' : (isPdf ? '자료.pdf' : '사진'));
  var card = el('div', 'df-item ' + (isLink ? 'link' : (isPdf ? 'pdf' : 'img')));
  card.setAttribute('data-kind', it.kind);
  card.setAttribute('data-idx', String(idx));

  if (isPdf || isLink){
    var a = document.createElement('a');
    a.className = 'df-open';
    a.href = it.url;
    a.target = '_blank';
    a.rel = 'noopener';
    a.setAttribute('aria-label', name + ' · 새 탭에서 열기');
    var ic = el('span', 'df-ico', isLink ? '🔗' : '📄');
    ic.setAttribute('aria-hidden', 'true');
    a.appendChild(ic);
    a.appendChild(el('span', 'df-name', isLink ? name : (/\.pdf$/i.test(name) ? name : name + '.pdf')));
    if (isLink) a.title = it.url;
    card.appendChild(a);
  } else {
    var b = el('button', 'df-open');
    b.type = 'button';
    b.setAttribute('aria-label', name + ' · 크게 보기');
    var img = document.createElement('img');
    img.className = 'df-thumb';
    img.alt = name;
    img.decoding = 'async';
    img.loading = 'lazy';
    img.src = it.url;
    img.addEventListener('error', function(){
      if (!img.parentNode) return;
      var fb = el('span', 'df-fallback', name);
      img.parentNode.replaceChild(fb, img);
    });
    b.appendChild(img);
    b.addEventListener('click', function(){ openDemoLightbox(idx, list); });
    card.appendChild(b);
  }

  if (isTeacher()){
    var del = el('button', 'df-del', '× 삭제');
    del.type = 'button';
    del.setAttribute('aria-label', name + ' 삭제');
    var armed = false, t = null;
    del.addEventListener('click', function(){
      if (!armed){
        armed = true;
        del.classList.add('armed');
        del.textContent = '정말 삭제?';
        clearTimeout(t);
        t = setTimeout(function(){
          armed = false;
          del.classList.remove('armed');
          del.textContent = '× 삭제';
        }, 4000);
        return;
      }
      clearTimeout(t);
      removeDemoFile(it);
    });
    card.appendChild(del);
  }
  return card;
}

function removeDemoFile(it){
  var list = demoFilesRead();
  var next = [], hit = false;
  for (var i = 0; i < list.length; i++){
    if (!hit && list[i].url === it.url){ hit = true; continue; }
    next.push(list[i]);
  }
  if (!hit) return;
  demoFilesSave(next);
  deleteDemoObject(it.url);
  closeDemoLightbox();
  paintDemo(false);
  toast('자료를 지웠어요.', 2400);
}

function renderFilesForm(list){
  var form = el('div', 'demo-form');
  var room = DEMO_MAX_FILES - list.length;
  form.appendChild(el('p', 'demo-lead', '이번 주 ' + clsName() +
    ' 자료(PDF·사진)를 올리거나 자료 링크를 붙여 둘 수 있어요. (선생님만 · 개당 ' + DEMO_MAX_LABEL + ' · ' + DEMO_MAX_FILES + '개까지)'));

  if (room <= 0){
    form.appendChild(el('p', 'demo-err', '자료가 ' + DEMO_MAX_FILES + '개로 가득 찼어요. 하나를 지우고 올려 주세요.'));
  }

  var secFile = el('section', 'demo-sec');
  secFile.appendChild(el('p', 'demo-sec-label', 'PDF·사진 파일 올리기'));
  var f1 = el('label', 'demo-field');
  f1.appendChild(el('span', 'demo-flabel', '파일'));
  var fi = document.createElement('input');
  fi.className = 'demo-input demo-file';
  fi.type = 'file';
  fi.accept = 'application/pdf,image/*';
  fi.multiple = true;
  fi.id = 'demoFilePick';
  f1.appendChild(fi);
  secFile.appendChild(f1);
  secFile.appendChild(el('p', 'demo-hint', '악보 PDF는 새 탭에서 열리고, 사진은 눌러서 크게 봅니다.'));

  var picked = el('p', 'demo-lead', '');
  picked.id = 'demoFilePicked';
  picked.hidden = true;
  secFile.appendChild(picked);

  var err = el('p', 'demo-err', '');
  err.hidden = true;
  err.id = 'demoFilesErr';
  var prog = el('p', 'demo-prog', '');
  prog.hidden = true;
  prog.id = 'demoFilesProg';

  var btnRow = el('div', 'demo-form-btns one');
  var ok = el('button', 'tbtn primary', '올리기');
  ok.type = 'button';
  ok.id = 'demoFilesUpload';
  btnRow.appendChild(ok);
  secFile.appendChild(err);
  secFile.appendChild(prog);
  secFile.appendChild(btnRow);
  form.appendChild(secFile);

  /* ── 자료 링크 (자료 목록에 함께 쌓인다) ── */
  var secLink = el('section', 'demo-sec');
  secLink.appendChild(el('p', 'demo-sec-label', '자료 링크 추가'));
  var lf1 = el('label', 'demo-field');
  lf1.appendChild(el('span', 'demo-flabel', '제목'));
  var lt = document.createElement('input');
  lt.className = 'demo-input';
  lt.type = 'text';
  lt.maxLength = 60;
  lt.autocomplete = 'off';
  lt.placeholder = '예: 12월 2주 악보 (구글 드라이브)';
  lt.id = 'demoFileLinkTitle';
  lf1.appendChild(lt);
  secLink.appendChild(lf1);

  var lf2 = el('label', 'demo-field');
  lf2.appendChild(el('span', 'demo-flabel', '주소'));
  var lu = document.createElement('input');
  lu.className = 'demo-input';
  lu.type = 'url';
  lu.inputMode = 'url';
  lu.autocomplete = 'off';
  lu.spellcheck = false;
  lu.placeholder = 'https://drive.google.com/...';
  lu.id = 'demoFileLinkUrl';
  lf2.appendChild(lu);
  secLink.appendChild(lf2);
  secLink.appendChild(el('p', 'demo-hint', 'PDF·악보를 드라이브에 두고 주소만 붙여도 자료 목록에 함께 보입니다.'));

  var lerr = el('p', 'demo-err', '');
  lerr.hidden = true;
  lerr.id = 'demoFileLinkErr';
  secLink.appendChild(lerr);

  var lbtns = el('div', 'demo-form-btns one');
  var lok = el('button', 'tbtn primary', '링크 추가');
  lok.type = 'button';
  lok.id = 'demoFileLinkAdd';
  lbtns.appendChild(lok);
  secLink.appendChild(lbtns);
  form.appendChild(secLink);

  var foot = el('div', 'demo-form-btns one');
  var cancel = el('button', 'tbtn', '닫기');
  cancel.type = 'button';
  cancel.id = 'demoFilesClose';
  foot.appendChild(cancel);
  form.appendChild(foot);

  demoBody.appendChild(form);

  /* 자료 링크 저장 */
  lok.addEventListener('click', function(){
    var raw = lu.value.trim();
    var ttl = lt.value.trim();
    var url = raw;
    if (url && !isHttp(url) && /^[\w.-]+\.[a-z]{2,}(?:[/?#]|$)/i.test(url)) url = 'https://' + url;
    if (!url || !isHttp(url)){
      lerr.textContent = '주소는 https:// 또는 http:// 로 시작하는 링크를 붙여 주세요.';
      lerr.hidden = false;
      return;
    }
    var cur = demoFilesRead();
    if (cur.length >= DEMO_MAX_FILES){
      lerr.textContent = '자료가 ' + DEMO_MAX_FILES + '개로 가득 찼어요. 하나를 지우고 넣어 주세요.';
      lerr.hidden = false;
      return;
    }
    cur.push({ url: url, name: (ttl || '자료 링크').slice(0, 80), kind: 'link', size: 0, at: Date.now() });
    demoFilesSave(cur);
    lerr.hidden = true;
    filesFormOpen = false;
    paintDemo(false);
    toast('자료 링크를 넣었어요.', 2800);
  });

  function fileListNow(){
    var out = [];
    var fs = fi.files;
    if (!fs) return out;
    for (var i = 0; i < fs.length; i++) out.push(fs[i]);
    return out;
  }
  fi.addEventListener('change', function(){
    var fs = fileListNow();
    picked.hidden = !fs.length;
    picked.textContent = fs.length ? ('고른 파일 ' + fs.length + '개 · ' + fs.map(function(f){ return f.name; }).join(', ')) : '';
  });

  ok.addEventListener('click', function(){
    if (filesBusy) return;
    var fs = fileListNow();
    if (!fs.length){
      err.textContent = '올릴 PDF나 사진을 골라 주세요.';
      err.hidden = false;
      return;
    }
    var take = [];
    for (var i = 0; i < fs.length; i++){
      var kind = docKindOf(fs[i]);
      if (!kind){
        err.textContent = 'PDF나 사진(JPG·PNG 등)만 올릴 수 있어요 · ' + fs[i].name;
        err.hidden = false;
        return;
      }
      if (fs[i].size > DEMO_MAX_BYTES){
        err.textContent = fs[i].name + ' 파일이 너무 커요 (' + fmtKB(fs[i].size) + ' / ' + DEMO_MAX_LABEL + ').';
        err.hidden = false;
        return;
      }
      take.push({ file: fs[i], kind: kind });
    }
    var roomNow = DEMO_MAX_FILES - demoFilesRead().length;
    if (take.length > roomNow){
      err.textContent = '자료는 ' + DEMO_MAX_FILES + '개까지예요. 지금은 ' + Math.max(0, roomNow) + '개까지 올릴 수 있어요.';
      err.hidden = false;
      return;
    }
    err.hidden = true;
    filesBusy = true;
    ok.disabled = true;
    cancel.disabled = true;
    prog.hidden = false;
    prog.textContent = '올리는 중… 0%';

    var done = 0, added = 0, cur = demoFilesRead(), stamp = Date.now();
    function step(){
      if (done >= take.length){
        filesBusy = false;
        filesFormOpen = false;
        paintDemo(false);
        toast(added + '개 자료를 올렸어요.', 3000);
        return;
      }
      var one = take[done];
      prog.textContent = '올리는 중… (' + (done + 1) + '/' + take.length + ') 0%';
      ok.textContent = '올리는 중… ' + (done + 1) + '/' + take.length;
      uploadDemoDoc(one.file, stamp, done + 1, one.kind, function(pct){
        prog.textContent = '올리는 중… (' + (done + 1) + '/' + take.length + ') ' + pct + '%';
      }, function(item){
        cur.push(item);
        demoFilesSave(cur);
        done++; added++;
        step();
      }, function(msg){
        filesBusy = false;
        ok.disabled = false;
        cancel.disabled = false;
        ok.textContent = '올리기';
        prog.hidden = true;
        err.textContent = msg + (added ? ' (' + added + '개는 올라갔어요. 닫으면 볼 수 있어요.)' : '');
        err.hidden = false;
      });
    }
    step();
  });
  cancel.addEventListener('click', function(){ filesFormOpen = false; paintDemo(false); });
}

function uploadDemoDoc(file, stamp, seq, kind, onProg, onDone, onFail){
  var path = cls + '/files/' + stamp + '_' + seq + '.' + docExtOf(file.name, kind);
  var upUrl = SUPA_URL + '/storage/v1/object/' + DEMO_BUCKET + '/' + path;
  var pubUrl = SUPA_URL + '/storage/v1/object/public/' + DEMO_BUCKET + '/' + path;
  var xhr = new XMLHttpRequest();
  xhr.open('POST', upUrl, true);
  xhr.timeout = 180000;
  xhr.setRequestHeader('apikey', SUPA_KEY);
  xhr.setRequestHeader('Authorization', 'Bearer ' + SUPA_KEY);
  xhr.setRequestHeader('Content-Type', file.type || (kind === 'pdf' ? 'application/pdf' : 'image/jpeg'));
  xhr.setRequestHeader('cache-control', 'max-age=3600');
  xhr.setRequestHeader('x-upsert', 'true');
  xhr.upload.onprogress = function(ev){
    if (ev.lengthComputable && ev.total > 0) onProg(Math.min(100, Math.round(ev.loaded / ev.total * 100)));
  };
  xhr.onload = function(){
    if (xhr.status >= 200 && xhr.status < 300){
      onDone({
        url: pubUrl,
        name: docPrettyName(file, kind),
        kind: kind,
        size: file.size || 0,
        at: Date.now()
      });
    } else {
      onFail('자료를 올리지 못했어요 (HTTP ' + xhr.status + '). 잠시 뒤 다시 해 주세요.');
    }
  };
  xhr.onerror = function(){ onFail('연결이 끊겨 올리지 못했어요. 다시 해 보세요.'); };
  xhr.ontimeout = function(){ onFail('시간이 너무 오래 걸려 올리지 못했어요. 파일을 나눠 다시 해 주세요.'); };
  xhr.send(file);
}

/* ═══════════════ 사진 크게 보기 (라이트박스) ═══════════════ */
function openDemoLightbox(idx, list){
  var target = list[idx];
  if (!target || target.kind === 'pdf') return;
  var imgs = [];
  for (var i = 0; i < list.length; i++) if (list[i].kind === 'image') imgs.push(list[i]);
  var start = -1;
  for (var j = 0; j < imgs.length; j++) if (imgs[j].url === target.url) start = j;
  if (start < 0) return;
  closeDemoLightbox();

  var lb = el('div', 'demo-lb');
  lb.id = 'demoLb';
  lb.setAttribute('role', 'dialog');
  lb.setAttribute('aria-modal', 'true');
  lb.setAttribute('aria-label', '자료 사진 크게 보기');

  var top = el('div', 'demo-lb-top');
  var nm = el('p', 'demo-lb-name', '');
  nm.id = 'demoLbName';
  var x = el('button', 'demo-lb-x', '✕ 닫기');
  x.type = 'button';
  x.id = 'demoLbClose';
  x.addEventListener('click', function(){ closeDemoLightbox(); });
  top.appendChild(nm); top.appendChild(x);

  var mid = el('div', 'demo-lb-mid');
  var prev = el('button', 'demo-lb-nav', '‹');
  prev.type = 'button';
  prev.id = 'demoLbPrev';
  prev.setAttribute('aria-label', '이전 사진');
  var img = document.createElement('img');
  img.className = 'demo-lb-img';
  img.id = 'demoLbImg';
  img.alt = '';
  var next = el('button', 'demo-lb-nav', '›');
  next.type = 'button';
  next.id = 'demoLbNext';
  next.setAttribute('aria-label', '다음 사진');
  mid.appendChild(prev); mid.appendChild(img); mid.appendChild(next);

  var foot = el('p', 'demo-lb-foot', '');
  foot.id = 'demoLbFoot';

  lb.appendChild(top); lb.appendChild(mid); lb.appendChild(foot);
  document.body.appendChild(lb);

  lbState = { imgs: imgs, pos: start };
  setDemoLightboxPos(start);

  prev.addEventListener('click', function(){ stepDemoLightbox(-1); });
  next.addEventListener('click', function(){ stepDemoLightbox(1); });
  lb.addEventListener('click', function(ev){ if (ev.target === lb || ev.target === mid) closeDemoLightbox(); });
  document.body.style.overflow = 'hidden';
  try { x.focus({ preventScroll: true }); } catch(e){}
}

function setDemoLightboxPos(pos){
  if (!lbState || !lbState.imgs.length) return;
  var imgs = lbState.imgs;
  if (pos < 0) pos = imgs.length - 1;
  if (pos >= imgs.length) pos = 0;
  lbState.pos = pos;
  var it = imgs[pos];
  var img = $('demoLbImg'), nm = $('demoLbName'), foot = $('demoLbFoot');
  var prev = $('demoLbPrev'), next = $('demoLbNext');
  if (img){ img.src = it.url; img.alt = it.name || '자료 사진'; }
  if (nm) nm.textContent = it.name || '자료 사진';
  if (prev) prev.hidden = imgs.length < 2;
  if (next) next.hidden = imgs.length < 2;
  if (foot) foot.textContent = imgs.length > 1 ? ((pos + 1) + ' / ' + imgs.length + ' · 좌우로 넘겨 볼 수 있어요') : '바깥을 누르면 닫혀요';
}

function stepDemoLightbox(step){
  if (!lbState) return;
  setDemoLightboxPos(lbState.pos + step);
}

function closeDemoLightbox(){
  var lb = $('demoLb');
  if (lb && lb.parentNode) lb.parentNode.removeChild(lb);
  lbState = null;
  document.body.style.overflow = '';
}

document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && $('demoLb')){ ev.preventDefault(); closeDemoLightbox(); }
});

/* ═══════════════ 매일 12시·6시 연습 알람 (.ics 다운로드) ═══════════════ */
function icsUtcStamp(d){
  return '' + d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()) +
         'T' + pad(d.getUTCHours()) + pad(d.getUTCMinutes()) + pad(d.getUTCSeconds()) + 'Z';
}

function buildPracticeIcs(){
  var now = new Date();
  var day = '' + now.getFullYear() + pad(now.getMonth() + 1) + pad(now.getDate());
  var stamp = icsUtcStamp(now);
  var DESC = '악기 연습 수첩에서 오늘 연습 도장을 찍어 보세요!';

  function ev(id, hh, name){
    return [
      'BEGIN:VEVENT',
      'UID:guitar-practice-' + pad(hh) + '00-' + id + '@guitar-practice',
      'DTSTAMP:' + stamp,
      'DTSTART;TZID=Asia/Seoul:' + day + 'T' + pad(hh) + '0000',
      'DTEND;TZID=Asia/Seoul:' + day + 'T' + pad(hh) + '1000',
      'RRULE:FREQ=DAILY',
      'SUMMARY:' + name,
      'DESCRIPTION:' + DESC,
      'BEGIN:VALARM',
      'TRIGGER:-PT0M',
      'ACTION:DISPLAY',
      'DESCRIPTION:' + name,
      'END:VALARM',
      'END:VEVENT'
    ];
  }

  var lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Guitar Practice//KR',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    /* 아이폰·안드로이드 캘린더가 한국 시각으로 읽도록 표준 시간대를 함께 넣는다 */
    'BEGIN:VTIMEZONE',
    'TZID:Asia/Seoul',
    'BEGIN:STANDARD',
    'DTSTART:19700101T000000',
    'TZOFFSETFROM:+0900',
    'TZOFFSETTO:+0900',
    'TZNAME:KST',
    'END:STANDARD',
    'END:VTIMEZONE'
  ];
  lines = lines.concat(ev('noon', 12, '🎵 악기 연습 시간 (낮 12시)'));
  lines = lines.concat(ev('evening', 18, '🎵 악기 연습 시간 (저녁 6시)'));
  lines.push('END:VCALENDAR');
  return lines.join('\r\n') + '\r\n';
}

function downloadPracticeIcs(){
  var text = buildPracticeIcs();
  var name = 'instrument-practice-alarm.ics';
  var blob = null;
  try { blob = new Blob([text], { type: 'text/calendar;charset=utf-8' }); } catch(e){ blob = null; }
  var url = '';
  if (blob && window.URL && window.URL.createObjectURL){
    url = URL.createObjectURL(blob);
  } else {
    url = 'data:text/calendar;charset=utf-8,' + encodeURIComponent(text);
  }
  var a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.rel = 'noopener';
  a.style.display = 'none';
  document.body.appendChild(a);
  try { a.click(); } catch(e){}
  setTimeout(function(){
    if (url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(url); } catch(e){} }
    if (a.parentNode) a.parentNode.removeChild(a);
  }, 2000);
  toast('캘린더 파일을 내려받았어요! 파일을 열어 ‘추가’를 누르시면 매일 12시·6시 알림이 등록됩니다.', 4600);
}

if ($('alarmBtn')) $('alarmBtn').addEventListener('click', downloadPracticeIcs);
