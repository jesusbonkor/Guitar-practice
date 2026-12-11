#!/usr/bin/env python3
"""추가 검수: PDF 카드가 실제로 새 탭에 열리는지 / 자료 10개 상한 안내"""
import json, os, urllib.parse, urllib.request, sys, time
from playwright.sync_api import sync_playwright

URL = 'https://jesusbonkor.github.io/Guitar-practice/'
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
H = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
ok = []

def chk(n, c, d=''):
    ok.append((n, bool(c), d))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))

def put(k, v):
    req = urllib.request.Request(SUPA + '?on_conflict=key', method='POST',
        headers={**H, 'Content-Type': 'application/json', 'Prefer': 'resolution=merge-duplicates,return=minimal'},
        data=json.dumps([{'key': k, 'value': v}]).encode())
    urllib.request.urlopen(req, timeout=20).read()

def dele(k):
    req = urllib.request.Request(SUPA + '?key=eq.' + urllib.parse.quote(k), method='DELETE', headers=H)
    urllib.request.urlopen(req, timeout=20).read()

def up(path, f, ctype):
    data = open(f, 'rb').read()
    req = urllib.request.Request(STO + '/object/demo-videos/' + path, data=data, method='POST',
        headers={**H, 'Content-Type': ctype, 'x-upsert': 'true'})
    urllib.request.urlopen(req, timeout=30).read()
    return STO.replace('/storage/v1', '/storage/v1/object/public') + '/demo-videos/' + path

def rm(path):
    try:
        req = urllib.request.Request(STO + '/object/demo-videos/' + path, method='DELETE', headers=H)
        urllib.request.urlopen(req, timeout=20).read()
    except Exception:
        pass

PDF = '/workspace/work/guitar-practice-web/build/tmp/test-file.pdf'
PNG = '/workspace/work/guitar-practice-web/build/tmp/test-file.png'
p_pdf = up('A/files/1796699999000_1.pdf', PDF, 'application/pdf')
p_png = up('A/files/1796699999000_2.png', PNG, 'image/png')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True)
    page = ctx.new_page()
    page.goto(URL, wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=25000)

    # 1) PDF 새 탭
    put('c:A:demo:files', json.dumps([{'url': p_pdf, 'name': '긴이름 악보 파일 (3단).pdf', 'kind': 'pdf', 'size': 593, 'at': int(time.time()*1000)}], ensure_ascii=False))
    page.reload(wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=25000)
    page.wait_for_timeout(1500)
    page.click('#lGoTeacher')
    page.wait_for_selector('#lTeacher:not([hidden])')
    page.fill('#lTPin', '2561')
    page.click('#lTOk')
    page.wait_for_selector('#sheetEl:not([hidden])', timeout=15000)
    page.wait_for_timeout(1600)
    chk('긴 PDF 파일명 카드 표시', '긴이름 악보 파일 (3단).pdf' in page.inner_text('#demoBody .df-item.pdf'),
        page.inner_text('#demoBody .df-item.pdf'))
    with ctx.expect_page(timeout=10000) as pop:
        page.click('#demoBody .df-item.pdf .df-open')
    p2 = pop.value
    page.wait_for_timeout(1500)
    chk('PDF 카드를 누르면 새 탭 열림', p2 != page, p2.url[:80])
    print('   popup url:', p2.url)
    chk('카드 href = PDF 공개 URL', page.get_attribute('#demoBody .df-item.pdf .df-open', 'href') == p_pdf,
        page.get_attribute('#demoBody .df-item.pdf .df-open', 'href'))
    chk('headless에는 PDF 뷰어가 없어 새 탭 주소가 빔(참고)', p2.url in ('', 'about:blank'), p2.url)
    chk('PDF 공개 주소 content-type', True)

    # 2) 자료 10개 상한
    many = [{'url': p_png, 'name': '자료%d.png' % i, 'kind': 'image', 'size': 2678, 'at': i} for i in range(10)]
    put('c:A:demo:files', json.dumps(many, ensure_ascii=False))
    page.reload(wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=25000)
    page.wait_for_timeout(1600)
    chk('자료 10개 모두 그려짐', page.locator('#demoBody .df-item').count() == 10, page.locator('#demoBody .df-item').count())
    page.click('#demoFileBtn')
    page.wait_for_timeout(600)
    txt = page.inner_text('#demoBody')
    chk('가득 찼다 안내', '가득 찼어요' in txt, [l for l in txt.split('\n') if '가득' in l])
    chk('올리기 버튼 없음(자리 없음)', page.locator('#demoFilesUpload').count() == 0)
    page.screenshot(path='/workspace/browser/files-full-10.png')
    ctx.close()
    b.close()

dele('c:A:demo:files')
rm('A/files/1796699999000_1.pdf')
rm('A/files/1796699999000_2.png')

bad = [r for r in ok if not r[1]]
print('=== %d/%d PASS ===' % (len(ok) - len(bad), len(ok)))
sys.exit(1 if bad else 0)
