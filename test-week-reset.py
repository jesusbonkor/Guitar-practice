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
2) ‹ 지난주(12/07~12/13) — 지난주 기록이 그대로 보인다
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
  audioStat: document.getElementById('audioStat').textContent.trim(),
  offset: sessionStorage.getItem('week:offset'),
  total: document.getElementById('totalStamps').textContent.trim(),
})"""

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
    chk('지난주 · 12/13 녹음 보임', c0['hasAudio'] and '12/13' in c0['when'], c0['when'])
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
    chk('옛 무날짜 키는 건드리지 않음', (kv.value(k('c:A:audio:0')) or '').endswith('GkXfo0AgQoaBAUL0'), kv.value(k('c:A:audio:0')))
    c0 = pg.evaluate(CARD, 0)
    chk('녹음한 카드에 12/14 녹음으로 보임', c0['hasAudio'] and '12/14' in c0['when'], c0['when'])
    chk('새 녹음 뒤에도 옛 키 그대로 두었다', (kv.value(k('c:A:audio:0')) or '').endswith('GkXfo0AgQoaBAUL0'),
        (kv.value(k('c:A:audio:0')) or '')[:24])
    pg.evaluate(CLOCK, pg.evaluate("t => new Date(t).getTime()", MON_NOW))
    goto_week(pg, -1)
    c0 = pg.evaluate(CARD, 0)
    chk('그 녹음은 지난주 화면에는 안 보임(12/13 녹음이 보임)', '12/13' in c0['when'], c0['when'])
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

    br.close()

ok = sum(1 for r in res if r[1])
print('\n%s %d/%d' % ('통과' if ok == len(res) else '실패', ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
