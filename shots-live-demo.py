#!/usr/bin/env python3
"""배포판 시범 연주 화면 스크린샷 — 쓰기(POST/PATCH/DELETE)는 모두 차단하는 읽기 전용.

선생님으로 들어가 반 칩을 차례로 눌러 **영상이 올라간 반**을 찾아 그 반으로 잰다.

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

MEASURE = r"""() => {
  const q=s=>document.querySelector(s), r=e=>e?e.getBoundingClientRect():null;
  const lh=e=>e?Math.round(e.getBoundingClientRect().height/(parseFloat(getComputedStyle(e).lineHeight)||16)):null;
  const card=q('.demo-play'), main=q('.demo-play .dp-main'), sub=q('.demo-play .dp-sub');
  const chips=Array.from(document.querySelectorAll('.demo-tools .demo-ext'));
  const rg=document.createRange();
  const chip=chips.map(b=>{ rg.selectNodeContents(b); return {t:b.textContent.trim(),
    lines: Math.max(1, Math.round(rg.getBoundingClientRect().height/(parseFloat(getComputedStyle(b).lineHeight)||14))),
    clip: b.scrollWidth>b.clientWidth+1, deco: getComputedStyle(b).textDecorationLine}; });
  const vb=Array.from(document.querySelectorAll('.demo-vtools .vt-btn'));
  return {eyebrow:(q('#demoEyebrow')||{}).textContent, badge: !!q('.demo-play .demo-badge'),
          card: r(card)?[Math.round(r(card).width),Math.round(r(card).height)]:null,
          mainLines: lh(main), subLines: lh(sub), subText: sub?sub.textContent.trim():null,
          stage: !!q('.demo-stage'),
          chips: chip, vbtnBottom: vb.length?Math.round(Math.max(...vb.map(b=>r(b).bottom))):null,
          demoTop: r(q('.demo'))?Math.round(r(q('.demo')).top):null,
          demoH: r(q('.demo'))?Math.round(r(q('.demo')).height):null,
          vh: innerHeight, docX: document.documentElement.scrollWidth-document.documentElement.clientWidth};
}"""

res = []
def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (vw, vh, fac) in ((360, 740, 1.45), (210, 460, 1.0)):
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
        ok = False
        try:
            pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
            pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
            pg.wait_for_timeout(1600)
            ok = pg.is_visible('.demo-tools .demo-ext')
        except Exception as e:
            print('teacher login err', e)
        chk('%s 선생님 화면(도구 단추 보임)' % tag, ok, pg.evaluate("() => (document.querySelector('#demoEyebrow')||{}).textContent"))
        # 영상이 올라간 반 찾기
        names = pg.evaluate("() => Array.from(document.querySelectorAll('#classBar .cls-chip .cl-name')).map(e=>e.textContent.trim())")
        print('    반 목록:', names)
        picked = None
        for i in range(len(names)):
            try:
                pg.click('#classBar .cls-chip >> nth=%d' % i)
                pg.wait_for_timeout(1500)
            except Exception as e:
                print('cls click err', e); break
            m = pg.evaluate(MEASURE)
            print('    반[%d] %s → %s' % (i, names[i], m['subText']))
            if m['badge']:
                picked = i
                break
        empty = picked is None
        if empty:
            print('    NOTE: 영상이 올라간 반이 없습니다 — 빈 상태(「아직 … 영상이 올라오지 않았어요」) 레이아웃만 봅니다.')
        else:
            chk('%s 영상이 올라간 반 찾음' % tag, True, (names, picked))
        if fac != 1.0:
            pg.evaluate(BUMP, fac); pg.wait_for_timeout(250)
        if empty:
            pg.evaluate("() => window.scrollTo(0, 0)"); pg.wait_for_timeout(200)
            m = pg.evaluate(MEASURE)
            print('   ', tag, json.dumps(m, ensure_ascii=False))
            pg.query_selector('.demo').screenshot(path=os.path.join(SHOT, 'live-%dx%d-%s-empty.png' % (vw, vh, fac)))
            chk('%s 칩 이름 한 줄·밑줄 없음' % tag, all(c['lines'] <= 1 and not c['clip'] and c['deco'] == 'none' for c in m['chips']), m['chips'])
            chk('%s 가로 넘침 없음' % tag, m['docX'] <= 0, m['docX'])
            chk('%s 쓰기 요청 0건' % tag, not blocked, blocked[:2])
            chk('%s 자바스크립트 오류 없음' % tag, not errs, errs[:2])
            ctx.close()
            continue
        # 펼치기
        try:
            pg.click('.demo-play'); pg.wait_for_timeout(1500)
        except Exception as e:
            print('play err', e)
        pg.evaluate("() => window.scrollTo(0, 0)"); pg.wait_for_timeout(300)
        m = pg.evaluate(MEASURE)
        print('   ', tag, json.dumps(m, ensure_ascii=False))
        pg.screenshot(path=os.path.join(SHOT, 'live-%dx%d-%s-open.png' % (vw, vh, fac)))
        pg.query_selector('.demo').screenshot(path=os.path.join(SHOT, 'live-%dx%d-%s-section.png' % (vw, vh, fac)))
        chk('%s 카드 높이 ≤ 64px' % tag, m['card'] and m['card'][1] <= 64, m['card'])
        chk('%s 제목 1~2줄 / 부제 1~3줄' % tag, m['mainLines'] and m['mainLines'] <= 2 and m['subLines'] and m['subLines'] <= 3,
            (m['mainLines'], m['subLines']))
        chk('%s 칩 이름 한 줄·밑줄 없음' % tag, all(c['lines'] <= 1 and not c['clip'] and c['deco'] == 'none' for c in m['chips']), m['chips'])
        chk('%s 가로 넘침 없음' % tag, m['docX'] <= 0, m['docX'])
        chk('%s 영상 펼쳐짐' % tag, m['stage'], m['stage'])
        sec = (m['vbtnBottom'] - m['demoTop']) if (m['vbtnBottom'] is not None and m['demoTop'] is not None) else None
        chk('%s 시범 연주 구역(제목~제목/영상 단추)이 한 화면 안' % tag, sec is not None and sec <= m['vh'],
            (sec, m['vh'], m['vbtnBottom']))
        chk('%s 쓰기 요청 0건' % tag, not blocked, blocked[:2])
        chk('%s 자바스크립트 오류 없음' % tag, not errs, errs[:2])
        print('    GET %d건' % len(gets))
        ctx.close()
    br.close()

bad = [r for r in res if not r[1]]
print('=== %d/%d PASS ===' % (len(res) - len(bad), len(res)))
for n, c, d in bad:
    print('FAIL', n, '|', d)
