#!/usr/bin/env python3
"""210×460(큰 글자)에서 시트(모달)가 한 화면에 들어오는지 — 로컬 목 전용.

    python3 test-sheets-210.py                # 목사님 수첩(index.html)
    REPO=baek python3 test-sheets-210.py      # 백승국 님 사본

운영 Supabase는 쓰지도 읽지도 않는다(file:// + MockKV). 글자는 실제 기기처럼
1.45배로 키운다(smoke-live-210.py 의 BUMPX 와 같은 방식).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

BASE = os.path.dirname(os.path.abspath(__file__))
BAEK = os.environ.get('REPO', '') == 'baek'
NS = 'baek:' if BAEK else ''
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-210')
os.makedirs(SHOTS, exist_ok=True)
TPIN = '0389' if BAEK else '2561'

BUMP = r"""() => {
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const fs = parseFloat(cs.fontSize);
    if (!fs || fs <= 0) continue;
    const hasText = Array.from(e.childNodes).some(c => c.nodeType === 3 && c.textContent.trim());
    const hasValue = e.tagName === 'INPUT' || e.tagName === 'TEXTAREA' || e.tagName === 'SELECT';
    if (!hasText && !hasValue) continue;
    e.style.fontSize = (fs * 1.45).toFixed(2) + 'px';
  }
  return true;
}
"""

MEASURE = r"""(sel) => {
  const sh = document.querySelector(sel + ' .esheet');
  if (!sh) return null;
  const R = e => e.getBoundingClientRect();
  const r = R(sh);
  const btns = Array.from(sh.querySelectorAll('.ebtn')).map(b => {
    const q = R(b);
    return {t: b.textContent.trim(),
            inside: q.left >= r.left - 1 && q.right <= r.right + 1 && q.top >= r.top - 1 && q.bottom <= r.bottom + 1,
            cut: b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1};
  });
  const cut = [];
  Array.from(sh.querySelectorAll('*')).forEach(e => {
    if (!e.textContent || !e.textContent.trim()) return;
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const own = Array.from(e.childNodes).some(c => c.nodeType === 3 && c.textContent.trim());
    if (!own) return;
    if (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1) {
      cut.push((e.id || e.className || e.tagName) + ' ' + e.scrollWidth + '/' + e.clientWidth);
    }
  });
  const h2 = sh.querySelector('h2');
  return {scroll: sh.scrollHeight - sh.clientHeight, h: Math.round(r.height),
          top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight,
          btns: btns, cut: cut.slice(0, 6),
          h2: h2 ? [h2.textContent.trim(), Math.round(R(h2).height)] : null,
          docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}
"""

res = []


def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))


def seed():
    rows = {
        NS + 'classes:list': json.dumps(['A', 'B', 'C']),
        NS + 'c:A:name': '색소폰 · 기초',
        NS + 'c:A:stu:0:name': '신영철',
        NS + 'c:A:stu:0:phone': '01092492404',
        NS + 'c:A:stu:1:name': '김가나다라마바사',
        NS + 'c:A:stu:1:phone': '01012345678',
        NS + 'c:A:sched': json.dumps({'days': [3], 'start': '18:00', 'end': '19:30'}),
        NS + 'c:A:eval:0:2026-12-11:badge': 'great',
        NS + 'c:A:eval:0:2026-12-11:note': '코드 전환이 많이 늘었어요.',
    }
    return rows


with sync_playwright() as p:
    br = p.chromium.launch()
    for bump in (1.45, 1.0):
        ctx = br.new_context(viewport={'width': 210, 'height': 460}, device_scale_factor=3,
                             locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        errs = []
        kv = MockKV(seed())
        kv.install(pg)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
        pg.wait_for_timeout(500)
        tag = 'x%.2f' % bump
        # 학생: 반 입장 번호 창
        pg.click('#lGoOpen')
        pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(300)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(150)
        m = pg.evaluate(MEASURE, '#entryModal')
        pg.locator('#entryModal .esheet').screenshot(path=os.path.join(SHOTS, '%s-entrypin.png' % tag))
        chk('%s · 입장 번호 창: 스크롤 없음·화면 안' % tag, m['scroll'] <= 0 and m['bottom'] <= m['vh'] + 1 and m['top'] >= 0, m)
        chk('%s · 입장 번호 창: 단추 잘림 없음' % tag, all(b['inside'] and not b['cut'] for b in m['btns']), m['btns'])
        chk('%s · 입장 번호 창: 글자 잘림 없음' % tag, not m['cut'], m['cut'])
        chk('%s · 입장 번호 창: 가로 넘침 없음' % tag, m['docX'] <= 0, m['docX'])
        pg.screenshot(path=os.path.join(SHOTS, '%s-entrypin-full.png' % tag))
        pg.click('#entryCancel'); pg.wait_for_timeout(200)
        # 학생 등록 화면(반 입장 번호를 먼저 통과한다)
        pg.click('#lGoReg'); pg.wait_for_timeout(600)
        if pg.locator('#entryModal').is_visible():
            pg.fill('#entryPin', NS and '1111' or '1111'); pg.click('#entryOk'); pg.wait_for_timeout(700)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(120)
        pg.screenshot(path=os.path.join(SHOTS, '%s-land-reg.png' % tag), full_page=False)
        r = pg.evaluate("""() => {
          const q = s => document.querySelector(s), R = e => e && e.getBoundingClientRect();
          const ok = q('#lRegOk');
          return {ok: ok && ok.offsetParent ? [Math.round(R(ok).top), Math.round(R(ok).bottom)] : null,
                  vh: innerHeight,
                  docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                  scroll: Math.round(document.documentElement.scrollHeight - innerHeight)};
        }""")
        chk('%s · 학생 등록: 가로 넘침 없음' % tag, r['docX'] <= 0, r)
        pg.evaluate("document.getElementById('lRegBack').click()"); pg.wait_for_timeout(250)
        # 선생님
        pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
        pg.wait_for_timeout(2000)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(150)
        # 일정 수정
        pg.click('#weekSchedBtn')
        pg.wait_for_selector('#schedModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(350)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(150)
        m = pg.evaluate(MEASURE, '#schedModal')
        d = pg.evaluate("""() => {
          const ch = Array.from(document.querySelectorAll('#schedDays .dchip'));
          return {n: ch.length,
                  boxes: ch.map(b => { const q = b.getBoundingClientRect();
                    return [Math.round(q.width), Math.round(q.height)]; }),
                  cuts: ch.filter(b => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1)
                          .map(b => b.textContent + ' ' + b.scrollWidth + '/' + b.clientWidth),
                  rows: new Set(ch.map(b => Math.round(b.getBoundingClientRect().top))).size,
                  tinW: Array.from(document.querySelectorAll('#schedModal .tin')).map(b => Math.round(b.getBoundingClientRect().width)),
                  tinH: Array.from(document.querySelectorAll('#schedModal .tin')).map(b => Math.round(b.getBoundingClientRect().height))};
        }""")
        pg.locator('#schedModal .esheet').screenshot(path=os.path.join(SHOTS, '%s-sched.png' % tag))
        pg.screenshot(path=os.path.join(SHOTS, '%s-sched-full.png' % tag))
        chk('%s · 일정 창: 스크롤 없음·화면 안' % tag, m['scroll'] <= 0 and m['bottom'] <= m['vh'] + 1 and m['top'] >= 0, m)
        chk('%s · 일정 창: 단추 잘림 없음' % tag, all(b['inside'] and not b['cut'] for b in m['btns']), m['btns'])
        chk('%s · 일정 창: 글자 잘림 없음' % tag, not m['cut'], m['cut'])
        chk('%s · 일정 창: 제목 두 줄 이하' % tag, m['h2'] and m['h2'][1] <= 46, m['h2'])
        chk('%s · 요일 칩 7개·글자 잘림 없음' % tag, d['n'] == 7 and not d['cuts'] and min(b[0] for b in d['boxes']) >= 24, d)
        chk('%s · 시간 입력 폭 90px 이상' % tag, min(d['tinW']) >= 90, d['tinW'])
        chk('%s · 일정 창: 가로 넘침 없음' % tag, m['docX'] <= 0, m['docX'])
        pg.click('#schedCancel'); pg.wait_for_timeout(250)
        # 입장 번호 설정
        pg.click('#entryBtn'); pg.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(300)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(120)
        m = pg.evaluate(MEASURE, '#entrySetModal')
        pins = pg.evaluate("""() => Array.from(document.querySelectorAll('#entrySetModal .pinrow')).map(r => {
          const q = r.getBoundingClientRect(), i = r.querySelector('.pinrow-in').getBoundingClientRect(),
                l = r.querySelector('.pinrow-cls');
          return {h: Math.round(q.height), inW: Math.round(i.width),
                  cut: l.scrollWidth > l.clientWidth + 1 || l.scrollHeight > l.clientHeight + 1,
                  lab: l.textContent}; })""")
        pg.locator('#entrySetModal .esheet').screenshot(path=os.path.join(SHOTS, '%s-entryset.png' % tag))
        chk('%s · 입장 번호 설정: 스크롤 없음·화면 안' % tag, m['scroll'] <= 0 and m['bottom'] <= m['vh'] + 1, m)
        chk('%s · 입장 번호 설정: 단추·글자 잘림 없음' % tag,
            all(b['inside'] and not b['cut'] for b in m['btns']) and not m['cut'], (m['btns'], m['cut']))
        chk('%s · 입장 번호 설정: 반 이름 잘림 없음' % tag, all(not x['cut'] for x in pins), pins)
        pg.click('#entrySetCancel'); pg.wait_for_timeout(250)
        # 반 관리
        pg.click('#classMgrBtn'); pg.wait_for_selector('#classMgrModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(300)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(120)
        m = pg.evaluate(MEASURE, '#classMgrModal')
        pg.locator('#classMgrModal .esheet').screenshot(path=os.path.join(SHOTS, '%s-classmgr.png' % tag))
        chk('%s · 반 관리: 스크롤 없음·화면 안' % tag, m['scroll'] <= 0 and m['bottom'] <= m['vh'] + 1, m)
        chk('%s · 반 관리: 단추 잘림 없음' % tag, all(b['inside'] and not b['cut'] for b in m['btns']), m['btns'])
        chk('%s · 반 관리: 글자 잘림 없음' % tag, not m['cut'], m['cut'])
        pg.click('#classMgrCancel'); pg.wait_for_timeout(250)
        # 평가 도장
        pg.click('#roster .card[data-i="0"] .eval-btn')
        pg.wait_for_selector('#evalModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(300)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(120)
        m = pg.evaluate(MEASURE, '#evalModal')
        bd = pg.evaluate("""() => Array.from(document.querySelectorAll('#evalGrid .ebadge')).map(b => {
          const q = b.getBoundingClientRect(), t = b.querySelector('.tx');
          return {w: Math.round(q.width), h: Math.round(q.height),
                  cut: t.scrollWidth > t.clientWidth + 1 || t.scrollHeight > t.clientHeight + 1}; })""")
        pg.locator('#evalModal .esheet').screenshot(path=os.path.join(SHOTS, '%s-eval.png' % tag))
        chk('%s · 평가 도장: 스크롤 없음·화면 안' % tag, m['scroll'] <= 0 and m['bottom'] <= m['vh'] + 1, m)
        chk('%s · 평가 도장: 단추·글자 잘림 없음' % tag,
            all(b['inside'] and not b['cut'] for b in m['btns']) and not m['cut'], (m['btns'], m['cut']))
        chk('%s · 평가 도장: 도장 칸 글자 잘림 없음' % tag, all(not x['cut'] for x in bd), bd)
        pg.click('#evalCancel'); pg.wait_for_timeout(250)
        # 반 옮기기
        pg.click('#roster .card[data-i="0"] .move-btn')
        pg.wait_for_selector('#moveModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(300)
        if bump != 1.0:
            pg.evaluate(BUMP); pg.wait_for_timeout(120)
        m = pg.evaluate(MEASURE, '#moveModal')
        pg.locator('#moveModal .esheet').screenshot(path=os.path.join(SHOTS, '%s-move.png' % tag))
        chk('%s · 반 옮기기: 스크롤 없음·화면 안' % tag, m['scroll'] <= 0 and m['bottom'] <= m['vh'] + 1, m)
        chk('%s · 반 옮기기: 단추·글자 잘림 없음' % tag,
            all(b['inside'] and not b['cut'] for b in m['btns']) and not m['cut'], (m['btns'], m['cut']))
        pg.click('#moveCancel'); pg.wait_for_timeout(200)
        chk('%s · JS 오류 없음' % tag, not errs, errs[:2])
        ctx.close()
    br.close()

ok = sum(1 for r in res if r[1])
print('\n%d/%d 통과' % (ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
