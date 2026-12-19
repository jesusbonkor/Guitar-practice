#!/usr/bin/env python3
"""주간 초기화 — 한 주가 지나면 도장·녹음·질문·답변·평가가 새로 시작되는지 (목 Supabase 전용).

운영 Supabase(kv_store·Storage)는 **절대 건드리지 않는다** — 모든 요청은
mock_supabase.MockKV 로 브라우저 안에서만 도는 가짜 저장소로 바뀐다(읽지도 않음).
시각은 브라우저 안에서만 Date 를 바꿔 끼워 시험한다(실제 시계·날짜와 무관).

    LOCAL=1 python3 test-week-reset.py
    REPO=baek-practice-web LOCAL=1 python3 test-week-reset.py

확인하는 것
1) 2026-12-14(월) 화면 — 이번 주(12/14~12/20)는 비어 있고, 지난주 기록이 보이지 않는다
   · 요일 도장·연습 횟수·평가 도장·질문·답변·과제·녹음이 모두 새 주 기준
   · 옛 무날짜 녹음은 그 녹음한 날이 그 주에 들어 있을 때만 보인다(12/13 녹음은 지난주, 12/14 녹음은 이번 주)
   · 2026-12-19 목사님 지시로 **한 주일이 지난 녹음은 남기지 않는다** — 선생님 화면을 열 때 지난 주 녹음은 지워진다
2) ‹ 지난주(12/07~12/13) — 도장·질문·답변·과제는 그대로 보이고, 녹음만 지워져 있다
3) 일요일 밤에 열어 둔 화면이 월요일 0시를 넘기면 스스로 새 주로 넘어간다(다시 열지 않아도)
4) 이번 주에 새로 녹음하면 주간 키(c:{반}:audio:{i}:{월요일})에 저장되고, 지난주 화면에는 안 보인다
5) 학생이 이번 주에 남긴 질문·선생님 답변은 그 주에만 남는다
6) 반 옮기기·내보내기가 주간 키(질문·답변·녹음)까지 함께 옮기고 지운다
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
SHOTS = os.path.join(BASE, 'build', 'shots-week')
os.makedirs(SHOTS, exist_ok=True)
k = lambda s: NS + s

MON_NOW = '2026-12-14T20:00:00+09:00'      # 월요일 저녁 (이번 주 12/14~12/20)
SUN_NOW = '2026-12-13T23:50:00+09:00'      # 일요일 밤 (이번 주 12/07~12/13)
MON_AFTER = '2026-12-14T00:05:00+09:00'    # 그 화면을 켜 둔 채 월요일 0시 5분

SEED = {
    k('c:A:stu:0:name'): '김하늘', k('c:A:stu:0:phone'): '01011112222',
    k('c:A:stu:1:name'): '박서준', k('c:A:stu:1:phone'): '01033334444',
    k('c:A:stu:2:name'): '최윤슬', k('c:A:stu:2:phone'): '01077778888',
    # ── 지난주(12/07~12/13) 기록 ──
    k('c:A:tick:0:2026-12-08'): '1', k('c:A:cnt:0:2026-12-08'): '3',
    k('c:A:tick:0:2026-12-09'): '1', k('c:A:cnt:0:2026-12-09'): '1',
    k('c:A:eval:0:2026-12-07:badge'): 'great',
    k('c:A:eval:0:2026-12-07:note'): '지난주 칭찬',
    k('c:A:stu:0:q'): '지난주 질문입니다',          # 옛 무날짜 키
    k('c:A:stu:0:a'): '지난주 답변입니다',
    k('c:A:stu:0:hw'): '지난주 과제: 크로매틱',
    k('c:A:audio:0'): 'data:audio/webm;base64,GkXfo0AgQoaBAUL0',   # 12/13 녹음 (옛 키)
    k('c:A:ameta:0'): json.dumps({'time': '2026-12-13T10:00:00.000Z', 'size': 20000}),
    # ── 이번 주(12/14~12/20) 기록 — 박서준(1번) ──
    k('c:A:tick:1:2026-12-14'): '1', k('c:A:cnt:1:2026-12-14'): '2',
    k('c:A:stu:1:q:2026-12-14'): '이번 주 질문입니다',
    k('c:A:stu:1:a:2026-12-14'): '이번 주 답변입니다',
    k('c:A:audio:1:2026-12-14'): 'data:audio/webm;base64,GkXfo0AgQoaBAUL1',
    k('c:A:ameta:1:2026-12-14'): json.dumps({'time': '2026-12-14T01:00:00.000Z', 'size': 21000}),
    # ── 최윤슬(2번) — 오늘(12/14) 녹음이지만 옛 무날짜 키 ──
    k('c:A:audio:2'): 'data:audio/webm;base64,GkXfo0AgQoaBAUL2',
    k('c:A:ameta:2'): json.dumps({'time': '2026-12-14T00:30:00.000Z', 'size': 22000}),
}

CLOCK = """(ms) => {
  if (!window.__realDate) window.__realDate = Date;
  const R = window.__realDate;
  if (!window.__fakeDate) {
    window.__fakeDate = class extends R {
      constructor(...a){ if (!a.length) super(window.__nowMs); else super(...a); }
      static now(){ return window.__nowMs; }
    };
  }
  window.__nowMs = ms;
  window.Date = window.__fakeDate;
  return new Date().toString();
}"""

CARD = """(i) => {
  const c = document.querySelector('#roster .card[data-i="' + i + '"]');
  if (!c) return null;
  const qa = c.querySelector('.qa');
  const tx = e => e ? e.textContent.trim() : '';
  return {
    count: tx(c.querySelector('.count b')),
    min: tx(c.querySelector('.count-min')),
    daysOn: Array.from(c.querySelectorAll('.stampbtn')).filter(b => b.classList.contains('on')).length,
    qaHidden: !!qa.hidden, qaText: tx(qa),
    hwHidden: !!c.querySelector('.hw').hidden, hwText: tx(c.querySelector('.hw-text')),
    hasAudio: !c.querySelector('.has').hidden, when: tx(c.querySelector('.when')),
    evalBtn: tx(c.querySelector('.eval-btn')),
  };
}"""

HEAD = """() => ({
  badge: document.getElementById('weekBadge').textContent.trim(),
  range: document.getElementById('weekRange').textContent.trim(),
  sub: document.getElementById('weekSub').textContent.trim(),
  audioStat: document.getElementById('audioStat').textContent.trim(),
  offset: sessionStorage.getItem('week:offset'),
  total: document.getElementById('totalStamps').textContent.trim(),
})"""

# 요일 칸 — 요일 글자·날짜·도장·오늘 표시
DAYSJS = """() => {
  const c = document.querySelector('#roster .card[data-i="0"]');
  if (!c) return null;
  return Array.from(c.querySelectorAll('.day')).map(d => {
    const b = d.querySelector('.stampbtn');
    return { dow: (d.querySelector('.dow') || {}).textContent || '',
             num: (d.querySelector('.dnum') || {}).textContent || '',
             on: !!(b && b.classList.contains('on')),
             today: d.classList.contains('today'),
             future: d.classList.contains('future') };
  });
}"""

res = []
def chk(name, cond, detail=''):
    res.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


def new_page(br, kv, now_iso, me=None, view=(390, 844), shot_dir=None):
    ctx = br.new_context(viewport={'width': view[0], 'height': view[1]}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    if me is not None:
        ctx.add_init_script("try{sessionStorage.setItem('%sme','%s');}catch(e){}" % (NS, me))
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    kv.install(pg)
    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    # 시계를 시험용 시각으로 고정 (화면이 이미 그린 뒤에도 몇 번 더 맞춘다)
    js = "t => new Date(t).getTime()"
    ms = pg.evaluate(js, now_iso)
    pg.evaluate(CLOCK, ms)
    pg.evaluate("() => { try{ document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new Event('focus')); }catch(e){} }")
    pg.wait_for_timeout(400)
    pg.evaluate(CLOCK, ms)
    return ctx, pg, errs, ms


def open_teacher(pg):
    pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
    pg.wait_for_timeout(1500)


def goto_week(pg, times):
    sel = '#prevWeek' if times < 0 else '#nextWeek'
    for _ in range(abs(times)):
        pg.click(sel)
        pg.wait_for_timeout(350)


def head(pg):
    return pg.evaluate(HEAD)


def days(pg):
    return pg.evaluate(DAYSJS) or []


def dows(pg):
    return [x['dow'] for x in days(pg)]


def nums(pg):
    return [x['num'] for x in days(pg)]


def pick_class(pg, c, wait=1800):
    pg.click('#classBar .cls-chip[data-cls="%s"]' % c)
    pg.wait_for_timeout(wait)
    return head(pg)


def tick_clock(pg, iso):
    ms = pg.evaluate("t => new Date(t).getTime()", iso)
    pg.evaluate(CLOCK, ms)
    pg.evaluate("() => { document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new Event('focus')); }")
    pg.wait_for_timeout(800)
    return head(pg)


with sync_playwright() as pw:
    # 가짜 마이크·자동 허용 — 녹음 단추를 실제로 눌러 저장하는 길을 시험한다
    br = pw.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
    # 다른 길(파일 고르기)로 떨어질 때를 위한 작은 소리 파일
    audio = '/tmp/week-test-audio.webm'
    with open(audio, 'wb') as f:
        f.write(b'\x1aE\xdf\xa3' + b'\x00' * 900)

    # ══════════ 1) 월요일 화면 — 이번 주만 보인다 ══════════
    kv = MockKV(dict(SEED))
    ctx, pg, errs, _ = new_page(br, kv, MON_NOW)
    open_teacher(pg)
    h = pg.evaluate(HEAD)
    chk('월요일 · 첫 화면은 이번 주', h['badge'] == '이번 주' and '12월 14일' in h['range'] and '12월 20일' in h['range'], h)
    c0 = pg.evaluate(CARD, 0)
    chk('이번 주 · 지난주 도장은 안 보임(0/7)', c0['count'] == '0' and c0['daysOn'] == 0, c0)
    chk('이번 주 · 지난주 연습 횟수도 안 보임', c0['min'] == '', c0['min'])
    chk('이번 주 · 지난주 평가 도장 없음', c0['evalBtn'] == '평가 도장 찍기', c0['evalBtn'])
    chk('이번 주 · 지난주 질문·답변 안 보임', c0['qaHidden'], c0['qaText'])
    chk('이번 주 · 옛 과제 안 보임', c0['hwHidden'], c0['hwText'])
    chk('이번 주 · 지난주(12/13) 녹음 안 보임', c0['hasAudio'] is False, c0['when'])
    c1 = pg.evaluate(CARD, 1)
    chk('이번 주 · 이번 주 도장·연습 횟수는 보임', c1['count'] == '1' and '2번' in c1['min'], c1)
    chk('이번 주 · 이번 주 질문·답변 보임',
        (not c1['qaHidden']) and '이번 주 질문입니다' in c1['qaText'] and '이번 주 답변입니다' in c1['qaText'], c1['qaText'])
    chk('이번 주 · 이번 주 녹음 보임(12/14)', c1['hasAudio'] and '12/14' in c1['when'], c1['when'])
    c2 = pg.evaluate(CARD, 2)
    chk('이번 주 · 옛 키라도 오늘(12/14) 녹음은 보임', c2['hasAudio'] and '12/14' in c2['when'], c2['when'])
    chk('이번 주 · 녹음 2건 집계', h['audioStat'] == '녹음 2건', h['audioStat'])
    chk('스크립트 오류 없음', not errs, errs)
    pg.screenshot(path=os.path.join(SHOTS, 'this-week.png'))

    # ══════════ 2) ‹ 지난주 — 지난주 기록 그대로 ══════════
    goto_week(pg, -1)
    h = pg.evaluate(HEAD)
    chk('지난주 · 머리말', h['badge'] == '지난주' and '12월 7일' in h['range'] and '12월 13일' in h['range'], h)
    c0 = pg.evaluate(CARD, 0)
    chk('지난주 · 도장 2개', c0['count'] == '2' and c0['daysOn'] == 2, c0)
    chk('지난주 · 연습 4번', '4번' in c0['min'], c0['min'])
    chk('지난주 · 평가 도장 있음', c0['evalBtn'] == '도장 바꾸기', c0['evalBtn'])
    chk('지난주 · 옛 질문·답변 보임',
        (not c0['qaHidden']) and '지난주 질문입니다' in c0['qaText'] and '지난주 답변입니다' in c0['qaText'], c0['qaText'])
    chk('지난주 · 옛 과제 보임', (not c0['hwHidden']) and '크로매틱' in c0['hwText'], c0['hwText'])
    chk('지난주 · 12/13 녹음은 한 주일이 지나 지워졌다(2026-12-19 지시)', c0['hasAudio'] is False, c0['when'])
    c1 = pg.evaluate(CARD, 1)
    chk('지난주 · 이번 주 질문·녹음은 안 보임',
        c1['qaHidden'] and c1['hasAudio'] is False and c1['count'] == '0', c1)
    c2 = pg.evaluate(CARD, 2)
    chk('지난주 · 12/14 녹음은 안 보임', c2['hasAudio'] is False, c2['when'])
    pg.screenshot(path=os.path.join(SHOTS, 'last-week.png'))

    # ══════════ 4) 이번 주에 새로 녹음 → 주간 키 ══════════
    pg.click('#backToday'); pg.wait_for_timeout(500)
    pg.evaluate(CLOCK, pg.evaluate("t => new Date(t).getTime()", MON_NOW))
    fired = False
    try:
        with pg.expect_file_chooser(timeout=2500) as fc:
            pg.click('#roster .card[data-i="0"] .rec-btn')
        fc.value.set_files(audio)
        fired = True
    except Exception:
        fired = False      # 마이크가 열렸다 — 1.5초 녹음하고 다시 눌러 저장
    if not fired:
        pg.wait_for_timeout(1500)
        pg.click('#roster .card[data-i="0"] .rec-btn')
    pg.wait_for_timeout(2200)
    weekly_audio = kv.value(k('c:A:audio:0:2026-12-14'))
    weekly_meta = kv.value(k('c:A:ameta:0:2026-12-14'))
    chk('새 녹음은 주간 키에 저장(c:A:audio:0:2026-12-14)', weekly_audio is not None and weekly_audio.startswith('data:audio/'),
        (weekly_audio or '')[:32])
    chk('녹음 정보도 주간 키(c:A:ameta:0:2026-12-14)', weekly_meta is not None and '2026-12-14' in (weekly_meta or ''), weekly_meta)
    chk('옛 무날짜 키(12/13 녹음)는 지난 주라서 이미 정리됨', kv.value(k('c:A:audio:0')) is None, kv.value(k('c:A:audio:0')))
    c0 = pg.evaluate(CARD, 0)
    chk('녹음한 카드에 12/14 녹음으로 보임', c0['hasAudio'] and '12/14' in c0['when'], c0['when'])
    chk('새 녹음 뒤에도 옛 키는 다시 생기지 않는다', kv.value(k('c:A:audio:0')) is None,
        (kv.value(k('c:A:audio:0')) or '')[:24])
    pg.evaluate(CLOCK, pg.evaluate("t => new Date(t).getTime()", MON_NOW))
    goto_week(pg, -1)
    c0 = pg.evaluate(CARD, 0)
    chk('그 녹음은 지난주 화면에는 안 보임(지난 주 녹음은 남기지 않음)', c0['hasAudio'] is False, c0['when'])
    goto_week(pg, 1)

    # ══════════ 6) 반 옮기기 — 주간 키까지 함께 ══════════
    pg.wait_for_timeout(400)
    pg.click('#roster .card[data-i="1"] .move-btn')
    pg.wait_for_selector('#moveModal:not([hidden])', timeout=6000)
    pg.wait_for_timeout(700)
    pg.click('#moveList .mlcs[data-cls="C"]')
    pg.wait_for_timeout(300)
    pg.click('#moveOk')
    try:
        pg.wait_for_function("() => document.getElementById('toast').textContent.indexOf('옮겼어요') >= 0", timeout=20000)
    except Exception:
        pass
    pg.wait_for_timeout(1200)
    moved = {
        'q': kv.value(k('c:C:stu:0:q:2026-12-14')),
        'a': kv.value(k('c:C:stu:0:a:2026-12-14')),
        'audio': kv.value(k('c:C:audio:0:2026-12-14')),
        'ameta': kv.value(k('c:C:ameta:0:2026-12-14')),
        'tick': kv.value(k('c:C:tick:0:2026-12-14')),
    }
    chk('반 옮기기 · 이번 주 질문·답변·녹음·도장이 함께 옮겨짐',
        moved['q'] == '이번 주 질문입니다' and moved['a'] == '이번 주 답변입니다'
        and (moved['audio'] or '').startswith('data:audio/') and moved['ameta'] and moved['tick'] == '1', moved)
    chk('반 옮기기 · 원래 반의 주간 키는 지워짐',
        kv.value(k('c:A:stu:1:q:2026-12-14')) is None and kv.value(k('c:A:audio:1:2026-12-14')) is None,
        (kv.value(k('c:A:stu:1:q:2026-12-14')), kv.value(k('c:A:audio:1:2026-12-14'))))

    # ══════════ 6-2) 내보내기 — 주간 키까지 지운다 ══════════
    pg.click('#roster .card[data-i="2"] .phone-reset')
    pg.wait_for_selector('#expModal:not([hidden])', timeout=6000)
    pg.wait_for_timeout(300)
    pg.click('#expOk')
    try:
        pg.wait_for_function("() => document.getElementById('toast').textContent.indexOf('내보냈어요') >= 0", timeout=20000)
    except Exception:
        pass
    pg.wait_for_timeout(900)
    chk('내보내기 · 옛 키·이름·전화가 지워짐',
        kv.value(k('c:A:audio:2')) is None and kv.value(k('c:A:ameta:2')) is None
        and kv.value(k('c:A:stu:2:name')) is None, kv.value(k('c:A:audio:2')))
    chk('내보내기 · 남의 주간 키는 그대로', kv.value(k('c:A:stu:1:q:2026-12-14')) is None
        and kv.value(k('c:A:audio:0:2026-12-14')) is not None)
    chk('1단계 스크립트 오류 없음', not errs, errs)
    ctx.close()

    # ══════════ 3) 일요일 밤에 열어 둔 화면 → 월요일 0시에 새 주 ══════════
    kv2 = MockKV(dict(SEED))
    ctx2, pg2, errs2, _ = new_page(br, kv2, SUN_NOW)
    open_teacher(pg2)
    h = pg2.evaluate(HEAD)
    c0 = pg2.evaluate(CARD, 0)
    chk('일요일 밤 · 지난주(12/07~12/13)를 이번 주로 보고 있음',
        h['badge'] == '이번 주' and '12월 7일' in h['range'] and c0['count'] == '2', (h, c0['count']))
    chk('일요일 밤 · 지난주 도장·평가·질문·녹음이 보임',
        c0['daysOn'] == 2 and c0['evalBtn'] == '도장 바꾸기' and '지난주 질문입니다' in c0['qaText']
        and c0['hasAudio'] and '12/13' in c0['when'], c0)
    pg2.screenshot(path=os.path.join(SHOTS, 'sun-2350.png'))

    # 자정을 넘긴다 — 앱을 다시 열지 않고 화면만 되살아난 상황
    pg2.evaluate(CLOCK, pg2.evaluate("t => new Date(t).getTime()", MON_AFTER))
    pg2.evaluate("() => { document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new Event('focus')); }")
    pg2.wait_for_timeout(700)
    h = pg2.evaluate(HEAD)
    c0 = pg2.evaluate(CARD, 0)
    chk('월요일 0시 · 화면이 새 주(12/14~12/20)로 넘어감',
        h['badge'] == '이번 주' and '12월 14일' in h['range'] and '12월 20일' in h['range'], h)
    chk('월요일 0시 · 도장·연습 횟수가 새 주로 초기화', c0['count'] == '0' and c0['daysOn'] == 0 and c0['min'] == '', c0)
    chk('월요일 0시 · 평가 도장 사라짐', c0['evalBtn'] == '평가 도장 찍기', c0['evalBtn'])
    chk('월요일 0시 · 지난주 질문·답변 사라짐', c0['qaHidden'], c0['qaText'])
    chk('월요일 0시 · 지난주 녹음 사라짐', c0['hasAudio'] is False, c0['when'])
    chk('월요일 0시 · 보던 주 위치도 이번 주로', h['offset'] == '0', h['offset'])
    chk('월요일 0시 · 오늘(12/14) 열 표시',
        pg2.evaluate("() => (document.querySelector('#roster .card[data-i=\"0\"] .day.today .dnum')||{}).textContent") == '14',
        pg2.evaluate("() => (document.querySelector('#roster .card[data-i=\"0\"] .day.today .dnum')||{}).textContent"))
    pg2.screenshot(path=os.path.join(SHOTS, 'mon-0005-after.png'))
    goto_week(pg2, -1)
    c0 = pg2.evaluate(CARD, 0)
    chk('월요일 0시 뒤 ‹ 지난주로 가면 지난주 기록 그대로',
        c0['count'] == '2' and '지난주 질문입니다' in c0['qaText'] and '12/13' in c0['when'], c0)
    chk('2단계 스크립트 오류 없음', not errs2, errs2)
    ctx2.close()

    # ══════════ 5) 학생 — 이번 주 질문은 그 주에만 ══════════
    kv3 = MockKV(dict(SEED))
    ctx3, pg3, errs3, _ = new_page(br, kv3, MON_NOW, me='0')
    pg3.wait_for_timeout(1200)
    chk('학생 · 이번 주에는 질문하기 단추', pg3.locator('#qaAsk0').count() == 1,
        pg3.locator('#qaAsk0').count())
    pg3.click('#qaAsk0'); pg3.wait_for_timeout(400)
    pg3.fill('#qaIn0', '이번 주에 남긴 질문')
    pg3.click('#qaSave0'); pg3.wait_for_timeout(1400)
    chk('학생 · 이번 주 질문은 주간 키로 저장', kv3.value(k('c:A:stu:0:q:2026-12-14')) == '이번 주에 남긴 질문',
        kv3.value(k('c:A:stu:0:q:2026-12-14')))
    chk('학생 · 옛 질문 키는 그대로(지난주 몫)', kv3.value(k('c:A:stu:0:q')) == '지난주 질문입니다',
        kv3.value(k('c:A:stu:0:q')))
    goto_week(pg3, -1)
    c0 = pg3.evaluate(CARD, 0)
    chk('학생 · 지난주에는 옛 질문이 보임', '지난주 질문입니다' in c0['qaText'], c0['qaText'])
    yes = pg3.evaluate("() => { const t = document.querySelector('#roster .card[data-i=\"0\"] .qa'); return t ? t.innerText : ''; }")
    chk('학생 · 지난주 화면에 이번 주 질문은 없음', '이번 주에 남긴 질문' not in yes, yes[:80])
    chk('3단계 스크립트 오류 없음', not errs3, errs3)
    ctx3.close()

    # ══════════ 7) 반별 수업 요일 — 그 반 첫 수업 요일 0시에 새 주 ══════════
    SEED2 = dict(SEED)
    SEED2.update({
        k('c:A:sched'): json.dumps({'days': [0], 'start': '18:00', 'end': '19:30'}),
        k('c:B:sched'): json.dumps({'days': [4], 'start': '18:00', 'end': '19:30'}),   # 금통반(금)
        k('c:C:sched'): json.dumps({'days': [3], 'start': '18:00', 'end': '19:30'}),   # 색소폰기초(목)
        k('c:B:stu:0:name'): '안영숙', k('c:B:stu:0:phone'): '01055556666',
        k('c:B:stu:1:name'): '길숙미', k('c:B:stu:1:phone'): '01077770000',
        k('c:C:stu:0:name'): '윤재성', k('c:C:stu:0:phone'): '01099990000',
        # 직전 배포(모든 반 월요일 기준)가 금요일 반의 이번 주에 2026-12-14 이름으로 저장한 기록
        k('c:B:stu:0:q:2026-12-14'): '월요일 기준으로 저장된 질문',
        k('c:B:stu:0:a:2026-12-14'): '월요일 기준으로 저장된 답변',
        k('c:B:audio:0:2026-12-14'): 'data:audio/webm;base64,GkXfo0AgQoaBAUL3',
        k('c:B:ameta:0:2026-12-14'): json.dumps({'time': '2026-12-14T01:00:00.000Z', 'size': 23000}),
        # 주 구분 없던 시절의 질문
        k('c:B:stu:1:q'): '옛 무날짜 질문',
        # 목요일 반 이번 주(12/10~12/16) 기록 — 목요일 0시에 새 주가 되면 사라져야 한다
        k('c:C:tick:0:2026-12-10'): '1', k('c:C:cnt:0:2026-12-10'): '3',
        k('c:C:tick:0:2026-12-16'): '1', k('c:C:cnt:0:2026-12-16'): '2',
    })
    kv4 = MockKV(dict(SEED2))
    ctx4, pg4, errs4, _ = new_page(br, kv4, MON_NOW)
    open_teacher(pg4)

    # ── 7-1) 월요일 반(A반): 월~일
    h = head(pg4)
    chk('월요일 반 · 이번 주는 월~일(12/14~12/20)', '12월 14일' in h['range'] and '12월 20일' in h['range'], h['range'])
    chk('월요일 반 · 요일 글자 월화수목금토일', dows(pg4) == list('월화수목금토일'), dows(pg4))
    chk('월요일 반 · 14~20일 · 오늘은 첫 칸', nums(pg4) == [str(n) for n in range(14, 21)] and days(pg4)[0]['today'], days(pg4))

    # ── 7-2) 금요일 반(B반·금통반): 금~목, 12/11~12/17
    h = pick_class(pg4, 'B')
    chk('금요일 반 · 이번 주는 금~목(12/11~12/17)', '12월 11일' in h['range'] and '12월 17일' in h['range'], h['range'])
    chk('금요일 반 · 요일 글자 금토일월화수목', dows(pg4) == list('금토일월화수목'), dows(pg4))
    d = days(pg4)
    chk('금요일 반 · 11~17일 · 오늘(14일)은 넷째 칸', nums(pg4) == [str(n) for n in range(11, 18)] and d[3]['today'] and not d[0]['today'], d)
    chk('금요일 반 · 머리말에 금요일 일정', '금요일 오후 6:00–7:30' in h['sub'], h['sub'])
    chk('금요일 반 · 금~일은 지난 날 · 화~목은 아직 안 온 날',
        [x['future'] for x in d] == [False, False, False, False, True, True, True],
        [x['future'] for x in d])

    # ── 7-3) 직전 배포(월요일 기준)가 남긴 2026-12-14 키도 이번 주 기록으로 읽힌다
    c0 = pg4.evaluate(CARD, 0)
    chk('금요일 반 · 12/14 이름으로 저장된 질문·답변이 이번 주에 보임',
        (not c0['qaHidden']) and '월요일 기준으로 저장된 질문' in c0['qaText']
        and '월요일 기준으로 저장된 답변' in c0['qaText'], c0['qaText'])
    chk('금요일 반 · 12/14 이름으로 저장된 녹음도 이번 주에 보임', c0['hasAudio'] and '12/14' in c0['when'], c0['when'])
    c1b = pg4.evaluate(CARD, 1)
    chk('금요일 반 · 옛 무날짜 질문도 이번 주(12/13과 겹치는 주)에 보임',
        (not c1b['qaHidden']) and '옛 무날짜 질문' in c1b['qaText'], c1b['qaText'])
    pg4.screenshot(path=os.path.join(SHOTS, 'fri-this-week.png'))
    goto_week(pg4, 1)
    c1b = pg4.evaluate(CARD, 1)
    h = head(pg4)
    chk('금요일 반 · 다음 주(12/18~12/24)에는 옛 질문이 안 보임', c1b['qaHidden'] and '12월 18일' in h['range'], (h['range'], c1b['qaText']))
    c0 = pg4.evaluate(CARD, 0)
    chk('금요일 반 · 다음 주에는 12/14 질문·녹음도 안 보임', c0['qaHidden'] and c0['hasAudio'] is False, c0)
    pg4.click('#backToday'); pg4.wait_for_timeout(500)

    # ── 7-4) 이번 주 답변을 쓰면 주 시작 키(12/11)로 모이고, 12/14 사본은 지워진다
    pg4.click('#qaAnsEdit0'); pg4.wait_for_timeout(300)
    pg4.fill('#qaAnsIn0', '이번 주에 새로 쓴 답변')
    pg4.click('#qaAnsSave0'); pg4.wait_for_timeout(1400)
    chk('금요일 반 · 새 답변은 주 시작 키(c:B:stu:0:a:2026-12-11)',
        kv4.value(k('c:B:stu:0:a:2026-12-11')) == '이번 주에 새로 쓴 답변', kv4.value(k('c:B:stu:0:a:2026-12-11')))
    chk('금요일 반 · 다른 날짜(12/14) 사본은 지워 둘로 안 보임', kv4.value(k('c:B:stu:0:a:2026-12-14')) is None,
        kv4.value(k('c:B:stu:0:a:2026-12-14')))
    c0 = pg4.evaluate(CARD, 0)
    chk('금요일 반 · 새 답변이 화면에 보임', '이번 주에 새로 쓴 답변' in c0['qaText'], c0['qaText'])

    # ── 7-5) 목요일 반(C반·색소폰기초): 목~수, 12/10~12/16
    h = pick_class(pg4, 'C')
    chk('목요일 반 · 이번 주는 목~수(12/10~12/16)', '12월 10일' in h['range'] and '12월 16일' in h['range'], h['range'])
    chk('목요일 반 · 요일 글자 목금토일월화수', dows(pg4) == list('목금토일월화수'), dows(pg4))
    d = days(pg4)
    chk('목요일 반 · 10~16일 · 오늘(14일)은 다섯째 칸', nums(pg4) == [str(n) for n in range(10, 17)] and d[4]['today'], d)
    c0 = pg4.evaluate(CARD, 0)
    chk('목요일 반 · 이번 주 12/10·12/16 도장 둘 다 보임', c0['count'] == '2' and d[0]['on'] and d[6]['on'], c0)
    pg4.screenshot(path=os.path.join(SHOTS, 'thu-this-week.png'))
    chk('4단계 스크립트 오류 없음', not errs4, errs4)
    ctx4.close()

    # ══════════ 7-6) 목요일 반 — 수 23:50 → 목 00:05 에 새 주 ══════════
    WED_LATE = '2026-12-16T23:50:00+09:00'      # 목요일 반 주간(12/10~12/16)의 마지막 밤
    THU_EARLY = '2026-12-17T00:05:00+09:00'     # 목요일 0시 5분 → 새 주(12/17~12/23)
    kv5 = MockKV(dict(SEED2))
    ctx5, pg5, errs5, _ = new_page(br, kv5, WED_LATE)
    open_teacher(pg5)
    pick_class(pg5, 'C')
    h = tick_clock(pg5, WED_LATE)
    chk('목요일 반 · 수요일 밤에는 아직 12/10~12/16', '12월 10일' in h['range'] and '12월 16일' in h['range'], h['range'])
    c0 = pg5.evaluate(CARD, 0)
    chk('목요일 반 · 수요일 밤 도장 2개', c0['count'] == '2', c0['count'])
    h = tick_clock(pg5, THU_EARLY)
    chk('목요일 반 · 목요일 0시에 새 주(12/17~12/23)', '12월 17일' in h['range'] and '12월 23일' in h['range'], h['range'])
    chk('목요일 반 · 새 주 요일 글자 목금토일월화수', dows(pg5) == list('목금토일월화수'), dows(pg5))
    d = days(pg5)
    chk('목요일 반 · 새 주는 17일이 첫 칸이고 오늘 표시', nums(pg5) == [str(n) for n in range(17, 24)] and d[0]['today'], d)
    c0 = pg5.evaluate(CARD, 0)
    chk('목요일 반 · 도장·연습 횟수는 새 주로 초기화', c0['count'] == '0' and c0['min'] == '' and c0['daysOn'] == 0, c0)
    chk('목요일 반 · 보던 주 위치도 이번 주로', h['offset'] == '0', h['offset'])
    pg5.screenshot(path=os.path.join(SHOTS, 'thu-0005-after.png'))
    goto_week(pg5, -1)
    h = head(pg5)
    c0 = pg5.evaluate(CARD, 0)
    chk('목요일 반 · ‹ 지난주(12/10~12/16) 기록 그대로', '12월 10일' in h['range'] and c0['count'] == '2', (h['range'], c0['count']))
    chk('5단계 스크립트 오류 없음', not errs5, errs5)
    ctx5.close()

    # ══════════ 7-7) 금요일 반 — 목 23:50 → 금 00:05 에 새 주 ══════════
    THU_LATE = '2026-12-17T23:50:00+09:00'      # 금요일 반 주간(12/11~12/17)의 마지막 밤
    FRI_EARLY = '2026-12-18T00:05:00+09:00'     # 금요일 0시 5분 → 새 주(12/18~12/24)
    kv6 = MockKV(dict(SEED2))
    ctx6, pg6, errs6, _ = new_page(br, kv6, THU_LATE)
    open_teacher(pg6)
    pick_class(pg6, 'B')
    h = tick_clock(pg6, THU_LATE)
    chk('금요일 반 · 목요일 밤에는 아직 12/11~12/17', '12월 11일' in h['range'] and '12월 17일' in h['range'], h['range'])
    c0 = pg6.evaluate(CARD, 0)
    chk('금요일 반 · 목요일 밤 12/14 이름 녹음은 이번 주에 보임', c0['hasAudio'] and '12/14' in c0['when'], c0['when'])
    h = tick_clock(pg6, FRI_EARLY)
    chk('금요일 반 · 금요일 0시에 새 주(12/18~12/24)', '12월 18일' in h['range'] and '12월 24일' in h['range'], h['range'])
    chk('금요일 반 · 새 주 요일 글자 금토일월화수목', dows(pg6) == list('금토일월화수목'), dows(pg6))
    c0 = pg6.evaluate(CARD, 0)
    chk('금요일 반 · 새 주에는 12/14 녹음·질문 안 보임', c0['hasAudio'] is False and c0['qaHidden'], c0)
    chk('6단계 스크립트 오류 없음', not errs6, errs6)
    ctx6.close()

    # ══════════ 7-8) 선생님이 수업 요일을 바꾸면 그 반 주간도 바로 바뀐다 ══════════
    kv7 = MockKV(dict(SEED2))
    ctx7, pg7, errs7, _ = new_page(br, kv7, MON_NOW)
    open_teacher(pg7)
    pg7.click('#weekSchedBtn')
    pg7.wait_for_selector('#schedModal:not([hidden])')
    pg7.click('#schedDays .dchip[data-d="0"]')      # 월요일 해제
    pg7.click('#schedDays .dchip[data-d="1"]')      # 화요일
    pg7.click('#schedSave')
    pg7.wait_for_timeout(1200)
    h = head(pg7)
    chk('일정 수정(월→화) 직후 주간이 화요일 기준(12/08~12/14)', '12월 8일' in h['range'] and '12월 14일' in h['range'], h['range'])
    chk('일정 수정 뒤 요일 글자 화수목금토일월', dows(pg7) == list('화수목금토일월'), dows(pg7))
    chk('일정 수정 뒤 오늘은 마지막 칸', days(pg7)[6]['today'] if len(days(pg7)) == 7 else False, nums(pg7))
    chk('일정 수정 뒤 저장된 요일', json.loads(kv7.value(k('c:A:sched'))).get('days') == [1], kv7.value(k('c:A:sched')))
    pg7.screenshot(path=os.path.join(SHOTS, 'sched-edit-tue.png'))
    chk('7단계 스크립트 오류 없음', not errs7, errs7)
    ctx7.close()

    br.close()

ok = sum(1 for r in res if r[1])
print('\n%s %d/%d' % ('통과' if ok == len(res) else '실패', ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
