#!/usr/bin/env python3
"""시범 연주 구도 검수 (목 Supabase 전용 · 운영 kv_store 읽지도 쓰지도 않음).

- 210×460(목사님 삼성 브라우저 확대 상태 재현) · 280×620 · 320×640 · 360×740 · 390×844
- 글자 1.0배 / 1.45배
- 영상이 올라간 상태(선생님 화면)에서
  · 「🎬 영상 올리기」·「📎 PDF/사진 올리기」가 한 줄에 들어가는지
  · 시범 연주 카드 높이·제목 줄 수(세로로 잘게 꺾이지 않는지)
  · 영상 플레이어와 「제목」/「영상」 단추가 한 화면에 들어오는지
를 재고 스크린샷을 남긴다.

    LD_LIBRARY_PATH=/workspace/.chromium-libs/root/usr/lib/x86_64-linux-gnu python3 shots-demo-fit.py
    REPO=baek-practice-web python3 shots-demo-fit.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

REPO = os.environ.get('REPO', '')
BASE = os.path.abspath(os.path.join('/workspace/work', REPO)) if REPO else os.path.dirname(os.path.abspath(__file__))
NS = 'baek:' if 'baek' in os.path.basename(BASE) else ''
TPIN = '0389' if NS else '2561'
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-demo')
os.makedirs(SHOTS, exist_ok=True)

k = lambda s: NS + s
SEED = {
    k('c:A:stu:0:name'): '김하늘', k('c:A:stu:0:phone'): '01011112222',
    k('c:A:stu:1:name'): '박서준', k('c:A:stu:1:phone'): '01033334444',
    k('c:A:demo:videoUrl'): 'https://example.com/demo.mp4',
    k('c:A:demo:videoTitle'): '압축된 동영상',
    k('c:A:demo:files'): json.dumps([{'url': 'https://example.com/a.pdf', 'name': '12월 코드 전환 악보.pdf',
                                      'kind': 'pdf', 'size': 120000, 'at': 1}]),
    k('c:A:demo:desc'): '이번 주는 코드 전환 50번, 하루 20분씩 연습해 오세요.',
}

BUMP = r"""(fac) => {
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const fs = parseFloat(cs.fontSize);
    if (!fs || fs <= 0) continue;
    const hasText = Array.from(e.childNodes).some(c => c.nodeType === 3 && c.textContent.trim());
    const hasValue = e.tagName === 'INPUT' || e.tagName === 'TEXTAREA' || e.tagName === 'SELECT';
    if (!hasText && !hasValue) continue;
    e.style.fontSize = (fs * fac).toFixed(2) + 'px';
  }
}"""

MEASURE = r"""() => {
  const q = s => document.querySelector(s);
  const rect = e => e ? e.getBoundingClientRect() : null;
  const lines = e => {
    if (!e) return null;
    const r = e.getBoundingClientRect();
    const lh = parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.3;
    return Math.round(r.height / lh);
  };
  const d = q('.demo'), card = q('.demo-play'), stage = q('.demo-stage');
  const main = q('.demo-play .dp-main'), sub = q('.demo-play .dp-sub');
  const badge = q('.demo-play .demo-badge');
  const tools = Array.from(document.querySelectorAll('.demo-tools .demo-ext'));
  const chipLines = tools.map(b => {
    const cs = getComputedStyle(b);
    const lh = parseFloat(cs.lineHeight) || 14;
    const rg = document.createRange();
    rg.selectNodeContents(b);
    const rh = rg.getBoundingClientRect().height;
    return {lines: Math.max(1, Math.round(rh / lh)), clip: b.scrollWidth > b.clientWidth + 1,
            h: Math.round(rh), w: Math.round(b.getBoundingClientRect().width),
            deco: cs.textDecorationLine, txt: b.textContent.trim()};
  });
  const vbtns = Array.from(document.querySelectorAll('.demo-vtools .vt-btn'));
  const overflow = [];
  document.querySelectorAll('.demo *').forEach(e => {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = e.getBoundingClientRect();
    if (r.width && (r.right > innerWidth + 1 || r.left < -1))
      overflow.push((e.className || e.tagName) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
    if (e.scrollWidth > e.clientWidth + 1 && cs.overflowX !== 'visible')
      overflow.push('clip:' + (e.className || e.tagName));
  });
  return {
    vw: innerWidth, vh: innerHeight,
    demo: d ? [Math.round(rect(d).width), Math.round(rect(d).height)] : null,
    demoTop: d ? Math.round(rect(d).top) : null,
    demoBottom: d ? Math.round(rect(d).bottom) : null,
    card: card ? [Math.round(rect(card).width), Math.round(rect(card).height)] : null,
    mainLines: lines(main), subLines: lines(sub), badgeLines: lines(badge),
    mainW: main ? Math.round(rect(main).width) : null,
    stage: stage ? [Math.round(rect(stage).width), Math.round(rect(stage).height)] : null,
    toolRows: tools.length ? Array.from(new Set(tools.map(b => Math.round(rect(b).top)))).length : 0,
    chipLines: chipLines,
    toolH: tools.length ? tools.map(b => Math.round(rect(b).height)) : [],
    toolText: tools.map(b => b.textContent.trim()),
    vbtnBottom: vbtns.length ? Math.round(Math.max(...vbtns.map(b => rect(b).bottom))) : null,
    vbtnTop: vbtns.length ? Math.round(Math.min(...vbtns.map(b => rect(b).top))) : null,
    overflow: overflow.slice(0, 8),
    docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

CASES = [(210, 460, 1.0), (280, 620, 1.0), (320, 640, 1.0), (320, 640, 1.45),
         (360, 740, 1.0), (360, 740, 1.45), (390, 844, 1.0), (390, 844, 1.45)]

res = []
def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (vw, vh, fac) in CASES:
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2,
                             locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        kv = MockKV(dict(SEED))
        kv.install(pg)
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(300)
        pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(1200)
        # 글자 확대는 화면을 그린 뒤에 적용(다시 그려도 유지되도록 두 번)
        if fac != 1.0:
            pg.evaluate(BUMP, fac); pg.wait_for_timeout(200)
        tag = '%dx%d·%s' % (vw, vh, fac)
        # ⓪ 올린 영상이 있으면 처음부터 플레이어가 펼쳐진다(자동 재생은 안 함)
        v0 = pg.evaluate("""() => {
          const card = document.querySelector('.demo-play'), vd = document.querySelector('.demo-stage video');
          return {open: card ? card.getAttribute('aria-expanded') : null,
                  stage: !!document.querySelector('.demo-stage'),
                  playing: vd ? !vd.paused : null};
        }""")
        chk('%s · 올린 영상은 처음부터 펼쳐 보임(자동 재생 안 함)' % tag,
            v0['open'] == 'true' and v0['stage'] and v0['playing'] is False, v0)
        # ① 카드 닫힌 상태 — 한 번 눌러 접는다
        pg.click('.demo-play'); pg.wait_for_timeout(600)
        if fac != 1.0:
            pg.evaluate(BUMP, fac); pg.wait_for_timeout(150)
        m = pg.evaluate(MEASURE)
        chk('%s · 도구 단추 이름 한 줄·밑줄 없음' % tag,
            all(c['lines'] <= 1 and not c['clip'] and c['deco'] == 'none' for c in m['chipLines']), m['chipLines'])
        chk('%s · 카드 높이 ≤ 64px' % tag, m['card'] and m['card'][1] <= 64, m['card'])
        chk('%s · 제목 1~2줄' % tag, m['mainLines'] and m['mainLines'] <= 2, (m['mainLines'], m['mainW']))
        chk('%s · 부제 1~2줄' % tag, m['subLines'] and m['subLines'] <= 2, m['subLines'])
        chk('%s · 넘침 없음' % tag, not m['overflow'] and m['docX'] <= 0, (m['overflow'], m['docX']))
        print('   ', tag, json.dumps(m, ensure_ascii=False))
        el = pg.query_selector('.demo')
        el.screenshot(path=os.path.join(SHOTS, 'fit-%s-closed.png' % tag.replace('·', 'x')))
        # ② 영상 펼친 상태 — 플레이어 + 제목/영상 단추가 한 화면에
        pg.click('.demo-play'); pg.wait_for_timeout(700)
        if fac != 1.0:
            pg.wait_for_timeout(50)
        m2 = pg.evaluate(MEASURE)
        chk('%s · 펼침: 제목/영상 단추가 화면 안' % tag,
            m2['vbtnBottom'] is not None and m2['vbtnBottom'] <= vh, (m2['vbtnTop'], m2['vbtnBottom'], vh))
        chk('%s · 펼침: 넘침 없음' % tag, not m2['overflow'] and m2['docX'] <= 0, m2['overflow'])
        chk('%s · 펼침: 카드 높이 ≤ 64px' % tag, m2['card'] and m2['card'][1] <= 64, m2['card'])
        print('   ', tag, 'open', json.dumps(m2, ensure_ascii=False))
        pg.screenshot(path=os.path.join(SHOTS, 'fit-%s-open.png' % tag.replace('·', 'x')))
        pg.query_selector('.demo').screenshot(path=os.path.join(SHOTS, 'fit-%s-open-el.png' % tag.replace('·', 'x')))
        chk('%s · 자바스크립트 오류 없음' % tag, not errs, errs[:2])
        ctx.close()
    br.close()

bad = [r for r in res if not r[1]]
print('\n=== %d/%d PASS ===' % (len(res) - len(bad), len(res)))
for n, c, d in bad:
    print('FAIL', n, '|', d)
sys.exit(1 if bad else 0)
