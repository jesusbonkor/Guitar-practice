#!/usr/bin/env python3
"""반별 PDF·사진 자료 올리기/삭제 + 영상 제목 수정·삭제 + 매일 알람(.ics) — headless Chromium 390px 실측

사용:
  LOCAL=1 python3 test-files.py         # 로컬(빌드 폴더를 띄워서)
  python3 test-files.py                 # 배포판(깃허브 페이지스)
"""
import json, os, re, sys, urllib.parse, urllib.request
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
# ── 안전장치(2026-12-11): 이 시험은 **운영 kv_store(실제 학생 기록)** 에 쓰고 지운다.
#    LOCAL=1 은 화면만 로컬에서 띄울 뿐 데이터는 운영 DB 로 간다.
#    그래서 ALLOW_LIVE=1 없이는 절대 돌지 않는다. 목 검수는 test-classes.py · test-narrow.py 등을 쓴다.
if os.environ.get('ALLOW_LIVE') != '1':
    print('!! 운영 kv_store 에 실제로 쓰는 시험입니다(등록·도장·전학·내보내기).')
    print('   정말 운영에 대고 시험하려면 ALLOW_LIVE=1 을 붙여 주세요.')
    print('   목으로 도는 검수: test-entry-pin.py / test-classes.py / test-narrow.py / test-ko-wrap.py / test-vertical-names.py')
    raise SystemExit(2)

SUPA = 'https://iprekzbmihikvpabeems.supabase.co/rest/v1/kv_store'
# ── 안전장치: 운영 배포판·운영 Supabase 를 향한 실행을 막는다 ────────────────
# 이 시험은 kv_store 의 demo:* 키를 지우고 학생 자리(c:*:stu:N)를 초기화하는 등
# **운영 데이터를 실제로 고친다**. 그래서 기본은 목/로컬만 허용하고,
# 정말 필요할 때만 ALLOW_LIVE=1 을 붙여 실행한다.
if 'localhost' not in URL and '127.0.0.1' not in URL and os.environ.get('ALLOW_LIVE') != '1':
    print('!! 운영 배포판(%s)을 향한 실행이라 중단합니다.' % URL)
    print('   로컬/목으로 돌리려면 LOCAL=1 (또는 URL=http://127.0.0.1:PORT/index.html),')
    print('   정말 운영에 대고 시험하려면 ALLOW_LIVE=1 을 붙여 주세요.')
    raise SystemExit(2)

STO = 'https://iprekzbmihikvpabeems.supabase.co/storage/v1'
KEY = 'sb_publishable_iux0uH1posnEOJhbFl8UbQ_lMARmWXB'
SHOT = '/workspace/browser'
PNG = '/workspace/work/guitar-practice-web/build/tmp/test-file.png'
PDF = '/workspace/work/guitar-practice-web/build/tmp/test-file.pdf'
MP4 = '/workspace/work/guitar-practice-web/build/tmp/test-demo.mp4'
results = []

def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))

def hdr(extra=None):
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    if extra: h.update(extra)
    return h

def rest(method, query='', body=None, extra=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(SUPA + ('?' + query if query else ''), data=data, method=method, headers=hdr(extra))
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode()
    return json.loads(raw) if raw.strip() else []

def one(key):
    r = rest('GET', 'select=value&key=eq.' + urllib.parse.quote(key))
    return r[0]['value'] if r else None

def storage_list(prefix=''):
    req = urllib.request.Request(STO + '/object/list/demo-videos',
        data=json.dumps({'prefix': prefix, 'limit': 200, 'offset': 0}).encode(),
        method='POST', headers=hdr({'Content-Type': 'application/json'}))
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode() or '[]')

def http_code(url):
    try:
        req = urllib.request.Request(url, method='HEAD')
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return str(e)

def purge_all():
    """이전 시험 실행이 남긴 자료·영상 키와 시험 파일을 먼저 지운다."""
    for c in ('A', 'B', 'C'):
        rest('DELETE', 'key=eq.' + urllib.parse.quote('c:%s:demo:files' % c))
        rest('DELETE', 'key=eq.' + urllib.parse.quote('c:%s:demo:videoUrl' % c))
        rest('DELETE', 'key=eq.' + urllib.parse.quote('c:%s:demo:videoTitle' % c))
        rest('DELETE', 'key=eq.' + urllib.parse.quote('c:%s:demo:url' % c))
        rest('DELETE', 'key=eq.' + urllib.parse.quote('c:%s:demo:title' % c))
    for c in ('A', 'B', 'C'):
        for row in storage_list(c):
            if row.get('name') in ('.emptyFolderPlaceholder',):
                continue
            for sub in ([row['name']] if row['name'] != 'files' else ['files']):
                pass
        # {반}/files/* 지우기
        for row in storage_list(c + '/files'):
            nm = row.get('name')
            if not nm: continue
            url = STO + '/object/demo-videos/' + c + '/files/' + urllib.parse.quote(nm)
            req = urllib.request.Request(url, method='DELETE', headers=hdr())
            try:
                urllib.request.urlopen(req, timeout=20).read()
            except Exception:
                pass
    for row in storage_list(''):
        nm = row.get('name')
        if nm and nm.endswith(('.mp4', '.png', '.pdf', '.mov')):
            req = urllib.request.Request(STO + '/object/demo-videos/' + urllib.parse.quote(nm), method='DELETE', headers=hdr())
            try: urllib.request.urlopen(req, timeout=20).read()
            except Exception: pass

def toast(page):
    return page.evaluate("document.getElementById('toast').textContent")

def toast_wait(page, part, timeout=25000):
    page.wait_for_function("(t)=>document.getElementById('toast').textContent.indexOf(t)>=0", arg=part, timeout=timeout)

print('== 대상:', URL)
purge_all()

with sync_playwright() as p:
    b = p.chromium.launch()
    errs = []
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
    page = ctx.new_page()
    page.on('pageerror', lambda e: errs.append('page: ' + str(e)))
    page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    page.goto(URL, wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=25000)
    page.wait_for_timeout(400)
    chk('입장 화면 로드', page.locator('#lHome').is_visible())
    chk('문서 제목 = 악기 연습 수첩', page.title() == '악기 연습 수첩', page.title())
    chk('첫 화면 제목 = 악기 연습 수첩', page.inner_text('#landing .ltitle').replace('\n',' ').strip().endswith('악기 연습 수첩'), page.inner_text('#landing .ltitle'))
    chk('첫 화면 작은 글씨 = 악기 강습 · 주간 점검', page.inner_text('#landing .leyebrow') == '악기 강습 · 주간 점검', page.inner_text('#landing .leyebrow'))
    chk('JS 오류 없음(부팅)', not errs, errs[:3])

    # ── 알람 버튼: 입장 화면에서는 숨김 확인용으로 먼저 선생님 진입 ──
    page.click('#lGoTeacher')
    page.wait_for_selector('#lTeacher:not([hidden])')
    page.fill('#lTPin', '2561')
    page.click('#lTOk')
    page.wait_for_selector('#sheetEl:not([hidden])', timeout=15000)
    page.wait_for_timeout(1600)
    chk('선생님 모드 진입', '선생님 모드' in page.inner_text('#whoName'), page.inner_text('#whoName'))
    chk('수첩 헤더 제목 = 악기 연습 수첩', page.inner_text('#sheetEl .title-row h1') == '악기 연습 수첩', page.inner_text('#sheetEl .title-row h1'))
    chk('수첩 작은 글씨 = 악기 강습 · 주간 점검', page.inner_text('#sheetEl .title-row .eyebrow') == '악기 강습 · 주간 점검', page.inner_text('#sheetEl .title-row .eyebrow'))
    chk('화면에 기타 없음', page.evaluate("document.body.innerText.indexOf('기타') < 0"),
        page.evaluate("(function(){var t=document.body.innerText;var i=t.indexOf('기타');return i<0?'':t.slice(Math.max(0,i-20),i+20);})()"))
    chk('화면에 기타 이모지 없음', page.evaluate("document.body.innerText.indexOf('\U0001F3B8') < 0"))

    # ── 반별 자료: A반에 PNG + PDF 올리기 ──
    chk('A반 자료 없음: 자료 칸 숨김', page.locator('#demoBody .df-wrap').count() == 0)
    chk('PDF/사진 올리기 버튼 있음', page.inner_text('#demoFileBtn') == '📎 PDF/사진 올리기', page.inner_text('#demoFileBtn'))
    chk('영상 올리기 버튼 이름', page.inner_text('#demoVid') == '🎬 영상 올리기', page.inner_text('#demoVid'))
    hb = page.locator('#demoFileBtn').bounding_box()
    vb = page.locator('#demoVid').bounding_box()
    chk('두 버튼이 한 줄에 나란히', abs((hb['y'] + hb['height'] / 2) - (vb['y'] + vb['height'] / 2)) < 6,
        (round(hb['y'], 1), round(vb['y'], 1)))
    chk('PDF 버튼이 영상 버튼 오른쪽', hb['x'] > vb['x'] + vb['width'] - 2, (round(vb['x'], 1), round(hb['x'], 1)))
    chk('버튼이 화면 안에 들어옴(넘침 없음)', hb['x'] + hb['width'] <= 390, round(hb['x'] + hb['width'], 1))
    page.screenshot(path=SHOT + '/files-teacher-head.png', clip={'x': 0, 'y': 0, 'width': 390, 'height': 400})

    page.click('#demoFileBtn')
    page.wait_for_selector('#demoFilePick')
    chk('파일 입력 accept', page.get_attribute('#demoFilePick', 'accept') == 'application/pdf,image/*',
        page.get_attribute('#demoFilePick', 'accept'))
    chk('파일 입력 multiple', page.get_attribute('#demoFilePick', 'multiple') is not None)
    page.set_input_files('#demoFilePick', [PNG, PDF])
    page.wait_for_timeout(300)
    chk('고른 파일 안내', '고른 파일 2개' in page.inner_text('#demoFilePicked'), page.inner_text('#demoFilePicked'))
    page.click('#demoFilesUpload')
    toast_wait(page, '자료를 올렸어요')
    page.wait_for_timeout(1500)

    raw = one('c:A:demo:files')
    chk('kv_store c:A:demo:files 저장', bool(raw), raw)
    items = json.loads(raw) if raw else []
    chk('자료 2개', len(items) == 2, len(items))
    chk('이미지 종류 표시', any(i.get('kind') == 'image' for i in items), [i.get('kind') for i in items])
    chk('PDF 종류 표시', any(i.get('kind') == 'pdf' for i in items), [i.get('kind') for i in items])
    chk('경로 규칙 {cls}/files/{timestamp}_{idx}.{ext}',
        all(re.search(r'/demo-videos/A/files/\d{13}_[12]\.(png|pdf)$', i['url']) for i in items),
        [i['url'].split('/demo-videos/')[-1] for i in items])
    img_item = [i for i in items if i['kind'] == 'image'][0]
    pdf_item = [i for i in items if i['kind'] == 'pdf'][0]
    chk('이미지 파일 실제 존재(200)', http_code(img_item['url']) == 200, http_code(img_item['url']))
    chk('PDF 파일 실제 존재(200)', http_code(pdf_item['url']) == 200, http_code(pdf_item['url']))
    chk('PDF content-type application/pdf',
        'application/pdf' in (urllib.request.urlopen(urllib.request.Request(pdf_item['url'], method='HEAD'), timeout=20).headers.get('content-type') or ''),
        urllib.request.urlopen(urllib.request.Request(pdf_item['url'], method='HEAD'), timeout=20).headers.get('content-type'))

    # 화면 표시
    chk('자료 칸 그려짐', page.locator('#demoBody .df-wrap').count() == 1)
    chk('자료 라벨(2개)', '이번 주 자료 · 2개' in page.inner_text('#demoBody .df-label'), page.inner_text('#demoBody .df-label'))
    chk('이미지 미리보기 카드', page.locator('#demoBody .df-item.img .df-thumb').count() == 1)
    chk('이미지 썸네일 로드됨', page.evaluate("(function(){var i=document.querySelector('.df-item.img .df-thumb');return !!i && i.complete && i.naturalWidth>0;})()"))
    pdfa = page.locator('#demoBody .df-item.pdf .df-open')
    chk('PDF 카드 📄 + 파일명', pdfa.inner_text().startswith('📄') and 'test-file.pdf' in pdfa.inner_text(), pdfa.inner_text())
    chk('PDF 카드 target=_blank', page.get_attribute('#demoBody .df-item.pdf .df-open', 'target') == '_blank')
    chk('PDF 카드 rel=noopener', 'noopener' in (page.get_attribute('#demoBody .df-item.pdf .df-open', 'rel') or ''))
    chk('PDF 카드 href = 저장된 주소', page.get_attribute('#demoBody .df-item.pdf .df-open', 'href') == pdf_item['url'])
    chk('다른 반 자료 없음(B반)', one('c:B:demo:files') is None)
    page.screenshot(path=SHOT + '/files-A-teacher.png')

    # 라이트박스
    page.click('#demoBody .df-item.img .df-open')
    page.wait_for_selector('#demoLb', timeout=5000)
    page.wait_for_timeout(500)
    chk('라이트박스 열림', page.locator('#demoLb').is_visible())
    chk('라이트박스 사진 = 올린 사진', page.get_attribute('#demoLbImg', 'src') == img_item['url'])
    lb = page.locator('#demoLbImg').bounding_box()
    chk('사진이 크게(화면 폭 대부분) 보임', lb['width'] >= 300, round(lb['width'], 1))
    page.screenshot(path=SHOT + '/files-lightbox.png')
    page.click('#demoLbClose')
    page.wait_for_timeout(300)
    chk('닫기로 라이트박스 닫힘', page.locator('#demoLb').count() == 0)

    # ── 학생 화면: 자료가 보이고 삭제 버튼은 없어야 ──
    ctx_s = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                          locale='ko-KR', timezone_id='Asia/Seoul')
    ps = ctx_s.new_page()
    ps.on('pageerror', lambda e: errs.append('student: ' + str(e)))
    ps.goto(URL, wait_until='load')
    ps.wait_for_selector('html[data-boot="ready"]', timeout=25000)
    ps.wait_for_timeout(400)
    ps.click('#lGoReg'); pass_entry_any(ps)
    ps.fill('#lRegName', '자료테스트')
    ps.fill('#lRegPhone', '010-9999-0000')
    ps.click('#lRegOk')
    ps.wait_for_selector('#sheetEl:not([hidden])', timeout=15000)
    ps.wait_for_timeout(1800)
    chk('학생: A반 자료 2개 보임', ps.locator('#demoBody .df-item').count() == 2, ps.locator('#demoBody .df-item').count())
    chk('학생: 이미지 미리보기 보임', ps.locator('#demoBody .df-item.img .df-thumb').count() == 1)
    chk('학생: PDF 카드 보임', ps.locator('#demoBody .df-item.pdf').count() == 1)
    chk('학생: 삭제 버튼 없음', ps.locator('#demoBody .df-del').count() == 0)
    chk('학생: 올리기 버튼 숨김', ps.locator('#demoFileBtn').count() == 0 or not ps.locator('#demoFileBtn').is_visible())
    chk('학생: 제목 수정·영상 삭제 없음', ps.locator('#demoTitleEdit').count() == 0 and ps.locator('#demoVideoDel').count() == 0)
    ps.click('#demoBody .df-item.img .df-open')
    ps.wait_for_selector('#demoLb', timeout=5000)
    chk('학생: 라이트박스 열림', ps.locator('#demoLb').is_visible())
    ps.screenshot(path=SHOT + '/files-A-student-lightbox.png')
    ps.click('#demoLbClose')
    ps.wait_for_timeout(300)
    chk('학생: 알람 버튼 보임', ps.locator('#alarmBtn').is_visible())
    ps.screenshot(path=SHOT + '/files-A-student.png')
    chk('학생: JS 오류 없음', not [e for e in errs if e.startswith('student')], errs)
    ctx_s.close()
    rest('DELETE', 'key=eq.' + urllib.parse.quote('c:A:stu:0:name'))
    rest('DELETE', 'key=eq.' + urllib.parse.quote('c:A:stu:0:phone'))

    # ── B반으로 전환: A반 자료 안 보임 ──
    page.click('#classBar .cls-chip[data-cls="B"]')
    page.wait_for_timeout(2600)
    chk('B반: 자료 칸 없음', page.locator('#demoBody .df-wrap').count() == 0)
    chk('B반: 자료 라벨 없음', page.inner_text('#demoBody').count('이번 주 자료') == 0, page.inner_text('#demoBody')[:60])
    page.screenshot(path=SHOT + '/files-B-empty.png')
    page.click('#classBar .cls-chip[data-cls="A"]')
    page.wait_for_timeout(2600)
    chk('A반 돌아오면 자료 다시 보임', page.locator('#demoBody .df-item').count() == 2, page.locator('#demoBody .df-item').count())

    # 라이트박스 열고 반 전환 → 닫히는지 (라이트박스가 화면을 덮어 탭으로는 못 누르므로 스크립트로 반 전환)
    page.click('#demoBody .df-item.img .df-open')
    page.wait_for_selector('#demoLb')
    page.evaluate("document.querySelector('#classBar .cls-chip[data-cls=\"B\"]').click()")
    page.wait_for_timeout(2600)
    chk('반 전환 시 라이트박스 닫힘', page.locator('#demoLb').count() == 0)
    chk('반 전환 뒤 body 스크롤 복구', page.evaluate("document.body.style.overflow") in ('', 'visible'),
        page.evaluate("document.body.style.overflow"))
    page.click('#classBar .cls-chip[data-cls="A"]')
    page.wait_for_timeout(2600)

    # ── 영상 올리고 제목 수정·삭제 ──
    page.click('#demoVid')
    page.wait_for_selector('#demoVidFile')
    page.set_input_files('#demoVidFile', MP4)
    page.fill('#demoVidTitle', 'A반 시범 · 처음 제목')
    page.click('#demoVidUpload')
    toast_wait(page, '영상을 올렸어요')
    page.wait_for_timeout(1600)
    a_vid = one('c:A:demo:videoUrl')
    chk('A반 영상 업로드', bool(a_vid) and 'demo-videos' in (a_vid or ''), a_vid)
    chk('제목 수정 버튼 바로 보임', page.locator('#demoTitleEdit').is_visible())
    chk('영상 삭제 버튼 바로 보임', page.locator('#demoVideoDel').is_visible())
    chk('제목 수정 버튼 글자', page.inner_text('#demoTitleEdit') == '제목 수정', page.inner_text('#demoTitleEdit'))
    chk('영상 삭제 버튼 글자', page.inner_text('#demoVideoDel') == '영상 삭제', page.inner_text('#demoVideoDel'))
    page.locator('#demoBody').screenshot(path=SHOT + '/video-tools.png')

    page.click('#demoTitleEdit')
    page.wait_for_selector('#demoTitleIn')
    chk('제목 수정 입력칸에 지금 제목', page.input_value('#demoTitleIn') == 'A반 시범 · 처음 제목', page.input_value('#demoTitleIn'))
    page.fill('#demoTitleIn', 'A반 시범 · 고친 제목')
    page.click('#demoTitleSave')
    toast_wait(page, '제목을 바꿨어요', timeout=8000)
    page.wait_for_timeout(1200)
    chk('kv_store 제목 바뀜', one('c:A:demo:videoTitle') == 'A반 시범 · 고친 제목', one('c:A:demo:videoTitle'))
    chk('카드 부제에 고친 제목', 'A반 시범 · 고친 제목' in page.inner_text('#demoBody'), page.inner_text('#demoBody')[:120])
    page.locator('#demoBody').screenshot(path=SHOT + '/video-title-edited.png')

    page.click('#demoVideoDel')
    page.wait_for_timeout(300)
    chk('1차 클릭: 정말 삭제할까요?', page.inner_text('#demoVideoDel') == '정말 삭제할까요?', page.inner_text('#demoVideoDel'))
    chk('1차 클릭에는 지워지지 않음', one('c:A:demo:videoUrl') == a_vid)
    page.locator('#demoBody').screenshot(path=SHOT + '/video-del-armed.png')
    page.click('#demoVideoDel')
    toast_wait(page, '올린 영상을 지웠어요', timeout=8000)
    page.wait_for_timeout(1500)
    chk('영상 키 삭제', one('c:A:demo:videoUrl') is None, one('c:A:demo:videoUrl'))
    chk('제목 키 삭제', one('c:A:demo:videoTitle') is None, one('c:A:demo:videoTitle'))
    chk('Storage 영상 파일 삭제(404)', http_code(a_vid) in (404, 400), http_code(a_vid))
    chk('A반은 기본 영상으로 돌아감', page.locator('#demoBody .demo-play').count() == 1)
    chk('영상 삭제 버튼 사라짐(올린 영상 없음)', page.locator('#demoVideoDel').count() == 0)
    chk('자료는 그대로', page.locator('#demoBody .df-item').count() == 2, page.locator('#demoBody .df-item').count())

    # ── 자료 개별 삭제 (2차 확인) ──
    page.locator('#demoBody .df-item.pdf .df-del').click()
    page.wait_for_timeout(300)
    chk('자료 삭제 1차: 정말 삭제?', page.inner_text('#demoBody .df-item.pdf .df-del') == '정말 삭제?',
        page.inner_text('#demoBody .df-item.pdf .df-del'))
    page.locator('#demoBody .df-item.pdf .df-del').screenshot(path=SHOT + '/file-del-armed.png')
    page.locator('#demoBody .df-item.pdf .df-del').click()
    toast_wait(page, '자료를 지웠어요', timeout=8000)
    page.wait_for_timeout(1500)
    left = json.loads(one('c:A:demo:files') or '[]')
    chk('PDF만 삭제되어 1개 남음', len(left) == 1 and left[0]['kind'] == 'image', left)
    chk('PDF Storage 파일 삭제(404)', http_code(pdf_item['url']) in (404, 400), http_code(pdf_item['url']))
    chk('화면에 이미지 1장만', page.locator('#demoBody .df-item').count() == 1)
    chk('라벨 1개로 갱신', '이번 주 자료 · 1개' in page.inner_text('#demoBody .df-label'), page.inner_text('#demoBody .df-label'))

    # 마지막 자료까지 지우면 칸이 사라져야
    page.locator('#demoBody .df-item.img .df-del').click()
    page.wait_for_timeout(200)
    page.locator('#demoBody .df-item.img .df-del').click()
    page.wait_for_timeout(2200)
    chk('자료 키 삭제', one('c:A:demo:files') is None, one('c:A:demo:files'))
    chk('자료 없으면 칸 숨김', page.locator('#demoBody .df-wrap').count() == 0)
    page.screenshot(path=SHOT + '/files-empty-again.png')

    # ── 매일 알람 .ics ──
    chk('알람 버튼 보임', page.locator('#alarmBtn').is_visible())
    chk('알람 버튼 글자', page.inner_text('#alarmBtn') == '⏰ 매일 12시·6시 연습 알람 추가', page.inner_text('#alarmBtn'))
    ab = page.locator('#alarmBtn').bounding_box()
    chk('알람 버튼이 화면 폭 안', ab['x'] >= 0 and ab['x'] + ab['width'] <= 390.5, round(ab['x'] + ab['width'], 1))
    with page.expect_download(timeout=15000) as dl:
        page.click('#alarmBtn')
    d = dl.value
    chk('내려받은 파일 이름', d.suggested_filename == 'instrument-practice-alarm.ics', d.suggested_filename)
    path = d.path()
    ics = open(path, encoding='utf-8', newline='').read()
    chk('BEGIN:VCALENDAR', ics.startswith('BEGIN:VCALENDAR'), ics[:40])
    chk('VERSION:2.0', 'VERSION:2.0' in ics)
    chk('PRODID:-//Guitar Practice//KR', 'PRODID:-//Guitar Practice//KR' in ics)
    chk('TZID=Asia/Seoul 명시', 'TZID:Asia/Seoul' in ics and 'DTSTART;TZID=Asia/Seoul' in ics)
    chk('VTIMEZONE 포함', 'BEGIN:VTIMEZONE' in ics and 'TZOFFSETTO:+0900' in ics)
    chk('정오 12:00 이벤트(T120000)', 'T120000' in ics)
    chk('저녁 18:00 이벤트(T180000)', 'T180000' in ics)
    chk('RRULE:FREQ=DAILY 2개', ics.count('RRULE:FREQ=DAILY') == 2, ics.count('RRULE:FREQ=DAILY'))
    chk('VALARM 2개', ics.count('BEGIN:VALARM') == 2, ics.count('BEGIN:VALARM'))
    chk('TRIGGER:-PT0M', ics.count('TRIGGER:-PT0M') == 2, ics.count('TRIGGER:-PT0M'))
    chk('ACTION:DISPLAY', ics.count('ACTION:DISPLAY') == 2, ics.count('ACTION:DISPLAY'))
    chk('SUMMARY 낮 12시', 'SUMMARY:🎵 악기 연습 시간 (낮 12시)' in ics, [l for l in ics.split('\r\n') if l.startswith('SUMMARY')])
    chk('SUMMARY 저녁 6시', 'SUMMARY:🎵 악기 연습 시간 (저녁 6시)' in ics)
    chk('DESCRIPTION 문구', ics.count('악기 연습 수첩에서 오늘 연습 도장을 찍어 보세요!') == 2, ics.count('악기 연습 수첩에서 오늘 연습 도장을 찍어 보세요!'))
    chk('CRLF 줄바꿈', '\r\n' in ics and '\n\n' not in ics)
    chk('VEVENT 2개 / VCALENDAR 닫힘', ics.count('BEGIN:VEVENT') == 2 and ics.rstrip().endswith('END:VCALENDAR'), ics[-40:].replace('\r\n', ' | '))
    chk('10분 길이(DTEND)', ics.count('T121000') == 1 and ics.count('T181000') == 1)
    toast_wait(page, '캘린더 파일을 내려받았어요', timeout=6000)
    chk('안내 토스트', '추가’를 누르시면 매일 12시·6시 알림이 등록됩니다' in toast(page), toast(page))
    page.screenshot(path=SHOT + '/alarm-toast.png')
    open('/workspace/work/guitar-practice-web/build/tmp/sample-alarm.ics', 'w', encoding='utf-8', newline='').write(ics)

    # ── 학생 화면 확인(로그아웃 후 학생으로) ──
    page.click('#changeMe')
    page.wait_for_timeout(800)
    chk('학생 화면: 알람 버튼 그대로 있음', page.locator('#alarmBtn').is_visible() if page.locator('#sheetEl').is_visible() else True)
    chk('JS 오류 없음(전체)', not errs, errs[:5])
    ctx.close()
    b.close()

# ── 정리 ──
purge_all()
chk('정리: kv_store demo:files 비었음', all(one('c:%s:demo:files' % c) is None for c in ('A', 'B', 'C')))
chk('정리: kv_store demo:videoUrl 비었음', all(one('c:%s:demo:videoUrl' % c) is None for c in ('A', 'B', 'C')))
left_files = []
for c in ('A', 'B', 'C'):
    left_files += [(c, r.get('name')) for r in storage_list(c + '/files') if r.get('name')]
chk('정리: demo-videos 버킷의 files 비었음', not left_files, left_files)

bad = [r for r in results if not r[1]]
print('=== %d/%d PASS ===' % (len(results) - len(bad), len(results)))
for n, ok, dd in bad:
    print('  FAIL:', n, '|', dd)
sys.exit(1 if bad else 0)
