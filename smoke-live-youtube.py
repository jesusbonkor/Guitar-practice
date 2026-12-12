#!/usr/bin/env python3
"""배포판 읽기 전용 확인 — 시범 연주 칸의 유튜브 링크가 화면에서 바로 서는지.

쓰기(POST/PATCH/DELETE) 요청은 전부 막는다 → 운영 kv_store 무변경.

    python3 smoke-live-youtube.py
    URL=https://jesusbonkor.github.io/Baek-practice/ TPIN=0389 NAME=baek python3 smoke-live-youtube.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright

URL = os.environ.get('URL', 'https://jesusbonkor.github.io/Guitar-practice/')
TPIN = os.environ.get('TPIN', '2561')
NAME = os.environ.get('NAME', 'guitar')
SHOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'browser')
os.makedirs(SHOT, exist_ok=True)

res = []
writes = []


def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))


MEASURE = r"""() => {
  const q = s => document.querySelector(s);
  const R = e => e ? e.getBoundingClientRect() : null;
  const r1 = v => Math.round(v * 10) / 10;
  const wrap = q('.demo-yt-wrap'), fr = q('.demo-yt-frame'), demo = q('.demo');
  const over = [];
  document.querySelectorAll('.demo *').forEach(e => {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = e.getBoundingClientRect();
    if (r.width && (r.right > innerWidth + 1 || r.left < -1))
      over.push((typeof e.className === 'string' ? e.className : e.tagName) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
  });
  const link = q('.demo-yt .demo-ext-link') || q('.demo .demo-ext-link');
  return {
    cls: (document.querySelector('#demoEyebrow') || {}).textContent || null,
    yt: document.querySelectorAll('.demo .demo-yt').length,
    iframe: document.querySelectorAll('.demo .demo-yt-frame').length,
    src: fr ? fr.getAttribute('src') : null,
    title: q('.demo-yt-title') ? q('.demo-yt-title').textContent : null,
    linkText: link ? link.textContent : null,
    linkHref: link ? link.getAttribute('href') : null,
    wrap: wrap ? [r1(R(wrap).width), r1(R(wrap).height)] : null,
    demo: demo ? [r1(R(demo).width), r1(R(demo).height)] : null,
    over: over.slice(0, 6),
    docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 210, 'height': 460}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()

    def route(r):
        try:
            if r.request.method in ('POST', 'PATCH', 'DELETE', 'PUT'):
                writes.append(r.request.method + ' ' + r.request.url[:120])
                r.abort()
            else:
                r.continue_()
        except Exception:
            try:
                r.continue_()
            except Exception:
                pass

    pg.route('**/*', route)
    pg.goto(URL, wait_until='load', timeout=45000)
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=30000)
    pg.wait_for_timeout(400)
    pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=30000)
    pg.wait_for_timeout(1600)
    pg.evaluate("() => { const e = document.querySelector('.demo'); if (e) e.scrollIntoView({block:'start'}); }")
    pg.wait_for_timeout(2500)
    m = pg.evaluate(MEASURE)
    print(json.dumps(m, ensure_ascii=False))
    chk('배포판 · 시범 연주 칸 있음', m['demo'] is not None, m['demo'])
    # 반을 하나씩 열어 유튜브 링크가 있는 반을 찾는다 (읽기만)
    chips = pg.evaluate("""() => Array.from(document.querySelectorAll('.cls-chip'))
        .filter(b => b.offsetParent && b.getBoundingClientRect().width > 0)
        .map(b => (b.querySelector('.cl-name') || {}).textContent || b.textContent.trim())""")
    print('   반 목록:', chips)
    seen = {}
    for i, nm in enumerate(chips):
        try:
            pg.evaluate("""i => { const b = Array.from(document.querySelectorAll('.cls-chip'))
                .filter(x => x.offsetParent && x.getBoundingClientRect().width > 0)[i];
                if (b) b.click(); }""", i)
            pg.wait_for_timeout(1800)
            pg.evaluate("() => { const e = document.querySelector('.demo'); if (e) e.scrollIntoView({block:'start'}); }")
            pg.wait_for_timeout(900)
            mm = pg.evaluate(MEASURE)
        except Exception as e:
            print('   chip', nm, type(e).__name__)
            continue
        seen[nm] = mm
        print('   ', nm, json.dumps({k2: mm[k2] for k2 in ('yt', 'iframe', 'src', 'title', 'linkText', 'wrap')}, ensure_ascii=False))
        if mm['iframe']:
            m = mm
            break
    if not m['iframe'] and seen:
        m = list(seen.values())[0]
    if m['iframe']:
        chk('배포판 · 유튜브 링크가 플레이어로 바로 섬', m['yt'] == 1 and m['iframe'] == 1, (m['yt'], m['iframe']))
        chk('배포판 · 임베드 주소', bool(m['src']) and m['src'].startswith('https://www.youtube.com/embed/'), m['src'])
        chk('배포판 · 16:9', m['wrap'] and abs(m['wrap'][1] / m['wrap'][0] - 9 / 16) <= 0.012, m['wrap'])
        chk('배포판 · 「유튜브에서 열기」 보조 링크', bool(m['linkText']) and '유튜브에서 열기' in m['linkText'], (m['linkText'], m['linkHref']))
        # 유튜브가 실제로 그려졌는지 (https 에서는 referrer 가 실려야 재생된다)
        ok = False
        for fr in pg.frames:
            if 'youtube.com/embed' in (fr.url or ''):
                try:
                    fr.wait_for_selector('video', timeout=12000)
                    ok = fr.evaluate("() => !!document.querySelector('video')")
                except Exception as e:
                    print('   frame', fr.url[:60], type(e).__name__)
        chk('배포판 · 유튜브 플레이어가 실제로 그려짐(영상 요소)', ok)
    else:
        print('   (이 반에는 유튜브 링크가 없음 — 링크:', m['linkHref'], ')')
    chk('배포판 · 가로 넘침 없음', not m['over'] and m['docX'] <= 0, (m['over'], m['docX']))
    chk('배포판 · 수첩 저장소(kv_store) 쓰기 0건',
        not [w for w in writes if 'supabase.co' in w], [w for w in writes if 'supabase.co' in w][:3])
    if writes:
        print('   (유튜브 자체 요청 %d건 막힘 — 수첩과 무관)' % len([w for w in writes if 'supabase.co' not in w]))
    shot = os.path.join(SHOT, 'live-%s-youtube-210x460.png' % NAME)
    pg.screenshot(path=shot)
    print('   shot', shot)
    el = pg.query_selector('.demo')
    if el:
        el.screenshot(path=os.path.join(SHOT, 'live-%s-youtube-210x460-demo.png' % NAME))
    ctx.close()
    br.close()

ok = sum(1 for r in res if r[1])
print('\n=== %d/%d PASS ===' % (ok, len(res)))
for n, c, d in res:
    if not c:
        print('FAIL', n, '|', d)
sys.exit(0 if ok == len(res) else 1)
