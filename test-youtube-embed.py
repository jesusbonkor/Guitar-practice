#!/usr/bin/env python3
"""유튜브 링크를 화면에서 바로 보여 주는지 검수 (목 Supabase 전용 · 운영 kv_store 읽지도 쓰지도 않음).

- 유튜브 주소 모양(youtu.be · watch?v= · shorts · live · embed · t=1m30s)마다
  11자리 영상 ID 와 시작 시간을 제대로 뽑는지
- 시범 연주 칸에서 링크가 「↗ 제목」 글자가 아니라 16:9 플레이어로 바로 서는지
  (iframe src·allow·allowfullscreen·referrerpolicy, 제목, 「유튜브에서 열기」 보조 링크)
- 유튜브가 아닌 링크는 예전처럼 「↗ 제목」 링크 하나로 남는지
- 210×460(목사님 삼성 브라우저 확대 상태) · 360×740 에서 가로로 넘치거나 찌그러지지 않는지

    LD_LIBRARY_PATH=/workspace/.chromium-libs/root/usr/lib/x86_64-linux-gnu python3 test-youtube-embed.py
    REPO=baek-practice-web python3 test-youtube-embed.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

REPO = os.environ.get('REPO', '')
BASE = os.path.abspath(os.path.join('/workspace/work', REPO)) if REPO else os.path.dirname(os.path.abspath(__file__))
NS = 'baek:' if 'baek' in os.path.basename(BASE) else ''
TPIN = '0389' if NS else '2561'
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-youtube')
os.makedirs(SHOTS, exist_ok=True)

k = lambda s: NS + s
TITLE = '복식호흡 방법'

# (이름, 저장된 주소, 제목, 기대 영상 ID, 기대 start)
# (이름, 저장된 주소, 제목, 기대 영상 ID, 기대 start, 파일 이름 꼬리)
YT_CASES = [
    ('youtu.be+t', 'https://youtu.be/aqz-KE-bpKQ?t=30', TITLE, 'aqz-KE-bpKQ', 30, 'youtu.be-t30'),
    ('watch', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ', TITLE, 'dQw4w9WgXcQ', 0, 'watch'),
    ('watch+t', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1m30s', TITLE, 'dQw4w9WgXcQ', 90, 'watch-t1m30s'),
    ('shorts', 'https://youtube.com/shorts/abcDEF12345?feature=share', '짧은 영상', 'abcDEF12345', 0, 'shorts'),
    ('live', 'https://www.youtube.com/live/abcdefghijk', '라이브', 'abcdefghijk', 0, 'live'),
    ('embed', 'https://www.youtube.com/embed/xyzXYZ12345?start=90', '임베드', 'xyzXYZ12345', 90, 'embed-start90'),
    ('m.youtube', 'https://m.youtube.com/watch?v=aqz-KE-bpKQ', TITLE, 'aqz-KE-bpKQ', 0, 'm-youtube'),
    ('무제목', 'https://youtu.be/aqz-KE-bpKQ', '', 'aqz-KE-bpKQ', 0, 'notitle'),
]
OTHER = ('https://drive.google.com/file/d/xyz/view', '드라이브 자료', 'plain-link')

CASES = [(210, 460, 1.0), (210, 460, 1.45), (360, 740, 1.0), (360, 740, 1.45)]
if os.environ.get('VIEWS'):        # VIEWS=210:460:1.0,360:740:1.0 처럼 골라 돌릴 때
    CASES = []
    for c in os.environ['VIEWS'].split(','):
        _w, _h, _f = c.split(':')
        CASES.append((int(_w), int(_h), float(_f)))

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

MEASURE = r"""() => {
  const q = s => document.querySelector(s);
  const R = e => e ? e.getBoundingClientRect() : null;
  const r1 = v => Math.round(v * 10) / 10;
  const wrap = q('.demo-yt-wrap'), fr = q('.demo-yt-frame'), demo = q('.demo'), body = q('#demoBody');
  const w = R(wrap), f = R(fr), d = R(demo), b = R(body);
  const over = [], bad = [];
  document.querySelectorAll('.demo *').forEach(e => {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = e.getBoundingClientRect();
    if (r.width && (r.right > innerWidth + 1 || r.left < -1))
      over.push((typeof e.className === 'string' ? e.className : e.tagName) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
    if (r.width && e.scrollWidth > e.clientWidth + 1)
      bad.push((typeof e.className === 'string' ? e.className : e.tagName) + ' sw=' + e.scrollWidth + ' cw=' + e.clientWidth);
  });
  const link = q('.demo-yt .demo-ext-link');
  const ext = q('.demo .demo-ext-link');
  return {
    iframes: document.querySelectorAll('.demo .demo-yt-frame').length,
    ytBoxes: document.querySelectorAll('.demo .demo-yt').length,
    extLinks: document.querySelectorAll('.demo .demo-ext-link').length,
    src: fr ? fr.getAttribute('src') : null,
    allow: fr ? fr.getAttribute('allow') : null,
    full: fr ? fr.hasAttribute('allowfullscreen') : null,
    ref: fr ? fr.getAttribute('referrerpolicy') : null,
    titleAttr: fr ? fr.getAttribute('title') : null,
    title: q('.demo-yt-title') ? q('.demo-yt-title').textContent : null,
    linkText: link ? link.textContent : null,
    linkHref: link ? link.getAttribute('href') : null,
    linkTarget: link ? link.getAttribute('target') : null,
    extText: ext ? ext.textContent : null,
    extHref: ext ? ext.getAttribute('href') : null,
    wrap: w ? [r1(w.width), r1(w.height)] : null,
    fr: f ? [r1(f.width), r1(f.height)] : null,
    demo: d ? [r1(d.width), r1(d.height)] : null,
    body: b ? [r1(b.width)] : null,
    over: over.slice(0, 6), bad: bad.slice(0, 6),
    docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

res = []


def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


def seed(url, title):
    row = {k('c:A:stu:0:name'): '김하늘', k('c:A:stu:0:phone'): '01011112222'}
    if url:
        row[k('c:A:demo:url')] = url
    if title:
        row[k('c:A:demo:title')] = title
    row[k('c:A:demo:desc')] = '이번 주는 복식호흡을 배우며 숨을 들이쉬고 참기 30초 하기'
    return row


def open_teacher(pg):
    pg.click('#lGoTeacher')
    pg.fill('#lTPin', TPIN)
    pg.click('#lTOk')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    pg.wait_for_timeout(1200)


def wait_frame(pg):
    """유튜브 플레이어가 실제로 그려질 때까지 (안 그려져도 검수는 계속)"""
    try:
        pg.wait_for_function(
            "() => { const f = document.querySelector('.demo-yt-frame');"
            " if (!f || !f.contentWindow) return false;"
            " try { return !!f.contentDocument.querySelector('video'); } catch(e){ return false; } }",
            timeout=12000)
    except Exception:
        pass


with sync_playwright() as pw:
    br = pw.chromium.launch()

    # ── 0) 유튜브가 아닌 주소는 플레이어를 만들지 않는다 (화면으로 확인)
    BAD = ['https://youtube.com/watch?v=short', 'https://example.com/youtu.be/aqz-KE-bpKQ',
           'https://www.youtube.com/watch?v=abcdefghij', 'https://vimeo.com/12345',
           'https://drive.google.com/file/d/xyz/view']
    for u in BAD:
        ctx = br.new_context(viewport={'width': 210, 'height': 460}, locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        kv = MockKV(seed(u, '그냥 링크'))
        kv.install(pg)
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(200)
        open_teacher(pg)
        got = pg.evaluate("() => ({ yt: document.querySelectorAll('.demo .demo-yt').length,"
                          " link: document.querySelectorAll('.demo .demo-ext-link').length,"
                          " href: (document.querySelector('.demo .demo-ext-link') || {}).href || null })")
        chk('유튜브 아님 → 플레이어 없이 링크로: %s' % u,
            got['yt'] == 0 and got['link'] == 1 and got['href'] == u, got)
        ctx.close()

    # ── 1) 화면 검수: 유튜브 링크 + 일반 링크
    for (vw, vh, fac) in CASES:
        tag0 = '%dx%d·%s' % (vw, vh, fac)
        for (nm, u, ttl, eid, estart, slug) in YT_CASES + [('일반 링크', OTHER[0], OTHER[1], '', 0, OTHER[2])]:
            tag = '%s·%s' % (tag0, nm)
            ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2,
                                 locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            kv = MockKV(seed(u, ttl))
            kv.install(pg)
            pg.goto(URL, wait_until='load')
            pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
            pg.wait_for_timeout(300)
            open_teacher(pg)
            if fac != 1.0:
                pg.evaluate(BUMP, fac)
                pg.wait_for_timeout(200)
            if eid:
                wait_frame(pg)
            pg.evaluate("() => { const e = document.querySelector('.demo-yt') || document.querySelector('.demo-ext-link');"
                        " if (e) e.scrollIntoView({block:'center'}); }")
            pg.wait_for_timeout(400)
            m = pg.evaluate(MEASURE)

            if eid:
                chk('%s · 플레이어 하나 서고 글자 링크로 남지 않음' % tag,
                    m['ytBoxes'] == 1 and m['iframes'] == 1 and m['extLinks'] == 1, (m['ytBoxes'], m['iframes'], m['extLinks']))
                want = 'https://www.youtube.com/embed/%s?rel=0&playsinline=1' % eid + ('&start=%d' % estart if estart else '')
                chk('%s · iframe 주소' % tag, m['src'] == want, m['src'])
                chk('%s · allow·allowfullscreen·referrerpolicy' % tag,
                    m['allow'] == 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share'
                    and m['full'] and m['ref'] == 'strict-origin-when-cross-origin', (m['allow'], m['full'], m['ref']))
                chk('%s · 16:9 비율' % tag,
                    m['wrap'] and abs(m['wrap'][1] / m['wrap'][0] - 9 / 16) <= 0.012, m['wrap'])
                chk('%s · iframe 이 래퍼 안을 채움(테두리 1.5px 만 남김)' % tag,
                    m['fr'] and m['wrap'] and abs(m['fr'][0] - m['wrap'][0]) <= 4 and abs(m['fr'][1] - m['wrap'][1]) <= 4
                    and abs(m['fr'][1] / m['fr'][0] - 9 / 16) <= 0.012,
                    (m['fr'], m['wrap']))
                chk('%s · 래퍼가 칸 안에 들어감' % tag,
                    m['wrap'] and m['demo'] and m['wrap'][0] <= m['demo'][0] and m['wrap'][0] <= m['body'][0] + 0.5,
                    (m['wrap'][0], m['demo'], m['body']))
                chk('%s · 210px 에서도 플레이어 폭 150px 이상' % tag, m['wrap'][0] >= 150, m['wrap'][0])
                if ttl:
                    chk('%s · 제목은 플레이어 위에 한 번' % tag, m['title'] == ttl, m['title'])
                    chk('%s · 「유튜브에서 열기」 보조 링크' % tag,
                        m['linkText'] == '↗ %s · 유튜브에서 열기' % (ttl or '유튜브')
                        and m['linkHref'] == u and m['linkTarget'] == '_blank', (m['linkText'], m['linkHref'], m['linkTarget']))
                else:
                    chk('%s · 제목 없으면 제목 줄 없음' % tag, m['title'] is None, m['title'])
                    chk('%s · 제목 없으면 「↗ 유튜브 · 유튜브에서 열기」' % tag,
                        m['linkText'] == '↗ 유튜브 · 유튜브에서 열기', m['linkText'])
                chk('%s · iframe title 속성 있음' % tag, bool(m['titleAttr']), m['titleAttr'])
            else:
                chk('%s · 일반 링크는 예전처럼 「↗ 제목」 하나' % tag,
                    m['iframes'] == 0 and m['ytBoxes'] == 0 and m['extLinks'] == 1
                    and m['extText'] == '↗ ' + ttl and m['extHref'] == u,
                    (m['iframes'], m['extLinks'], m['extText'], m['extHref']))

            chk('%s · 가로로 넘치는 칸 없음' % tag, not m['over'] and m['docX'] <= 0, (m['over'], m['docX']))
            chk('%s · 잘린 글자 없음' % tag, not m['bad'], m['bad'])
            chk('%s · 자바스크립트 오류 없음' % tag, not errs, errs[:2])
            print('   ', tag, json.dumps(m, ensure_ascii=False))
            if (vw, vh, fac) in ((210, 460, 1.0), (360, 740, 1.0)) and slug in ('youtu.be-t30', 'shorts', 'watch', 'plain-link', 'notitle'):
                shot = os.path.join(SHOTS, 'yt-%dx%d-%s.png' % (vw, vh, slug))
                pg.screenshot(path=shot)
                elemshot = os.path.join(SHOTS, 'yt-%dx%d-%s-demo.png' % (vw, vh, slug))
                pg.query_selector('.demo').screenshot(path=elemshot)
                print('    shot', shot)
            ctx.close()
    br.close()

ok = sum(1 for r in res if r[1])
print('\n=== %d/%d PASS ===' % (ok, len(res)))
for n, c, d in res:
    if not c:
        print('FAIL', n, '|', d)
sys.exit(0 if ok == len(res) else 1)
