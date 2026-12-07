#!/usr/bin/env python3
"""배포된 GitHub Pages 판 실측 — 순차 도장 동작 확인"""
from playwright.sync_api import sync_playwright

URL = 'https://jesusbonkor.github.io/Guitar-practice/'
res = []
def chk(n, c, d=''):
    res.append((n, bool(c), d)); print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d else ''))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        locale='ko-KR', timezone_id='Asia/Seoul')
    ctx.add_init_script("try{sessionStorage.setItem('me','0');}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(800)
    cnt = lambda: pg.evaluate("localStorage.getItem('cnt:0:2026-12-08')")
    tst = lambda: pg.evaluate("document.getElementById('toast').textContent")
    cls = lambda k: pg.evaluate(f"(document.querySelector(\".pstamp[data-k='{k}']\")||{{}}).className||''")
    btn = lambda k: pg.locator(f".pstamp[data-k='{k}']")

    chk('배포판 로드·연습 줄 있음', pg.locator('.prac-row').count() == 1)
    chk('3번이 later(점선 흐림)', 'later' in cls(3), cls(3))
    btn(3).click(); pg.wait_for_timeout(300)
    chk('0에서 3번 차단', cnt() in (None, '0') and tst() == '순서대로 1번부터 하나씩 찍어 주세요.', (cnt(), tst()))
    pg.wait_for_timeout(2600)
    btn(1).click(); pg.wait_for_timeout(400)
    chk('1번 찍힘 cnt=1', cnt() == '1', cnt())
    btn(3).click(); pg.wait_for_timeout(300)
    chk('1에서 3번 차단', cnt() == '1' and tst() == '순서대로 2번부터 하나씩 찍어 주세요.', (cnt(), tst()))
    chk('2번 locked·3번 later', 'locked' in cls(2) and 'later' in cls(3), (cls(2), cls(3)))
    chk('JS 오류 없음', not errs, errs)
    pg.locator('.prac').screenshot(path='/workspace/browser/seq-6-live.png')
    b.close()

bad = [r for r in res if not r[1]]
print(f'=== {len(res)-len(bad)}/{len(res)} PASS ===')
