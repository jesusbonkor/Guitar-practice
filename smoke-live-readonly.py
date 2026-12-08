#!/usr/bin/env python3
"""배포판 읽기 전용 스모크 — 쓰기(POST/PATCH/DELETE) 요청은 모두 차단한다.

https://jesusbonkor.github.io/Guitar-practice/ 를 열어 입장 화면·선생님 주간 수첩이
정상으로 뜨고, 한글 문장이 어절 단위로 줄바꿈되며 잘리지 않는지만 본다.
"""
import json, os, sys, urllib.request
from playwright.sync_api import sync_playwright

URL = 'https://jesusbonkor.github.io/Guitar-practice/'
SHOT = '/workspace/work/guitar-practice-web/build/shots-ko'
os.makedirs(SHOT, exist_ok=True)
res = []
def chk(n, c, d=''):
    res.append((n, bool(c), str(d)))
    print(('PASS ' if c else 'FAIL ') + n + (' | ' + str(d) if d != '' else ''))

SCAN = r"""() => {
  const SKIP = new Set(['INPUT','TEXTAREA','SELECT','SCRIPT','STYLE','TITLE','svg','SVG']);
  const IDENT = ['name','lname-tx','pick-name','lnum','dnum','dow','num','dmin','count','count-min',
                 'wk-badge','dur','size','gname','pick-num','mlcs-name','df-name','eopt'];
  const bad = [], clip = []; const done = new Set();
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) {
    const t = (n.textContent||'').replace(/\s+/g,' ').trim();
    if (!t || !/[\uAC00-\uD7A3]/.test(t)) continue;
    const p = n.parentElement; if (!p || done.has(p)) continue; done.add(p);
    const tag = p.tagName;
    if (SKIP.has(tag) || SKIP.has(tag.toLowerCase())) continue;
    const cs = getComputedStyle(p);
    if (cs.display==='none'||cs.visibility==='hidden') continue;
    const r = p.getBoundingClientRect(); if (r.width<1||r.height<1) continue;
    const cls = (typeof p.className==='string'?p.className:'').trim().split(/\s+/);
    const ident = cls.some(c=>IDENT.indexOf(c)>=0);
    const sel = tag.toLowerCase()+(p.id?'#'+p.id:'')+(cls.length?'.'+cls.join('.'):'');
    const it = {sel, text:t.slice(0,50), wb:cs.wordBreak, ws:cs.whiteSpace,
                sw:p.scrollWidth, cw:p.clientWidth, sh:p.scrollHeight, ch:p.clientHeight};
    if (!ident && cs.whiteSpace!=='nowrap' && cs.wordBreak!=='keep-all') bad.push(it);
    const cutX = it.sw>it.cw+1 && (cs.overflowX!=='visible'||cs.overflow!=='visible');
    const cutY = it.sh>it.ch+1 && (cs.overflowY!=='visible'||cs.overflow!=='visible');
    if (!ident && (cutX||cutY)) clip.push(it);
  }
  return {bad, clip, docX: document.documentElement.scrollWidth-document.documentElement.clientWidth};
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 800}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    errs, blocked = [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    # 쓰기 요청은 전부 막는다 → 운영 데이터 무변경 보장
    def guard(route):
        m = route.request.method
        if m in ('GET', 'HEAD', 'OPTIONS'):
            route.continue_()
        else:
            blocked.append((m, route.request.url))
            route.abort()
    pg.route('**/rest/v1/**', guard)
    pg.route('**/storage/v1/**', guard)

    pg.goto(URL, wait_until='load')
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=25000)
    pg.wait_for_timeout(500)
    chk('배포판 입장 화면', pg.locator('#lHome').is_visible())
    chk('제목 = 악기 연습 수첩', pg.inner_text('#landing .ltitle').strip().endswith('악기 연습 수첩'))
    d = pg.evaluate(SCAN)
    chk('입장 화면 · 어절 단위 줄바꿈', not d['bad'], d['bad'][:3])
    chk('입장 화면 · 잘린 문장 없음', not d['clip'], d['clip'][:3])
    shot1 = os.path.join(SHOT, 'live-landing-360.png')
    pg.screenshot(path=shot1, full_page=True)

    # 반별 입장 번호 — 학생 창이 뜨는지(읽기만: 반 번호 GET 1번)
    pg.click('#lGoOpen')
    pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chk('배포판 반 입장 번호 창(학생)', pg.inner_text('#entryTitle').endswith('반 입장 번호'),
        pg.inner_text('#entryTitle'))
    chk('입장 번호는 4자리 입력칸', pg.get_attribute('#entryPin', 'maxlength') == '4',
        pg.get_attribute('#entryPin', 'maxlength'))
    d = pg.evaluate(SCAN)
    chk('입장 번호 창 · 잘린 문장 없음', not d['clip'], d['clip'][:3])
    pg.screenshot(path=os.path.join(SHOT, 'live-entry-pin-360.png'), full_page=True)
    pg.click('#entryCancel'); pg.wait_for_timeout(300)
    chk('번호 없이 닫으면 입장 화면 그대로', pg.locator('#lHome').is_visible())

    # 선생님 로그인은 localStorage 만 바꾸고 읽기(GET)만 한다
    pg.click('#lGoTeacher'); pg.fill('#lTPin', '2561'); pg.click('#lTOk')
    pg.wait_for_timeout(2500)
    chk('선생님 주간 수첩 열림', pg.locator('#sheetEl').is_visible())
    d = pg.evaluate(SCAN)
    chk('선생님 주간 · 어절 단위 줄바꿈', not d['bad'], d['bad'][:3])
    chk('선생님 주간 · 잘린 문장 없음', not d['clip'], d['clip'][:3])
    chk('가로 넘침 없음', d['docX'] <= 0, d['docX'])
    rows = pg.evaluate("""() => Array.from(document.querySelectorAll('#roster .card')).map(c => ({
        name: (c.querySelector('.name')||{}).value,
        row: !!(c.querySelector('.hw') && !c.querySelector('.hw').hidden),
        txt: ((c.querySelector('.hw-text') || {}).textContent || '').trim() }))""")
    chk('옛 기본 과제 문구(하루 20분 · 코드 전환 50번)가 붙은 카드 없음',
        not [r for r in rows if r['row'] and r['txt'] == '하루 20분 · 코드 전환 50번'], rows)
    tl = pg.evaluate("""() => {
        const c = document.querySelector('#roster .card');
        if (!c) return {miss: true};
        const ev = c.querySelector('.eval-btn'), mv = c.querySelector('.move-btn'), rs = c.querySelector('.phone-reset');
        return {ev: ev && ev.textContent.trim(), mv: mv && mv.textContent.trim(), rs: rs && rs.textContent.trim(),
                ph: (c.querySelector('.phone-row b') || {}).textContent,
                old: document.body.innerText.indexOf('퇴학') >= 0,
                hwAdd: document.querySelectorAll('.hw-add').length};
    }""")
    chk('선생님 카드 단추 = 평가 도장 / 반 옮기기 / 내보내기',
        tl.get('mv') == '반 옮기기' and tl.get('rs') == '내보내기'
        and tl.get('ev') in ('평가 도장 찍기', '도장 바꾸기'), tl)
    chk('배포판에 「퇴학」·「＋ 과제 넣기」 없음', tl.get('old') is False and tl.get('hwAdd') == 0, tl)
    chk('과제 설명 영역(적기 단추 또는 설명) 있음',
        pg.locator('#demoDescAdd').count() == 1 or pg.locator('#demoDescBox').count() == 1)

    # 선생님 🔑 입장 번호 창 (보기만, 저장 안 누름)
    chk('선생님에게 🔑 입장 번호 단추 보임', pg.locator('#entryBtn').is_visible())
    pg.click('#entryBtn')
    pg.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
    pg.wait_for_timeout(700)
    pins = {c: pg.input_value('#entryPinRows .pinrow[data-cls="%s"] input' % c) for c in ('A', 'B', 'C')}
    chk('설정 창에 A·B·C 세 반 번호(4자리)',
        pg.locator('#entryPinRows .pinrow').count() == 3 and all(len(v) == 4 and v.isdigit() for v in pins.values()),
        pins)
    pg.screenshot(path=os.path.join(SHOT, 'live-teacher-entry-pins-360.png'), full_page=True)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    chk('ESC 로 설정 창 닫힘', not pg.locator('#entrySetModal').is_visible())
    shot2 = os.path.join(SHOT, 'live-teacher-360.png')
    pg.screenshot(path=shot2, full_page=True)
    chk('JS 오류 없음', not errs, errs[:3])
    chk('쓰기 요청 0건(차단된 요청 없음)', not blocked, blocked[:4])
    br.close()

print('\n스크린샷:', shot1, shot2)
ok = sum(1 for r in res if r[1])
print('%d/%d 통과' % (ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
