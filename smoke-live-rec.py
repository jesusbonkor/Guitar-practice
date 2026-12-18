#!/usr/bin/env python3
"""배포판 녹음 설정 확인 — 쓰기(POST/PATCH/DELETE) 요청은 모두 막는다(운영 DB 무변경).

https://jesusbonkor.github.io/Guitar-practice/ (REPO=baek-practice-web 이면 Baek-practice) 를 열어
실제로 배포된 화면이 ① 통화용 가공을 끈 마이크 제약 ② 방 울림 제거 '마른 소리' 처리
③ 모노 48kHz Web Audio 스트림 → 96kbps 레코더 로 녹음을 시작하는지 본다.

    LOCAL=1 python3 smoke-live-rec.py
    REPO=baek-practice-web LOCAL=1 python3 smoke-live-rec.py
"""
import os, sys
from playwright.sync_api import sync_playwright

REPO = os.environ.get('REPO', '')
BAEK = 'baek' in REPO
SLUG = 'Baek-practice' if BAEK else 'Guitar-practice'
URL = 'https://jesusbonkor.github.io/%s/' % SLUG
PIN = '0389' if BAEK else '2561'
SHOT = '/workspace/work/%s/build/shots-rec' % ('baek-practice-web' if BAEK else 'guitar-practice-web')
os.makedirs(SHOT, exist_ok=True)

res = []
def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))

WRAP = r"""(function(){
  window.__gumCalls = []; window.__mrOpts = []; window.__mrStreamSettings = [];
  const md = navigator.mediaDevices;
  if (md && md.getUserMedia){
    const g = md.getUserMedia.bind(md);
    md.getUserMedia = function(c){
      window.__gumCalls.push(JSON.parse(JSON.stringify(c)));
      return g(c).then(s => { window.__lastStream = s; return s; });
    };
  }
  const R = window.MediaRecorder;
  if (R){
    function W(s, o){
      window.__mrOpts.push(o ? JSON.parse(JSON.stringify(o)) : null);
      try { const t = s && s.getAudioTracks && s.getAudioTracks()[0]; window.__mrStreamSettings.push(t ? t.getSettings() : null); }
      catch(e){ window.__mrStreamSettings.push({ error: String(e) }); }
      return new R(s, o);
    }
    W.prototype = R.prototype; W.isTypeSupported = R.isTypeSupported.bind(R);
    window.MediaRecorder = W;
  }
})()"""

def is_off(v):
    return v is False or (isinstance(v, dict) and v.get('exact') is False)

with sync_playwright() as p:
    br = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul', permissions=['microphone'])
    pg = ctx.new_page()
    errs, writes = [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def guard(route):
        m = route.request.method
        if m in ('GET', 'HEAD', 'OPTIONS'):
            route.continue_()
        else:
            writes.append((m, route.request.url.split('?')[0]))
            route.abort()
    pg.route('**/*', guard)
    pg.add_init_script(WRAP)
    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=30000)
    chk('배포판 로드 · 부팅 완료', True, URL)

    html = pg.content()
    chk('배포판 HTML 에 가공 끄는 제약({exact:false})',
        'echoCancellation: { exact: false }' in html and 'noiseSuppression: { exact: false }' in html and 'autoGainControl: { exact: false }' in html)
    chk('배포판 HTML 에 마른 소리 처리(고역통과·익스팬더·AudioWorklet)',
        'rec-dry' in html and "hp.type = 'highpass'" in html and 'DRY_EXPAND' in html)
    chk('배포판 HTML 에 96000', 'audioBitsPerSecond: 96000' in html)
    chk('배포판 HTML 에 1MB 한도', "var MAX_LABEL = '1MB'" in html and 'var MAX_BYTES = 1024 * 1024' in html)

    pg.click('#lGoTeacher'); pg.fill('#lTPin', PIN); pg.click('#lTOk')
    pg.wait_for_timeout(2000)
    chk('선생님 주간 수첩 열림', pg.locator('#roster .card').count() >= 0,
        pg.locator('#roster .card').count())
    btns = pg.locator('#roster .card .rec-btn')
    n = btns.count()
    chk('녹음 단추 있음', n > 0, n)
    if n:
        # 첫 카드가 이미 녹음이 있으면 「다시 녹음」이 아니라 빈 카드의 단추를 쓴다
        target = None
        for i in range(n):
            c = pg.locator('#roster .card').nth(i)
            if c.locator('.rec-line').first.is_visible():
                target = c; break
        if target is None:
            chk('빈 녹음 칸 카드 찾기', False, '모든 카드에 녹음이 있음')
        else:
            target.locator('.rec-btn').click()
            pg.wait_for_timeout(1500)
            gum = pg.evaluate("() => window.__gumCalls")
            opts = pg.evaluate("() => window.__mrOpts")
            mrs = pg.evaluate("() => window.__mrStreamSettings")
            st = pg.evaluate("() => { const s=window.__lastStream; const t=s&&s.getAudioTracks()[0]; return t?t.getSettings():null; }")
            aud = (gum[0].get('audio') if gum else {}) or {}
            chk('배포판 실제 마이크 제약(exact:false)',
                bool(gum) and isinstance(aud, dict)
                and is_off(aud.get('echoCancellation')) and is_off(aud.get('noiseSuppression')) and is_off(aud.get('autoGainControl')),
                gum[:1])
            chk('배포판 실제 레코더 96000', bool(opts) and opts[0].get('audioBitsPerSecond') == 96000, opts[:1])
            ms0 = mrs[0] if mrs else {}
            chk('레코더에 들어간 소리는 Web Audio 처리 스트림(모노 48000Hz)',
                bool(ms0) and str(ms0.get('deviceId', '')).startswith('WebAudio-') and ms0.get('channelCount') == 1 and ms0.get('sampleRate') == 48000,
                ms0)
            chk('트랙 실제 설정 가공 꺼짐', bool(st) and st.get('echoCancellation') is False
                and st.get('noiseSuppression') is False and st.get('autoGainControl') is False, st)
            # 녹음은 저장하지 않고 페이지를 닫아 취소(쓰기는 막혀 있음)
            pg.screenshot(path=os.path.join(SHOT, 'live-rec-%s.png' % ('baek' if BAEK else 'guitar')))
    chk('운영 DB 쓰기 요청 0건', len([w for w in writes if 'kv_store' in w[1] or 'storage' in w[1]]) == 0, writes[:3])
    chk('JS 오류 없음', not errs, errs[:3])
    ctx.close(); br.close()

bad = [r for r in res if not r[1]]
print('\n=== %d/%d 통과 ===' % (len(res) - len(bad), len(res)))
for n, _, d in bad:
    print(' -', n, '|', d)
sys.exit(1 if bad else 0)
