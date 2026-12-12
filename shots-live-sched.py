#!/usr/bin/env python3
"""배포판 「일정 수정」 시트 210×460 스크린샷(읽기 전용) — 목사님 수첩·백승국 님 사본.

    NAME=guitar TPIN=2561 python3 shots-live-sched.py
    NAME=baek   TPIN=0389 URL=https://jesusbonkor.github.io/Baek-practice/ python3 shots-live-sched.py

쓰기(POST/PATCH/DELETE)는 전부 막고, 시트는 [닫기] 로 닫는다 → 운영 kv_store 무변경.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright

NAME = os.environ.get('NAME', 'guitar')
URL = os.environ.get('URL', 'https://jesusbonkor.github.io/Guitar-practice/')
TPIN = os.environ.get('TPIN', '2561')
OUT = os.path.join('/workspace/browser')
os.makedirs(OUT, exist_ok=True)

BUMP = r"""() => {
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const fs = parseFloat(cs.fontSize);
    if (!fs || fs <= 0) continue;
    const hasText = Array.from(e.childNodes).some(c => c.nodeType === 3 && c.textContent.trim());
    const hasValue = e.tagName === 'INPUT' || e.tagName === 'TEXTAREA' || e.tagName === 'SELECT';
    if (!hasText && !hasValue) continue;
    e.style.fontSize = (fs * 1.45).toFixed(2) + 'px';
  }
  return true;
}
"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for (vw, vh) in ((210, 460), (360, 800)):
        for bump in ((False, True) if vw == 210 else (False,)):
            ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=3,
                                 locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page()
            blocked = []
            pg.route('**/rest/v1/**', lambda r: r.continue_() if r.request.method in ('GET', 'HEAD', 'OPTIONS')
                     else (blocked.append(r.request.method), r.abort())[1])
            pg.route('**/storage/v1/**', lambda r: r.continue_() if r.request.method in ('GET', 'HEAD', 'OPTIONS')
                     else (blocked.append(r.request.method), r.abort())[1])
            pg.goto(URL, wait_until='load')
            pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
            pg.wait_for_timeout(600)
            pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
            pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
            pg.wait_for_timeout(2200)
            pg.click('#weekSchedBtn')
            pg.wait_for_selector('#schedModal:not([hidden])', timeout=8000)
            pg.wait_for_timeout(400)
            if bump:
                pg.evaluate(BUMP); pg.wait_for_timeout(200)
            tag = '%s-%dx%d%s' % (NAME, vw, vh, '-big' if bump else '')
            m = pg.evaluate("""() => {
              const sh = document.querySelector('#schedModal .esheet'), r = sh.getBoundingClientRect();
              return {scroll: sh.scrollHeight - sh.clientHeight, h: Math.round(r.height),
                      top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight,
                      title: sh.querySelector('h2').innerText, eyebrow: sh.querySelector('.eeyebrow').innerText,
                      tinW: Array.from(sh.querySelectorAll('.tin')).map(i => Math.round(i.getBoundingClientRect().width)),
                      docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
            }""")
            print(tag, m, 'blocked=', blocked[:2])
            pg.screenshot(path=os.path.join(OUT, 'sched210-%s-full.png' % tag))
            pg.locator('#schedModal .esheet').screenshot(path=os.path.join(OUT, 'sched210-%s-sheet.png' % tag))
            pg.click('#schedCancel'); pg.wait_for_timeout(250)
            ctx.close()
    br.close()
