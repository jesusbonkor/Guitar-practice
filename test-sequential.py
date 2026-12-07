#!/usr/bin/env python3
"""순차 1개씩 도장 체크 — headless Chromium 390px 검수"""
import functools, http.server, json, socketserver, threading, sys, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path('/workspace/mini-apps/guitar-practice')
PORT = 0

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

handler = functools.partial(Quiet, directory=str(ROOT))
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
PORT = httpd.server_address[1]
URL = f'http://127.0.0.1:{PORT}/index.html'

results = []
def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail else ''))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        locale='ko-KR', timezone_id='Asia/Seoul')
    ctx.add_init_script("try{sessionStorage.setItem('me','0');}catch(e){}")
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(600)

    cnt = lambda: page.evaluate("localStorage.getItem('cnt:0:2026-12-08')")
    tstamp = lambda: page.evaluate("document.getElementById('toast').textContent")
    toast_shown = lambda: page.evaluate("!document.getElementById('toast').hidden")
    btn = lambda k: page.locator(f".pstamp[data-k='{k}']")
    cls = lambda k: page.evaluate(f"(document.querySelector(\".pstamp[data-k='{k}']\")||{{}}).className||''")

    chk('내 카드에 오늘 연습 줄이 붙음', page.locator('.prac-row').count() == 1, page.locator('.prac-row').count())
    chk('시작 상태 cnt 없음', cnt() in (None, '0'), cnt())
    chk('3번 도장이 later 상태', 'later' in (cls(3) or ''), cls(3))
    chk('2번 도장이 later 상태', 'later' in (cls(2) or ''), cls(2))
    chk('1번 도장은 다음 차례(잠금 아님)', ('later' not in (cls(1) or '')) and ('locked' not in (cls(1) or '')), cls(1))
    page.screenshot(path='/workspace/browser/seq-1-start.png')

    # 1) 0 상태에서 3번 클릭 → 차단
    btn(3).click(); page.wait_for_timeout(300)
    chk('0에서 3번 클릭: cnt 0 유지', cnt() in (None, '0'), cnt())
    chk('0에서 3번 클릭: 안내 토스트', tstamp() == '순서대로 1번부터 하나씩 찍어 주세요.', tstamp())
    page.screenshot(path='/workspace/browser/seq-2-block3.png')
    page.wait_for_timeout(2600)

    # 2) 0 상태에서 2번 클릭 → 차단
    btn(2).click(); page.wait_for_timeout(300)
    chk('0에서 2번 클릭: cnt 0 유지', cnt() in (None, '0'), cnt())
    chk('0에서 2번 클릭: 안내 토스트', tstamp() == '순서대로 1번부터 하나씩 찍어 주세요.', tstamp())
    page.wait_for_timeout(2600)

    # 3) 1번 클릭 → 1 저장
    btn(1).click(); page.wait_for_timeout(400)
    chk('1번 클릭: cnt=1 저장', cnt() == '1', cnt())
    chk('1번 클릭: 1번 도장 on', 'on' in (cls(1) or '') and 'later' not in (cls(1) or ''), cls(1))
    chk('1시간 기다림: 2번이 locked(모래시계)', 'locked' in (cls(2) or ''), cls(2))
    chk('1시간 기다림: 3번은 locked 아님', 'locked' not in (cls(3) or ''), cls(3))
    chk('1시간 기다림: 3번은 later', 'later' in (cls(3) or ''), cls(3))
    chk('1시간 기다림 안내 문구', '1시간' in page.locator('.prac-lock').inner_text(), page.locator('.prac-lock').inner_text())
    page.screenshot(path='/workspace/browser/seq-3-first.png')

    # 4) 바로 3번 클릭 → 차단(1 유지)
    btn(3).click(); page.wait_for_timeout(300)
    chk('1에서 3번 클릭: cnt 1 유지', cnt() == '1', cnt())
    chk('1에서 3번 클릭: 안내 토스트', tstamp() == '순서대로 2번부터 하나씩 찍어 주세요.', tstamp())
    page.wait_for_timeout(2600)

    # 5) 바로 2번 클릭 → 1시간 제한으로 차단
    btn(2).click(); page.wait_for_timeout(300)
    chk('1시간 안에 2번 클릭: cnt 1 유지', cnt() == '1', cnt())
    chk('1시간 안에 2번 클릭: 1시간 안내', '1시간' in tstamp(), tstamp())
    page.wait_for_timeout(4400)

    # 6) 61분 전으로 시각 돌린 뒤 2번 클릭 → 2 저장
    page.evaluate("""() => {
      const k='cntTime:0:2026-12-08';
      localStorage.setItem(k, String(Date.now() - 61*60*1000));
    }""")
    page.reload(wait_until='load'); page.wait_for_timeout(500)
    chk('61분 뒤: 2번 locked 아님', 'locked' not in (cls(2) or ''), cls(2))
    btn(2).click(); page.wait_for_timeout(400)
    chk('61분 뒤 2번 클릭: cnt=2 저장', cnt() == '2', cnt())
    page.screenshot(path='/workspace/browser/seq-4-second.png')

    # 7) 3번 클릭 → 1시간 제한(차단)
    btn(3).click(); page.wait_for_timeout(300)
    chk('2에서 바로 3번 클릭: cnt 2 유지(1시간)', cnt() == '2', cnt())

    chk('JS 오류 없음', not errs, errs)
    b.close()

httpd.shutdown(); httpd.server_close()
bad = [r for r in results if not r[1]]
print(f'\n=== {len(results)-len(bad)}/{len(results)} PASS ===')
sys.exit(1 if bad else 0)
