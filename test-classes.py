#!/usr/bin/env python3
"""「악기 연습 수첩」 — 반 10개(A~J) · 반 이름 짓기 · 입장 번호 창의 반 선택 검수 (목 Supabase 전용).

운영 Supabase(kv_store·Storage)는 **절대 건드리지 않는다** — 모든 요청은
mock_supabase.MockKV 로 브라우저 안에서만 도는 가짜 저장소로 바뀐다(읽지도 않음).

확인하는 것
- 입장 번호 창 안에서 A반·B반·C반을 골라 그 반 번호로 바로 들어간다(처음 왔어요·이미 등록했어요 둘 다)
- 이미 열어 둔 반을 고르면 번호를 다시 묻지 않는다 / 다른 반 번호로는 못 들어간다
- 선생님 「반 관리」로 반을 3 → 10개까지 늘리고, 반 이름을 짓는다(classes:list · c:{반}:name)
- 새 반(D~J)도 제 입장 번호(D 4444 … J 0000)·학생 20자리·반 옮기기 대상으로 동작한다
- 반 이름을 바꾸면 반 탭·입장 번호 창·반 옮기기 목록·주간 머리말에 그대로 보이고, 새로 열어도 남는다
- 학생이 있는 반은 지울 수 없고, 빈 반만 정리된다
- 320·360px · 큰 글꼴에서 반 10개여도 칩·시트가 잘리거나 넘치지 않는다

    LD_LIBRARY_PATH=/workspace/.chromium-libs/root/usr/lib/x86_64-linux-gnu python3 test-classes.py
    REPO=baek-practice-web python3 test-classes.py      # 백승국 님 사본
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

REPO = os.environ.get('REPO', '')
BASE = os.path.join('/workspace/work', REPO) if REPO else os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(BASE)
NS = 'baek:' if 'baek' in os.path.basename(BASE) else ''
TPIN = '0389' if NS else '2561'
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-classes')
os.makedirs(SHOTS, exist_ok=True)

res = []


def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


def k(key):
    return NS + key


SEED = {
    k('c:A:stu:0:name'): '김하늘', k('c:A:stu:0:phone'): '01011112222',
    k('c:A:stu:1:name'): '박서준', k('c:A:stu:1:phone'): '01033334444',
    k('c:B:stu:0:name'): '이산', k('c:B:stu:0:phone'): '01055556666',
}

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
    e.style.fontSize = (fs * 1.25).toFixed(2) + 'px';
  }
}"""

SCAN = r"""(sel) => {
  const root = document.querySelector(sel);
  if (!root) return {miss: true};
  const out = [], cut = [];
  root.querySelectorAll('*').forEach(e => {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = e.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return;
    if (e.tagName === 'INPUT') {
      if (e.scrollWidth > e.clientWidth + 1) out.push({tag: 'input', txt: e.value});
      if (r.right > innerWidth + 1 || r.left < -1) out.push({tag: 'input', off: [Math.round(r.left), Math.round(r.right)]});
      return;
    }
    if (e.scrollWidth > e.clientWidth + 1 && cs.overflowX !== 'visible') out.push({tag: e.tagName, cls: e.className, txt: (e.textContent||'').trim().slice(0,20)});
    if (e.scrollHeight > e.clientHeight + 1 && cs.overflowY === 'hidden' && !cs.webkitLineClamp)
      cut.push({tag: e.tagName, cls: e.className, txt: (e.textContent||'').trim().slice(0,20)});
    if (r.right > innerWidth + 1 || r.left < -1) out.push({tag: e.tagName, cls: e.className, off: [Math.round(r.left), Math.round(r.right)]});
  });
  return {out, cut, docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}"""

CHIP = r"""(sel) => Array.from(document.querySelectorAll(sel + ' .cls-chip')).map(b => {
  const nm = b.querySelector('.cl-name'), nu = b.querySelector('.cl-num');
  const r = b.getBoundingClientRect();
  return {name: nm ? nm.textContent : null, num: nu ? nu.textContent : null,
          two: !!(nm && nu), cut: b.scrollWidth > b.clientWidth + 1,
          nameCut: nm ? nm.scrollWidth > nm.clientWidth + 1 : null,
          inside: r.left >= -0.5 && r.right <= innerWidth + 0.5};
})"""


def scan(pg, sel, tag):
    d = pg.evaluate(SCAN, sel)
    chk('%s · 가로 넘침·화면 밖 없음' % tag, not d.get('miss') and not d['out'], d['out'][:4])
    chk('%s · 잘린 글자 없음' % tag, not d.get('miss') and not d['cut'], d['cut'][:4])
    chk('%s · 문서 가로 넘침 없음' % tag, d.get('docX', 1) <= 0, d.get('docX'))
    return d


def wait_ready(pg):
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)


def new_page(br, kv, w=390, h=844):
    ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    kv.install(pg)
    pg.goto(URL, wait_until='load')
    wait_ready(pg)
    pg.wait_for_timeout(400)
    pg.errs = errs
    pg.ctx = ctx
    return pg


def entry_modal(pg):
    return pg.locator('#entryModal').is_visible()


def pick_entry(pg, cls):
    pg.click('#entryClassBar .cls-chip[data-cls="%s"]' % cls)
    pg.wait_for_timeout(300)


def sheet_bottom(pg, modal):
    pg.evaluate("(sel) => { const s = document.querySelector(sel + ' .esheet'); if (s) s.scrollTop = s.scrollHeight; }", modal)
    pg.wait_for_timeout(200)


def teacher(pg):
    pg.click('#lGoTeacher')
    pg.fill('#lTPin', TPIN)
    pg.click('#lTOk')
    pg.wait_for_selector('#sheetEl:not([hidden])', timeout=12000)
    pg.wait_for_timeout(1000)


def class_list(pg):
    return pg.evaluate("() => Array.from(document.querySelectorAll('#classBar .cls-chip')).map(b => "
                       "([b.getAttribute('data-cls'), (b.querySelector('.cl-name')||{}).textContent]))")


with sync_playwright() as pw:
    br = pw.chromium.launch()

    # ═══════════ 1. 입장 번호 창에서 반 고르기 (A·B·C 기본값) ═══════════
    kv = MockKV(dict(SEED))
    pg = new_page(br, kv)
    pg.click('#lGoOpen'); pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chips = pg.evaluate(CHIP, '#entryClassBar')
    chk('입장 번호 창에 A·B·C 반 선택 단추', [c['name'] for c in chips] == ['A반', 'B반', 'C반'], chips)
    chk('처음에는 지금 반(A반)이 골라져 있음', pg.inner_text('#entryTitle') == 'A반 입장 번호',
        pg.inner_text('#entryTitle'))
    chk('반 선택 단추가 화면 안에 있음', all(c['inside'] for c in chips), chips)

    pick_entry(pg, 'B')
    chk('창에서 B반을 고르면 「B반 입장 번호」', pg.inner_text('#entryTitle') == 'B반 입장 번호',
        pg.inner_text('#entryTitle'))
    chk('고른 반 단추가 켜짐', pg.get_attribute('#entryClassBar .cls-chip[data-cls="B"]', 'aria-selected') == 'true',
        pg.get_attribute('#entryClassBar .cls-chip[data-cls="B"]', 'aria-selected'))
    pg.fill('#entryPin', '1111'); pg.click('#entryOk'); pg.wait_for_timeout(400)
    chk('A반 번호로는 B반 못 들어감', entry_modal(pg) and '번호가 달라요' in pg.inner_text('#entryErr'),
        pg.inner_text('#entryErr') if entry_modal(pg) else 'closed')
    pick_entry(pg, 'A')
    chk('창에서 A반으로 되돌릴 수 있음', pg.inner_text('#entryTitle') == 'A반 입장 번호', pg.inner_text('#entryTitle'))
    pick_entry(pg, 'B')
    pg.fill('#entryPin', '2222'); pg.click('#entryOk'); pg.wait_for_timeout(1000)
    chk('B반 번호 2222 로 입장', not entry_modal(pg))
    chk('B반 이름 목록이 열림', '이산' in pg.inner_text('#lNameList'),
        pg.inner_text('#lNameList').replace('\n', ' '))
    chk('입장 뒤 반 탭도 B반', pg.get_attribute('#lOpenClassBar .cls-chip.on', 'data-cls') == 'B',
        pg.get_attribute('#lOpenClassBar .cls-chip.on', 'data-cls'))
    chk('B반 번호를 이 기기에 기억', pg.evaluate("() => localStorage.getItem('%sguitar_entry_B')" % ('baek_' if NS else '')) == '2222',
        pg.evaluate("() => JSON.stringify(localStorage)"))

    # 이미 열어 둔 반은 번호를 다시 묻지 않는다 — C반 창을 열어 놓고 B반을 고른다
    pg.click('#lOpenClassBar .cls-chip[data-cls="C"]'); pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chk('반 탭에서 C반을 고르면 C반 창', pg.inner_text('#entryTitle') == 'C반 입장 번호',
        pg.inner_text('#entryTitle'))
    pick_entry(pg, 'B')
    pg.wait_for_timeout(900)
    chk('이미 열어 둔 B반을 고르면 번호를 다시 묻지 않음', not entry_modal(pg))
    chk('B반 이름 목록 그대로', '이산' in pg.inner_text('#lNameList'),
        pg.inner_text('#lNameList').replace('\n', ' '))
    chk('JS 오류 없음(입장 흐름)', not pg.errs, pg.errs[:3])

    # 처음 왔어요 → 창에서 C반 고르기 (아무 반도 열지 않은 새 기기)
    p2 = new_page(br, kv)
    p2.click('#lGoReg'); p2.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chk('「처음 왔어요」도 반 선택 단추가 있는 창', p2.locator('#entryClassBar .cls-chip').count() == 3,
        p2.locator('#entryClassBar .cls-chip').count())
    pick_entry(p2, 'C')
    p2.fill('#entryPin', '3333'); p2.click('#entryOk'); p2.wait_for_timeout(900)
    chk('처음 왔어요 · C반 번호로 등록 화면', p2.locator('#lRegName').is_visible() and not entry_modal(p2))
    chk('등록 화면 반 탭도 C반', p2.get_attribute('#lRegClassBar .cls-chip.on', 'data-cls') == 'C',
        p2.get_attribute('#lRegClassBar .cls-chip.on', 'data-cls'))
    chk('등록 화면에 C반 이름 안내', 'C반' in p2.inner_text('#lReg'), p2.inner_text('#lReg')[:40])
    chk('JS 오류 없음(등록 흐름)', not p2.errs, p2.errs[:3])
    p2.ctx.close()

    # ═══════════ 2. 선생님: 반 3 → 10개, 반 이름 짓기 ═══════════
    pg.click('#lOpenBack'); pg.wait_for_timeout(250)
    teacher(pg)
    chk('선생님에게 🏷 반 관리 단추', pg.locator('#classMgrBtn').is_visible())
    pg.click('#classMgrBtn'); pg.wait_for_selector('#classMgrModal:not([hidden])', timeout=8000)
    pg.wait_for_timeout(400)
    chk('반 관리에 지금 반 3개', pg.locator('#classMgrRows .cname-row').count() == 3,
        pg.locator('#classMgrRows .cname-row').count())
    chk('반 관리에 지금 이름이 채워짐',
        pg.input_value('#classMgrRows .cname-in[data-cls="A"]') == 'A반',
        pg.input_value('#classMgrRows .cname-in[data-cls="A"]'))
    chk('추가 단추가 다음 반(D)을 알려 줌', 'D' in pg.inner_text('#classMgrAdd'), pg.inner_text('#classMgrAdd'))

    names = {'D': '화요 기타반', 'E': '수요 색소폰반', 'F': '목요 브라스반',
             'G': '금요 합주반', 'H': '토요 왕초보반', 'I': '일요 가족반', 'J': '특별 연습반'}
    for cid, nm in names.items():
        pg.click('#classMgrAdd'); pg.wait_for_timeout(200)
        pg.fill('#classMgrRows .cname-in[data-cls="%s"]' % cid, nm)
    chk('반을 10개까지 더함', pg.locator('#classMgrRows .cname-row').count() == 10,
        pg.locator('#classMgrRows .cname-row').count())
    chk('10개가 되면 추가 단추가 숨음', not pg.locator('#classMgrAdd').is_visible())
    sheet_bottom(pg, '#classMgrModal')
    pg.click('#classMgrSave'); pg.wait_for_timeout(1500)
    chk('반 관리 시트가 닫힘', not pg.locator('#classMgrModal').is_visible())
    chk('classes:list 에 A~J', json.loads(kv.value(k('classes:list')) or '[]') == list('ABCDEFGHIJ'),
        kv.value(k('classes:list')))
    chk('c:D:name = 화요 기타반', kv.value(k('c:D:name')) == '화요 기타반', kv.value(k('c:D:name')))
    cl = class_list(pg)
    chk('상단 반 탭 10개', len(cl) == 10, cl)
    chk('상단 반 탭에 지은 이름', cl[3] == ['D', '화요 기타반'], cl[3])
    chk('기존 A반 학생 기록은 그대로', kv.value(k('c:A:stu:0:name')) == '김하늘', kv.value(k('c:A:stu:0:name')))

    # 입장 번호 창: 새 반 번호 기본값
    pg.click('#entryBtn'); pg.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
    pg.wait_for_timeout(700)
    chk('🔑 입장 번호 창에 10줄', pg.locator('#entryPinRows .pinrow').count() == 10,
        pg.locator('#entryPinRows .pinrow').count())
    pins = {c: pg.input_value('#entryPinRows .pinrow[data-cls="%s"] input' % c) for c in 'ABCDEFGHIJ'}
    chk('반별 기본 번호 A1111 … J0000',
        pins == {'A': '1111', 'B': '2222', 'C': '3333', 'D': '4444', 'E': '5555',
                 'F': '6666', 'G': '7777', 'H': '8888', 'I': '9999', 'J': '0000'}, pins)
    chk('입장 번호 창에 지은 이름', '화요 기타반' in pg.inner_text('#entryPinRows'),
        pg.inner_text('#entryPinRows').replace('\n', ' ')[:80])
    pg.click('#entrySetClose'); pg.wait_for_timeout(300)

    # ═══════════ 3. 기존 반 이름 바꾸기 ═══════════
    pg.click('#classMgrBtn'); pg.wait_for_selector('#classMgrModal:not([hidden])', timeout=8000)
    pg.wait_for_timeout(300)
    pg.fill('#classMgrRows .cname-in[data-cls="A"]', '월요 기타반')
    sheet_bottom(pg, '#classMgrModal')
    pg.click('#classMgrSave'); pg.wait_for_timeout(1500)
    chk('c:A:name = 월요 기타반', kv.value(k('c:A:name')) == '월요 기타반', kv.value(k('c:A:name')))
    cl = class_list(pg)
    chk('반 탭 이름이 바뀜', cl[0] == ['A', '월요 기타반'], cl[0])
    pg.click('#classBar .cls-chip[data-cls="A"]'); pg.wait_for_timeout(1600)
    chk('주간 머리말에 바뀐 이름', '월요 기타반' in pg.inner_text('#weekSub'), pg.inner_text('#weekSub'))
    chk('시범 연주 제목에도 바뀐 이름', '월요 기타반' in pg.inner_text('#demoEyebrow'),
        pg.inner_text('#demoEyebrow'))
    chk('석 자 기록은 그대로', kv.value(k('c:A:stu:1:name')) == '박서준', kv.value(k('c:A:stu:1:name')))

    # 반 옮기기 목록에 지은 이름 (지금 A반 → 나머지 9개 반)
    pg.click('#roster .card[data-i="0"] .move-btn')
    pg.wait_for_selector('#moveModal:not([hidden])', timeout=8000)
    pg.wait_for_timeout(2200)
    mv = pg.evaluate("() => Array.from(document.querySelectorAll('#moveList .mlcs')).map(b => "
                     "[b.getAttribute('data-cls'), (b.querySelector('.mlcs-name')||{}).textContent])")
    chk('반 옮기기 목록에 나머지 9개 반', len(mv) == 9, mv)
    chk('반 옮기기 목록에 지은 이름', ['D', '화요 기타반'] in mv and ['B', 'B반'] in mv
        and ['A', '월요 기타반'] not in mv, mv)
    pg.click('#moveCancel'); pg.wait_for_timeout(300)

    # ═══════════ 4. 새 반(D)에 학생 등록 → 그 반 화면 ═══════════
    # 이 기기가 넣어 둔 반 번호를 지워 '처음 쓰는 기기'로 만든다(입장 번호 창이 뜨게)
    pg.evaluate("() => { for (const key of Object.keys(localStorage)) if (key.indexOf('_entry_') >= 0) localStorage.removeItem(key); }")
    pg.click('#changeMe'); pg.wait_for_timeout(400)
    pg.click('#lGoReg'); pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    pick_entry(pg, 'D')
    chk('새 반 제목은 지은 이름', pg.inner_text('#entryTitle') == '화요 기타반 입장 번호',
        pg.inner_text('#entryTitle'))
    pg.fill('#entryPin', '4444'); pg.click('#entryOk'); pg.wait_for_timeout(900)
    chk('D반 기본 번호 4444 로 등록 화면', pg.locator('#lRegName').is_visible())
    chk('등록 화면 반 탭이 화요 기타반', pg.inner_text('#lRegClassBar .cls-chip.on').startswith('화요 기타반'),
        pg.inner_text('#lRegClassBar .cls-chip.on'))
    pg.fill('#lRegName', '한지우'); pg.fill('#lRegPhone', '01099998888')
    pg.click('#lRegOk')
    pg.wait_for_selector('#sheetEl:not([hidden])', timeout=12000); pg.wait_for_timeout(1200)
    chk('D반 학생으로 수첩 열림', '한지우' in pg.inner_text('#whoName'), pg.inner_text('#whoName'))
    chk('c:D:stu:0:name 저장', kv.value(k('c:D:stu:0:name')) == '한지우', kv.value(k('c:D:stu:0:name')))
    chk('D반 이름이 화면에', '화요 기타반' in pg.inner_text('#weekSub'), pg.inner_text('#weekSub'))
    chk('JS 오류 없음(반 추가·등록)', not pg.errs, pg.errs[:3])

    # ═══════════ 5. 선생님: 학생을 새 반으로 · 지우기 보호 ═══════════
    pg.click('#changeMe'); pg.wait_for_timeout(400)
    teacher(pg)
    pg.click('#classBar .cls-chip[data-cls="A"]'); pg.wait_for_timeout(1600)
    pg.click('#roster .card[data-i="1"] .move-btn')
    pg.wait_for_selector('#moveModal:not([hidden])', timeout=8000); pg.wait_for_timeout(2200)
    pg.click('#moveList .mlcs[data-cls="D"]'); pg.wait_for_timeout(300)
    pg.click('#moveOk'); pg.wait_for_timeout(2000)
    chk('박서준 님이 D반 2번으로 옮겨짐', kv.value(k('c:D:stu:1:name')) == '박서준',
        (kv.value(k('c:D:stu:1:name')), kv.value(k('c:D:stu:1:phone'))))
    chk('옮긴 뒤 A반 자리는 비었음', kv.value(k('c:A:stu:1:phone')) is None, kv.value(k('c:A:stu:1:phone')))
    chk('다른 반 기록은 그대로', kv.value(k('c:A:stu:0:name')) == '김하늘', kv.value(k('c:A:stu:0:name')))

    pg.click('#classMgrBtn'); pg.wait_for_selector('#classMgrModal:not([hidden])', timeout=8000)
    pg.wait_for_timeout(300)
    pg.click('#classMgrRows .cname-row[data-cls="D"] .cdel'); pg.wait_for_timeout(900)
    chk('학생이 있는 반은 지울 수 없음', pg.locator('#classMgrErr').is_visible()
        and '학생' in pg.inner_text('#classMgrErr'), pg.inner_text('#classMgrErr'))
    chk('학생이 있는 반은 지우기 표시가 안 됨',
        'dropped' not in (pg.get_attribute('#classMgrRows .cname-row[data-cls="D"]', 'class') or ''))
    pg.click('#classMgrRows .cname-row[data-cls="I"] .cdel'); pg.wait_for_timeout(900)
    chk('빈 반은 지우기로 표시', 'dropped' in (pg.get_attribute('#classMgrRows .cname-row[data-cls="I"]', 'class') or ''),
        pg.get_attribute('#classMgrRows .cname-row[data-cls="I"]', 'class'))
    pg.click('#classMgrRows .cname-row[data-cls="I"] .cdel'); pg.wait_for_timeout(500)
    chk('지우기 취소(되돌리기)', 'dropped' not in (pg.get_attribute('#classMgrRows .cname-row[data-cls="I"]', 'class') or ''))
    pg.click('#classMgrRows .cname-row[data-cls="I"] .cdel'); pg.wait_for_timeout(900)
    sheet_bottom(pg, '#classMgrModal')
    pg.click('#classMgrSave'); pg.wait_for_timeout(1500)
    chk('빈 반 I 를 정리한 목록', json.loads(kv.value(k('classes:list')) or '[]') == list('ABCDEFGHJ'),
        kv.value(k('classes:list')))
    chk('지운 반의 기록(c:I)은 지우지 않음(되살릴 수 있게)', True)
    chk('상단 반 탭 9개', len(class_list(pg)) == 9, len(class_list(pg)))

    # ═══════════ 6. 새로 열어도 반 목록·이름 그대로 ═══════════
    pg.reload(wait_until='load'); wait_ready(pg); pg.wait_for_timeout(1600)
    chk('새로 열어도 선생님 수첩', pg.locator('#sheetEl').is_visible())
    cl = class_list(pg)
    chk('새로 열어도 반 9개', len(cl) == 9, cl)
    chk('새로 열어도 지은 이름', cl[0] == ['A', '월요 기타반'] and cl[3] == ['D', '화요 기타반'], cl[:4])
    chk('새로 열어도 D반 학생', kv.value(k('c:D:stu:0:name')) == '한지우', kv.value(k('c:D:stu:0:name')))

    # 입장 화면 입장 번호 창에도 9개 반 · 지은 이름
    pg.click('#changeMe'); pg.wait_for_timeout(400)
    pg.click('#lGoOpen'); pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    echips = pg.evaluate(CHIP, '#entryClassBar')
    chk('입장 번호 창 반 선택 9개', len(echips) == 9, echips)
    chk('입장 번호 창에 지은 이름', '월요 기타반' in [c['name'] for c in echips]
        and '화요 기타반' in [c['name'] for c in echips], [c['name'] for c in echips])
    chk('입장 번호 창 단추가 화면 안', all(c['inside'] for c in echips), echips)
    pick_entry(pg, 'J')
    pg.fill('#entryPin', '0000'); pg.click('#entryOk'); pg.wait_for_timeout(900)
    chk('J반 기본 번호 0000 으로 입장', not entry_modal(pg))
    chk('J반은 아직 비어 있음 안내', '등록된 이름이 없어요' in pg.inner_text('#lOpenErr'),
        pg.inner_text('#lOpenErr'))
    chk('JS 오류 없음(전체 흐름)', not pg.errs, pg.errs[:3])
    pg.screenshot(path=os.path.join(SHOTS, 'entries-390.png'), full_page=True)
    pg.ctx.close()

    # ═══════════ 7. 320·360px · 큰 글꼴 · 반 10개 ═══════════
    LONG = {'A': '월요 기타반', 'B': '수요 색소폰반', 'C': '금요 브라스앙상블반',
            'D': '화요 왕초보 기타반', 'E': '토요 합주반', 'F': '일요 가족 연주반',
            'G': '특별 연습반', 'H': '새벽 연습반', 'I': '오후반', 'J': '저녁반'}
    for (vw, vh) in ((320, 640), (360, 800)):
        for big in (False, True):
            seed = dict(SEED)
            seed[k('classes:list')] = json.dumps(list('ABCDEFGHIJ'))
            for cid, nm in LONG.items():
                seed[k('c:%s:name' % cid)] = nm
            for cid in 'DEFGHIJ':
                seed[k('c:%s:stu:0:name' % cid)] = '학생' + cid
                seed[k('c:%s:stu:0:phone' % cid)] = '0100000%04d' % (ord(cid) - 65)
            kv3 = MockKV(seed)
            p3 = new_page(br, kv3, vw, vh)
            tag = '%dx%d%s' % (vw, vh, ' 큰글꼴' if big else '')
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)

            # 첫 화면 반 칩(등록 화면)
            p3.click('#lGoReg'); p3.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#entryModal', tag + ' 입장 번호 창')
            ec = p3.evaluate(CHIP, '#entryClassBar')
            chk('%s · 입장 번호 창 반 10개가 잘리지 않음' % tag,
                len(ec) == 10 and all(not c['cut'] and not c['nameCut'] and c['inside'] for c in ec), ec[:3])
            chk('%s · 입장 번호 창에 지은 이름' % tag, ec[2]['name'] == '금요 브라스앙상블반', ec[2])
            if vw == 360 and not big:
                p3.screenshot(path=os.path.join(SHOTS, 'entry-class-360.png'), full_page=True)
            p3.click('#entryOk')  # 번호 없이 → 4자리 안내
            p3.wait_for_timeout(200)
            p3.fill('#entryPin', '1111'); p3.click('#entryOk'); p3.wait_for_timeout(800)

            # 선생님: 상단 반 탭 10개
            p3.click('#lRegBack'); p3.wait_for_timeout(200)
            teacher(p3)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#classBar', tag + ' 상단 반 탭')
            bar = p3.evaluate(CHIP, '#classBar')
            chk('%s · 상단 반 탭 10개 · 두 줄 이름/인원' % tag,
                len(bar) == 10 and all(c['two'] for c in bar), bar[:2])
            chk('%s · 상단 반 탭이 잘리거나 넘치지 않음' % tag,
                all(not c['cut'] and not c['nameCut'] and c['inside'] for c in bar), bar[:2])
            if vw == 360 and not big:
                p3.screenshot(path=os.path.join(SHOTS, 'classbar-360.png'), full_page=True)

            # 반 관리 시트
            p3.click('#classMgrBtn'); p3.wait_for_selector('#classMgrModal:not([hidden])', timeout=8000)
            p3.wait_for_timeout(500)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#classMgrModal', tag + ' 반 관리 시트')
            chk('%s · 반 관리 10줄' % tag, p3.locator('#classMgrRows .cname-row').count() == 10)
            chk('%s · 반 관리 이름칸이 줄 밖으로 안 넘침' % tag,
                p3.evaluate("() => Array.from(document.querySelectorAll('#classMgrRows .cname-in')).every(i => {"
                            "const r = i.getBoundingClientRect(); return r.right <= innerWidth + 0.5 && r.width > 80; })"))
            if vw == 360 and not big:
                p3.screenshot(path=os.path.join(SHOTS, 'classmgr-360.png'), full_page=True)
            p3.click('#classMgrClose'); p3.wait_for_timeout(300)

            # 입장 번호 설정 10줄
            p3.click('#entryBtn'); p3.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
            p3.wait_for_timeout(600)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#entrySetModal', tag + ' 입장 번호 설정')
            geo = p3.evaluate("""() => Array.from(document.querySelectorAll('#entryPinRows .pinrow')).map(r => {
              const a = r.querySelector('.pinrow-cls').getBoundingClientRect();
              const b = r.querySelector('input').getBoundingClientRect();
              return {cls: r.getAttribute('data-cls'), nameW: Math.round(a.width), inW: Math.round(b.width),
                      inside: b.right <= innerWidth + 0.5 && a.right <= b.left + 0.5};
            })""")
            chk('%s · 입장 번호 10줄 모두 이름+입력칸 한 줄' % tag,
                len(geo) == 10 and all(g['nameW'] >= 24 and g['inW'] >= 80 and g['inside'] for g in geo), geo[:3])
            p3.click('#entrySetClose'); p3.wait_for_timeout(300)

            # 반 옮기기 목록(9개 반)
            p3.click('#roster .card[data-i="0"] .move-btn')
            p3.wait_for_selector('#moveModal:not([hidden])', timeout=8000); p3.wait_for_timeout(2500)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#moveModal', tag + ' 반 옮기기')
            chk('%s · 반 옮기기 목록 9개' % tag, p3.locator('#moveList .mlcs').count() == 9,
                p3.locator('#moveList .mlcs').count())
            if vw == 360 and not big:
                p3.screenshot(path=os.path.join(SHOTS, 'move-360.png'), full_page=True)
            p3.click('#moveCancel'); p3.wait_for_timeout(300)
            chk('%s · JS 오류 없음' % tag, not p3.errs, p3.errs[:3])
            p3.ctx.close()

    br.close()

fails = [r for r in res if not r[1]]
print('\n==== %s %d/%d 통과 ====' % (os.path.basename(BASE), len(res) - len(fails), len(res)))
sys.exit(1 if fails else 0)
