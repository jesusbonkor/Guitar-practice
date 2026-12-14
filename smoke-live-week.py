#!/usr/bin/env python3
"""배포판 읽기 전용 스모크 — 반별 수업 요일 기준 주간.

쓰기(POST·PATCH·DELETE) 요청은 모두 차단하고, 운영 kv_store 는 읽기만 한다.
  · 오늘 날짜와 각 반의 c:{반}:sched(days[0]) 로 이번 주 7일을 계산해 두고,
  · 배포판(https://jesusbonkor.github.io/Guitar-practice/)을 선생님으로 열어
    반을 하나씩 골라 머리말 날짜 범위와 요일 칸 글자가 그 계산과 같은지 본다.

    python3 smoke-live-week.py
"""
import datetime, json, os, sys, urllib.parse, urllib.request

URL = os.environ.get('URL', 'https://jesusbonkor.github.io/Guitar-practice/')
SUPA = 'https://iprekzbmihikvpabeems.supabase.co/rest/v1/kv_store'
KEY = 'sb_publishable_iux0uH1posnEOJhbFl8UbQ_lMARmWXB'
NS = '' if 'Baek' not in URL else 'baek:'
PIN = '0389' if NS else '2561'
SHOT = '/workspace/work/guitar-practice-web/build/shots-week'
os.makedirs(SHOT, exist_ok=True)
DAYS = '월화수목금토일'

res = []
def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))


def live_sched(c):
    q = urllib.parse.quote('%sc:%s:sched' % (NS, c), safe='')
    req = urllib.request.Request(SUPA + '?select=key,value&key=eq.' + q,
                                 headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.load(r)
    if not rows:
        return 0                      # 저장된 일정이 없으면 기본값 월요일
    try:
        days = json.loads(rows[0]['value']).get('days') or [0]
        return int(days[0]) % 7
    except Exception:
        return 0


def week_of(now, start_dow):
    """start_dow(0=월)로 시작하는 주에서 now 가 든 주의 첫날"""
    w = (now.weekday()) % 7            # python: 월=0 … 일=6
    return now - datetime.timedelta(days=(w - start_dow) % 7)


NOW = datetime.datetime.now()
chk('오늘(브라우저 Asia/Seoul 기준) 날짜', True, NOW.strftime('%Y-%m-%d %a'))

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    errs, blocked = [], []

    def guard(route):
        m = route.request.method
        if m in ('GET', 'HEAD', 'OPTIONS'):
            route.continue_()
        else:
            blocked.append((m, route.request.url))
            route.abort()

    pg.route('**/rest/v1/**', guard)
    pg.route('**/storage/v1/**', guard)
    pg.on('pageerror', lambda e: errs.append(str(e)))

    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
    pg.wait_for_timeout(500)
    pg.click('#lGoTeacher'); pg.fill('#lTPin', PIN); pg.click('#lTOk')
    pg.wait_for_timeout(2500)
    chk('배포판 선생님 주간 수첩 열림', pg.locator('#sheetEl').is_visible())

    HEAD = """() => ({
      range: document.getElementById('weekRange').textContent.trim(),
      sub: document.getElementById('weekSub').textContent.trim(),
      badge: document.getElementById('weekBadge').textContent.trim(),
      offset: sessionStorage.getItem('week:offset'),
    })"""
    DOW = """() => Array.from(document.querySelectorAll('#roster .card .day')).slice(0, 7)
              .map(d => (d.querySelector('.dow') || {}).textContent || '')"""
    NUM = """() => Array.from(document.querySelectorAll('#roster .card .day')).slice(0, 7)
              .map(d => (d.querySelector('.dnum') || {}).textContent || '')"""

    for c in ('A', 'B', 'C'):
        sd = live_sched(c)
        ws = week_of(NOW, sd)
        we = ws + datetime.timedelta(days=6)
        pg.click('#classBar .cls-chip[data-cls="%s"]' % c)
        pg.wait_for_timeout(3000)
        h = pg.evaluate(HEAD)
        dows = pg.evaluate(DOW)
        nums = pg.evaluate(NUM)
        want_dows = [DAYS[(sd + i) % 7] for i in range(7)]
        want_nums = [str((ws + datetime.timedelta(days=i)).day) for i in range(7)]
        tag = '%s반(시작 %s요일)' % (c, DAYS[sd])
        chk('%s · 머리말이 이번 주 %d/%d~%d/%d' % (tag, ws.month, ws.day, we.month, we.day),
            ('%d월 %d일' % (ws.month, ws.day)) in h['range'] and ('%d월 %d일' % (we.month, we.day)) in h['range'],
            (h['range'], h['badge']))
        if not dows:
            # 등록된 학생이 없는 반은 카드가 없어 요일 칸을 볼 수 없다 — 머리말만 본다
            chk('%s · 학생 없음(카드 없음) · 머리말만 확인' % tag, len(nums) == 0, 'no cards')
        else:
            chk('%s · 요일 칸 %s' % (tag, ''.join(want_dows)), dows[:7] == want_dows, dows[:7])
            chk('%s · 날짜 칸 %s' % (tag, ','.join(want_nums)), nums[:7] == want_nums, nums[:7])
        chk('%s · 이번 주로 보는 중' % tag, h['offset'] in (None, '0'), h['offset'])
        pg.evaluate('window.scrollTo(0,0)')
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOT, 'live-week-%s.png' % c), clip={'x': 0, 'y': 150, 'width': 390, 'height': 330})

    chk('JS 오류 없음', not errs, errs[:3])
    chk('쓰기 요청 0건', not blocked, blocked[:4])
    br.close()

print('\n스크린샷: %s/live-week-{A,B,C}.png' % SHOT)
ok = sum(1 for r in res if r[1])
print('%d/%d 통과' % (ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
