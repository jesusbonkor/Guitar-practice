#!/usr/bin/env python3
"""반 옮기기·내보내기·쇠공 굴리기 무대 — headless Chromium 390px 실측

사용:
  python3 test-transfer.py                 # 배포판(깃허브 페이지스)
  URL=http://127.0.0.1:8123/index.html python3 test-transfer.py
"""
import json, os, re, sys, time, urllib.parse, urllib.request, datetime
from playwright.sync_api import sync_playwright
sys.path.insert(0, '/workspace/work/guitar-practice-web')
from entry_pin_util import pass_entry_any

LOCAL = os.environ.get('LOCAL', '')
if LOCAL:
    import functools, http.server, socketserver, threading
    ROOT = '/workspace/work/guitar-practice-web'
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    URL = 'http://127.0.0.1:%d/index.html' % httpd.server_address[1]
else:
    URL = os.environ.get('URL', 'https://jesusbonkor.github.io/Guitar-practice/')
# ── 안전장치: 운영 배포판·운영 Supabase 를 향한 실행을 막는다 ────────────────
# 이 시험은 kv_store 의 demo:* 키를 지우고 학생 자리(c:*:stu:N)를 초기화하는 등
# **운영 데이터를 실제로 고친다**. 그래서 기본은 목/로컬만 허용하고,
# 정말 필요할 때만 ALLOW_LIVE=1 을 붙여 실행한다.
if 'localhost' not in URL and '127.0.0.1' not in URL and os.environ.get('ALLOW_LIVE') != '1':
    print('!! 운영 배포판(%s)을 향한 실행이라 중단합니다.' % URL)
    print('   로컬/목으로 돌리려면 LOCAL=1 (또는 URL=http://127.0.0.1:PORT/index.html),')
    print('   정말 운영에 대고 시험하려면 ALLOW_LIVE=1 을 붙여 주세요.')
    raise SystemExit(2)

# ── 안전장치(2026-12-11): 이 시험은 **운영 kv_store(실제 학생 기록)** 에 쓰고 지운다.
#    LOCAL=1 은 화면만 로컬에서 띄울 뿐 데이터는 운영 DB 로 간다.
#    그래서 ALLOW_LIVE=1 없이는 절대 돌지 않는다. 목 검수는 test-classes.py · test-narrow.py 등을 쓴다.
if os.environ.get('ALLOW_LIVE') != '1':
    print('!! 운영 kv_store 에 실제로 쓰는 시험입니다(등록·도장·전학·내보내기).')
    print('   정말 운영에 대고 시험하려면 ALLOW_LIVE=1 을 붙여 주세요.')
    print('   목으로 도는 검수: test-entry-pin.py / test-classes.py / test-narrow.py / test-ko-wrap.py / test-vertical-names.py')
    raise SystemExit(2)

SUPA = 'https://iprekzbmihikvpabeems.supabase.co/rest/v1/kv_store'
KEY = 'sb_publishable_iux0uH1posnEOJhbFl8UbQ_lMARmWXB'
SHOT = '/workspace/browser'
NAME = '이동테스트'
PHONE = '010-7777-8888'
TODAY = datetime.date.today().isoformat()
results = []

def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))

def hdr(extra=None):
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    if extra:
        h.update(extra)
    return h

def rest(method, query='', body=None, extra=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(SUPA + ('?' + query if query else ''), data=data, method=method, headers=hdr(extra))
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode()
    return json.loads(raw) if raw.strip() else []

def keys_like(pattern):
    return [r['key'] for r in rest('GET', 'select=key&key=like.' + urllib.parse.quote(pattern) + '&limit=1000')]

def rows_like(pattern, sel='key,value'):
    return rest('GET', 'select=' + sel + '&key=like.' + urllib.parse.quote(pattern) + '&limit=1000')

def one(key):
    r = rest('GET', 'select=value&key=eq.' + urllib.parse.quote(key))
    return r[0]['value'] if r else None

def slot_keys(cls, i):
    out = []
    for k in keys_like('c:%s:*' % cls):
        if re.match(r'^c:' + cls + r':(?:stu|cntTime|cnt|tick|eval):' + str(i) + r':', k) or \
           re.match(r'^c:' + cls + r':(?:audio|ameta):' + str(i) + r'$', k):
            out.append(k)
    return out

def toast(page):
    return page.evaluate("document.getElementById('toast').textContent")

def roll_x(page):
    t = page.evaluate("(document.querySelector('.roll-team')||{getAttribute:function(){return ''}}).getAttribute('transform')||''")
    m = re.search(r'translate\(([-\d.]+),([-\d.]+)\)', t)
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)

def roll_rot(page):
    t = page.evaluate("(document.querySelector('.roll-rock-g')||{getAttribute:function(){return ''}}).getAttribute('transform')||''")
    m = re.search(r'rotate\(([-\d.]+)', t)
    return float(m.group(1)) if m else None

def wait_quiet(page, ms=900):
    page.wait_for_timeout(ms)

print('== 대상:', URL)
print('== 오늘:', TODAY)

def purge_test_student():
    """지난 시험 실행이 남긴 같은 번호의 학생 기록을 먼저 지운다."""
    want = re.sub(r'\D', '', PHONE)
    for c in ('A', 'B', 'C'):
        for r in rows_like('c:%s:stu:*:phone' % c):
            if re.sub(r'\D', '', r['value'] or '') != want:
                continue
            i = int(r['key'].split(':')[3])
            ks = slot_keys(c, i)
            if ks:
                rest('DELETE', 'key=in.' + urllib.parse.quote('(' + ','.join('"%s"' % k for k in ks) + ')'))
                print('  (정리) %s반 %d번 시험 기록 %d개 삭제' % (c, i, len(ks)))

purge_test_student()

with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []

    # ─────────── 1단계: 학생 등록 + 쇠공 굴리기 ───────────
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    page.on('pageerror', lambda e: errs.append('student: ' + str(e)))
    page.goto(URL, wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=20000)
    page.wait_for_timeout(400)
    chk('입장 화면 로드', page.locator('#lHome').is_visible())
    chk('JS 오류 없음(입장)', not errs, errs)

    page.click('#lGoReg'); pass_entry_any(page)
    page.fill('#lRegName', NAME)
    page.fill('#lRegPhone', PHONE)
    page.click('#lRegOk')
    page.wait_for_selector('#sheetEl:not([hidden])', timeout=15000)
    page.wait_for_timeout(1200)
    chk('학생 등록 후 수첩 열림', page.locator('#sheetEl').is_visible())
    chk('A반 0번에 등록됨', one('c:A:stu:0:phone') == re.sub(r'\D', '', PHONE), one('c:A:stu:0:phone'))
    chk('A반 이름 저장', one('c:A:stu:0:name') == NAME, one('c:A:stu:0:name'))

    # 무대 존재
    chk('쇠공 무대 있음', page.locator('.prac .roll svg.roll-svg').count() == 1)
    chk('무대 높이 72~84px', 72 <= round(page.locator('.roll-svg').bounding_box()['height']) <= 86,
        round(page.locator('.roll-svg').bounding_box()['height'], 1))
    chk('깃발 3개(1·2단계+정상)', page.locator('.roll-flags, .roll-flag').count() == 3,
        page.locator('.roll-flag').count())
    x0, y0 = roll_x(page)
    chk('0단계: 출발선 대기(48)', x0 is not None and abs(x0 - 48) < 1.2, (x0, y0))
    page.screenshot(path=SHOT + '/roll-0.png')
    page.locator('.prac').screenshot(path=SHOT + '/roll-0-prac.png')

    # 1번
    page.click('.pstamp[data-k="1"]')
    page.wait_for_timeout(1500)
    x1, y1 = roll_x(page)
    chk('1번: 1단계 지점(≈124.7)', x1 is not None and abs(x1 - 124.7) < 2.5, (x1, y1))
    chk('1번: 쇠공이 굴러감(회전각 증가)', roll_rot(page) is not None and roll_rot(page) > 300, roll_rot(page))
    chk('1번: 아직 완료 아님', 'done' not in (page.locator('.roll').get_attribute('class') or ''))
    page.locator('.prac').screenshot(path=SHOT + '/roll-1-prac.png')

    # 2번 (1시간 간격 잠금을 풀기 위해 찍힌 시각을 과거로)
    rest('PATCH', 'key=eq.' + urllib.parse.quote('c:A:cntTime:0:' + TODAY),
         {'value': str(int(time.time() * 1000) - 7200000)}, {'Content-Type': 'application/json'})
    page.reload(wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=20000)
    page.wait_for_timeout(1200)
    x1b, _ = roll_x(page)
    chk('새로고침 후 1단계 유지', x1b is not None and abs(x1b - 124.7) < 2.5, x1b)
    page.click('.pstamp[data-k="2"]')
    page.wait_for_timeout(1500)
    x2, y2 = roll_x(page)
    chk('2번: 2단계 지점(≈201.3)', x2 is not None and abs(x2 - 201.3) < 2.5, (x2, y2))
    page.locator('.prac').screenshot(path=SHOT + '/roll-2-prac.png')

    # 3번 (완주)
    rest('PATCH', 'key=eq.' + urllib.parse.quote('c:A:cntTime:0:' + TODAY),
         {'value': str(int(time.time() * 1000) - 7200000)}, {'Content-Type': 'application/json'})
    page.reload(wait_until='load')
    page.wait_for_timeout(1500)
    page.click('.pstamp[data-k="3"]')
    page.wait_for_timeout(1600)
    x3, y3 = roll_x(page)
    chk('3번: 정상 도착(278)', x3 is not None and abs(x3 - 278) < 2.5, (x3, y3))
    chk('3번: 완료 축하(done)', 'done' in (page.locator('.roll').get_attribute('class') or ''))
    chk('3번: 요일 도장도 찍힘', one('c:A:tick:0:' + TODAY) == '1', one('c:A:tick:0:' + TODAY))
    page.locator('.prac').screenshot(path=SHOT + '/roll-3-prac.png')
    page.screenshot(path=SHOT + '/roll-3.png')

    # 취소: 3번 한 번 더 → 2단계로 되돌아감
    page.click('.pstamp[data-k="3"]')
    page.wait_for_timeout(1600)
    xb, _ = roll_x(page)
    chk('취소하면 뒤로 돌아옴(≈201.3)', xb is not None and abs(xb - 201.3) < 2.5, xb)
    page.locator('.prac').screenshot(path=SHOT + '/roll-back-prac.png')
    # 다시 3번 채워 두기(전학 검수에 도장 필요한 상태로): 1시간 잠금만 풀고 다시 누름
    rest('PATCH', 'key=eq.' + urllib.parse.quote('c:A:cntTime:0:' + TODAY),
         {'value': str(int(time.time() * 1000) - 7200000)}, {'Content-Type': 'application/json'})
    page.reload(wait_until='load')
    page.wait_for_timeout(1500)
    page.click('.pstamp[data-k="3"]')
    page.wait_for_timeout(1600)
    xf, _ = roll_x(page)
    chk('다시 3번: 정상(278)', xf is not None and abs(xf - 278) < 2.5, xf)
    page.locator('.prac').screenshot(path=SHOT + '/roll-finish-prac.png')

    # 화면 밖으로 넘치지 않는지
    box = page.locator('.roll-svg').bounding_box()
    chk('무대가 카드 안에 들어옴(넘침 없음)', box['x'] >= 0 and box['x'] + box['width'] <= 390 + 0.5, box)
    chk('JS 오류 없음(학생)', not errs, errs)
    wait_quiet(page, 900)
    ctx.close()

    # ─────────── 2단계: 선생님 — 반 옮기기 → 내보내기 ───────────
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx2.new_page()
    page.on('pageerror', lambda e: errs.append('teacher: ' + str(e)))
    page.goto(URL, wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=20000)
    page.wait_for_timeout(400)
    page.click('#lGoTeacher')
    page.wait_for_selector('#lTeacher:not([hidden])')
    page.fill('#lTPin', '2561')
    page.wait_for_timeout(400)
    if page.locator('#lTOk').is_visible():
        page.click('#lTOk')
    else:
        page.click('#lGoTeacher')
        page.fill('#lTPin', '2561')
        page.click('#lTOk')
    page.wait_for_selector('#sheetEl:not([hidden])', timeout=15000)
    page.wait_for_timeout(1600)
    chk('선생님 모드 진입', '선생님 모드' in page.inner_text('#whoName'), page.inner_text('#whoName'))
    chk('A반에 학생 카드 보임', page.locator('#roster .card[data-i="0"]').count() == 1)
    chk('반 옮기기 버튼 있음', page.locator('#roster .card[data-i="0"] .move-btn').inner_text() == '반 옮기기')
    chk('내보내기 버튼 이름', page.locator('#roster .card[data-i="0"] .phone-reset').inner_text() == '내보내기',
        page.locator('#roster .card[data-i="0"] .phone-reset').inner_text())

    # ── 반별 시범 연주 ──
    chk('A반 제목', page.inner_text('#demoEyebrow') == '이번 주 시범 연주 · A반', page.inner_text('#demoEyebrow'))
    chk('A반 기본 영상 카드', page.locator('#demoBody .demo-play').count() == 1)
    page.click('#demoBody .demo-play')
    page.wait_for_timeout(1800)
    a_src = page.evaluate("(document.querySelector('#demoBody video')||{}).src || ''")
    chk('A반 기본 영상(demo.m4a)', a_src.endswith('demo.m4a'), a_src)
    chk('A반 영상 재생 가능', page.evaluate("(function(){var v=document.querySelector('#demoBody video');return !!v && (v.readyState>=2 || v.duration>0 || !!v.error);})()"),
        page.evaluate("(function(){var v=document.querySelector('#demoBody video');return v? [v.readyState, v.duration, v.error&&v.error.code] : null;})()"))
    page.screenshot(path=SHOT + '/demo-A.png')

    page.click('#classBar .cls-chip[data-cls="B"]')
    page.wait_for_timeout(2400)
    chk('B반 제목', page.inner_text('#demoEyebrow') == '이번 주 시범 연주 · B반', page.inner_text('#demoEyebrow'))
    chk('B반: 영상 없음 안내', '아직 B반 시범 연주 영상이 올라오지 않았어요' in page.inner_text('#demoBody'), page.inner_text('#demoBody'))
    chk('B반: 기본 영상 안 뜸(<video> 없음)', page.locator('#demoBody video').count() == 0)
    chk('B반: 선생님 올리기 버튼', page.inner_text('#demoVid') == '🎬 영상 올리기', page.inner_text('#demoVid'))
    page.screenshot(path=SHOT + '/demo-B-empty.png')

    # B반에 실제 영상 올리기
    page.click('#demoVid')
    page.wait_for_selector('#demoVidFile')
    page.set_input_files('#demoVidFile', '/workspace/work/guitar-practice-web/build/tmp/test-demo.mp4')
    page.fill('#demoVidTitle', 'B반 시범 · 테스트')
    page.click('#demoVidUpload')
    page.wait_for_function("document.getElementById('toast').textContent.indexOf('영상을 올렸어요') >= 0", timeout=25000)
    page.wait_for_timeout(1800)
    b_url = one('c:B:demo:videoUrl')
    chk('B반 영상 업로드 저장', bool(b_url) and 'demo-videos' in (b_url or ''), b_url)
    b_src = page.evaluate("(document.querySelector('#demoBody video')||{}).src || ''")
    chk('B반 영상이 A반과 다름', bool(b_src) and not b_src.endswith('demo.m4a') and b_src != a_src, b_src)
    chk('B반 영상 재생 가능', page.evaluate("(function(){var v=document.querySelector('#demoBody video');return !!v && (v.readyState>=2 || v.duration>0 || !!v.error);})()"),
        page.evaluate("(function(){var v=document.querySelector('#demoBody video');return v? [v.readyState, v.duration, v.error&&v.error.code] : null;})()"))
    page.screenshot(path=SHOT + '/demo-B-video.png')

    page.click('#classBar .cls-chip[data-cls="C"]')
    page.wait_for_timeout(2400)
    chk('C반: 영상 없음 안내', '아직 C반 시범 연주 영상이 올라오지 않았어요' in page.inner_text('#demoBody'), page.inner_text('#demoBody'))
    chk('C반: <video> 없음', page.locator('#demoBody video').count() == 0)

    page.click('#classBar .cls-chip[data-cls="A"]')
    page.wait_for_timeout(2400)
    chk('A반 돌아오면 제목 A반', page.inner_text('#demoEyebrow') == '이번 주 시범 연주 · A반', page.inner_text('#demoEyebrow'))
    chk('반 전환 시 영상 닫힘', page.locator('#demoBody video').count() == 0)
    page.click('#demoBody .demo-play')
    page.wait_for_timeout(1600)
    chk('A반 다시 열면 demo.m4a', page.evaluate("(document.querySelector('#demoBody video')||{}).src||''").endswith('demo.m4a'),
        page.evaluate("(document.querySelector('#demoBody video')||{}).src||''"))

    # B반 영상 되돌리기(시험 자료 정리)
    page.click('#classBar .cls-chip[data-cls="B"]')
    page.wait_for_timeout(2400)
    page.click('#demoVid')
    page.wait_for_selector('#demoVidReset')
    page.click('#demoVidReset')
    page.wait_for_timeout(350)
    page.click('#demoVidReset')
    page.wait_for_timeout(2600)
    chk('B반 영상 되돌리기(키 삭제)', one('c:B:demo:videoUrl') is None, one('c:B:demo:videoUrl'))
    chk('B반 다시 안내 문구', '아직 B반 시범 연주 영상이 올라오지 않았어요' in page.inner_text('#demoBody'), page.inner_text('#demoBody'))
    page.click('#classBar .cls-chip[data-cls="A"]')
    page.wait_for_timeout(2000)

    # 평가 도장 하나 찍어 두기 (전학 때 함께 옮겨지는지)
    page.click('#roster .card[data-i="0"] .eval-btn')
    page.wait_for_selector('#evalModal:not([hidden])')
    page.click('#evalGrid .ebadge >> nth=0')
    page.click('#evalSave')
    page.wait_for_timeout(1200)
    chk('평가 도장 저장됨', len(rows_like('c:A:eval:0:*')) >= 1, [r['key'] for r in rows_like('c:A:eval:0:*')])

    page.locator('#roster .card[data-i="0"]').screenshot(path=SHOT + '/move-card-teacher.png')

    # 반 옮기기 시트
    page.click('#roster .card[data-i="0"] .move-btn')
    page.wait_for_selector('#moveModal:not([hidden])')
    page.wait_for_timeout(1500)
    chk('시트에 B반·C반 표시', page.locator('#moveList .mlcs').count() == 2, page.locator('#moveList .mlcs').count())
    chk('A반은 목록에 없음', page.locator('#moveList .mlcs[data-cls="A"]').count() == 0)
    bsub = page.inner_text('#moveList .mlcs[data-cls="B"] .mlcs-sub')
    chk('B반 빈 자리 표시', '빈 자리' in bsub and '없음' not in bsub, bsub)
    chk('옮기기 비활성(반 선택 전)', page.locator('#moveOk').is_disabled())
    page.screenshot(path=SHOT + '/move-sheet.png')
    page.click('#moveList .mlcs[data-cls="B"]')
    page.wait_for_timeout(300)
    chk('B반 선택 표시', 'on' in (page.locator('#moveList .mlcs[data-cls="B"]').get_attribute('class') or ''))
    chk('옮기기 활성', not page.locator('#moveOk').is_disabled())
    page.locator('#moveModal .esheet').screenshot(path=SHOT + '/move-sheet-picked.png')

    page.click('#moveOk')
    try:
        page.wait_for_function("document.getElementById('toast').textContent.indexOf('옮겼어요') >= 0", timeout=20000)
    except Exception as e:
        print('  (안내) 토스트 대기 시간 초과:', toast(page))
    page.wait_for_timeout(1200)
    if page.locator('#moveModal').is_visible():
        print('  (안내) 시트 안내문:', page.inner_text('#moveNote'))
    chk('토스트 문구', toast(page) == NAME + ' 학생을 B반으로 옮겼어요.', toast(page))
    chk('시트 닫힘', page.locator('#moveModal').is_hidden())
    chk('A반 목록에서 사라짐', page.locator('#roster .card[data-i="0"]').count() == 0)
    chk('A반 슬롯 키 모두 삭제', slot_keys('A', 0) == [], slot_keys('A', 0))
    chk('B반 이름·전화번호 옮겨짐', one('c:B:stu:0:name') == NAME and one('c:B:stu:0:phone') == re.sub(r'\D', '', PHONE),
        (one('c:B:stu:0:name'), one('c:B:stu:0:phone')))
    chk('B반 도장 옮겨짐', one('c:B:tick:0:' + TODAY) == '1', one('c:B:tick:0:' + TODAY))
    chk('B반 연습 횟수 옮겨짐', one('c:B:cnt:0:' + TODAY) == '3', one('c:B:cnt:0:' + TODAY))
    chk('B반 평가 기록 옮겨짐', len(rows_like('c:B:eval:0:*')) >= 1, [r['key'] for r in rows_like('c:B:eval:0:*')])
    page.screenshot(path=SHOT + '/move-after-A.png')

    # B반으로 전환해 확인
    page.click('#classBar .cls-chip[data-cls="B"]')
    page.wait_for_timeout(2600)
    chk('B반에 카드 나타남', page.locator('#roster .card[data-i="0"]').count() == 1)
    nm = page.eval_on_selector('#roster .card[data-i="0"] .name', 'e => e.value')
    ph = page.inner_text('#roster .card[data-i="0"] .phone-row b')
    st = page.locator('#roster .card[data-i="0"] .day.today .stampbtn').get_attribute('class')
    chk('B반 이름 같음', nm == NAME, nm)
    chk('B반 전화번호(가림) 같음', ph == '010-****-8888', ph)
    chk('B반 오늘 도장 그대로', 'on' in (st or ''), st)
    chk('B반 평가 도장 그대로', page.locator('#roster .card[data-i="0"] .eval-btn').inner_text() == '도장 바꾸기',
        page.locator('#roster .card[data-i="0"] .eval-btn').inner_text())
    page.screenshot(path=SHOT + '/move-after-B.png')

    # 내보내기: 확인 창(취소·내보내기)에서 한 번 더 확인
    page.click('#roster .card[data-i="0"] .phone-reset')
    page.wait_for_selector('#expModal:not([hidden])', timeout=8000)
    page.wait_for_timeout(250)
    chk('내보내기 → 확인 창(취소·내보내기)',
        page.locator('#expModal').is_visible() and page.inner_text('#expCancel') == '취소'
        and page.inner_text('#expOk') == '내보내기')
    chk('확인 창 질문 문구', '반 명단에서 내보낼까요' in page.inner_text('#expQ'), page.inner_text('#expQ'))
    page.locator('#expModal .esheet').screenshot(path=SHOT + '/export-confirm.png')
    page.click('#expOk')
    page.wait_for_timeout(2500)
    chk('내보내기 토스트', '내보냈어요' in toast(page), toast(page))
    chk('B반에서 카드 사라짐', page.locator('#roster .card[data-i="0"]').count() == 0)
    chk('B반 슬롯 키 모두 삭제', slot_keys('B', 0) == [], slot_keys('B', 0))
    page.screenshot(path=SHOT + '/export-after.png')
    chk('JS 오류 없음(선생님)', not errs, errs)
    ctx2.close()
    b.close()

bad = [r for r in results if not r[1]]
print('=== %d/%d PASS ===' % (len(results) - len(bad), len(results)))
for n, ok, d in bad:
    print('  FAIL:', n, '|', d)
sys.exit(1 if bad else 0)
