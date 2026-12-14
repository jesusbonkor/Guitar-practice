#!/usr/bin/env python3
"""세로 화면(360·390·320)에서 학생 이름이 항상 보이는지 검수한다.

운영 Supabase(kv_store)는 절대 건드리지 않는다 — 모든 요청은 mock_supabase.MockKV 로
브라우저 안에서만 도는 가짜 저장소로 바뀐다. (읽기도 하지 않음)

    python3 test-vertical-names.py
"""
import json, math, os, sys, datetime
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV
from entry_pin_util import pass_entry, pass_entry_any

BASE = os.path.dirname(os.path.abspath(__file__))
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-vertical')
os.makedirs(SHOTS, exist_ok=True)

LONG = '김가나다라마바사아자차카타파하'
NAMES = ['김하늘', '박서준', '이서연', '최민준', '정예린', LONG]
MIN_NAME_W = 96          # 이름 칸 최소 폭(px) — 이보다 좁아지면 잘려 보인다

res = []
def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail else ''))

def seed():
    rows = {}
    for i, n in enumerate(NAMES):
        rows['c:A:stu:%d:name' % i] = n
        rows['c:A:stu:%d:phone' % i] = '0101234%04d' % (1000 + i)
    # 평가 도장 + 한마디가 붙은 카드 (도장이 이름을 가리지 않는지)
    for i in (0, 1, 5):          # 5번은 아주 긴 이름 + 도장
        rows['c:A:eval:%d:2026-12-07:badge' % i] = 'great'
        rows['c:A:eval:%d:2026-12-07:note' % i] = '코드 전환이 많이 늘었어요'
    for i in (1, 2):
        for d in ('2026-12-07', '2026-12-08'):
            rows['c:A:tick:%d:%s' % (i, d)] = '1'
            rows['c:A:cnt:%d:%s' % (i, d)] = '9'
    rows['c:B:stu:0:name'] = '윤지호'
    rows['c:B:stu:0:phone'] = '01055556666'
    rows['c:C:stu:0:name'] = '김ㅇㅇ'
    rows['c:C:stu:0:phone'] = '01044442222'
    return rows

MEASURE = """() => {
  const out = [];
  document.querySelectorAll('#roster .card').forEach(c => {
    const nm = c.querySelector('.name');
    if (!nm) return;
    const r = nm.getBoundingClientRect();
    const cs = getComputedStyle(nm);
    const cv = document.createElement('canvas').getContext('2d');
    cv.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
    const textW = cv.measureText(nm.value).width;
    let overlap = 0;
    const mark = c.querySelector('.mark');
    if (mark && !mark.hidden) {
      const m = mark.getBoundingClientRect();
      overlap = Math.max(0, Math.min(r.right, m.right) - Math.max(r.left, m.left)) *
                Math.max(0, Math.min(r.bottom, m.bottom) - Math.max(r.top, m.top));
    }
    out.push({ i: c.getAttribute('data-i'), v: nm.value, w: Math.round(r.width),
               h: Math.round(r.height), textW: Math.round(textW), overlap: Math.round(overlap),
               color: cs.color, bg: getComputedStyle(c).backgroundColor,
               hasmark: c.classList.contains('hasmark'),
               cardOverflow: (function(){ const t = c.querySelector('.ctop'); return t ? t.scrollWidth - t.clientWidth : 0; })() });
  });
  return out;
}"""

def contrast(c1, c2):
    def lum(s):
        n = [int(x) for x in s.replace('rgba', '').replace('rgb', '').strip('() ,').split(',')[:3]]
        v = []
        for c in n:
            c = c / 255.0
            v.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    a, b = lum(c1), lum(c2)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)

def check_rows(rows, tag):
    ok_w = [d for d in rows if d['w'] >= MIN_NAME_W]
    chk('%s · 이름 칸 폭 %dpx 이상 (%d장)' % (tag, MIN_NAME_W, len(rows)), len(ok_w) == len(rows),
        [d for d in rows if d['w'] < MIN_NAME_W])
    solid = [d for d in rows if d['v'] and (d['textW'] <= d['w'] + 1 or d['textW'] > d['w'])]
    chk('%s · 이름 글자 있음' % tag, all(d['v'] for d in rows), [d['v'] for d in rows])
    chk('%s · 평가 도장이 이름을 가리지 않음' % tag, all(d['overlap'] == 0 for d in rows),
        [(d['v'], d['overlap']) for d in rows if d['overlap']])
    chk('%s · 이름 줄이 옆으로 넘치지 않음' % tag, all(d['cardOverflow'] <= 1 for d in rows),
        [(d['v'], d['cardOverflow']) for d in rows if d['cardOverflow'] > 1])
    worst = min(contrast(d['color'], d['bg']) for d in rows)
    chk('%s · 이름 글자 대비 %.1f:1 (3 이상)' % (tag, worst), worst >= 3.0, worst)

def open_teacher(pg):
    pg.click('#lGoTeacher'); pg.fill('#lTPin', '2561'); pg.click('#lTOk')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=10000)
    pg.wait_for_timeout(1200)

with sync_playwright() as p:
    br = p.chromium.launch()

    for (vw, vh) in ((360, 800), (390, 844), (320, 640)):
        for scheme in ('light', 'dark'):
            kv = MockKV(seed())
            ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2,
                                 locale='ko-KR', timezone_id='Asia/Seoul', color_scheme=scheme)
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            kv.install(pg)
            pg.goto(URL, wait_until='load')
            pg.wait_for_timeout(400)

            # ── 1) 입장: 이미 등록했어요 이름 목록
            pg.click('#lGoOpen')
            pass_entry_any(pg)
            pg.wait_for_selector('#lNameList .lname-tx', timeout=10000)
            chips = pg.evaluate("""Array.from(document.querySelectorAll('#lOpenClassBar .cls-chip')).map(e =>
                ((e.querySelector('.cl-name') || {}).textContent || '') + ' ' + ((e.querySelector('.cl-num') || {}).textContent || ''))""")
            chk('%dx%d %s · 반 칩 둘째 줄에 학생 수' % (vw, vh, scheme), chips[0].strip() == 'A반 6명', chips)
            names = pg.evaluate("""() => Array.from(document.querySelectorAll('#lNameList .lname-tx')).map(e => {
                const r = e.getBoundingClientRect(); return {t: e.textContent, w: Math.round(r.width), sw: e.scrollWidth};
            })""")
            chk('%dx%d %s · 입장 이름 6개 모두 보임' % (vw, vh, scheme),
                len(names) == 6 and all(n['w'] > 40 for n in names), names)
            pg.screenshot(path=os.path.join(SHOTS, 'landing-%dx%d-%s.png' % (vw, vh, scheme)), full_page=True)

            # ── 2) 선생님 모드 주간 수첩
            pg.click('#lOpenBack'); pg.wait_for_timeout(150)
            open_teacher(pg)
            # 시험 자료(평가 도장)는 2026-12-07~13 주에 놓여 있다 — 그 주로 맞춘다
            _n_wk = (datetime.date(2026, 12, 7) -
                     (datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday()))).days // 7
            for _ in range(abs(_n_wk)):
                pg.click('#prevWeek' if _n_wk < 0 else '#nextWeek')
                pg.wait_for_timeout(320)
            rows = pg.evaluate(MEASURE)
            chk('%dx%d %s · 선생님 카드 6장' % (vw, vh, scheme), len(rows) == 6, len(rows))
            check_rows(rows, '%dx%d %s 선생님 주간' % (vw, vh, scheme))
            chk('%dx%d %s · 도장 있는 카드에 hasmark' % (vw, vh, scheme),
                sum(1 for d in rows if d['hasmark']) == 3, [d['hasmark'] for d in rows])
            pg.screenshot(path=os.path.join(SHOTS, 'teacher-week-%dx%d-%s.png' % (vw, vh, scheme)), full_page=True)

            # 긴 이름은 말줄임표로 잘리고, 칸은 96px 이상
            longrow = [d for d in rows if d['v'] == LONG]
            chk('%dx%d %s · 긴 이름 칸도 96px 이상' % (vw, vh, scheme),
                longrow and longrow[0]['w'] >= MIN_NAME_W, longrow)
            chk('%dx%d %s · 긴 이름 + 도장도 겹치지 않음' % (vw, vh, scheme),
                longrow and longrow[0]['overlap'] == 0 and longrow[0]['hasmark'], longrow)

            # ── 3) 월말 평가 이름
            pg.click('#tabMonth'); pg.wait_for_timeout(600)
            g = pg.evaluate("""() => Array.from(document.querySelectorAll('.gcard .gname')).map(e => {
                const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
                return {t: e.textContent, w: Math.round(r.width), h: Math.round(r.height), lh: parseFloat(cs.lineHeight)};
            })""")
            chk('%dx%d %s · 포도송이 이름 6개 · 두 줄까지 표시' % (vw, vh, scheme),
                len(g) == 6 and all(x['w'] > 60 and x['h'] <= x['lh'] * 2 + 2 for x in g), g[:2])
            pg.screenshot(path=os.path.join(SHOTS, 'month-%dx%d-%s.png' % (vw, vh, scheme)), full_page=True)

            # ── 4) 학생 모드(내 카드 + 친구들)
            pg.click('#tabWeek'); pg.wait_for_timeout(200)
            pg.click('#changeMe'); pg.wait_for_timeout(300)
            pg.click('#lGoOpen'); pass_entry_any(pg); pg.wait_for_timeout(600)
            pg.locator('#lNameList .lname').first.click(); pg.wait_for_timeout(300)
            pg.fill('#lAuthPhone', '1000'); pg.click('#lAuthOk')
            pg.wait_for_timeout(1200)
            rows = pg.evaluate(MEASURE)
            chk('%dx%d %s · 학생 모드 카드 6장' % (vw, vh, scheme), len(rows) == 6, len(rows))
            check_rows(rows, '%dx%d %s 학생 주간' % (vw, vh, scheme))
            chk('%dx%d %s · 내 카드 이름 보임' % (vw, vh, scheme),
                rows[0]['v'] == '김하늘' and rows[0]['w'] >= MIN_NAME_W, rows[0])
            pg.screenshot(path=os.path.join(SHOTS, 'student-week-%dx%d-%s.png' % (vw, vh, scheme)), full_page=True)

            chk('%dx%d %s · JS 오류 없음' % (vw, vh, scheme), not errs, errs)
            ctx.close()

    # ── 5) 반 전환·새로고침이 동기화와 겹쳐도 학생 이름이 나타난다
    kv = MockKV(seed(), delay_ms=250)
    ctx = br.new_context(viewport={'width': 360, 'height': 800}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    kv.install(pg)
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(300)
    open_teacher(pg)

    def cards():
        return pg.evaluate("""() => ({
            cls: document.querySelector('#classBar .cls-chip.on').textContent,
            n: document.querySelectorAll('#roster .card').length,
            names: Array.from(document.querySelectorAll('#roster .card .name')).map(e => e.value)
        })""")

    # 읽는 중(폴링)에 반 전환 — 예전에는 이 요청이 통째로 무시되어 이름이 안 나왔다
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    pg.click('#classBar .cls-chip[data-cls="C"]')
    pg.wait_for_timeout(3500)
    st = cards()
    chk('폴링 중 반 전환 → C반 학생 이름 표시', st['n'] == 1 and st['names'] == ['김ㅇㅇ'], st)

    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    pg.click('#classBar .cls-chip[data-cls="A"]')
    pg.wait_for_timeout(3500)
    st = cards()
    chk('폴링 중 A반 복귀 → 이름 6개 표시', st['n'] == 6 and '김하늘' in st['names'], st)

    # 읽는 중 새로고침
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    pg.click('#refreshBtn')
    pg.wait_for_timeout(2500)
    toast = pg.inner_text('#toast')
    chk('폴링 중 새로고침 → 실제로 다시 읽고 알림', '새로 불러왔어요' in toast, toast)
    chk('새로고침 뒤 이름 유지', cards()['n'] == 6, cards())
    chk('동기화 검수 JS 오류 없음', not errs, errs)
    ctx.close()

    # ── 6) 아직 안 읽은 반에 등록할 때 남의 자리를 덮어쓰지 않는다
    kv2 = MockKV(seed(), delay_ms=250)
    ctx = br.new_context(viewport={'width': 360, 'height': 800}, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); kv2.install(pg)
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(300)
    pg.click('#lGoReg'); pass_entry_any(pg)
    pg.locator('#lRegClassBar .cls-chip[data-cls="C"]').click()   # C반은 아직 안 읽음
    pass_entry_any(pg)
    pg.fill('#lRegName', '새학생')
    pg.fill('#lRegPhone', '01077778888')
    pg.click('#lRegOk')
    pg.wait_for_timeout(2500)
    c0 = kv2.value('c:C:stu:0:name')
    c1 = kv2.value('c:C:stu:1:name')
    chk('안 읽은 반 등록 → 기존 0번 자리 보존', c0 == '김ㅇㅇ', c0)
    chk('안 읽은 반 등록 → 다음 빈자리(2번)에 등록', c1 == '새학생' or kv2.value('c:C:stu:2:name') == '새학생',
        {k: v for k, v in kv2.rows.items() if k.startswith('c:C:stu')})
    ctx.close()
    br.close()

ok = sum(1 for r in res if r[1])
print('\n%d/%d 통과' % (ok, len(res)))
if ok != len(res):
    print('실패:')
    for n, c, d in res:
        if not c:
            print('  -', n, '|', d)
sys.exit(0 if ok == len(res) else 1)
