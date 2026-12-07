#!/usr/bin/env python3
"""배포판 실측: 학생 등록 · 공용 저장 · 선생님 모드 · 월말 평가 · 웹 녹음"""
import json, urllib.request
from playwright.sync_api import sync_playwright

URL = 'https://jesusbonkor.github.io/Guitar-practice/'
SUPA = 'https://iprekzbmihikvpabeems.supabase.co'
KEY = 'sb_publishable_iux0uH1posnEOJhbFl8UbQ_lMARmWXB'
SHOT = 'build/shots'

res = []
def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d else ''))

def db(path):
    req = urllib.request.Request(SUPA + path, headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=20).read().decode() or '[]')

def wait_picker(pg):
    pg.wait_for_function("() => { const p=document.getElementById('picker'); return p && !p.hidden; }", timeout=25000)

with sync_playwright() as p:
    br = p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])

    # ── 1. 학생 자기 등록 ──
    c1 = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                        locale='ko-KR', timezone_id='Asia/Seoul')
    pg = c1.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until='load')
    wait_picker(pg)
    chk('로드 JS 오류 없음', not errs, errs)
    chk('처음에 이름 고르기 창', pg.is_visible('#picker'))
    chk('prompt: 링크 없음', pg.locator('a[href^="prompt:"]').count() == 0)
    chk('A/B/C반 칩 3개(본문)', pg.locator('#classBar .cls-chip').count() == 3)
    chk('A/B/C반 칩 3개(로그인창)', pg.locator('#pickerClassBar .cls-chip').count() == 3)

    pg.click('#pickNew')
    pg.fill('#regName', '김하늘')
    pg.fill('#regPhone', '010-1234-5678')
    pg.click('#regOk')
    pg.wait_for_timeout(1200)
    who = pg.inner_text('#whoName')
    chk('등록 후 바로 입장', '김하늘' in who, who)
    chk('내 카드가 맨 위', pg.eval_on_selector('.card', 'e => e.getAttribute("data-i")') == '0')
    chk('이름 고르기 창 닫힘', not pg.is_visible('#picker'))

    # 오늘(화) 도장 찍기
    pg.locator(".card[data-i='0'] .day").nth(1).locator('.stampbtn').click()
    pg.wait_for_timeout(1500)
    on = pg.locator(".card[data-i='0'] .day").nth(1).locator('.stampbtn').get_attribute('class')
    chk('오늘 도장 찍힘(화면)', 'on' in on, on)
    rows = db('/rest/v1/kv_store?select=key,value&key=like.c:A:tick:0:*')
    chk('도장이 공용 저장소에 저장됨', any(r['key'] == 'c:A:tick:0:2026-12-08' for r in rows), rows)

    # 다른 학생 카드 보호(등록된 친구 없음 → 내 카드만)
    chk('학생 모드: 남의 카드 없음', pg.locator('.card').count() == 1, pg.locator('.card').count())
    chk('학생 모드: 평가 ✎ 버튼 없음', pg.locator('.trow').first.is_hidden())
    pg.screenshot(path=f'{SHOT}/01-student-390.png', full_page=False)

    # ── 2. 새 브라우저(시크릿)에서 본인 확인 후 같은 도장 보임 ──
    c2 = br.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
    pg2 = c2.new_page(); errs2 = []
    pg2.on('pageerror', lambda e: errs2.append(str(e)))
    pg2.goto(URL, wait_until='load')
    wait_picker(pg2)
    names = pg2.inner_text('#pickerList')
    chk('새 창에서 등록된 이름 보임', '김하늘' in names, names[:60].replace('\n', ' / '))
    chk('새 창 JS 오류 없음', not errs2, errs2)
    pg2.locator('#pickerList .pick-row').first.click()
    pg2.fill('#authPhone', '5678')
    pg2.click('#authOk')
    pg2.wait_for_timeout(1500)
    who2 = pg2.inner_text('#whoName')
    on2 = pg2.locator(".card[data-i='0'] .day").nth(1).locator('.stampbtn').get_attribute('class')
    chk('뒤 4자리로 본인 확인 통과', '김하늘' in who2, who2)
    chk('새 창에서 방금 찍은 도장이 그대로 보임', 'on' in on2, on2)
    pg2.screenshot(path=f'{SHOT}/02-shared-desktop.png', full_page=False)

    # ── 3. 선생님 모드 (PIN 2561) ──
    c3 = br.new_context(viewport={'width': 1280, 'height': 1100}, locale='ko-KR', timezone_id='Asia/Seoul')
    pg3 = c3.new_page(); errs3 = []
    pg3.on('pageerror', lambda e: errs3.append(str(e)))
    pg3.goto(URL, wait_until='load')
    wait_picker(pg3)
    pg3.click('#pickTeacher')
    pg3.fill('#tPin', '9999')
    pg3.click('#tOk'); pg3.wait_for_timeout(400)
    chk('틀린 PIN은 거부', pg3.is_visible('#tErr'))
    pg3.fill('#tPin', '2561')
    pg3.click('#tOk')
    pg3.wait_for_timeout(1500)
    who3 = pg3.inner_text('#whoName')
    chk('선생님 모드 입장', '선생님 모드' in who3, who3)
    chk('선생님 모드 JS 오류 없음', not errs3, errs3)
    chk('등록 학생 카드 + 평가 버튼', pg3.locator('.eval-btn').count() >= 1, pg3.locator('.eval-btn').count())
    chk('전화번호 가림 표시', '****' in pg3.inner_text('.phone-row'), pg3.inner_text('.phone-row').replace('\n', ' '))
    chk('선생님: 빈 자리 접기 있음', pg3.locator('.empty-fold').count() == 1)
    chk('선생님: 가짜 도장 줄 없음(내 카드 없음)', pg3.locator('.card.me').count() == 0)

    # 평가 도장 찍기
    pg3.locator('.eval-btn').first.click()
    pg3.wait_for_timeout(400)
    chk('평가 시트 열림', pg3.is_visible('#evalModal'))
    pg3.locator('.ebadge').first.click()
    pg3.fill('#evalNote', '코드 전환이 늘었어요')
    pg3.click('#evalSave')
    pg3.wait_for_timeout(1200)
    chk('평가 도장 카드에 찍힘', pg3.locator('.mark').first.is_visible())
    er = db('/rest/v1/kv_store?select=key,value&key=like.c:A:eval:0:*')
    chk('평가가 공용 저장소에 저장됨', any('badge' in r['key'] for r in er), er)
    pg3.screenshot(path=f'{SHOT}/03-teacher-desktop.png', full_page=False)

    # ── 4. 🍇 월말 평가 ──
    pg3.click('#tabMonth')
    pg3.wait_for_timeout(900)
    chk('월말 평가 화면', pg3.is_visible('#viewMonth') and not pg3.is_visible('#viewWeek'))
    chk('12월 포도송이 카드', pg3.locator('.gcard').count() == 1, pg3.locator('.gcard').count())
    txt = pg3.inner_text('.gcard')
    chk('포도송이 요약(1알)', '1알' in txt, txt.replace('\n', ' | '))
    n_circ = pg3.locator('.gcard svg circle').count()
    chk('12월 31알 + 하이라이트', n_circ >= 31, n_circ)
    ripe = pg3.locator('.gcard svg circle[fill^="url(#gRipe)"]').count()
    chk('도장 찍은 날 = 익은 알 1개', ripe == 1, ripe)
    chk('월 합계 줄', '12월 합계' in pg3.inner_text('#monthSum'), pg3.inner_text('#monthSum'))
    pg3.screenshot(path=f'{SHOT}/04-month-desktop.png', full_page=False)
    lab1 = pg3.inner_text('#monthLabel')
    pg3.click('#prevMonth'); pg3.wait_for_timeout(500)
    lab2 = pg3.inner_text('#monthLabel')
    chk('월 이동', lab1 != lab2 and '11월' in lab2, (lab1, lab2))

    c4 = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    pg4 = c4.new_page()
    pg4.goto(URL, wait_until='load')
    wait_picker(pg4)
    pg4.locator('#pickerList .pick-row').first.click()
    pg4.fill('#authPhone', '5678'); pg4.click('#authOk')
    pg4.wait_for_timeout(1200)
    pg4.click('#tabMonth'); pg4.wait_for_timeout(800)
    chk('390px 월말 평가 2열 카드', pg4.locator('.gcard').count() == 1)
    pg4.screenshot(path=f'{SHOT}/05-month-390.png', full_page=False)

    # ── 5. 웹 마이크 녹음 ──
    try:
        pg4.click('#tabWeek'); pg4.wait_for_timeout(600)
        pg4.locator('.card').first.locator('.rec-btn').click()
        pg4.wait_for_timeout(2200)
        lbl = pg4.locator('.card').first.locator('.rec-btn').inner_text()
        chk('녹음 중 표시', '녹음 중' in lbl, lbl)
        pg4.locator('.card').first.locator('.rec-btn').click()
        pg4.wait_for_timeout(2500)
        has = pg4.locator('.card').first.locator('.rec').inner_text()
        chk('녹음 저장됨', '다시 녹음' in has, has.replace('\n', ' | ')[:90])
        am = db('/rest/v1/kv_store?select=key,value&key=like.c:A:ameta:0')
        chk('녹음 정보 저장', len(am) == 1, am)
        au = db('/rest/v1/kv_store?select=key&key=eq.c:A:audio:0')
        chk('녹음 본문 저장', len(au) == 1, au)
        pg4.screenshot(path=f'{SHOT}/06-record-390.png', full_page=False)
    except Exception as e:
        chk('녹음 테스트', False, repr(e)[:160])

    # ── 6. 반 분리 + 친구 카드 보호 ──
    c5 = br.new_context(viewport={'width': 1280, 'height': 1000}, locale='ko-KR', timezone_id='Asia/Seoul')
    pg5 = c5.new_page(); e5 = []
    pg5.on('pageerror', lambda e: e5.append(str(e)))
    pg5.goto(URL, wait_until='load'); wait_picker(pg5)
    pg5.locator('#pickerClassBar .cls-chip').nth(1).click()
    pg5.wait_for_timeout(1800)
    chk('로그인 창에서 반 전환(B반)', 'B반' in pg5.inner_text('#pickerCls'), pg5.inner_text('#pickerCls'))
    chk('B반은 빈 자리만', '김하늘' not in pg5.inner_text('#pickerList'))
    pg5.click('#pickNew'); pg5.fill('#regName', '박바다'); pg5.fill('#regPhone', '010-2222-3333'); pg5.click('#regOk')
    pg5.wait_for_timeout(1600)
    chk('B반 등록 후 바로 입장', '박바다' in pg5.inner_text('#whoName'), pg5.inner_text('#whoName'))
    chk('B반에는 A반 도장 없음', pg5.locator(".card[data-i='0'] .stampbtn.on").count() == 0)
    chk('키 이름에 반 구분(c:B:)', len(db('/rest/v1/kv_store?select=key&key=like.c:B:stu:0:*')) >= 2)

    # A반 두 번째 학생 등록 → 친구 카드가 보이고 수정은 막힘
    pg5.click('#changeMe')
    pg5.locator('#pickerClassBar .cls-chip').nth(0).click()
    pg5.wait_for_timeout(1800)
    pg5.click('#pickNew'); pg5.fill('#regName', '이산'); pg5.fill('#regPhone', '010-4444-5555'); pg5.click('#regOk')
    pg5.wait_for_timeout(1600)
    chk('A반 카드 2장(나 + 친구)', pg5.locator('.card').count() == 2, pg5.locator('.card').count())
    other = pg5.locator(".card[data-i='0']")
    chk('친구 카드 요일 도장 막힘', other.locator('.stampbtn').first.is_disabled())
    chk('친구 카드 녹음 버튼 없음', other.locator('.rec-btn').is_hidden())
    chk('내 카드(data-i=1)는 수정 가능', not pg5.locator(".card[data-i='1'] .stampbtn").first.is_disabled())
    chk('반 분리 테스트 JS 오류 없음', not e5, e5)
    pg5.screenshot(path=f'{SHOT}/07-classmate-desktop.png', full_page=False)

    br.close()

print('\n== 요약: %d 통과 / %d 실패' % (sum(1 for r in res if r[1]), sum(1 for r in res if not r[1])))
