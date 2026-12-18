#!/usr/bin/env python3
"""녹음 음질 — 악기 원음 설정(가공 끄기)·방 울림(리버브) 제거·96kbps·1MB 한도 (목 Supabase 전용).

운영 Supabase(kv_store·Storage)는 **절대 건드리지 않는다** — 모든 요청은
mock_supabase.MockKV 로 브라우저 안에서만 도는 가짜 저장소로 바뀐다(읽지도 않음).

    LOCAL=1 python3 test-rec-audio.py
    REPO=baek-practice-web LOCAL=1 python3 test-rec-audio.py

확인하는 것
1) getUserMedia 에 통화용 가공을 끄는 제약({exact:false} 3종 + channelCount 1·sampleRate 48000 ideal)을 넘긴다
2) MediaRecorder 옵션이 audioBitsPerSecond 96000 이다
3) 제약을 거절하는 브라우저면 exact → plain false → { audio: true } 순서로 물러나 녹음이 된다
4) 마이크 권한 거부(NotAllowedError)면 다시 시도하지 않고 기존 안내대로 파일 고르기로 넘어간다
5) MAX_BYTES 1MB — 900KB 녹음은 저장되고 1.1MB 는 '1MB' 안내로 막힌다(녹음·파일 올리기 모두)
6) 실제 크로미움 가짜 마이크로 4초 녹음 → Web Audio '마른 소리' 처리(고역통과+익스팬더)를 거쳐
   모노 48kHz 로 레코더에 들어가고, 비트레이트가 96kbps 근처(32kbps 아님)
7) 녹음 중 재생 금지 · 녹음 시작 시 재생 중이던 소리는 먼저 멈춤(스피커 소리가 마이크로 들어가지 않게)
8) 가짜 마이크 입력 파일(소리 → 방 울림처럼 지수 감쇠하는 꼬리 → 배경 잡음)로 녹음해,
   꼬리와 배경 잡음이 실제로 더 빠르고 깊게 줄어드는지 실측
"""
import json, os, sys, threading, functools, http.server, socketserver, subprocess, time, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

REPO = os.environ.get('REPO', '')
BASE = os.path.abspath(os.path.join('/workspace/work', REPO)) if REPO else os.path.dirname(os.path.abspath(__file__))
NS = 'baek:' if 'baek' in os.path.basename(BASE) else ''
TPIN = '0389' if NS else '2561'
SHOTS = os.path.join(BASE, 'build', 'shots-rec')
TMP = os.path.join(BASE, 'build', 'tmp')
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(TMP, exist_ok=True)
k = lambda s: NS + s

# 목/실제 시험 모두 http://127.0.0.1 로 띄운다 (getUserMedia·AudioWorklet 이 보안 문맥에서 동작하도록)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
Handler = functools.partial(Quiet, directory=BASE)
srv = socketserver.TCPServer(('127.0.0.1', 0), Handler)
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % PORT

import base64 as _b64, io as _io, datetime as _dt
_buf = _io.BytesIO()
_w = wave.open(_buf, 'wb'); _w.setnchannels(1); _w.setsampwidth(2); _w.setframerate(8000); _w.writeframes(b'\x00\x00' * 4000); _w.close()
TINY_WAV = 'data:audio/wav;base64,' + _b64.b64encode(_buf.getvalue()).decode()
WEEK_A = (_dt.date.today() - _dt.timedelta(days=_dt.date.today().weekday())).isoformat()

SEED = {}
for i, nm in enumerate(['김하늘', '박서준', '최윤슬', '정민재', '한지우', '오세훈']):
    SEED[k('c:A:stu:%d:name' % i)] = nm
    SEED[k('c:A:stu:%d:phone' % i)] = '0101111%04d' % i
# 6번 카드에는 이미 녹음이 있다 — 재생 중 녹음 시작 시 멈춤·녹음 중 재생 막힘 시험용
SEED[k('c:A:stu:6:name')] = '이서연'
SEED[k('c:A:stu:6:phone')] = '01011110006'
SEED[k('c:A:audio:6:%s' % WEEK_A)] = TINY_WAV
SEED[k('c:A:ameta:6:%s' % WEEK_A)] = json.dumps({'time': '2026-12-18T00:00:00.000Z', 'size': len(TINY_WAV)})
SEED[k('c:A:stu:7:name')] = '박지호'
SEED[k('c:A:stu:7:phone')] = '01011110007'

# ── 마이크·레코더 목: 넘어온 제약/옵션을 그대로 적어 두고 정해진 방식으로 답한다 ──
MICMOCK = r"""(function(){
  window.__gumCalls = [];
  window.__mrOpts = [];
  window.__mrStreams = [];
  window.__mode = 'ok';          // ok | over(exact만 거절) | over2(상세 전부 거절) | denied
  window.__blobBytes = 12000;
  const md = navigator.mediaDevices || (navigator.mediaDevices = {});
  const fakeStream = () => ({ _fake: true, getTracks: () => [{ stop(){}, kind:'audio' }],
                              getAudioTracks: () => [{ stop(){}, kind:'audio' }] });
  md.getUserMedia = function(c){
    window.__gumCalls.push(JSON.parse(JSON.stringify(c)));
    const a = c && c.audio;
    const detailed = !!(a && typeof a === 'object');
    const exactObj = !!(detailed && a.echoCancellation && typeof a.echoCancellation === 'object');
    if (window.__mode === 'denied'){
      const e = new Error('denied'); e.name = 'NotAllowedError'; return Promise.reject(e);
    }
    if (window.__mode === 'over' && exactObj){
      const e = new Error('over'); e.name = 'OverconstrainedError'; return Promise.reject(e);
    }
    if (window.__mode === 'over2' && detailed){
      const e = new Error('over2'); e.name = 'OverconstrainedError'; return Promise.reject(e);
    }
    return Promise.resolve(fakeStream());
  };
  function FakeMR(stream, opts){
    window.__mrOpts.push(opts ? JSON.parse(JSON.stringify(opts)) : null);
    window.__mrStreams.push(stream && stream._fake ? 'fake-stream' : 'other');
    this.stream = stream; this.state = 'inactive';
    this.mimeType = (opts && opts.mimeType) || 'audio/webm';
    this.ondataavailable = null; this.onstop = null;
  }
  FakeMR.prototype.start = function(){ this.state = 'recording'; };
  FakeMR.prototype.stop = function(){
    this.state = 'inactive';
    const bytes = new Uint8Array(window.__blobBytes);
    try { if (this.ondataavailable) this.ondataavailable({ data: new Blob([bytes], { type: this.mimeType }) }); } catch(e){}
    try { if (this.onstop) this.onstop(); } catch(e){}
  };
  FakeMR.isTypeSupported = function(){ return true; };
  window.MediaRecorder = FakeMR;
})()"""

# ── 실제 레코더를 감싸 넘어온 제약/옵션만 적는다 (가짜 마이크 시험용) ──
REALWRAP = r"""(function(){
  window.__gumCalls = [];
  window.__mrOpts = [];
  window.__mrStreamSettings = [];
  window.__lastStream = null;
  const md = navigator.mediaDevices;
  const g = md.getUserMedia.bind(md);
  md.getUserMedia = function(c){
    window.__gumCalls.push(JSON.parse(JSON.stringify(c)));
    return g(c).then(s => { window.__lastStream = s; return s; });
  };
  const R = window.MediaRecorder;
  function W(s, o){
    window.__mrOpts.push(o ? JSON.parse(JSON.stringify(o)) : null);
    try { const t = s && s.getAudioTracks && s.getAudioTracks()[0]; window.__mrStreamSettings.push(t ? t.getSettings() : null); }
    catch(e){ window.__mrStreamSettings.push({ error: String(e) }); }
    return new R(s, o);
  }
  W.prototype = R.prototype;
  W.isTypeSupported = R.isTypeSupported.bind(R);
  window.MediaRecorder = W;
})()"""

CARD = """(i) => {
  const c = document.querySelector('#roster .card[data-i="' + i + '"]');
  if (!c) return null;
  const q = s => c.querySelector(s);
  const tx = e => e ? e.textContent.trim() : '';
  const recBtn = q('.rec-btn');
  return {
    hasRecBtn: !!recBtn, recShown: !!(recBtn && !recBtn.hidden && !recBtn.offsetParent === false),
    recording: !!(recBtn && recBtn.classList.contains('recording')),
    recLabel: tx(recBtn && recBtn.querySelector('span')),
    msg: tx(q('.msg')), msgHidden: q('.msg') ? q('.msg').hidden : true,
    hasShown: q('.has') ? !q('.has').hidden : false,
    size: tx(q('.size')), dur: tx(q('.dur')), when: tx(q('.when')),
  };
}"""

res = []
def chk(name, cond, detail=''):
    res.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


def card(pg, i):
    return pg.evaluate(CARD, i)


def open_teacher(pg, br):
    pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
    pg.wait_for_timeout(1800)


def wait_card(pg, i, timeout=15000):
    pg.wait_for_selector('#roster .card[data-i="%d"] .rec-btn' % i, state='visible', timeout=timeout)


def rec_start(pg, i):
    pg.click('#roster .card[data-i="%d"] .rec-btn' % i)
    pg.wait_for_function(
        "i => { const c=document.querySelector('#roster .card[data-i=\"'+i+'\"]');"
        " const b=c && c.querySelector('.rec-btn'); return !!(b && b.classList.contains('recording')); }",
        arg=i, timeout=8000)


def rec_stop(pg, i):
    pg.click('#roster .card[data-i="%d"] .rec-btn' % i)
    pg.wait_for_function(
        "i => { const c=document.querySelector('#roster .card[data-i=\"'+i+'\"]');"
        " const b=c && c.querySelector('.rec-btn'); return !!(b && !b.classList.contains('recording')); }",
        arg=i, timeout=8000)
    pg.wait_for_timeout(600)


def audio_rows(kv, i):
    return {key: v for key, v in kv.rows.items() if (':audio:%d' % i) in key or (':ameta:%d' % i) in key}


def is_off(v):
    return v is False or (isinstance(v, dict) and v.get('exact') is False)


# ── 시험용 입력 소리: 배경 잡음 → 440Hz 복합음(1.2초) → 방 울림처럼 지수 감쇠하는 꼬리(0.8초) → 배경 잡음 ──
def make_dry_input(path):
    import numpy as np
    sr = 48000; dur = 6.0; n = int(sr * dur); t = np.arange(n) / sr
    x = np.zeros(n)
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, n); noise *= 10 ** (-62 / 20) / np.std(noise)
    x += noise
    a = int(1.5 * sr); b = int(2.7 * sr); tt = t[a:b] - t[a]
    sig = 0.5 * np.sin(2 * np.pi * 440 * tt) + 0.25 * np.sin(2 * np.pi * 880 * tt) + 0.12 * np.sin(2 * np.pi * 1320 * tt)
    sig = sig / np.max(np.abs(sig)) * 0.28
    x[a:b] += sig
    c = int(3.5 * sr); tt2 = t[b:c] - t[b]
    env = 10 ** (-15 / 20) * np.exp(-tt2 / 0.11)
    tail = 0.5 * np.sin(2 * np.pi * 440 * tt2) + 0.25 * np.sin(2 * np.pi * 880 * tt2) + 0.12 * np.sin(2 * np.pi * 1320 * tt2)
    x[b:c] += tail * env * 0.28 / np.max(np.abs(sig))
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes()); w.close()


with sync_playwright() as p:
    br = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])

    # ═══ A. 목 마이크·목 레코더 — 제약·옵션·대체 경로·용량 한도·재생 제어 ═══
    kv = MockKV(dict(SEED))
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(MICMOCK)
    kv.install(pg)
    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    open_teacher(pg, br)
    wait_card(pg, 0)

    import re as _re
    _src = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    _mb = _re.search(r'var MAX_BYTES = ([^;]+);', _src)
    _lb = _re.search(r"var MAX_LABEL = '([^']+)';", _src)
    chk('상수 MAX_BYTES = 1024*1024', bool(_mb) and _mb.group(1).strip().replace(' ', '') == '1024*1024', _mb.group(1) if _mb else None)
    chk('상수 MAX_LABEL = 1MB', bool(_lb) and _lb.group(1) == '1MB', _lb.group(1) if _lb else None)
    chk('소스에 마른 소리 처리(고역통과·익스팬더·AudioWorklet) 있음',
        'rec-dry' in _src and "hp.type = 'highpass'" in _src and 'DRY_EXPAND' in _src)

    # 1) 정상 경로 — 제약·옵션 확인. 그 전에 6번 카드 녹음을 재생해 둔다 (스피커 소리 차단 시험)
    pg.click('#roster .card[data-i="6"] .play')
    pg.wait_for_timeout(400)
    playing_before = pg.evaluate("() => { const p=document.getElementById('player'); return !p.paused; }")
    rec_start(pg, 0)
    c0 = card(pg, 0)
    chk('녹음 시작(정상 경로) · 버튼이 녹음 중', c0['recording'], c0['recLabel'])
    paused_after = pg.evaluate("() => document.getElementById('player').paused")
    chk('재생 중이던 녹음이 녹음 시작과 함께 멈춤', playing_before and paused_after, (playing_before, paused_after))
    gum = pg.evaluate("() => window.__gumCalls")
    chk('getUserMedia 에 상세 오디오 제약을 넘김', len(gum) >= 1 and isinstance(gum[0].get('audio'), dict), json.dumps(gum[:1], ensure_ascii=False))
    aud = (gum[0].get('audio') if gum else {}) or {}
    chk('echoCancellation {exact:false}', aud.get('echoCancellation') == {'exact': False}, aud.get('echoCancellation'))
    chk('noiseSuppression {exact:false}', aud.get('noiseSuppression') == {'exact': False}, aud.get('noiseSuppression'))
    chk('autoGainControl {exact:false}', aud.get('autoGainControl') == {'exact': False}, aud.get('autoGainControl'))
    chk('channelCount ideal 1', aud.get('channelCount') == {'ideal': 1}, aud.get('channelCount'))
    chk('sampleRate ideal 48000', aud.get('sampleRate') == {'ideal': 48000}, aud.get('sampleRate'))

    # 녹음 중에는 재생 버튼이 막힌다 (6번 카드 재생 단추)
    pg.click('#roster .card[data-i="6"] .play')
    pg.wait_for_timeout(300)
    c6_busy = card(pg, 6)
    chk('녹음 중 재생 막힘 안내', '녹음 중에는 재생할 수 없어요' in c6_busy['msg'], c6_busy['msg'])

    rec_stop(pg, 0)
    opts = pg.evaluate("() => window.__mrOpts")
    streams = pg.evaluate("() => window.__mrStreams")
    chk('MediaRecorder audioBitsPerSecond = 96000', bool(opts) and opts[0].get('audioBitsPerSecond') == 96000, opts[:1])
    chk('목 마이크에서는 마른 소리 처리를 못 하면 원음 스트림으로 물러남', streams and streams[0] == 'fake-stream', streams[:2])
    c0 = card(pg, 0)
    rows0 = audio_rows(kv, 0)
    chk('녹음 저장됨(주간 키)', len([r for r in rows0 if ':audio:' in r]) == 1, list(rows0.keys()))
    chk('저장 안내 문구', '저장했어요' in c0['msg'], c0['msg'])
    chk('12,000B 녹음 크기 표시', c0['size'] == '12KB', c0['size'])
    chk('용량 제한에 걸리지 않음', '너무' not in c0['msg'], c0['msg'])

    # 2) 900KB — 500KB 옛 한도라면 막혔을 크기
    pg.evaluate("() => { window.__blobBytes = 900 * 1024; }")
    rec_start(pg, 1)
    rec_stop(pg, 1)
    c1 = card(pg, 1)
    rows1 = audio_rows(kv, 1)
    chk('900KB 녹음 저장됨(500KB 한도 상향 확인)', len([r for r in rows1 if ':audio:' in r]) == 1, list(rows1.keys()))
    chk('900KB 저장 안내(막힘 아님)', '저장했어요' in c1['msg'], c1['msg'])
    chk('900KB 크기 표시', 'KB' in c1['size'], c1['size'])

    # 3) 1.1MB — 새 한도에서도 막힌다
    pg.evaluate("() => { window.__blobBytes = 1126400; }")
    rec_start(pg, 2)
    rec_stop(pg, 2)
    c2 = card(pg, 2)
    rows2 = audio_rows(kv, 2)
    chk('1.1MB 녹음은 저장 안 됨', len([r for r in rows2 if ':audio:' in r]) == 0, list(rows2.keys()))
    chk('1.1MB 안내에 1MB 표기', '1MB' in c2['msg'] and '너무' in c2['msg'], c2['msg'])

    # 4) exact 제약만 거절 → plain false 로 한 번 더
    pg.evaluate("() => { window.__mode = 'over'; window.__gumCalls = []; window.__mrOpts = []; window.__blobBytes = 12000; }")
    rec_start(pg, 3)
    gum2 = pg.evaluate("() => window.__gumCalls")
    chk('exact 제약 거절 시 두 번 시도', len(gum2) == 2, len(gum2))
    a2 = (gum2[1].get('audio') if len(gum2) > 1 else {}) or {}
    chk('두 번째는 plain false 제약', len(gum2) > 1 and is_off(a2.get('echoCancellation')) and is_off(a2.get('noiseSuppression')) and is_off(a2.get('autoGainControl')), gum2[1:])
    chk('대체 경로로도 녹음 시작', card(pg, 3)['recording'], card(pg, 3)['recLabel'])
    rec_stop(pg, 3)
    chk('대체 경로 녹음 저장', len([r for r in audio_rows(kv, 3) if ':audio:' in r]) == 1, list(audio_rows(kv, 3).keys()))

    # 4-b) 상세 제약 전부 거절 → { audio: true }
    pg.evaluate("() => { window.__mode = 'over2'; window.__gumCalls = []; window.__blobBytes = 12000; }")
    rec_start(pg, 7)
    gum2b = pg.evaluate("() => window.__gumCalls")
    chk('상세 제약 전부 거절 시 세 번 시도', len(gum2b) == 3, len(gum2b))
    chk('마지막은 { audio: true }', len(gum2b) == 3 and gum2b[2] == {'audio': True}, gum2b[2:])
    rec_stop(pg, 7)

    # 5) 권한 거부 → 다시 시도하지 않고 파일 고르기 안내
    pg.evaluate("() => { window.__mode = 'denied'; window.__gumCalls = []; }")
    pg.click('#roster .card[data-i="4"] .rec-btn')
    pg.wait_for_timeout(900)
    gum3 = pg.evaluate("() => window.__gumCalls")
    c4 = card(pg, 4)
    chk('권한 거부 시 한 번만 요청(불필요한 재요청 없음)', len(gum3) == 1, len(gum3))
    chk('권한 거부 안내', '마이크를 쓸 수 없어' in c4['msg'], c4['msg'])
    chk('권한 거부 시 저장 안 됨', len([r for r in audio_rows(kv, 4) if ':audio:' in r]) == 0, list(audio_rows(kv, 4).keys()))

    # 6) 파일 올리기 용량 한도 — 900KB 통과 · 1.2MB 차단
    big = os.path.join(BASE, 'build', 'tmp', 'rec-900k.mp3')
    with open(big, 'wb') as f:
        f.write(b'\x1aE\xdf\xa3' + b'\x00' * (900 * 1024 - 4))
    huge = os.path.join(BASE, 'build', 'tmp', 'rec-1200k.mp3')
    with open(huge, 'wb') as f:
        f.write(b'\x1aE\xdf\xa3' + b'\x00' * (1200 * 1024 - 4))
    pg.evaluate("() => { window.__mode = 'denied'; }")
    pg.click('#roster .card[data-i="5"] .rec-btn')   # → 파일 고르기 창(pickFor=5)
    pg.wait_for_timeout(700)
    pg.set_input_files('#filePick', big)
    pg.wait_for_timeout(1500)
    c5 = card(pg, 5)
    chk('파일 900KB 올리기 통과', len([r for r in audio_rows(kv, 5) if ':audio:' in r]) == 1, (c5['msg'], list(audio_rows(kv, 5).keys())))
    pg.click('#roster .card[data-i="4"] .rec-btn')   # → 파일 고르기 창(pickFor=4)
    pg.wait_for_timeout(700)
    pg.set_input_files('#filePick', huge)
    pg.wait_for_timeout(1200)
    c4b = card(pg, 4)
    chk('파일 1.2MB 차단 + 1MB 안내', '1MB' in c4b['msg'] and '너무' in c4b['msg'], c4b['msg'])
    chk('파일 1.2MB 저장 안 됨', len([r for r in audio_rows(kv, 4) if ':audio:' in r]) == 0)

    pg.screenshot(path=os.path.join(SHOTS, 'rec-mock-390.png'), full_page=False)
    chk('JS 오류 없음(목 구간)', not errs, errs[:3])
    ctx.close()

    # ═══ B. 실제 크로미움 가짜 마이크 — 마른 소리 처리(Web Audio)·비트레이트 실측 ═══
    br2 = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    kv2 = MockKV(dict(SEED))
    ctx2 = br2.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul',
                           permissions=['microphone'])
    pg2 = ctx2.new_page()
    errs2 = []
    pg2.on('pageerror', lambda e: errs2.append(str(e)))
    pg2.add_init_script(REALWRAP)
    kv2.install(pg2)
    pg2.goto(URL, wait_until='load')
    pg2.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    open_teacher(pg2, br2)
    wait_card(pg2, 0)
    t0 = time.time()
    rec_start(pg2, 0)
    chk('실제 마이크(가짜 장치) 녹음 시작', card(pg2, 0)['recording'], card(pg2, 0)['recLabel'])
    pg2.wait_for_timeout(4000)
    t1 = time.time()
    rec_stop(pg2, 0)
    gumR = pg2.evaluate("() => window.__gumCalls")
    optsR = pg2.evaluate("() => window.__mrOpts")
    mrs = pg2.evaluate("() => window.__mrStreamSettings")
    settings = pg2.evaluate("() => { try { const s=window.__lastStream; const t=s && s.getAudioTracks()[0]; return t ? t.getSettings() : null; } catch(e){ return String(e); } }")
    audR = (gumR[0].get('audio') if gumR else {}) or {}
    chk('실제 getUserMedia 제약도 가공 끔(exact:false)', is_off(audR.get('echoCancellation')) and is_off(audR.get('noiseSuppression')) and is_off(audR.get('autoGainControl')), json.dumps(gumR[:1], ensure_ascii=False))
    chk('실제 MediaRecorder 96000', bool(optsR) and optsR[0].get('audioBitsPerSecond') == 96000, optsR[:1])
    ms0 = mrs[0] if mrs else {}
    chk('레코더에 들어간 소리는 Web Audio 처리 스트림(모노 48000Hz)',
        bool(ms0) and str(ms0.get('deviceId', '')).startswith('WebAudio-') and ms0.get('channelCount') == 1 and ms0.get('sampleRate') == 48000,
        ms0)
    rowsR = {key: v for key, v in kv2.rows.items() if ':ameta:0' in key}
    size = None
    if rowsR:
        raw = list(rowsR.values())[0]
        if isinstance(raw, dict): raw = raw.get('value')
        try: size = json.loads(raw).get('size')
        except Exception as e: print('   [ameta parse error]', e)
    dur = max(t1 - t0, 0.5)
    kbps = (size * 8 / 1000.0 / dur) if size else 0
    chk('실제 녹음 저장됨', bool(size), (size, dur))
    chk('실측 비트레이트 96kbps 근처(65~135)', 65 <= kbps <= 135, '%.0f kbps (%.1f초, %s bytes)' % (kbps, dur, size))
    chk('옛 32kbps 아님', kbps > 45, '%.0f kbps' % kbps)
    chk('녹음 트랙 설정(참고)', True, json.dumps(settings, ensure_ascii=False))
    cR = card(pg2, 0)
    chk('실제 녹음 저장 안내', '저장했어요' in cR['msg'], cR['msg'])

    # 45초 한도(REC_MAX_MS)를 끝까지 채운 녹음 — 1MB 가 필요한 이유(약 540KB)
    if os.environ.get('SLOW') == '1':
        import datetime
        week_start = (datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday())).isoformat()
        ts = time.time()
        rec_start(pg2, 1)
        pg2.wait_for_timeout(47000)          # 45초 자동 정지
        pg2.wait_for_selector('#roster .card[data-i="1"] .rec-btn.recording', state='detached', timeout=15000)
        pg2.wait_for_timeout(2500)
        te = time.time()
        rowL = kv2.rows.get(k('c:A:ameta:1:%s' % week_start))
        rawL = rowL.get('value') if isinstance(rowL, dict) else rowL
        sizeL = json.loads(rawL).get('size') if rawL else None
        durL = te - ts
        kbpsL = (sizeL * 8 / 1000.0 / durL) if sizeL else 0
        chk('45초 녹음이 1MB 안에 들어옴', bool(sizeL) and sizeL < 1024 * 1024,
            '%s B (%.0f KB) · %.0f kbps · %.1f초' % (sizeL, (sizeL or 0) / 1024, kbpsL, durL))
        chk('45초 녹음은 옛 500KB 한도라면 막혔을 크기', bool(sizeL) and sizeL > 500 * 1024,
            '%s B' % sizeL)
        chk('45초 녹음 비트레이트도 96kbps 근처', 65 <= kbpsL <= 135, '%.0f kbps' % kbpsL)
    pg2.screenshot(path=os.path.join(SHOTS, 'rec-real-390.png'))
    chk('JS 오류 없음(실제 구간)', not errs2, errs2[:3])
    ctx2.close()
    br2.close()

    # ═══ C. 방 울림(리버브) 꼬리 제거 실측 — 꼬리 달린 입력 소리를 가짜 마이크로 넣어 녹음 ═══
    dry_in = os.path.join(TMP, 'dry-test-input.wav')
    make_dry_input(dry_in)
    br3 = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
                                  '--use-file-for-fake-audio-capture=' + dry_in])
    kv3 = MockKV(dict(SEED))
    ctx3 = br3.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul',
                           permissions=['microphone'])
    pg3 = ctx3.new_page()
    errs3 = []
    pg3.on('pageerror', lambda e: errs3.append(str(e)))
    pg3.add_init_script(REALWRAP)
    kv3.install(pg3)
    pg3.goto(URL, wait_until='load')
    pg3.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    open_teacher(pg3, br3)
    wait_card(pg3, 0)
    rec_start(pg3, 0)
    pg3.wait_for_timeout(5900)
    rec_stop(pg3, 0)
    rows3 = {key: v for key, v in kv3.rows.items() if ':audio:0' in key}
    chk('울림 시험 녹음 저장됨', len(rows3) == 1, list(rows3.keys()))
    if rows3:
        rawv = list(rows3.values())[0]
        if isinstance(rawv, dict): rawv = rawv.get('value')
        mime, b64s = rawv.split(',', 1)
        rec_webm = os.path.join(TMP, 'dry-test-out.webm')
        rec_wav = os.path.join(TMP, 'dry-test-out.wav')
        open(rec_webm, 'wb').write(__import__('base64').b64decode(b64s))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', rec_webm, '-ar', '48000', '-ac', '1', rec_wav], check=True)
        pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,bit_rate:stream=channels,sample_rate',
                             '-of', 'json', rec_webm], capture_output=True, text=True)
        info = json.loads(pr.stdout)
        st0 = (info.get('streams') or [{}])[0]
        chk('울림 시험 녹음은 모노 48000Hz', st0.get('channels') == 1 and st0.get('sample_rate') == '48000', st0)
        import numpy as np
        w = wave.open(rec_wav); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        def env_db(seg):
            return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        # 입력과 녹음의 음(440Hz) 시작 찾기: 50ms 창 RMS 가 -22dB 넘는 첫 지점
        hop = int(sr * 0.05)
        e = np.array([env_db(x[i:i + hop]) for i in range(0, len(x) - hop, hop)])
        onset = next((i for i, v in enumerate(e) if v > -22), None)
        if onset is None:
            chk('시험 입력 소리(음) 감지', False, 'no onset · max %.1f dB' % e.max())
        else:
            tone = float(np.median(e[onset + 2:onset + 20]))          # 음 지속 구간(1초) 기준 레벨
            # 입력 파일: 음은 1.5~2.7초(1.2초), 꼬리는 그 뒤 0.8초 동안 -15dB→-78dB 로 감쇠
            #   음 끝 +0.25초: 입력 -23dB, +0.35초 -33dB, +0.45초 -41dB, +0.55초 -49dB, +0.65초 -56dB
            #   배경 잡음: 입력 -63dB
            end = onset + int(1.2 / 0.05)                              # 50ms 창 단위
            def rel(idx): return round(e[idx] - tone, 1) if 0 <= idx < len(e) else None
            tail_045 = rel(end + 9)     # 음 끝 +0.45초 (입력 약 -41dB)
            tail_055 = rel(end + 11)    # 음 끝 +0.55초 (입력 약 -49dB)
            tail_065 = rel(end + 13)    # 음 끝 +0.65초 (입력 약 -56dB)
            gap = rel(end + 16)         # 음 끝 +0.80초 이후 배경 (입력 약 -63dB)
            chk('마른 소리: 음 자체는 그대로(기준 레벨 유지)', abs(tone) > 8, 'tone %.1f dBFS' % tone)
            chk('리버브 꼬리 +0.45초에서 이미 -45dB 아래', tail_045 is not None and tail_045 <= -45, tail_045)
            chk('리버브 꼬리 +0.55초에서 -60dB 아래', tail_055 is not None and tail_055 <= -60, tail_055)
            chk('리버브 꼬리 +0.65초에서 -70dB 아래', tail_065 is not None and tail_065 <= -70, tail_065)
            chk('배경 잡음도 기준보다 -70dB 아래로 가라앉음', gap is not None and gap <= -70, gap)
            print('   [울림 실측] tone %.1f dBFS · onset %.2fs · tail+0.45s %s dB · +0.55s %s dB · +0.65s %s dB · gap %s dB'
                  % (tone, onset * 0.05, tail_045, tail_055, tail_065, gap))
        chk('JS 오류 없음(울림 구간)', not errs3, errs3[:3])
    ctx3.close(); br3.close()
    br.close()

srv.shutdown()

bad = [r for r in res if not r[1]]
print('\n=== %d/%d 통과 ===' % (len(res) - len(bad), len(res)))
if bad:
    print('실패:')
    for n, _, d in bad:
        print(' -', n, '|', d)
sys.exit(1 if bad else 0)
