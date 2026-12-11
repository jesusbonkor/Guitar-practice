#!/usr/bin/env python3
"""배포판 읽기 전용 확인 — 「반 고르기」 입장 번호 창 · 선생님 「🏷 반 관리」 (쓰기 요청 전부 차단).

    SITE=https://jesusbonkor.github.io/Guitar-practice/  TPIN=2561 python3 shots-live-classes.py
    SITE=https://jesusbonkor.github.io/Baek-practice/    TPIN=0389 python3 shots-live-classes.py
"""
import os, sys
from playwright.sync_api import sync_playwright

SITE = os.environ.get('SITE', 'https://jesusbonkor.github.io/Guitar-practice/')
TPIN = os.environ.get('TPIN', '2561')
NAME = os.environ.get('NAME', 'live')
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'shots-classes')
os.makedirs(SHOT, exist_ok=True)

res = []
def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))

CHIP = """(sel) => Array.from(document.querySelectorAll(sel + ' .cls-chip')).map(b => {
  const nm = b.querySelector('.cl-name'); const r = b.getBoundingClientRect();
  return {name: nm ? nm.textContent : null, cut: b.scrollWidth > b.clientWidth + 1,
          nameCut: nm ? nm.scrollWidth > nm.clientWidth + 1 : null,
          inside: r.left >= -0.5 && r.right <= innerWidth + 0.5};
})"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (vw, vh) in ((390, 844), (360, 800), (320, 640)):
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2,
                             locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        errs, blocked = [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))

        def guard(route):
            if route.request.method in ('GET', 'HEAD', 'OPTIONS'):
                route.continue_()
            else:
                blocked.append((route.request.method, route.request.url))
                route.abort()

        pg.route('**/rest/v1/**', guard)
        pg.route('**/storage/v1/**', guard)
        pg.goto(SITE, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
        pg.wait_for_timeout(600)
        tag = '%dx%d' % (vw, vh)

        # ── 학생: 입장 번호 창 안의 반 고르기
        pg.click('#lGoOpen')
        pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(400)
        chips = pg.evaluate(CHIP, '#entryClassBar')
        chk('%s 반 고르기 단추 3개(A·B·C)' % tag, len(chips) == 3 and [c['name'] for c in chips][:1] == ['A반'], chips)
        chk('%s 반 고르기 단추가 잘리거나 넘치지 않음' % tag,
            all(not c['cut'] and not c['nameCut'] and c['inside'] for c in chips), chips)
        chk('%s 처음 제목 「A반 입장 번호」' % tag, pg.inner_text('#entryTitle') == 'A반 입장 번호',
            pg.inner_text('#entryTitle'))
        if vw == 390:
            pg.screenshot(path=os.path.join(SHOT, '%s-entry-class-390.png' % NAME), full_page=True)
        pg.click('#entryClassBar .cls-chip[data-cls="B"]')
        pg.wait_for_timeout(300)
        chk('%s 창에서 B반을 고르면 제목이 바뀜' % tag, pg.inner_text('#entryTitle') == 'B반 입장 번호',
            pg.inner_text('#entryTitle'))
        chk('%s 고른 반 단추가 켜짐' % tag,
            pg.get_attribute('#entryClassBar .cls-chip[data-cls="B"]', 'aria-selected') == 'true')
        if vw == 360:
            pg.screenshot(path=os.path.join(SHOT, '%s-entry-class-360.png' % NAME), full_page=True)
        pg.click('#entryCancel'); pg.wait_for_timeout(300)

        # ── 선생님: 🏷 반 관리
        pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
        pg.wait_for_selector('#sheetEl:not([hidden])', timeout=20000)
        pg.wait_for_timeout(1800)
        chk('%s 선생님 주간 열림' % tag, '선생님 모드' in pg.inner_text('#whoName'), pg.inner_text('#whoName'))
        chk('%s 🏷 반 관리 단추 보임' % tag, pg.locator('#classMgrBtn').is_visible())
        bar = pg.evaluate(CHIP, '#classBar')
        chk('%s 상단 반 탭이 잘리지 않음' % tag,
            len(bar) >= 3 and all(not c['cut'] and not c['nameCut'] and c['inside'] for c in bar), bar)
        pg.click('#classMgrBtn')
        pg.wait_for_selector('#classMgrModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(500)
        rows = pg.locator('#classMgrRows .cname-row').count()
        names = pg.evaluate("() => Array.from(document.querySelectorAll('#classMgrRows .cname-in')).map(i => i.value)")
        chk('%s 반 관리에 지금 반과 이름' % tag, rows >= 3 and names[:3] == ['A반', 'B반', 'C반'], names)
        chk('%s 「＋ 반 추가」로 다음 반을 알려 줌' % tag, '반 추가' in pg.inner_text('#classMgrAdd'),
            pg.inner_text('#classMgrAdd'))
        pg.screenshot(path=os.path.join(SHOT, '%s-classmgr-%d.png' % (NAME, vw)), full_page=True)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        chk('%s ESC 로 반 관리 닫힘' % tag, not pg.locator('#classMgrModal').is_visible())
        chk('%s JS 오류 없음' % tag, not errs, errs[:3])
        chk('%s kv_store 쓰기 요청 0건' % tag, not blocked, blocked[:3])
        ctx.close()

    br.close()

bad = [r for r in res if not r[1]]
print('\n==== %s %d/%d 통과 ====' % (NAME, len(res) - len(bad), len(res)))
for n, ok, d in bad:
    print('  FAIL:', n, '|', d)
sys.exit(1 if bad else 0)
