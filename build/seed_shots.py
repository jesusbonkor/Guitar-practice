#!/usr/bin/env python3
"""월말 평가 화면 확인용 임시 데이터 + 스크린샷 (확인 뒤 삭제)"""
import json, urllib.request, datetime
from playwright.sync_api import sync_playwright

URL = 'https://jesusbonkor.github.io/Guitar-practice/'
SUPA = 'https://iprekzbmihikvpabeems.supabase.co'
KEY = 'sb_publishable_iux0uH1posnEOJhbFl8UbQ_lMARmWXB'
SHOT = 'build/shots'
NAMES = ['김하늘', '이산', '박바다', '최별', '정하람', '한결', '오솔', '윤슬']

def post(rows):
    req = urllib.request.Request(SUPA + '/rest/v1/kv_store?on_conflict=key',
        data=json.dumps(rows).encode(), method='POST',
        headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json',
                 'Prefer': 'resolution=merge-duplicates,return=minimal'})
    urllib.request.urlopen(req, timeout=30).read()

def wipe():
    for pat in ['like.c:*', 'like.teacher*']:
        req = urllib.request.Request(SUPA + '/rest/v1/kv_store?key=' + pat, method='DELETE',
            headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY})
        urllib.request.urlopen(req, timeout=30).read()

now = datetime.datetime.now(datetime.timezone.utc).isoformat()
rows = []
for i, nm in enumerate(NAMES):
    rows.append({'key': f'c:A:stu:{i}:name', 'value': nm, 'updated_at': now})
    rows.append({'key': f'c:A:stu:{i}:phone', 'value': '0100000%04d' % (1000 + i), 'updated_at': now})
    for d in range(1, 9):
        date = f'2026-12-{d:02d}'
        play = (d * 3 + i * 2) % 5
        if play:
            rows.append({'key': f'c:A:cnt:{i}:{date}', 'value': str(play), 'updated_at': now})
        if play >= 2 and (d + i) % 4 != 3:
            rows.append({'key': f'c:A:tick:{i}:{date}', 'value': '1', 'updated_at': now})
    if i % 3 == 0:
        rows.append({'key': f'c:A:eval:0:2026-12-07:badge', 'value': 'great', 'updated_at': now})
        rows.append({'key': f'c:A:eval:{i}:2026-12-07:badge', 'value': 'good', 'updated_at': now})
post(list({r['key']: r for r in rows}.values()))
print('seeded', len({r['key'] for r in rows}))

with sync_playwright() as p:
    b = p.chromium.launch()
    # 선생님 · 넓은 화면
    c = b.new_context(viewport={'width': 1440, 'height': 1200}, device_scale_factor=1, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = c.new_page()
    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => !document.getElementById('picker').hidden", timeout=25000)
    pg.click('#pickTeacher'); pg.fill('#tPin', '2561'); pg.click('#tOk')
    pg.wait_for_timeout(1800)
    pg.screenshot(path=f'{SHOT}/10-teacher-week-1440.png')
    pg.click('#tabMonth'); pg.wait_for_timeout(1200)
    pg.screenshot(path=f'{SHOT}/11-month-1440.png', full_page=True)
    # 390 · 학생
    c2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    pg2 = c2.new_page()
    pg2.goto(URL, wait_until='load')
    pg2.wait_for_function("() => !document.getElementById('picker').hidden", timeout=25000)
    pg2.screenshot(path=f'{SHOT}/12-picker-390.png')
    pg2.locator('#pickerList .pick-row').first.click()
    pg2.fill('#authPhone', '1000'); pg2.click('#authOk')
    pg2.wait_for_timeout(1500)
    pg2.click('#tabMonth'); pg2.wait_for_timeout(1200)
    pg2.screenshot(path=f'{SHOT}/13-month-390.png', full_page=True)
    b.close()

wipe()
print('wiped')
