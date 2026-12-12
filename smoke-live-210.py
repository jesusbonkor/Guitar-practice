#!/usr/bin/env python3
"""배포판 읽기 전용 확인 — 210px(큰 글자) 컴팩트 배치 · 내보내기 확인 창 · 올린 영상 자동 펼침.

    python3 smoke-live-210.py                       # 목사님 수첩
    URL=https://jesusbonkor.github.io/Baek-practice/ TPIN=... python3 smoke-live-210.py   # 백승국 님 사본


쓰기(POST/PATCH/DELETE) 요청은 전부 막는다 → 운영 kv_store 무변경.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright

URL = os.environ.get('URL', 'https://jesusbonkor.github.io/Guitar-practice/')
SHOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build', 'shots-narrow')
os.makedirs(SHOT, exist_ok=True)
TPIN = os.environ.get('TPIN', '2561')
BUMP = r"""() => {
  for (const e of document.querySelectorAll('body *')) { if (e.style && e.style.fontSize) e.style.fontSize = ''; }
  return true;
}
"""
BUMPX = r"""() => {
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
res = []


def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))


with sync_playwright() as p:
    br = p.chromium.launch()
    for (vw, vh) in ((210, 460), (360, 800)):
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=3,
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
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/rest/v1/**', guard)
        pg.route('**/storage/v1/**', guard)
        pg.goto(URL, wait_until='load')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
        pg.wait_for_timeout(600)
        tag = '%dx%d' % (vw, vh)
        # 선생님 로그인(읽기만: 비밀번호 확인은 앱 안에서만)
        pg.click('#lGoTeacher'); pg.fill('#lTPin', TPIN); pg.click('#lTOk')
        pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
        pg.wait_for_timeout(2200)
        if vw == 210:
            pg.evaluate(BUMPX); pg.wait_for_timeout(200)
        w = pg.evaluate("""() => {
          const q = s => document.querySelector(s);
          const lines = e => { if (!e) return null; const cs = getComputedStyle(e);
            const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.3;
            return Math.round(e.getBoundingClientRect().height / lh); };
          const c = q('#roster .card[data-i="0"]');
          const rings = c ? Array.from(c.querySelectorAll('.ring')).map(e => e.getBoundingClientRect()) : [];
          const btns = c ? Array.from(c.querySelectorAll('.stampbtn')).map(e => e.getBoundingClientRect()) : [];
          const cr = c ? c.getBoundingClientRect() : null;
          const parts = {};
          ['.wk-badge', '.wk-range', '.wk-sub-row', '#weekSchedBtn', '.wk-btn'].forEach(sel => {
            const e = q(sel); if (e) { const r = e.getBoundingClientRect();
              parts[sel] = [Math.round(r.top), Math.round(r.bottom), Math.round(r.height)]; }
          });
          return {parts,
                  weekbarH: Math.round(q('.weekbar').getBoundingClientRect().height),
                  badge: lines(q('#weekBadge')), range: lines(q('#weekRange')), sub: lines(q('#weekSub')),
                  rangeTxt: q('#weekRange').textContent, subTxt: q('#weekSub').textContent,
                  rings: rings.length,
                  overlap: btns.slice(1).map((b, k) => Math.round(btns[k].right - b.left)),
                  inside: rings.every(r => cr && r.left >= cr.left && r.right <= cr.right),
                  square: rings.every(r => Math.abs(r.width - r.height) <= 1),
                  docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        }""")
        chk('%s · 주간 머리말 3~5줄·높이 130px 이하' % tag,
            w['badge'] <= 1 and w['range'] <= 2 and w['sub'] <= 2 and (vw > 300 or w['weekbarH'] <= 130), w)
        if vw == 210:
            chk('%s · 날짜·반 표기 컴팩트(12.7 ~ 12.13 / A반 · 월 오후 …)' % tag,
                '~' in w['rangeTxt'] and '일' not in w['rangeTxt'] and '요일' not in w['subTxt'],
                (w['rangeTxt'], w['subTxt']))
        chk('%s · 요일 도장 7칸 겹침 0·카드 안·정원' % tag,
            w['rings'] == 7 and all(o <= 0.5 for o in w['overlap']) and w['inside'] and w['square'], w)
        chk('%s · 가로 넘침 없음' % tag, w['docX'] <= 0, w['docX'])
        pg.screenshot(path=os.path.join(SHOT, 'live-%s-teacher.png' % tag))
        # 수업 일정 수정 시트 — 210px 에서 한 화면에 들어오는지(읽기만: [닫기] 로 닫는다)
        pg.click('#weekSchedBtn')
        pg.wait_for_selector('#schedModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(350)
        if vw == 210:
            pg.evaluate(BUMPX); pg.wait_for_timeout(150)
        s = pg.evaluate("""() => {
          const sh = document.querySelector('#schedModal .esheet'), r = sh.getBoundingClientRect();
          const chips = Array.from(document.querySelectorAll('#schedDays .dchip'));
          const btns = Array.from(sh.querySelectorAll('.ebtn')).map(b => { const q = b.getBoundingClientRect();
            return {t: b.textContent, inside: q.top >= r.top - 1 && q.bottom <= r.bottom + 1}; });
          return {scroll: sh.scrollHeight - sh.clientHeight, h: Math.round(r.height),
                  bottom: Math.round(r.bottom), vh: innerHeight, btns: btns, title: sh.querySelector('h2').innerText,
                  chipCut: chips.filter(c => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1).length,
                  chipBox: chips.length ? [Math.round(chips[0].getBoundingClientRect().width),
                                          Math.round(chips[0].getBoundingClientRect().height)] : null,
                  tinW: Array.from(sh.querySelectorAll('.tin')).map(i => Math.round(i.getBoundingClientRect().width)),
                  docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        }""")
        chk('%s · 일정 시트 · 한 화면·단추 창 안·요일 칸 글자 안 잘림' % tag,
            s['scroll'] <= 0 and s['bottom'] <= s['vh'] + 1 and all(b['inside'] for b in s['btns'])
            and s['chipCut'] == 0 and s['docX'] <= 0 and min(s['tinW']) >= 90, s)
        pg.locator('#schedModal .esheet').screenshot(path=os.path.join(SHOT, 'live-%s-sched-sheet.png' % tag))
        pg.screenshot(path=os.path.join(SHOT, 'live-%s-sched.png' % tag))
        pg.click('#schedCancel'); pg.wait_for_timeout(200)
        chk('%s · 일정 시트 닫힘(기록 무변경)' % tag, not pg.locator('#schedModal').is_visible(), '')
        # 내보내기 확인 창(읽기만: [취소] 로 닫는다)
        pg.click('#roster .card[data-i="0"] .phone-reset')
        pg.wait_for_selector('#expModal:not([hidden])', timeout=8000)
        pg.wait_for_timeout(300)
        if vw == 210:
            pg.evaluate(BUMPX); pg.wait_for_timeout(150)
        e = pg.evaluate("""() => {
          const sh = document.querySelector('#expModal .esheet'), r = sh.getBoundingClientRect();
          const bs = Array.from(document.querySelectorAll('#expModal .ebtn')).map(b => {
            const q = b.getBoundingClientRect();
            return {t: b.textContent, inside: q.left >= r.left - 0.5 && q.right <= r.right + 0.5
                      && q.top >= r.top - 0.5 && q.bottom <= r.bottom + 0.5,
                    cut: b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1};
          });
          return {btns: bs, scroll: sh.scrollHeight - sh.clientHeight,
                  txt: sh.innerText, vh: innerHeight, top: Math.round(r.top), bottom: Math.round(r.bottom)};
        }""")
        chk('%s · 내보내기 확인 창 · 두 단추 창 안·안 잘림·스크롤 없음' % tag,
            all(b['inside'] and not b['cut'] for b in e['btns']) and e['scroll'] <= 0 and e['bottom'] <= e['vh'] + 1, e['btns'])
        chk('%s · 확인 창 질문 문구' % tag, '반 명단에서 내볼까요' in e['txt'] or '반 명단에서 내보낼까요' in e['txt'])
        pg.screenshot(path=os.path.join(SHOT, 'live-%s-export.png' % tag))
        pg.locator('#expModal .esheet').screenshot(path=os.path.join(SHOT, 'live-%s-export-sheet.png' % tag))
        pg.click('#expCancel'); pg.wait_for_timeout(250)
        chk('%s · 확인 창 닫힘(기록 무변경 — 쓰기 요청 0건)' % tag,
            not pg.locator('#expModal').is_visible() and not blocked, blocked[:3])
        # 반별로 돌며 올린 영상이 있는 반은 처음부터 펼쳐지는지
        chips = pg.evaluate("() => Array.from(document.querySelectorAll('#classBar .cls-chip')).map(b => b.getAttribute('data-cls'))")
        seen = []
        for c in chips:
            pg.click('#classBar .cls-chip[data-cls="%s"]' % c); pg.wait_for_timeout(2000)
            v = pg.evaluate("""() => {
              const card = document.querySelector('.demo-play');
              return {open: card ? card.getAttribute('aria-expanded') : null,
                      stage: !!document.querySelector('.demo-stage'),
                      badge: !!document.querySelector('.demo-play .demo-badge')};
            }""")
            seen.append((c, v['open'], v['stage'], v['badge']))
            if v['badge']:
                chk('%s · %s반 올린 영상 → 들어가면 펼쳐짐' % (tag, c), v['open'] == 'true' and v['stage'] is True, v)
                if vw == 360:
                    pg.screenshot(path=os.path.join(SHOT, 'live-%s-video-%s.png' % (tag, c)))
        print('   ', tag, '반별', seen)
        chk('%s · JS 오류 없음' % tag, not errs, errs[:2])
        chk('%s · 쓰기 요청 0건' % tag, not blocked, blocked[:3])
        ctx.close()
    br.close()

ok = sum(1 for r in res if r[1])
print('\n%d/%d 통과' % (ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
