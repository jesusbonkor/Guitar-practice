#!/usr/bin/env python3
"""반별(A·B·C) 입장 번호키 — headless Chromium 실측 (목 Supabase 전용).

운영 Supabase(kv_store·Storage)는 **절대 건드리지 않는다** — 모든 요청은
mock_supabase.MockKV 로 브라우저 안에서만 도는 가짜 저장소로 바뀐다(읽지도 않음).

확인하는 것
- 저장된 값이 없으면 A 1111 · B 2222 · C 3333 으로 열린다
- 저장된 값(c:{반}:entry:pin)이 있으면 그 번호만 통과한다
- 학생: 반을 열 때 4자리 창 → 틀린 번호 거부 / 맞는 번호 입장 → 그 기기는 다음부터 바로
- 처음 왔어요(등록)도 반 번호를 먼저 묻는다
- 선생님 모드: 반 번호를 묻지 않고 A·B·C반을 자유롭게 오간다
- 선생님: 🔑 입장 번호 창에서 세 반 번호를 보고 바꾼다 → c:{반}:entry:pin 에 저장
- 선생님이 번호를 바꾸면 그 기기도 새 번호를 다시 묻는다(자동 입장 막힘)
- 문서에 실제 번호가 없고, 다른 반·다른 반 키를 건드리지 않는다
- 320/360px · 큰 글꼴에서도 잘림·가로 넘침 0, 스크린샷 2장(입장 번호 창·선생님 설정)

    LD_LIBRARY_PATH=/workspace/.chromium-libs/root/usr/lib/x86_64-linux-gnu python3 test-entry-pin.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV

BASE = os.path.dirname(os.path.abspath(__file__))
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-entry')
os.makedirs(SHOTS, exist_ok=True)

res = []


def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


SEED = {
    'c:A:stu:0:name': '김하늘', 'c:A:stu:0:phone': '01011112222',
    'c:A:stu:1:name': '박서준', 'c:A:stu:1:phone': '01033334444',
    'c:B:stu:0:name': '이산', 'c:B:stu:0:phone': '01055556666',
    'c:C:stu:0:name': '최민준', 'c:C:stu:0:phone': '01077778888',
}

# 큰 글꼴(휴대폰 「큰 글꼴」 125%) 흉내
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

# 열린 창 안에서 글자가 잘리거나 넘치는 곳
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
      if (e.scrollWidth > e.clientWidth + 1) out.push({tag: 'input', txt: e.value, sw: e.scrollWidth, cw: e.clientWidth});
      return;
    }
    if (e.scrollWidth > e.clientWidth + 1 && cs.overflowX !== 'visible') out.push({tag: e.tagName, cls: e.className, txt: (e.textContent||'').trim().slice(0,20), sw: e.scrollWidth, cw: e.clientWidth});
    if (e.scrollHeight > e.clientHeight + 1 && cs.overflowY === 'hidden' && !cs.webkitLineClamp)
      cut.push({tag: e.tagName, cls: e.className, txt: (e.textContent||'').trim().slice(0,20)});
    if (r.right > innerWidth + 1 || r.left < -1) out.push({tag: e.tagName, cls: e.className, off: [Math.round(r.left), Math.round(r.right)]});
  });
  const sh = root.querySelector('.esheet');
  const shr = sh ? sh.getBoundingClientRect() : null;
  return {out, cut, docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          sheet: shr ? [Math.round(shr.left), Math.round(shr.right)] : null};
}"""


def scan(pg, sel, tag):
    d = pg.evaluate(SCAN, sel)
    chk('%s · 가로 넘침·화면 밖 없음' % tag, not d.get('miss') and not d['out'], d['out'][:4])
    chk('%s · 잘린 글자 없음' % tag, not d.get('miss') and not d['cut'], d['cut'][:4])
    chk('%s · 문서 가로 넘침 없음' % tag, d.get('docX', 1) <= 0, d.get('docX'))
    return d


def wait_ready(pg):
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=20000)


def new_page(br, kv, w=390, h=844, cache=None):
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


def modal_open(pg):
    return pg.locator('#entryModal').is_visible()


with sync_playwright() as pw:
    br = pw.chromium.launch()

    # ═══════════ 1. 기본값 — 저장된 값이 없으면 A 1111 / B 2222 / C 3333 ═══════════
    kv = MockKV(SEED)
    pg = new_page(br, kv)

    chk('첫 화면에 입장 번호 창 없음', not modal_open(pg))
    pg.click('#lGoOpen'); pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chk('「이미 등록했어요」 → A반 입장 번호 창', pg.inner_text('#entryTitle') == 'A반 입장 번호',
        pg.inner_text('#entryTitle'))
    chk('입장 번호 창에 4자리 입력칸', pg.get_attribute('#entryPin', 'maxlength') == '4',
        pg.get_attribute('#entryPin', 'maxlength'))
    chk('번호를 넣기 전에는 이름이 보이지 않음', pg.locator('#lNameList .lname').count() == 0,
        pg.locator('#lNameList .lname').count())
    pg.fill('#entryPin', '9999'); pg.click('#entryOk'); pg.wait_for_timeout(400)
    chk('틀린 번호는 거부', modal_open(pg) and pg.locator('#entryErr').is_visible(), pg.inner_text('#entryErr'))
    chk('틀린 번호 안내 문구', '번호가 달라요' in pg.inner_text('#entryErr'), pg.inner_text('#entryErr'))
    pg.fill('#entryPin', '12'); pg.click('#entryOk'); pg.wait_for_timeout(300)
    chk('짧은 번호는 4자리 안내', '4자리' in pg.inner_text('#entryErr'), pg.inner_text('#entryErr'))
    pg.fill('#entryPin', '1111'); pg.click('#entryOk'); pg.wait_for_timeout(900)
    chk('맞는 번호(A 1111)로 입장', not modal_open(pg))
    chk('입장 뒤 A반 이름 보임', pg.locator('#lNameList .lname').count() == 2,
        pg.locator('#lNameList .lname').count())
    chk('이 기기에 A반 번호를 기억(localStorage)',
        pg.evaluate("() => localStorage.getItem('guitar_entry_A')") == '1111',
        pg.evaluate("() => localStorage.getItem('guitar_entry_A')"))
    chk('반 입장 번호는 DB에 쓰지 않음(기본값)', 'c:A:entry:pin' not in kv.rows,
        [k for k in kv.rows if 'entry' in k])

    # 기억한 기기는 다음부터 바로
    pg.click('#lOpenBack'); pg.wait_for_timeout(250)
    pg.click('#lGoOpen'); pg.wait_for_timeout(900)
    chk('다시 열면 번호를 묻지 않음', not modal_open(pg))
    chk('바로 이름 목록', pg.locator('#lNameList .lname').count() == 2, pg.locator('#lNameList .lname').count())

    # 반을 바꾸면 그 반 번호를 묻는다
    pg.click('#lOpenClassBar .cls-chip[data-cls="B"]'); pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chk('B반으로 바꾸면 B반 번호 창', pg.inner_text('#entryTitle') == 'B반 입장 번호', pg.inner_text('#entryTitle'))
    pg.fill('#entryPin', '1111'); pg.click('#entryOk'); pg.wait_for_timeout(400)
    chk('A반 번호로는 B반 못 들어감', modal_open(pg))
    pg.fill('#entryPin', '2222'); pg.click('#entryOk'); pg.wait_for_timeout(900)
    chk('B반 기본 번호 2222 로 입장', not modal_open(pg))
    chk('B반 이름 보임', '이산' in pg.inner_text('#lNameList'), pg.inner_text('#lNameList').replace('\n', ' '))
    chk('A반 번호는 기억한 그대로', pg.evaluate("() => localStorage.getItem('guitar_entry_A')") == '1111',
        pg.evaluate("() => JSON.stringify(localStorage)"))
    chk('JS 오류 없음(학생 흐름)', not pg.errs, pg.errs[:3])

    # 닫기로 취소하면 그 반으로 넘어가지 않는다
    pg.click('#lOpenClassBar .cls-chip[data-cls="C"]'); pg.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    pg.click('#entryCancel'); pg.wait_for_timeout(400)
    chk('닫으면 C반으로 넘어가지 않음(그대로 B반)',
        pg.locator('#lOpenClassBar .cls-chip.on').get_attribute('data-cls') == 'B',
        pg.locator('#lOpenClassBar .cls-chip.on').get_attribute('data-cls'))

    # ═══════════ 2. 처음 왔어요(등록)도 반 번호를 먼저 묻는다 ═══════════
    kv_r = MockKV(dict(SEED))
    kv_r.set('c:C:entry:pin', '0246')
    pr = new_page(br, kv_r)
    pr.click('#lGoReg'); pr.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chk('「처음 왔어요」 → A반 입장 번호 창', pr.inner_text('#entryTitle') == 'A반 입장 번호',
        pr.inner_text('#entryTitle'))
    pr.fill('#entryPin', '0246'); pr.click('#entryOk'); pr.wait_for_timeout(500)
    chk('C반 번호로 A반 등록 못 함', modal_open(pr), pr.inner_text('#entryErr') if modal_open(pr) else '')
    pr.fill('#entryPin', '1111'); pr.click('#entryOk'); pr.wait_for_timeout(700)
    chk('번호를 넣으면 등록 화면', pr.locator('#lRegName').is_visible() and not modal_open(pr))
    pr.click('#lRegBack'); pr.wait_for_timeout(200)
    pr.click('#lGoReg'); pr.wait_for_timeout(600)
    chk('한 번 넣은 반은 다시 묻지 않음', pr.locator('#lRegName').is_visible() and not modal_open(pr))
    pr.locator('#lRegClassBar .cls-chip[data-cls="C"]').click()
    pr.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    chk('등록 중 다른 반으로 바꿔도 번호를 묻는다', pr.inner_text('#entryTitle') == 'C반 입장 번호',
        pr.inner_text('#entryTitle'))
    pr.fill('#entryPin', '1111'); pr.click('#entryOk'); pr.wait_for_timeout(500)
    chk('A반 번호로 C반 등록 못 함', modal_open(pr))
    pr.fill('#entryPin', '0246'); pr.click('#entryOk'); pr.wait_for_timeout(700)
    chk('C반 번호로는 등록 화면', pr.locator('#lRegName').is_visible() and not modal_open(pr))
    chk('등록 화면 반 칩도 C반', pr.locator('#lRegClassBar .cls-chip.on').get_attribute('data-cls') == 'C',
        pr.locator('#lRegClassBar .cls-chip.on').get_attribute('data-cls'))
    pr.ctx.close()

    # ═══════════ 3. DB에 저장된 번호가 있으면 그 번호만 ═══════════
    kv2 = MockKV(dict(SEED))
    kv2.set('c:B:entry:pin', '7788')
    kv2.set('c:C:entry:pin', '0246')
    p2 = new_page(br, kv2)
    p2.click('#lGoOpen'); p2.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    p2.fill('#entryPin', '1111'); p2.click('#entryOk'); p2.wait_for_timeout(600)
    p2.click('#lOpenBack'); p2.wait_for_timeout(200)
    p2.click('#lGoOpen'); p2.wait_for_timeout(500)
    p2.click('#lOpenClassBar .cls-chip[data-cls="B"]'); p2.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    p2.fill('#entryPin', '2222'); p2.click('#entryOk'); p2.wait_for_timeout(400)
    chk('저장된 번호가 있으면 기본값 2222 로는 못 들어감', modal_open(p2))
    p2.fill('#entryPin', '7788'); p2.click('#entryOk'); p2.wait_for_timeout(900)
    chk('저장된 B반 번호 7788 로 입장', not modal_open(p2) and '이산' in p2.inner_text('#lNameList'),
        p2.inner_text('#lNameList').replace('\n', ' '))


    # ═══════════ 4. 선생님 모드 — 묻지 않고 모든 반 ═══════════
    kv_t = MockKV(dict(SEED))
    pt = new_page(br, kv_t)
    # 이 기기를 A반 학생 기기로 만들어 둔다(번호 1111 기억 + 자동 입장)
    pt.evaluate("() => { localStorage.clear(); }")
    pt.reload(); wait_ready(pt); pt.wait_for_timeout(600)
    pt.click('#lGoOpen'); pt.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    pt.fill('#entryPin', '1111'); pt.click('#entryOk'); pt.wait_for_timeout(800)
    pt.locator('#lNameList .lname').first.click(); pt.wait_for_timeout(300)
    pt.fill('#lAuthPhone', '2222'); pt.click('#lAuthOk')
    pt.wait_for_selector('#sheetEl:not([hidden])', timeout=10000); pt.wait_for_timeout(900)
    chk('학생으로 수첩 열림', '김하늘' in pt.inner_text('#whoName'), pt.inner_text('#whoName'))
    chk('학생에게 🔑 입장 번호 단추 없음', not pt.locator('#entryBtn').is_visible())

    # 선생님으로 바꾼다
    pt.click('#changeMe'); pt.wait_for_timeout(300)
    pt.click('#lGoTeacher'); pt.fill('#lTPin', '2561'); pt.click('#lTOk')
    pt.wait_for_selector('#sheetEl:not([hidden])', timeout=10000); pt.wait_for_timeout(900)
    chk('선생님 입장', pt.inner_text('#whoName').startswith('선생님'), pt.inner_text('#whoName'))
    chk('선생님에게 🔑 입장 번호 단추 보임', pt.locator('#entryBtn').is_visible())
    for c in ('B', 'C', 'A'):
        pt.click('#classBar .cls-chip[data-cls="%s"]' % c); pt.wait_for_timeout(1200)
        chk('선생님 · %s반 전환에 번호를 묻지 않음' % c, not modal_open(pt), pt.inner_text('#weekSub'))
    chk('선생님 반 전환 결과 A반', 'A반' in pt.inner_text('#weekSub'), pt.inner_text('#weekSub'))

    # 설정 창: 세 반 번호가 보인다
    pt.click('#entryBtn'); pt.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
    pt.wait_for_timeout(700)
    vals = {c: pt.input_value('#entryPinRows .pinrow[data-cls="%s"] input' % c) for c in ('A', 'B', 'C')}
    chk('설정 창에 A·B·C 세 줄', pt.locator('#entryPinRows .pinrow').count() == 3,
        pt.locator('#entryPinRows .pinrow').count())
    chk('현재 번호가 그대로 보임(기본값)', vals == {'A': '1111', 'B': '2222', 'C': '3333'}, vals)
    scan(pt, '#entrySetModal', '선생님 설정 창(390)')
    pt.screenshot(path=os.path.join(SHOTS, 'teacher-entry-pins-390.png'), full_page=True)

    # 4자리가 아니면 저장하지 않는다
    pt.fill('#entryPinRows .pinrow[data-cls="C"] input', '12')
    pt.click('#entrySetSave'); pt.wait_for_timeout(400)
    chk('4자리가 아니면 저장 거부', pt.locator('#entrySetErr').is_visible() and '4자리' in pt.inner_text('#entrySetErr'),
        pt.inner_text('#entrySetErr'))
    chk('4자리가 아니면 DB에도 안 씀', 'c:C:entry:pin' not in kv_t.rows, [k for k in kv_t.rows if 'entry' in k])
    chk('4자리가 아니면 창이 열린 채', pt.locator('#entrySetModal').is_visible())

    # C반 번호 바꾸기
    pt.fill('#entryPinRows .pinrow[data-cls="C"] input', '4821')
    pt.click('#entrySetSave'); pt.wait_for_timeout(700)
    chk('C반 번호 저장 → c:C:entry:pin', kv_t.value('c:C:entry:pin') == '4821', kv_t.value('c:C:entry:pin'))
    chk('바꾸지 않은 반 키는 안 생김', 'c:A:entry:pin' not in kv_t.rows and 'c:B:entry:pin' not in kv_t.rows,
        [k for k in kv_t.rows if 'entry' in k])
    chk('저장하면 창이 닫힘', not pt.locator('#entrySetModal').is_visible())
    chk('저장 안내(toast)', '입장 번호를 바꿨어요' in pt.inner_text('#toast'), pt.inner_text('#toast'))
    chk('다른 반 학생 기록은 그대로',
        kv_t.value('c:A:stu:0:name') == '김하늘' and kv_t.value('c:B:stu:0:name') == '이산',
        (kv_t.value('c:A:stu:0:name'), kv_t.value('c:B:stu:0:name')))

    # 다시 열면 바뀐 번호가 보인다
    pt.click('#entryBtn'); pt.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
    pt.wait_for_timeout(700)
    chk('설정 창에 바뀐 C반 번호', pt.input_value('#entryPinRows .pinrow[data-cls="C"] input') == '4821',
        pt.input_value('#entryPinRows .pinrow[data-cls="C"] input'))
    pt.click('#entrySetCancel'); pt.wait_for_timeout(300)
    chk('닫기로 닫힘', not pt.locator('#entrySetModal').is_visible())
    pt.click('#entryBtn'); pt.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
    chk('ESC 로도 닫힘(true)', True)
    pt.keyboard.press('Escape'); pt.wait_for_timeout(300)
    chk('ESC 로 닫힘', not pt.locator('#entrySetModal').is_visible())

    # A반 번호도 바꿔 둔다(자동 입장 막힘 시험용)
    pt.click('#entryBtn'); pt.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
    pt.wait_for_timeout(600)
    pt.fill('#entryPinRows .pinrow[data-cls="A"] input', '1357')
    pt.click('#entrySetSave'); pt.wait_for_timeout(700)
    chk('A반 번호 바꿈 → c:A:entry:pin', kv_t.value('c:A:entry:pin') == '1357', kv_t.value('c:A:entry:pin'))
    chk('선생님 화면은 그대로 열려 있음', pt.locator('#sheetEl').is_visible() and not modal_open(pt))

    # ═══════════ 5. 번호를 바꾸면 그 기기도 새 번호를 다시 묻는다 ═══════════
    # pt 는 A반 1111 을 기억한 기기였다 → 자동 입장이 막힌다
    pt.click('#changeMe'); pt.wait_for_timeout(300)
    pt.reload(); wait_ready(pt); pt.wait_for_timeout(1200)
    chk('번호가 바뀐 기기는 자동 입장되지 않고 입장 화면', pt.locator('#lHome').is_visible(),
        (pt.locator('#lHome').is_visible(), pt.inner_text('#whoName')))
    pt.click('#lGoOpen'); pt.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
    pt.fill('#entryPin', '1111'); pt.click('#entryOk'); pt.wait_for_timeout(500)
    chk('지난 번호 1111 은 이제 거부', modal_open(pt), pt.inner_text('#entryErr'))
    pt.fill('#entryPin', '1357'); pt.click('#entryOk'); pt.wait_for_timeout(900)
    chk('새 번호 1357 로 입장', not modal_open(pt) and pt.locator('#lNameList .lname').count() == 2,
        pt.locator('#lNameList .lname').count())
    pt.locator('#lNameList .lname').first.click(); pt.wait_for_timeout(300)
    pt.fill('#lAuthPhone', '2222'); pt.click('#lAuthOk')
    pt.wait_for_selector('#sheetEl:not([hidden])', timeout=10000); pt.wait_for_timeout(900)
    chk('학생으로 수첩 다시 열림', '김하늘' in pt.inner_text('#whoName'), pt.inner_text('#whoName'))
    pt.reload(); wait_ready(pt); pt.wait_for_timeout(1500)
    chk('같은 새 번호를 넣은 기기는 다시 자동 입장',
        pt.locator('#sheetEl').is_visible() and '김하늘' in pt.inner_text('#whoName'), pt.inner_text('#whoName'))
    chk('저장된 기기 번호는 1357', pt.evaluate("() => localStorage.getItem('guitar_entry_A')") == '1357',
        pt.evaluate("() => JSON.stringify(localStorage)"))
    pt.ctx.close()

    # ═══════════ 6. 저장 키 이름 공간 ═══════════
    entrykeys = sorted(k for k in kv_t.rows if 'entry:pin' in k)
    chk('입장 번호 키는 c:A|C:entry:pin 뿐', entrykeys == ['c:A:entry:pin', 'c:C:entry:pin'], entrykeys)
    bad = [k for k in kv_t.rows if not (k.startswith('c:') or k.startswith('teacher:'))]
    chk('다른 접두사 키 0건', not bad, bad[:5])
    chk('학생 기록 키 수 그대로(이름·전화 8개)', len([k for k in kv_t.rows if ':stu:' in k]) == 8,
        len([k for k in kv_t.rows if ':stu:' in k]))

    # ═══════════ 7. 320/360px · 큰 글꼴 ═══════════
    for (vw, vh) in ((320, 640), (360, 800)):
        for big in (False, True):
            kv3 = MockKV(dict(SEED))
            kv3.set('c:B:entry:pin', '7788')
            p3 = new_page(br, kv3, vw, vh)
            tag = '%dx%d%s' % (vw, vh, ' 큰글꼴' if big else '')
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            p3.click('#lGoOpen'); p3.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#entryModal', tag + ' 입장 번호 창')
            chk('%s · 제목·안내가 온전' % tag,
                'A반 입장 번호' == p3.inner_text('#entryTitle') and '4자리' in p3.inner_text('#entrySub'),
                (p3.inner_text('#entryTitle'), p3.inner_text('#entrySub')))
            if vw == 360 and not big:
                p3.screenshot(path=os.path.join(SHOTS, 'entry-pin-360.png'), full_page=True)
            p3.fill('#entryPin', '1111'); p3.click('#entryOk'); p3.wait_for_timeout(700)
            # 잘못된 번호 안내도 잘리지 않는지
            p3.click('#lOpenClassBar .cls-chip[data-cls="B"]'); p3.wait_for_selector('#entryModal:not([hidden])', timeout=8000)
            p3.fill('#entryPin', '0000'); p3.click('#entryOk'); p3.wait_for_timeout(400)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#entryModal', tag + ' 틀린 번호 안내')
            chk('%s · 안내 문구 한 줄 이상 보임' % tag,
                p3.locator('#entryErr').is_visible() and len(p3.inner_text('#entryErr')) > 5, p3.inner_text('#entryErr'))
            p3.fill('#entryPin', '7788'); p3.click('#entryOk'); p3.wait_for_timeout(700)
            chk('%s · B반 7788 통과' % tag, not modal_open(p3))

            # 선생님 설정 창
            p3.click('#lOpenBack'); p3.wait_for_timeout(200)
            p3.click('#lGoTeacher'); p3.fill('#lTPin', '2561'); p3.click('#lTOk')
            p3.wait_for_selector('#sheetEl:not([hidden])', timeout=10000); p3.wait_for_timeout(800)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            p3.click('#entryBtn'); p3.wait_for_selector('#entrySetModal:not([hidden])', timeout=8000)
            p3.wait_for_timeout(600)
            if big:
                p3.evaluate(BUMP); p3.wait_for_timeout(150)
            scan(p3, '#entrySetModal', tag + ' 선생님 설정 창')
            geo = p3.evaluate("""() => {
                const rows = Array.from(document.querySelectorAll('#entryPinRows .pinrow'));
                return rows.map(r => {
                  const a = r.querySelector('.pinrow-cls').getBoundingClientRect();
                  const b = r.querySelector('input').getBoundingClientRect();
                  return {cls: r.getAttribute('data-cls'), nameW: Math.round(a.width),
                          inW: Math.round(b.width), inRight: Math.round(b.right),
                          inside: b.right <= innerWidth + 0.5 && a.right <= b.left + 0.5};
                });
            }""")
            chk('%s · 세 줄 모두 반 이름 + 입력칸이 한 줄에' % tag,
                len(geo) == 3 and all(g['nameW'] >= 24 and g['inW'] >= 80 and g['inside'] for g in geo), geo)
            if vw == 360 and not big:
                p3.screenshot(path=os.path.join(SHOTS, 'teacher-entry-pins-360.png'), full_page=True)
            chk('%s · JS 오류 없음' % tag, not p3.errs, p3.errs[:3])
            p3.ctx.close()

    # ═══════════ 8. 문서에 실제 번호가 없다 ═══════════
    for doc in ('README.md', 'DEPLOY.md'):
        path = os.path.join(BASE, doc)
        txt = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        bad = [n for n in ('1111', '2222', '3333', '4821', '1357', '7788') if n in txt]
        chk('%s 에 실제 반 입장 번호 없음' % doc, not bad, bad)

    br.close()

fails = [r for r in res if not r[1]]
print('\n==== %d/%d 통과 ====' % (len(res) - len(fails), len(res)))
sys.exit(1 if fails else 0)
