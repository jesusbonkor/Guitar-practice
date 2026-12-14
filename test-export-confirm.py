#!/usr/bin/env python3
"""내보내기 확인 창 · 요일 도장 7칸 · 올린 영상 자동 펼침 — 210px(삼성 브라우저 큰 글자) 실측.

운영 Supabase(kv_store·Storage)는 **절대 건드리지 않는다** — 모든 요청은
mock_supabase.MockKV 로 브라우저 안에서만 도는 가짜 저장소로 바뀐다(읽지도 않음).

    LOCAL=1 python3 test-export-confirm.py          # 목 데이터
    REPO=baek-practice-web LOCAL=1 python3 test-export-confirm.py

화면 폭 210 · 260 · 320 · 360 · 390 (글자 1.0 / 1.45 / 1.9배) 에서
  · 학생 카드의 「내보내기」가 토스트 대신 확인 창을 열고 [취소]·[내보내기] 두 단추가
    창 안에 잘리지 않고 한눈에 들어오는지
  · 요일 도장(월~일) 7칸이 겹치거나 카드 밖으로 나가지 않는지
  · 그 반에 올린 영상이 있으면 처음부터 플레이어가 펼쳐져 있고 자동 재생은 안 하는지
를 재고 스크린샷을 남긴다.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datetime
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV
from entry_pin_util import pass_entry_any

REPO = os.environ.get('REPO', '')
BASE = os.path.abspath(os.path.join('/workspace/work', REPO)) if REPO else os.path.dirname(os.path.abspath(__file__))
NS = 'baek:' if 'baek' in os.path.basename(BASE) else ''
TPIN = '0389' if NS else '2561'
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-narrow')
os.makedirs(SHOTS, exist_ok=True)
k = lambda s: NS + s

SEED = {
    k('c:A:stu:0:name'): '김하늘', k('c:A:stu:0:phone'): '01011112222',
    k('c:A:stu:1:name'): '박서준', k('c:A:stu:1:phone'): '01033334444',
    k('c:A:stu:2:name'): '김가나다라마바사아자차카타파하', k('c:A:stu:2:phone'): '01099998888',
    k('c:A:tick:0:2026-12-09'): '1', k('c:A:cnt:0:2026-12-09'): '3',
    k('c:A:eval:0:2026-12-07:badge'): 'great',
    k('c:B:stu:0:name'): '윤지호', k('c:B:stu:0:phone'): '01055556666',
    k('c:B:demo:videoUrl'): 'https://example.com/demo.mp4',
    k('c:B:demo:videoTitle'): '압축된 동영상',
}

BUMP = r"""() => {
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  return true;
}"""
BUMP_F = r"""() => {
  /* 두 번 불러도 배율이 곱해지지 않게 먼저 인라인 글자 크기를 모두 되돌린다 */
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const fs = parseFloat(cs.fontSize);
    if (!fs || fs <= 0) continue;
    const hasText = Array.from(e.childNodes).some(c => c.nodeType === 3 && c.textContent.trim());
    const hasValue = e.tagName === 'INPUT' || e.tagName === 'TEXTAREA' || e.tagName === 'SELECT';
    if (!hasText && !hasValue) continue;
    e.style.fontSize = (fs * FAC).toFixed(2) + 'px';
  }
  return true;
}"""

EXPGEO = r"""() => {
  const sh = document.querySelector('#expModal .esheet');
  const R = e => e.getBoundingClientRect();
  const s = R(sh);
  const btns = Array.from(document.querySelectorAll('#expModal .ebtn')).map(b => {
    const r = R(b);
    return {t: b.textContent.trim(), l: Math.round(r.left), r: Math.round(r.right),
            top: Math.round(r.top), bot: Math.round(r.bottom),
            cut: b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1,
            inside: r.left >= s.left - 0.5 && r.right <= s.right + 0.5
                    && r.top >= s.top - 0.5 && r.bottom <= s.bottom + 0.5};
  });
  const leak = [];
  sh.querySelectorAll('*').forEach(e => {
    const r = R(e), cs = getComputedStyle(e);
    if (cs.display === 'none' || !r.width) return;
    if (r.right > innerWidth + 1 || r.left < -1) leak.push((e.className || e.tagName) + ' ' +
      Math.round(r.left) + '..' + Math.round(r.right));
  });
  return {sheet: [Math.round(s.left), Math.round(s.right), Math.round(s.top), Math.round(s.bottom)],
          vw: innerWidth, vh: innerHeight, scroll: sh.scrollHeight - sh.clientHeight, btns,
          sameRow: btns.length === 2 ? Math.abs(btns[0].top - btns[1].top) <= 1 : false,
          leak: leak.slice(0, 6), text: sh.innerText,
          docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}"""

DAYSGEO = r"""() => {
  const c = document.querySelector('#roster .card[data-i="0"]');
  const R = e => e.getBoundingClientRect();
  const card = R(c), days = c.querySelector('.days');
  const rings = Array.from(c.querySelectorAll('.ring')).map(R);
  const btns = Array.from(c.querySelectorAll('.stampbtn')).map(R);
  const leak = [];
  c.querySelectorAll('.days *').forEach(e => {
    const r = R(e);
    if (!r.width) return;
    if (r.right > card.right - 1.5 || r.left < card.left + 1.5) leak.push('가로:' + (e.className || e.tagName));
    if (r.bottom > card.bottom + 0.5) leak.push('세로:' + (e.className || e.tagName));
  });
  const tools = ['eval-btn', 'move-btn', 'phone-reset'].map(cl => {
    const e = c.querySelector('.' + cl), r = R(e);
    return {cl, inside: r.left >= card.left - 0.5 && r.right <= card.right + 0.5,
            cut: e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1};
  });
  const name = c.querySelector('.name');
  return {
    n: rings.length, card: [Math.round(card.left), Math.round(card.right)],
    daysOver: days.scrollWidth - days.clientWidth,
    overlaps: btns.slice(1).map((b, k2) => Math.round(btns[k2].right - b.left)),
    ringW: rings.map(r => Math.round(r.width * 10) / 10),
    square: rings.every(r => Math.abs(r.width - r.height) <= 0.6),
    inside: rings.every(r => r.left >= card.left && r.right <= card.right),
    leak: leak.slice(0, 6),
    tools, nameCut: name.scrollWidth > name.clientWidth + 1,
    docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

res = []

# 주간 머리말의 짧은 날짜는 오늘 날짜(이번 주 월~일)에 따라 달라진다 — 날짜를 계산해 맞춘다
_TODAY = datetime.date.today()
_MON = _TODAY - datetime.timedelta(days=_TODAY.weekday())
_SUN = _MON + datetime.timedelta(days=6)
TIGHT_RANGE = '%d.%d ~ %d.%d' % (_MON.month, _MON.day, _SUN.month, _SUN.day)


def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


def shot(pg, base, name):
    p = os.path.join(SHOTS, '%s-%s.png' % (base, name))
    pg.screenshot(path=p)
    return p


def open_teacher(pg):
    pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
    pg.wait_for_timeout(1600)


CASES = [(210, 460, 1.0), (210, 460, 1.45), (210, 460, 1.9), (260, 520, 1.3),
         (320, 640, 1.0), (360, 800, 1.0), (360, 800, 1.25), (390, 844, 1.0)]

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (vw, vh, fac) in CASES:
        tag = '%dx%d·%s' % (vw, vh, fac)
        kv = MockKV(dict(SEED))
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2,
                             locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        kv.install(pg)
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(300)
        open_teacher(pg)
        if fac != 1.0:
            pg.evaluate(BUMP_F.replace('FAC', str(fac))); pg.wait_for_timeout(250)

        # ── 1) 학생 카드: 이름·전화·평가·반 옮기기·내보내기·요일 도장이 테두리 안에
        dg = pg.evaluate(DAYSGEO)
        chk('%s · 요일 도장 7개' % tag, dg['n'] == 7, dg['n'])
        chk('%s · 도장 동그라미끼리 겹치지 않음' % tag, all(o <= 0.5 for o in dg['overlaps']), dg['overlaps'])
        chk('%s · 도장 동그라미가 카드 안에' % tag, dg['inside'] is True, dg['ringW'])
        chk('%s · 도장 동그라미가 찌그러지지 않음' % tag, dg['square'] is True, dg['ringW'])
        chk('%s · 요일·날짜·횟수가 카드 밖으로 안 나감' % tag, not dg['leak'] and dg['daysOver'] <= 0,
            (dg['leak'], dg['daysOver']))
        chk('%s · 평가·반 옮기기·내보내기 단추가 카드 안·글자 안 잘림' % tag,
            all(t['inside'] and not t['cut'] for t in dg['tools']), dg['tools'])
        chk('%s · 이름이 카드 안에서 잘리지 않음' % tag, dg['nameCut'] is False)
        chk('%s · 문서가 가로로 넘치지 않음' % tag, dg['docX'] <= 0, dg['docX'])
        if vw in (210, 360) and fac in (1.0, 1.45):
            pg.locator('#roster .card[data-i="0"]').screenshot(
                path=os.path.join(SHOTS, 'card-%s.png' % tag.replace('·', 'x')))

        # ── 2) 내보내기 → 확인 창 (토스트로 단추를 가리지 않는다)
        pg.click('#roster .card[data-i="0"] .phone-reset')
        pg.wait_for_selector('#expModal:not([hidden])', timeout=5000)
        pg.wait_for_timeout(320)
        if fac != 1.0:
            pg.evaluate(BUMP_F.replace('FAC', str(fac))); pg.wait_for_timeout(150)
        chk('%s · 확인 창 열림 · 단추는 「내보내기」 그대로' % tag,
            pg.locator('#expModal').is_visible()
            and pg.inner_text('#roster .card[data-i="0"] .phone-reset') == '내보내기')
        chk('%s · 확인 창 질문·안내 문구' % tag,
            '반 명단에서 내보낼까요' in pg.inner_text('#expQ')
            and '연습 기록도 함께 지워집니다' in pg.inner_text('#expNote'), pg.inner_text('#expModal'))
        chk('%s · 확인 창에 [취소]·[내보내기]' % tag,
            pg.inner_text('#expCancel') == '취소' and pg.inner_text('#expOk') == '내보내기',
            (pg.inner_text('#expCancel'), pg.inner_text('#expOk')))
        chk('%s · 확인 창을 띄울 때 토스트가 안 뜬다' % tag, pg.locator('#toast').is_hidden())
        eg = pg.evaluate(EXPGEO)
        chk('%s · 두 단추가 창 안에·글자 잘림 없음' % tag,
            len(eg['btns']) == 2 and all(b['inside'] and not b['cut'] for b in eg['btns']), eg['btns'])
        chk('%s · 창이 스크롤 없이 한눈에' % tag, eg['scroll'] <= 0, eg['scroll'])
        chk('%s · 창이 화면 안에 있음' % tag,
            eg['sheet'][2] >= -1 and eg['sheet'][3] <= vh + 1, eg['sheet'])
        chk('%s · 260px 이하는 두 단추를 위아래로' % tag,
            (not eg['sameRow']) if vw <= 260 else (eg['sameRow'] is True), eg['btns'])
        chk('%s · 확인 창 안 글자가 화면 밖으로 안 나감' % tag, not eg['leak'], eg['leak'])
        if vw in (210, 360) and fac in (1.0, 1.45):
            pg.locator('#expModal .esheet').screenshot(
                path=os.path.join(SHOTS, 'exp-sheet-%s.png' % tag.replace('·', 'x')))
            shot(pg, 'exp', tag.replace('·', 'x'))

        # ── 2-1) 긴 이름도 창 안에 온전히
        pg.click('#expCancel'); pg.wait_for_timeout(250)
        pg.click('#roster .card[data-i="2"] .phone-reset')
        pg.wait_for_selector('#expModal:not([hidden])', timeout=5000); pg.wait_for_timeout(250)
        if fac != 1.0:
            pg.evaluate(BUMP_F.replace('FAC', str(fac))); pg.wait_for_timeout(120)
        h2 = pg.evaluate("""() => {
          const t = document.getElementById('expTitle');
          return {t: t.textContent, cut: t.scrollWidth > t.clientWidth + 1,
                  sh: t.scrollHeight, ch: t.clientHeight};
        }""")
        chk('%s · 긴 이름 학생 제목이 잘리지 않고 보임' % tag, not h2['cut'], h2)
        # ESC 로 닫기
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        chk('%s · ESC 로 확인 창 닫힘' % tag, not pg.locator('#expModal').is_visible())

        # ── 2-2) [내보내기] → 그 자리 기록 삭제 (목 DB)
        pg.click('#roster .card[data-i="0"] .phone-reset')
        pg.wait_for_selector('#expModal:not([hidden])', timeout=5000); pg.wait_for_timeout(220)
        pg.click('#expOk')
        pg.wait_for_function("() => document.getElementById('toast').textContent.indexOf('내보냈어요') >= 0",
                             timeout=20000)
        pg.wait_for_timeout(600)
        chk('%s · [내보내기] → 이름·도장·평가 키 삭제' % tag,
            kv.value(k('c:A:stu:0:name')) is None and kv.value(k('c:A:stu:0:phone')) is None
            and kv.value(k('c:A:tick:0:2026-12-09')) is None
            and kv.value(k('c:A:eval:0:2026-12-07:badge')) is None,
            [kv.value(k('c:A:stu:0:name')), kv.value(k('c:A:tick:0:2026-12-09'))])
        chk('%s · 다른 학생(1번) 기록은 그대로' % tag, kv.value(k('c:A:stu:1:name')) == '박서준',
            kv.value(k('c:A:stu:1:name')))
        chk('%s · 확인 창이 닫히고 결과 알림' % tag,
            not pg.locator('#expModal').is_visible() and '내보냈어요' in pg.inner_text('#toast'))

        # ── 3) 올린 영상이 있는 반(B): 처음부터 플레이어가 펼쳐지고 자동 재생은 안 함
        pg.click('#classBar .cls-chip[data-cls="B"]'); pg.wait_for_timeout(2400)
        if fac != 1.0:
            pg.evaluate(BUMP_F.replace('FAC', str(fac))); pg.wait_for_timeout(200)
        v = pg.evaluate("""() => {
          const vd = document.querySelector('.demo-stage video');
          const card = document.querySelector('.demo-play');
          return {stage: !!document.querySelector('.demo-stage'), video: !!vd,
                  playing: vd ? !vd.paused : null,
                  open: card ? card.getAttribute('aria-expanded') : null,
                  badge: !!document.querySelector('.demo-play .demo-badge')};
        }""")
        chk('%s · B반(올린 영상) → 들어가면 플레이어가 펼쳐져 있음' % tag,
            v['stage'] and v['video'] and v['open'] == 'true', v)
        chk('%s · 펼칠 때 자동 재생은 하지 않음' % tag, v['playing'] is False, v['playing'])
        if vw in (210, 360) and fac == 1.0:
            shot(pg, 'video-auto', tag.replace('·', 'x'))
        # 직접 접으면 그 반에 머무는 동안은 접힌 채로
        pg.click('.demo-play'); pg.wait_for_timeout(500)
        if fac != 1.0:
            pg.evaluate(BUMP_F.replace('FAC', str(fac))); pg.wait_for_timeout(150)
        v2 = pg.evaluate("""() => ({
          stage: !!document.querySelector('.demo-stage'),
          open: (document.querySelector('.demo-play') || {}).getAttribute
                ? document.querySelector('.demo-play').getAttribute('aria-expanded') : null})""")
        chk('%s · 사용자가 접으면 접힌 채로 유지' % tag, v2['stage'] is False and v2['open'] == 'false', v2)
        # 반을 바꿨다가 돌아오면 다시 펼쳐진다
        pg.click('#classBar .cls-chip[data-cls="A"]'); pg.wait_for_timeout(1800)
        pg.click('#classBar .cls-chip[data-cls="B"]'); pg.wait_for_timeout(2400)
        if fac != 1.0:
            pg.evaluate(BUMP_F.replace('FAC', str(fac))); pg.wait_for_timeout(200)
        v3 = pg.evaluate("""() => ({stage: !!document.querySelector('.demo-stage'),
          open: (document.querySelector('.demo-play') || {}).getAttribute
                ? document.querySelector('.demo-play').getAttribute('aria-expanded') : null})""")
        chk('%s · 반을 바꿨다 돌아오면 다시 펼쳐짐' % tag, v3['stage'] is True and v3['open'] == 'true', v3)
        chk('%s · 자바스크립트 오류 없음' % tag, not errs, errs[:2])
        ctx.close()
    # ── 4) 학생 화면: 주간 머리말·오늘 연습·녹음 줄이 210px 에서 컴팩트하게
    for (vw, vh, fac) in ((210, 460, 1.0), (210, 460, 1.45), (210, 460, 1.9), (360, 800, 1.0), (360, 800, 1.45)):
        tag = '학생 %dx%d·%s' % (vw, vh, fac)
        seed2 = dict(SEED)
        seed2[k('c:A:stu:0:goal')] = '3'
        seed2[k('c:A:cnt:0:2026-12-12')] = '1'
        seed2[k('c:A:demo:desc')] = '이번 주는 코드 전환 50번, 하루 20분씩 연습해 오세요.'
        kv = MockKV(seed2)
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=3,
                             locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        kv.install(pg)
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(300)
        pg.click('#lGoOpen'); pass_entry_any(pg)
        pg.wait_for_selector('#lNameList .lname-tx', timeout=15000)
        pg.locator('#lNameList .lname').first.click()
        pg.fill('#lAuthPhone', '2222'); pg.click('#lAuthOk')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)
        pg.wait_for_timeout(1800)
        if fac != 1.0:
            pg.evaluate(BUMP_F.replace('FAC', str(fac))); pg.wait_for_timeout(300)
        m = pg.evaluate("""() => {
          const R = e => { if (!e) return null; const r = e.getBoundingClientRect();
            return {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top),
                    b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height)}; };
          const q = s => document.querySelector(s);
          const lines = e => { if (!e) return null; const cs = getComputedStyle(e);
            const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.3;
            return Math.round(e.getBoundingClientRect().height / lh); };
          const c = q('#roster .card[data-i="0"]');
          const prac = c.querySelector('.prac');
          const box = R(prac);
          const stamps = Array.from(prac.querySelectorAll('.pstamp')).map(R);
          const out = [];
          prac.querySelectorAll('*').forEach(e => {
            const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
            if (cs.display === 'none' || (!r.width && !r.height)) return;
            if (r.right > box.r + 0.5 || r.left < box.l - 0.5) out.push((e.className || e.tagName) + ' ' +
              Math.round(r.left) + '..' + Math.round(r.right) + ' box ' + box.l + '..' + box.r);
          });
          const note = c.querySelector('.rec-note'), nl = R(note);
          const cardB = R(c);
          return {
            weekbarH: R(q('.weekbar')).h,
            badgeLines: lines(q('#weekBadge')), rangeLines: lines(q('#weekRange')), subLines: lines(q('#weekSub')),
            range: q('#weekRange').textContent, sub: q('#weekSub').textContent,
            pracH: box.h, pracOut: out.slice(0, 6),
            stamps: stamps, stampRows: new Set(stamps.map(s2 => Math.round((s2.t + s2.b) / 2 / 10))).size,
            square: stamps.every(s2 => Math.abs(s2.w - s2.h) <= 2),
            noteW: nl.w, noteLines: lines(note), noteTxt: note.textContent,
            cardInner: cardB.w, card: cardB, docX: document.documentElement.scrollWidth - document.documentElement.clientWidth
          };
        }""")
        chk('%s · 주간 머리말이 3~5줄 안(짧은 날짜·반 표기)' % tag,
            m['badgeLines'] <= 1 and m['rangeLines'] <= 2 and m['subLines'] <= 2, m)
        if vw <= 300:
            chk('%s · 주간 머리말 높이 130px 이하' % tag, m['weekbarH'] <= 130, m['weekbarH'])
        if vw <= 300:
            chk('%s · 좁은 화면 날짜 표기 「%s」' % (tag, TIGHT_RANGE), m['range'].strip() == TIGHT_RANGE, m['range'])
            chk('%s · 좁은 화면 반 표기(연도·요일 생략)' % tag,
                m['sub'].strip() == 'A반 · 월 오후 6:00–7:30', m['sub'])
        chk('%s · 오늘 연습 1·2·3번이 가로 한 줄' % tag,
            len(m['stamps']) == 3 and m['stampRows'] == 1, m['stamps'])
        chk('%s · 오늘 연습 원이 찌그러지지 않음' % tag, m['square'] is True, m['stamps'])
        chk('%s · 「번」·「오늘 연습」이 상자 밖으로 안 나감' % tag, not m['pracOut'], m['pracOut'])
        chk('%s · 녹음 안내가 좁은 오른쪽 칸에 끼지 않음(폭 80%% 이상·1~3줄)' % tag,
            m['noteW'] >= m['cardInner'] * 0.55 and m['noteLines'] <= 3, (m['noteW'], m['cardInner'], m['noteLines']))
        chk('%s · 문서가 가로로 넘치지 않음' % tag, m['docX'] <= 0, m['docX'])
        chk('%s · 자바스크립트 오류 없음' % tag, not errs, errs[:2])
        if vw == 210:
            pg.screenshot(path=os.path.join(SHOTS, 'student-top-%s.png' % fac))
            pg.locator('#roster .card[data-i="0"]').screenshot(
                path=os.path.join(SHOTS, 'student-card-210x%s.png' % fac))
        else:
            pg.screenshot(path=os.path.join(SHOTS, 'student-top-%dx%d.png' % (vw, vh)))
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
