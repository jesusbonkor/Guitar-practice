#!/usr/bin/env python3
"""다른 반 기록을 건드리지 않는지 확인: A반 학생을 B반으로 옮기고/내보내도 C반 학생은 그대로."""
import json, os, re, sys, time, urllib.parse, urllib.request
from playwright.sync_api import sync_playwright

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
TODAY = '2026-12-08'
res = []
def chk(n, c, d=''):
    res.append((n, bool(c), d)); print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))
def hdr(extra=None):
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY}
    if extra: h.update(extra)
    return h
def rest(method, q='', body=None, extra=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(SUPA + ('?' + q if q else ''), data=data, method=method, headers=hdr(extra))
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode()
    return json.loads(raw) if raw.strip() else []
def one(k):
    r = rest('GET', 'select=value&key=eq.' + urllib.parse.quote(k))
    return r[0]['value'] if r else None
def put(rows):
    rest('POST', 'on_conflict=key', rows, {'Content-Type': 'application/json', 'Prefer': 'resolution=merge-duplicates,return=minimal'})

# 시험용 학생 두 명: A반 0번(옮길 학생), C반 1번(건드리면 안 되는 학생)
put([{'key': 'c:A:stu:0:name', 'value': '옮김점검'}, {'key': 'c:A:stu:0:phone', 'value': '01000000002'},
     {'key': 'c:C:stu:1:name', 'value': 'C반점검'}, {'key': 'c:C:stu:1:phone', 'value': '01000000001'},
     {'key': 'c:C:tick:1:' + TODAY, 'value': '1'}])
chk('준비: A반 0번·C반 1번 생성', one('c:A:stu:0:phone') == '01000000002' and one('c:C:stu:1:phone') == '01000000001')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='load')
    page.wait_for_selector('html[data-boot="ready"]', timeout=20000)
    page.click('#lGoTeacher'); page.wait_for_selector('#lTeacher:not([hidden])')
    page.fill('#lTPin', '2561'); page.click('#lTOk')
    page.wait_for_selector('#sheetEl:not([hidden])'); page.wait_for_timeout(1600)

    # 1) A반 → B반 전학
    page.click('#roster .card[data-i="0"] .move-btn')
    page.wait_for_selector('#moveModal:not([hidden])'); page.wait_for_timeout(1500)
    page.click('#moveList .mlcs[data-cls="B"]'); page.click('#moveOk')
    page.wait_for_function("document.getElementById('toast').textContent.indexOf('옮겼어요') >= 0", timeout=20000)
    page.wait_for_timeout(1200)
    chk('전학: A반 0번 비었움', one('c:A:stu:0:phone') is None)
    chk('전학: B반 0번으로 이동', one('c:B:stu:0:phone') == '01000000002', one('c:B:stu:0:name'))
    chk('전학: C반 1번 이름 그대로', one('c:C:stu:1:name') == 'C반점검', one('c:C:stu:1:name'))
    chk('전학: C반 1번 전화번호 그대로', one('c:C:stu:1:phone') == '01000000001', one('c:C:stu:1:phone'))
    chk('전학: C반 1번 도장 그대로', one('c:C:tick:1:' + TODAY) == '1', one('c:C:tick:1:' + TODAY))

    # 2) B반에서 내보내기
    page.click('#classBar .cls-chip[data-cls="B"]'); page.wait_for_timeout(2400)
    page.click('#roster .card[data-i="0"] .phone-reset')
    page.wait_for_selector('#expModal:not([hidden])', timeout=8000)
    page.click('#expOk')
    page.wait_for_function("document.getElementById('toast').textContent.indexOf('내보냈어요') >= 0", timeout=20000)
    page.wait_for_timeout(1200)
    chk('내보내기: B반 0번 모두 삭제', one('c:B:stu:0:phone') is None and one('c:B:stu:0:name') is None)
    chk('내보내기: C반 1번 이름 그대로', one('c:C:stu:1:name') == 'C반점검', one('c:C:stu:1:name'))
    chk('내보내기: C반 1번 전화번호 그대로', one('c:C:stu:1:phone') == '01000000001', one('c:C:stu:1:phone'))
    chk('내보내기: C반 1번 도장 그대로', one('c:C:tick:1:' + TODAY) == '1', one('c:C:tick:1:' + TODAY))
    chk('JS 오류 없음', not errs, errs)
    b.close()

# 정리
ks = [k['key'] for k in rest('GET', 'select=key&key=like.' + urllib.parse.quote('c:*') + '&limit=1000')
      if re.match(r'^c:[ABC]:(stu:1|cnt:1|cntTime:1|tick:1|eval:1|audio:1|ameta:1)', k['key'])]
if ks:
    rest('DELETE', 'key=in.' + urllib.parse.quote('(' + ','.join('"%s"' % k for k in ks) + ')'))
bad = [r for r in res if not r[1]]
print('=== %d/%d PASS ===' % (len(res) - len(bad), len(res)))
sys.exit(1 if bad else 0)
