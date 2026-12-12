#!/usr/bin/env python3
"""시범 연주 화면 여러 상태 스크린샷 (목 Supabase 전용)."""
import json, os, sys
sys.path.insert(0, '/workspace/work/guitar-practice-web')
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

BASE = '/workspace/work/guitar-practice-web'
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-demo')
SEED = {
    'c:A:stu:0:name': '김하늘', 'c:A:stu:0:phone': '01011112222',
    'c:A:demo:videoUrl': 'https://example.com/demo.mp4',
    'c:A:demo:videoTitle': '압축된 동영상',
    'c:A:demo:files': json.dumps([{'url': 'https://example.com/a.pdf', 'name': '12월 코드 전환 악보.pdf',
                                   'kind': 'pdf', 'size': 120000, 'at': 1}]),
    'c:A:demo:desc': '이번 주는 코드 전환 50번, 하루 20분씩 연습해 오세요.',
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

def run(w, h, fac, clicks, name, teacher=True, seed=None):
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                             locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        kv = MockKV(dict(seed if seed is not None else SEED))
        kv.install(pg)
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(300)
        if teacher:
            pg.click('#lGoTeacher'); pg.fill('#lTPin', '2561'); pg.click('#lTOk')
        else:
            pg.click('#lGoOpen')
            pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
            pg.fill('#entryPin', '1111'); pg.click('#entryOk')
            pg.wait_for_timeout(600)
            pg.click('.lname >> nth=0')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(1200)
        if fac != 1:
            pg.evaluate(BUMP, fac); pg.wait_for_timeout(200)
        for c in clicks:
            pg.click(c); pg.wait_for_timeout(700)
        pg.screenshot(path=os.path.join(SHOTS, name + '.png'))
        # 넘침 검사
        bad = pg.evaluate("""() => {
          const out = [];
          document.querySelectorAll('.demo *').forEach(e => {
            const cs = getComputedStyle(e); if (cs.display==='none'||cs.visibility==='hidden') return;
            const r = e.getBoundingClientRect();
            if (r.width && (r.right > innerWidth + 1 || r.left < -1)) out.push((e.className||e.tagName)+' '+Math.round(r.left)+'..'+Math.round(r.right));
            if (e.scrollWidth > e.clientWidth + 1 && cs.overflowX !== 'visible') out.push('clip:'+(e.className||e.tagName));
          });
          return {out: out.slice(0,6), docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        }""")
        print(name, bad)
        br.close()

# 올린 영상이 있으면 처음부터 펼쳐 보이므로, '접힌' 상태는 한 번 눌러 만든다
for (w, h) in ((210, 460), (390, 844)):
    run(w, h, 1.0, ['.demo-play'], 'state-%dx%d-closed' % (w, h))
    run(w, h, 1.0, [], 'state-%dx%d-open' % (w, h))
    run(w, h, 1.0, ['#demoVid'], 'state-%dx%d-videoform' % (w, h))
    run(w, h, 1.0, ['#demoFileBtn'], 'state-%dx%d-fileform' % (w, h))
run(360, 740, 1.45, ['.demo-play'], 'state-360x740-1.45-closed')
run(360, 740, 1.45, ['#demoVid'], 'state-360x740-1.45-videoform')
run(390, 844, 1.0, [], 'state-390-student', teacher=False)
