#!/usr/bin/env python3
"""다크 모드 · 순차 도장 화면 확인용 스냅샷"""
import functools, http.server, socketserver, threading, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path('/workspace/mini-apps/guitar-practice')
PORT = 0
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
PORT = httpd.server_address[1]
URL = f'http://127.0.0.1:{PORT}/index.html'

with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ('light', 'dark'):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                            locale='ko-KR', timezone_id='Asia/Seoul', color_scheme=scheme)
        ctx.add_init_script("try{sessionStorage.setItem('me','0');}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL, wait_until='load'); pg.wait_for_timeout(500)
        if scheme == 'dark':
            pg.locator(".pstamp[data-k='1']").click(); pg.wait_for_timeout(500)
        el = pg.locator('.prac')
        el.screenshot(path=f'/workspace/browser/seq-5-{scheme}.png')
        print(scheme, pg.evaluate("(document.querySelector(\".pstamp[data-k='3']\")||{}).className"))
        ctx.close()
    b.close()
httpd.shutdown(); httpd.server_close()
