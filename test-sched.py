#!/usr/bin/env python3
"""반별 수업 일정(저장·표시·선생님 수정·동기화) + 하단 안내 줄바꿈 — headless Chromium 390×844 실측

실제 운영 Supabase에는 쓰지 않는다. mock_supabase.MockKV 로 kv_store 를 가로채서 시험한다.

사용:
  python3 test-sched.py            # 목 서버(기본) — 운영 데이터 무변경
  URL=... python3 test-sched.py    # 원할 때만 다른 주소
"""
import json, os, re, sys, functools, http.server, socketserver, threading, urllib.parse, urllib.request
sys.path.insert(0, '/workspace/work/guitar-practice-web')
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV
from entry_pin_util import pass_entry, pass_entry_any

LOCAL = os.environ.get('LOCAL', '1')
if LOCAL:
    ROOT = '/workspace/work/guitar-practice-web'
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    URL = 'http://127.0.0.1:%d/index.html' % httpd.server_address[1]
else:
    URL = os.environ.get('URL', 'https://jesusbonkor.github.io/Guitar-practice/')
SHOT = '/workspace/browser'
SEED = {
    'c:A:stu:0:name': '김하늘', 'c:A:stu:0:phone': '01011112222',
    'c:A:stu:1:name': '박바다', 'c:A:stu:1:phone': '01022223333',
    'c:B:stu:0:name': '이산', 'c:B:stu:0:phone': '01033334444',
    'c:C:stu:0:name': '김ㅇㅇ', 'c:C:stu:0:phone': '01044442222',
}
results = []

def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))

def toast(page):
    return page.evaluate("document.getElementById('toast').textContent")

def toast_wait(page, part, timeout=15000):
    page.wait_for_function("(t)=>document.getElementById('toast').textContent.indexOf(t)>=0", arg=part, timeout=timeout)

def li_lines(page, sel):
    """각 li 의 글자가 실제로 몇 줄로 그려졌는지"""
    return page.evaluate("""(sel)=>[...document.querySelectorAll(sel)].map(li=>{
      const r=document.createRange(); r.selectNodeContents(li);
      const rects=[...r.getClientRects()].filter(x=>x.height>0);
      const tops=[...new Set(rects.map(x=>Math.round(x.top)))];
      return {text:li.innerText.trim(), lines:tops.length, w:Math.round(rects.reduce((m,x)=>Math.max(m,x.width),0))};
    })""", sel)

def box(page, sel):
    return page.evaluate("""(sel)=>{const e=document.querySelector(sel); if(!e) return null;
      const r=e.getBoundingClientRect(); const cs=getComputedStyle(e);
      return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),
              font:cs.fontSize, lh:cs.lineHeight, text:e.innerText.trim()};}""", sel)

def overflow_x(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")

def week_sub(page):
    return page.inner_text('#weekSub').strip()

print('== 대상:', URL)
with sync_playwright() as p:
    b = p.chromium.launch()
    kv = MockKV(SEED)
    errs = []

    def new_page(w=390, h=844):
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                            locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append('page: ' + str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        kv.install(pg)
        pg.goto(URL, wait_until='load')
        pg.wait_for_selector('html[data-boot="ready"]', timeout=25000)
        pg.wait_for_timeout(500)
        return ctx, pg

    def login_student(pg, name, last4, cls='A'):
        pg.click('#lGoOpen')
        pass_entry_any(pg)
        if cls != 'A':
            pg.click('#lOpenClassBar .cls-chip[data-cls="%s"]' % cls)
            pass_entry_any(pg)
            pg.wait_for_timeout(1500)
        pg.wait_for_selector('#lNameList .lname', timeout=10000)
        pg.locator('#lNameList .lname', has_text=name).first.click()
        pg.wait_for_selector('#lAuth:not([hidden])')
        pg.fill('#lAuthPhone', last4)
        pg.click('#lAuthOk')
        pg.wait_for_selector('#sheetEl:not([hidden])', timeout=15000)
        pg.wait_for_timeout(1500)

    def login_teacher(pg, cls=None):
        if cls:
            pg.click('#lGoOpen')
            pass_entry(pg, cls)
            pg.wait_for_timeout(200)
            pg.click('#lOpenBack')
            pg.wait_for_timeout(200)
        pg.click('#lGoTeacher')
        pg.wait_for_selector('#lTeacher:not([hidden])')
        pg.fill('#lTPin', '2561')
        pg.click('#lTOk')
        pg.wait_for_selector('#sheetEl:not([hidden])', timeout=15000)
        pg.wait_for_timeout(1500)

    # ═════════ 1. 입장 화면 ═════════
    ctx_s, st = new_page()
    page = st
    chk('입장 화면 로드', page.locator('#lHome').is_visible())
    ln = box(page, '#landing .lnote')
    chk('.lnote 글씨 11.5~12px', ln['font'] in ('11.5px', '12px'), ln['font'])
    chk('.lnote 2줄, 줄마다 한 줄씩', ln['text'].count('\n') == 1, ln['text'])
    page.screenshot(path=SHOT + '/sched-01-landing.png')
    chk('JS 오류 없음(입장)', not errs, errs[:3])

    # ═════════ 2. 학생 A반 — 기본 일정 ═════════
    login_student(page, '박바다', '3333')
    chk('A반 학생 입장', '박바다' in page.inner_text('#whoName'), page.inner_text('#whoName'))
    chk('기본 일정 표시(월요일 오후 6:00–7:30)', week_sub(page) == '2026년 · A반 · 월요일 오후 6:00–7:30', week_sub(page))
    ws = box(page, '#weekSub')
    chk('일정 한 줄에 들어감', ws['h'] <= 20, (ws['w'], ws['h']))
    chk('학생에게 일정 수정 버튼 안 보임', not page.locator('#weekSchedBtn').is_visible())
    chk('학생 화면에 일정 수정 글자 없음', '일정 수정' not in page.inner_text('#weekHead'))

    foot = li_lines(page, '#viewWeek .foot li')
    chk('주간 하단 안내 4항목', len(foot) == 4, len(foot))
    chk('주간 하단 안내 항목마다 한 줄', all(x['lines'] == 1 for x in foot), [(x['text'][:12], x['lines']) for x in foot])
    fb = box(page, '#viewWeek .foot')
    chk('주간 하단 안내 12px', fb['font'] == '12px', fb['font'])
    chk('주간 하단 안내 가로 넘침 없음', max(x['w'] for x in foot) + 14 <= fb['w'], (max(x['w'] for x in foot), fb['w']))
    page.evaluate("document.querySelector('#viewWeek .foot').scrollIntoView({block:'center'})")
    page.wait_for_timeout(250)
    fbx = page.locator('#viewWeek .foot').bounding_box()
    page.screenshot(path=SHOT + '/sched-02-week-foot-student.png',
                    clip={'x': 0, 'y': max(0, fbx['y'] - 90), 'width': 390, 'height': min(844 - max(0, fbx['y'] - 90), fbx['height'] + 130)})
    chk('화면 가로 스크롤 없음(주간)', overflow_x(page) <= 0, overflow_x(page))

    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(200)
    page.screenshot(path=SHOT + '/sched-03-week-head-student.png', clip={'x': 0, 'y': 230, 'width': 390, 'height': 180})

    # ═════════ 3. 월말 평가 하단 안내 ═════════
    page.click('#tabMonth')
    page.wait_for_timeout(700)
    mf = li_lines(page, '#viewMonth .foot li')
    chk('월말 하단 안내 4항목', len(mf) == 4, len(mf))
    chk('월말 하단 안내 항목마다 한 줄', all(x['lines'] == 1 for x in mf), [(x['text'][:12], x['lines']) for x in mf])
    page.evaluate("document.querySelector('#viewMonth .foot').scrollIntoView({block:'center'})")
    page.wait_for_timeout(250)
    mbx = page.locator('#viewMonth .foot').bounding_box()
    page.screenshot(path=SHOT + '/sched-04-month-foot.png',
                    clip={'x': 0, 'y': max(0, mbx['y'] - 150), 'width': 390, 'height': min(844 - max(0, mbx['y'] - 150), mbx['height'] + 200)})
    chk('월말 안내 문구: 진한 보라/연한 보라/빈 윤곽', all(k in page.inner_text('#viewMonth .foot') for k in ('진한 보라', '연한 보라', '빈 윤곽')))
    page.click('#tabWeek')
    page.wait_for_timeout(500)

    # ═════════ 4. 선생님 — 수정 버튼과 시트 ═════════
    ctx_t, tt = new_page()
    login_teacher(tt)
    chk('선생님 모드', '선생님 모드' in tt.inner_text('#whoName'), tt.inner_text('#whoName'))
    chk('선생님: 일정 수정 버튼 보임', tt.locator('#weekSchedBtn').is_visible())
    sv = box(tt, '#weekSchedBtn')
    chk('일정 수정 버튼이 화면 안', sv['x'] >= 0 and sv['x'] + sv['w'] <= 390, (sv['x'], sv['w']))
    ws2 = box(tt, '#weekSub')
    chk('선생님: 일정 한 줄 유지', ws2['h'] <= 24, (ws2['w'], ws2['h']))
    tt.screenshot(path=SHOT + '/sched-05-week-head-teacher.png', clip={'x': 0, 'y': 230, 'width': 390, 'height': 190})

    tt.click('#weekSchedBtn')
    tt.wait_for_selector('#schedModal:not([hidden])')
    tt.wait_for_timeout(400)
    chk('시트 열림', tt.locator('#schedModal').is_visible())
    chk('시트 제목 = A반 수업 일정', tt.inner_text('#schedTitle') == 'A반 수업 일정', tt.inner_text('#schedTitle'))
    chips = tt.locator('#schedDays .dchip')
    chk('요일 칩 7개', chips.count() == 7, chips.count())
    chk('요일 칩 이름 월~일', [chips.nth(i).inner_text().strip() for i in range(7)] == list('월화수목금토일'),
        [chips.nth(i).inner_text().strip() for i in range(7)])
    chk('기본값: 월 선택됨', 'on' in (chips.nth(0).get_attribute('class') or ''), chips.nth(0).get_attribute('class'))
    chk('기본값: 다른 요일 선택 안 됨', all('on' not in (chips.nth(i).get_attribute('class') or '') for i in range(1, 7)))
    chk('시간 입력 type=time', tt.get_attribute('#schedStart', 'type') == 'time' and tt.get_attribute('#schedEnd', 'type') == 'time')
    chk('기본 시작 18:00', tt.input_value('#schedStart') == '18:00', tt.input_value('#schedStart'))
    chk('기본 끝 19:30', tt.input_value('#schedEnd') == '19:30', tt.input_value('#schedEnd'))
    chk('미리보기 기본값', tt.inner_text('#schedPreview') == '월요일 오후 6:00–7:30', tt.inner_text('#schedPreview'))
    sheet = box(tt, '#schedModal .esheet')
    chk('시트가 화면 폭 안', 0 <= sheet['x'] and sheet['x'] + sheet['w'] <= 390, (sheet['x'], sheet['w']))
    chk('시트가 화면 아래를 넘지 않음', sheet['y'] + sheet['h'] <= 845, (sheet['y'], sheet['h']))
    tt.screenshot(path=SHOT + '/sched-06-sheet-default.png')

    # 요일 모두 해제 → 저장 막힘
    tt.click('#schedDays .dchip:nth-child(1)')
    tt.wait_for_timeout(150)
    chk('월 해제되면 미리보기에서 요일 빠짐', '요일' not in tt.inner_text('#schedPreview'), tt.inner_text('#schedPreview'))
    tt.click('#schedSave')
    tt.wait_for_timeout(300)
    chk('요일 없이 저장 → 안내', tt.locator('#schedErr').is_visible() and '요일' in tt.inner_text('#schedErr'), tt.inner_text('#schedErr'))
    chk('요일 없이 저장 → 저장 안 됨', kv.value('c:A:sched') is None, kv.value('c:A:sched'))
    chk('시트 그대로 열려 있음', tt.locator('#schedModal').is_visible())
    tt.screenshot(path=SHOT + '/sched-07-sheet-error.png')

    # 월·수, 20:30 까지로 바꿔 저장
    tt.click('#schedDays .dchip:nth-child(1)')
    tt.click('#schedDays .dchip:nth-child(3)')
    tt.fill('#schedEnd', '20:30')
    tt.wait_for_timeout(200)
    chk('미리보기 월·수요일 오후 6:00–8:30', tt.inner_text('#schedPreview') == '월·수요일 오후 6:00–8:30', tt.inner_text('#schedPreview'))
    tt.screenshot(path=SHOT + '/sched-08-sheet-changed.png')
    tt.click('#schedSave')
    toast_wait(tt, '수업 일정을 바꿨어요')
    tt.wait_for_timeout(400)
    chk('저장 후 시트 닫힘', not tt.locator('#schedModal').is_visible())
    chk('저장 토스트에 새 일정', '월·수요일 오후 6:00–8:30' in toast(tt), toast(tt))
    chk('화면 일정 즉시 바뀜', week_sub(tt) == '2026년 · A반 · 월·수요일 오후 6:00–8:30', week_sub(tt))
    ws3 = box(tt, '#weekSub')
    chk('선생님: 여러 요일도 두 줄 이내', ws3['h'] <= 40, (ws3['w'], ws3['h']))
    raw = kv.value('c:A:sched')
    chk('kv_store c:A:sched 저장', bool(raw), raw)
    obj = json.loads(raw) if raw else {}
    chk('저장 값 days=[0,2]', obj.get('days') == [0, 2], obj.get('days'))
    chk('저장 값 start/end', obj.get('start') == '18:00' and obj.get('end') == '20:30', (obj.get('start'), obj.get('end')))
    chk('다른 반 키는 안 생김', kv.value('c:B:sched') is None and kv.value('c:C:sched') is None)
    tt.screenshot(path=SHOT + '/sched-09-teacher-saved.png', clip={'x': 0, 'y': 230, 'width': 390, 'height': 190})

    # ═════════ 5. 학생 화면으로 동기화(15초 폴) ═════════
    page.wait_for_function("()=>document.getElementById('weekSub').textContent.indexOf('월·수요일')>=0", timeout=25000)
    chk('학생 화면 폴 동기화(15초)', week_sub(page) == '2026년 · A반 · 월·수요일 오후 6:00–8:30', week_sub(page))
    chk('동기화 뒤에도 수정 버튼 없음', not page.locator('#weekSchedBtn').is_visible())
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(200)
    page.screenshot(path=SHOT + '/sched-10-student-synced.png', clip={'x': 0, 'y': 230, 'width': 390, 'height': 190})

    # 새로 열어도 저장된 값으로 뜬다(서버 → 화면)
    ctx_r, rp = new_page()
    login_student(rp, '김하늘', '2222')
    chk('새로 연 학생 화면도 같은 일정', week_sub(rp) == '2026년 · A반 · 월·수요일 오후 6:00–8:30', week_sub(rp))
    ctx_r.close()

    # ═════════ 6. 반별로 따로 (B반은 기본값, C반도 기본값) ═════════
    tt.click('#classBar .cls-chip:nth-child(2)')
    tt.wait_for_timeout(2500)
    chk('선생님 B반 전환', 'B반' in tt.inner_text('#whoName'), tt.inner_text('#whoName'))
    chk('B반은 기본 일정', week_sub(tt) == '2026년 · B반 · 월요일 오후 6:00–7:30', week_sub(tt))
    tt.click('#weekSchedBtn')
    tt.wait_for_selector('#schedModal:not([hidden])')
    tt.wait_for_timeout(300)
    chk('B반 시트 제목', tt.inner_text('#schedTitle') == 'B반 수업 일정', tt.inner_text('#schedTitle'))
    chk('B반 시트 기본값은 월요일', 'on' in (tt.locator('#schedDays .dchip').nth(0).get_attribute('class') or ''))
    tt.click('#schedDays .dchip:nth-child(1)')
    tt.click('#schedDays .dchip:nth-child(2)')
    tt.fill('#schedStart', '10:00')
    tt.fill('#schedEnd', '11:30')
    tt.wait_for_timeout(200)
    chk('B반 미리보기 화요일 오전 10:00–11:30', tt.inner_text('#schedPreview') == '화요일 오전 10:00–11:30', tt.inner_text('#schedPreview'))
    tt.click('#schedSave')
    toast_wait(tt, 'B반 수업 일정을 바꿨어요')
    tt.wait_for_timeout(400)
    chk('B반 화면 일정', week_sub(tt) == '2026년 · B반 · 화요일 오전 10:00–11:30', week_sub(tt))
    chk('A반 값은 그대로', json.loads(kv.value('c:A:sched')).get('days') == [0, 2], kv.value('c:A:sched'))
    chk('B반 값 저장', json.loads(kv.value('c:B:sched')).get('start') == '10:00', kv.value('c:B:sched'))
    tt.screenshot(path=SHOT + '/sched-11-teacher-B.png', clip={'x': 0, 'y': 230, 'width': 390, 'height': 190})

    # B반 학생 화면
    ctx_b, bp = new_page()
    login_student(bp, '이산', '4444', cls='B')
    chk('B반 학생: B반 일정 보임', week_sub(bp) == '2026년 · B반 · 화요일 오전 10:00–11:30', week_sub(bp))
    chk('B반 학생: 수정 버튼 없음', not bp.locator('#weekSchedBtn').is_visible())
    bp.evaluate("window.scrollTo(0,0)")
    bp.wait_for_timeout(200)
    bp.screenshot(path=SHOT + '/sched-12-student-B.png', clip={'x': 0, 'y': 230, 'width': 390, 'height': 190})

    # C반(운영 데이터가 있는 반)은 손대지 않았는지
    chk('C반 일정 키 없음', kv.value('c:C:sched') is None)
    chk('C반 학생 기록 그대로(이름)', kv.value('c:C:stu:0:name') == '김ㅇㅇ', kv.value('c:C:stu:0:name'))
    chk('C반 학생 기록 그대로(전화)', kv.value('c:C:stu:0:phone') == '01044442222', kv.value('c:C:stu:0:phone'))

    # ═════════ 6-1. 시트 닫기·반 전환·깨진 값 ═════════
    tt.click('#classBar .cls-chip[data-cls="A"]')
    tt.wait_for_timeout(2000)
    tt.click('#weekSchedBtn'); tt.wait_for_selector('#schedModal:not([hidden])')
    tt.keyboard.press('Escape'); tt.wait_for_timeout(300)
    chk('ESC 로 시트 닫힘', not tt.locator('#schedModal').is_visible())
    tt.click('#weekSchedBtn'); tt.wait_for_selector('#schedModal:not([hidden])')
    tt.mouse.click(195, 30); tt.wait_for_timeout(300)
    chk('어두운 바깥을 누르면 닫힘', not tt.locator('#schedModal').is_visible())
    tt.click('#weekSchedBtn'); tt.wait_for_selector('#schedModal:not([hidden])')
    tt.evaluate('''document.querySelector('#classBar .cls-chip[data-cls="B"]').click()''')
    tt.wait_for_timeout(2000)
    chk('반을 바꾸면 시트가 닫힘', not tt.locator('#schedModal').is_visible())
    chk('바꾼 반 일정으로 표시', week_sub(tt) == '2026년 · B반 · 화요일 오전 10:00–11:30', week_sub(tt))
    kv.set('c:C:sched', 'not-json')
    tt.click('#classBar .cls-chip[data-cls="C"]')
    tt.wait_for_timeout(2000)
    chk('저장 값이 깨졌으면 기본 일정', week_sub(tt) == '2026년 · C반 · 월요일 오후 6:00–7:30', week_sub(tt))
    kv.delete('c:C:sched')
    tt.click('#classBar .cls-chip[data-cls="A"]')
    tt.wait_for_timeout(2000)

    # ═════════ 7. 360px(작은 폰)와 다크 모드 ═════════
    ctx_n, np_ = new_page(360, 780)
    login_student(np_, '김하늘', '2222')
    nf = li_lines(np_, '#viewWeek .foot li')
    chk('360px: 주간 안내 항목마다 한 줄', all(x['lines'] == 1 for x in nf), [(x['text'][:12], x['lines']) for x in nf])
    chk('360px: 가로 스크롤 없음', overflow_x(np_) <= 0, overflow_x(np_))
    nfb = np_.locator('#viewWeek .foot').bounding_box()
    np_.evaluate("document.querySelector('#viewWeek .foot').scrollIntoView({block:'center'})")
    np_.wait_for_timeout(250)
    nfb = np_.locator('#viewWeek .foot').bounding_box()
    np_.screenshot(path=SHOT + '/sched-13-360-foot.png',
                   clip={'x': 0, 'y': max(0, nfb['y'] - 70), 'width': 360, 'height': min(780 - max(0, nfb['y'] - 70), nfb['height'] + 110)})
    ctx_n.close()

    ctx_d = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                          locale='ko-KR', timezone_id='Asia/Seoul', color_scheme='dark')
    dp = ctx_d.new_page(); kv.install(dp)
    dp.goto(URL, wait_until='load'); dp.wait_for_selector('html[data-boot="ready"]', timeout=25000)
    dp.wait_for_timeout(400)
    login_teacher(dp)
    dp.click('#weekSchedBtn')
    dp.wait_for_selector('#schedModal:not([hidden])')
    dp.wait_for_timeout(400)
    dchk = dp.locator('#schedDays .dchip.on')
    chk('다크 모드: 시트 열림', dp.locator('#schedModal').is_visible())
    chk('다크 모드: A반 요일 2개 선택 유지', dchk.count() == 2, dchk.count())
    dp.screenshot(path=SHOT + '/sched-14-sheet-dark.png')
    ctx_d.close()

    chk('JS 오류 없음(전체)', not errs, errs[:5])
    ctx_s.close(); ctx_t.close(); ctx_b.close()
    b.close()

bad = [r for r in results if not r[1]]
print('=== %d/%d PASS ===' % (len(results) - len(bad), len(results)))
for n, ok, d in bad:
    print('  FAIL:', n, '|', d)
sys.exit(1 if bad else 0)
