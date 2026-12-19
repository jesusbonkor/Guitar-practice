#!/usr/bin/env python3
"""새 재생 단추 화면 확인 — 210px(삼성 큰 글자) · 360px · 390px 에서 잘림·겹침 보기."""
import json
import os
import sys

sys.path.insert(0, '/workspace/work/guitar-practice-web')
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

BASE = os.environ.get('BASE', '/workspace/work/guitar-practice-web')
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-egress')
os.makedirs(SHOTS, exist_ok=True)

SEED = {
    'c:A:stu:0:name': '김하늘', 'c:A:stu:0:phone': '01011112222',
    'c:A:stu:1:name': '박서준', 'c:A:stu:1:phone': '01033334444',
    'c:A:demo:videoUrl': 'https://example.com/demo.mp4',
    'c:A:demo:videoTitle': '컨트리 주법에서 루트치고 코드 바꾸기',
    'c:A:demo:desc': 'Em - D 코드 전환을 천천히 네 번씩 반복합니다.',
}

BUMP = """(fac) => {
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

CHECK = """() => {
  const q = s => document.querySelector(s);
  const rect = e => e ? e.getBoundingClientRect() : null;
  const b = q('.demo-load'), st = q('.demo-stage'), vd = q('.demo-stage video');
  const tx = Array.from(document.querySelectorAll('.demo-load *')).map(e => {
    const r = e.getBoundingClientRect();
    return {cls: e.className, lines: Math.round(r.height / (parseFloat(getComputedStyle(e).lineHeight) || 12)),
            clip: e.scrollWidth > e.clientWidth + 1, w: Math.round(r.width)};
  });
  const overflow = [];
  document.querySelectorAll('.demo *').forEach(e => {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = e.getBoundingClientRect(), p = e.parentElement.getBoundingClientRect();
    if (r.right > p.right + 1 || r.left < p.left - 1) overflow.push([e.className, Math.round(r.left), Math.round(r.right), Math.round(p.left), Math.round(p.right)]);
  });
  return {
    btn: !!b, stage: st ? [Math.round(st.getBoundingClientRect().width), Math.round(st.getBoundingClientRect().height)] : null,
    videoHasSrc: vd ? !!(vd.currentSrc || vd.src) : null,
    btnRect: b ? [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().height)] : null,
    texts: tx, overflow, docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for (vw, vh, fac) in [(210, 460, 1.45), (260, 560, 1.45), (360, 740, 1.0), (390, 844, 1.45)]:
        ctx = br.new_context(viewport={'width': vw, 'height': vh})
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        kv = MockKV(dict(SEED))
        kv.install(pg)
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(400)
        pg.click('#lGoTeacher'); pg.fill('#lTPin', '2561'); pg.click('#lTOk')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(1200)
        if fac != 1.0:
            pg.evaluate(BUMP, fac); pg.wait_for_timeout(250)
        pg.evaluate("() => document.querySelector('.demo').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(200)
        m = pg.evaluate(CHECK)
        print('%dx%d·%s %s' % (vw, vh, fac, json.dumps(m, ensure_ascii=False)))
        print('   JS 오류:', errs[:2])
        pg.screenshot(path=os.path.join(SHOTS, 'demo-load-%dx%d-%s.png' % (vw, vh, fac)))
        if pg.locator('.demo').count():
            pg.query_selector('.demo').screenshot(path=os.path.join(SHOTS, 'demo-el-%dx%d-%s.png' % (vw, vh, fac)))
        ctx.close()
    br.close()
print('saved', SHOTS)
