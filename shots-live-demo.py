#!/usr/bin/env python3
"""배포판 시범 연주 화면 스크린샷 — 쓰기(POST/PATCH/DELETE)는 모두 차단하는 읽기 전용.

    SITE=https://jesusbonkor.github.io/Guitar-practice/ NAME=guitar TPIN=2561 python3 shots-live-demo.py
"""
import json, os, sys
from playwright.sync_api import sync_playwright

SITE = os.environ.get('SITE', 'https://jesusbonkor.github.io/Guitar-practice/')
TPIN = os.environ.get('TPIN', '2561')
NAME = os.environ.get('NAME', 'guitar')
BASE = os.path.abspath(os.path.join('/workspace/work', NAME + '-practice-web'))
SHOT = os.path.join(BASE, 'build', 'shots-demo')
os.makedirs(SHOT, exist_ok=True)

BUMP = r"""(fac) => {
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const fs = parseFloat(cs.fontSize);
    if (!fs || fs <= 0) continue;
    const hasText = Array.from(e.childNodes).some(c => c.nodeType === 3 && c.textContent.trim());
    if (!hasText) continue;
    e.style.fontSize = (fs * fac).toFixed(2) + 'px';
  }
}"""

res = []
def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (vw, vh, fac, openvid) in ((360, 740, 1.45, True), (360, 740, 1.45, False), (210, 460, 1.0, True)):
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2,
                             locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        errs, blocked, gets = [], [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        def guard(route):
            m = route.request.method
            if m in ('GET', 'HEAD', 'OPTIONS'):
                gets.append(route.request.url)
                route.continue_()
            else:
                blocked.append((m, route.request.url))
                route.abort()
        pg.route('**/rest/v1/**', guard)
        pg.route('**/storage/v1/**', guard)
        pg.goto(SITE, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=30000)
        pg.wait_for_timeout(600)
        tag = '%s %dx%d·%s' % (NAME, vw, vh, fac)
        # 선생님으로 들어간다 (앱 안에서만 도는 PIN 확인 — 서버 쓰기 없음)
        ok = False
        try:
            pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
            pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
            pg.wait_for_timeout(1600)
            ok = pg.is_visible('.demo-tools .demo-ext')
        except Exception as e:
            print('teacher login err', e)
        chk('%s 선생님 화면(도구 단추 보임)' % tag, ok, pg.evaluate("() => (document.querySelector('#demoEyebrow')||{}).textContent"))
        if fac != 1.0:
            pg.evaluate(BUMP, fac); pg.wait_for_timeout(250)
        if openvid:
            try:
                pg.click('.demo-play'); pg.wait_for_timeout(1200)
            except Exception as e:
                print('play err', e)
        pg.screenshot(path=os.path.join(SHOT, 'live-%dx%d-%s-%s.png' % (vw, vh, fac, 'open' if openvid else 'closed')))
        m = pg.evaluate("""() => {
          const q=s=>document.querySelector(s), r=e=>e?e.getBoundingClientRect():null;
          const lh=e=>e?Math.round(e.getBoundingClientRect().height/(parseFloat(getComputedStyle(e).lineHeight)||16)):null;
          const card=q('.demo-play'), main=q('.demo-play .dp-main'), sub=q('.demo-play .dp-sub');
          const chips=Array.from(document.querySelectorAll('.demo-tools .demo-ext'));
          const rg=document.createRange();
          const chip=chips.map(b=>{ rg.selectNodeContents(b); return {t:b.textContent.trim(),
            lines: Math.max(1, Math.round(rg.getBoundingClientRect().height/(parseFloat(getComputedStyle(b).lineHeight)||14))),
            clip: b.scrollWidth>b.clientWidth+1, deco: getComputedStyle(b).textDecorationLine}; });
          const vb=Array.from(document.querySelectorAll('.demo-vtools .vt-btn'));
          return {eyebrow:(q('#demoEyebrow')||{}).textContent, card: r(card)?[Math.round(r(card).width),Math.round(r(card).height)]:null,
                  mainLines: lh(main), subLines: lh(sub), subText: sub?sub.textContent.trim():null,
                  chips: chip, vbtnBottom: vb.length?Math.round(Math.max(...vb.map(b=>r(b).bottom))):null,
                  vh: innerHeight, docX: document.documentElement.scrollWidth-document.documentElement.clientWidth};
        }""")
        print('   ', tag, json.dumps(m, ensure_ascii=False))
        chk('%s 카드 높이 ≤ 64px' % tag, m['card'] and m['card'][1] <= 64, m['card'])
        chk('%s 제목 1~2줄 / 부제 1~2줄' % tag, m['mainLines'] and m['mainLines'] <= 2 and m['subLines'] and m['subLines'] <= 2,
            (m['mainLines'], m['subLines']))
        chk('%s 칩 이름 한 줄·밑줄 없음' % tag, all(c['lines'] <= 1 and not c['clip'] and c['deco'] == 'none' for c in m['chips']), m['chips'])
        chk('%s 가로 넘침 없음' % tag, m['docX'] <= 0, m['docX'])
        if openvid:
            chk('%s 제목/영상 단추가 화면 안' % tag, m['vbtnBottom'] is not None and m['vbtnBottom'] <= m['vh'],
                (m['vbtnBottom'], m['vh']))
        chk('%s 쓰기 요청 0건' % tag, not blocked, blocked[:2])
        chk('%s 자바스크립트 오류 없음' % tag, not errs, errs[:2])
        print('    GET %d건' % len(gets))
        ctx.close()
    br.close()

bad = [r for r in res if not r[1]]
print('=== %d/%d PASS ===' % (len(res) - len(bad), len(res)))
