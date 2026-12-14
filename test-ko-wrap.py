#!/usr/bin/env python3
"""세로 360×800 · 390×844 에서 한글 문장이 어절 중간에서 끊기거나 잘리지 않는지 전수 검수한다.

운영 Supabase(kv_store·Storage)는 **절대 건드리지 않는다** — 모든 요청은
mock_supabase.MockKV 로 브라우저 안에서만 도는 가짜 저장소로 바뀐다(읽지도 않음).

    python3 test-ko-wrap.py
"""
import json, os, sys, datetime
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV
from entry_pin_util import pass_entry, pass_entry_any

BASE = os.path.dirname(os.path.abspath(__file__))
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-ko')
os.makedirs(SHOTS, exist_ok=True)

LONG_NAME = '김가나다라마바사아자차카타파하'
LONG_HW = '하루 20분 · 코드 전환 50번 · 새 노래 「영일만 친구」 앞부분까지 천천히 익히기'
LONG_NOTE = '코드 전환이 많이 늘었어요. 다음 주에는 바레 코드를 천천히 익혀 봅시다.'
LONG_TITLE = '12월 둘째 주 시범 연주 · 아르페지오와 코드 전환을 천천히 함께 익혀 보기'
LONG_PDF = '12월 둘째 주 코드 전환 연습 악보 - 1과부터 4과까지.pdf'
DESC = '이번 주는 코드 전환 50번, 하루 20분씩 연습해 오세요.\n새 노래 「영일만 친구」 앞부분도 한 번씩 들어 봅시다.'
LEGACY_HW = '하루 20분 · 코드 전환 50번'

NAMES = ['김하늘', '박서준', '이서연', '최민준', '정예린', LONG_NAME]

res = []

# 시험 자료(과제·평가·도장·녹음)는 2026-12-07~13 주에 놓여 있다.
# 2026-12-14부터 옛 과제·녹음은 그 기록이 있는 주에서만 보이므로, 화면을 그 주로 맞춘다.
FIXTURE_MON = datetime.date(2026, 12, 7)


def goto_fixture_week(pg):
    today = datetime.date.today()
    mon = today - datetime.timedelta(days=today.weekday())
    n = (FIXTURE_MON - mon).days // 7
    sel = '#prevWeek' if n < 0 else '#nextWeek'
    for _ in range(abs(n)):
        pg.click(sel)
        pg.wait_for_timeout(320)


def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


def seed(with_desc=False):
    rows = {}
    for i, n in enumerate(NAMES):
        rows['c:A:stu:%d:name' % i] = n
        rows['c:A:stu:%d:phone' % i] = '0101234%04d' % (1000 + i)
    # 0번: 과제를 실제로 적은 학생 / 1번: 옛 기본 문구가 저장된 학생(빈 과제로 보여야 함)
    rows['c:A:stu:0:hw'] = LONG_HW
    rows['c:A:stu:1:hw'] = LEGACY_HW
    for i in (0, 1, 5):
        rows['c:A:eval:%d:2026-12-07:badge' % i] = 'great'
        rows['c:A:eval:%d:2026-12-07:note' % i] = LONG_NOTE
    for i in (1, 2):
        for d in ('2026-12-07', '2026-12-08'):
            rows['c:A:tick:%d:%s' % (i, d)] = '1'
            rows['c:A:cnt:%d:%s' % (i, d)] = '9'
    rows['c:A:sched'] = json.dumps({'days': [0, 2], 'start': '18:00', 'end': '19:30'})
    rows['c:A:demo:videoUrl'] = 'https://example.com/demo.mp4'
    rows['c:A:demo:videoTitle'] = LONG_TITLE
    rows['c:A:demo:files'] = json.dumps([
        {'url': 'https://example.com/a.pdf', 'name': LONG_PDF, 'kind': 'pdf', 'size': 120000, 'at': 1},
        {'url': 'https://example.com/b.jpg', 'name': '칠판 사진.jpg', 'kind': 'image', 'size': 90000, 'at': 2},
    ])
    rows['c:A:ameta:0'] = json.dumps({'time': '2026-12-08T04:12:00.000Z', 'size': 210000})
    rows['c:A:audio:0'] = 'data:audio/webm;base64,AAAA'
    if with_desc:
        rows['c:A:demo:desc'] = DESC
    rows['c:B:stu:0:name'] = '윤지호'
    rows['c:B:stu:0:phone'] = '01055556666'
    rows['c:C:stu:0:name'] = '김ㅇㅇ'
    rows['c:C:stu:0:phone'] = '01044442222'
    return rows


# ── 화면 전체 계측 ──────────────────────────────────────────────
# 한글이 있는 보이는 글자 요소를 모두 모아
#   (1) word-break 가 keep-all 인지 (어절 중간 줄바꿈 방지)
#   (2) overflow 로 잘려 있는지 (scrollWidth > clientWidth, scrollHeight > clientHeight)
#   (3) 문서가 가로로 넘치는지
# 를 본다. 입력칸(input/textarea)과 이름·파일명 같은 낱개 이름표는 따로 다룬다.
SCAN = r"""() => {
  const SKIP = new Set(['INPUT','TEXTAREA','SELECT','SCRIPT','STYLE','TITLE','svg','SVG']);
  const IDENT = ['name','lname-tx','pick-name','lnum','dnum','dow','num','dmin','count','count-min',
                 'wk-badge','dur','size','gnum','pick-num','mlcs-name','lnum','df-name','eopt'];
  const bad = [], clip = [];
  const done = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const t = (n.textContent || '').replace(/\s+/g, ' ').trim();
    if (!t || !/[\uAC00-\uD7A3]/.test(t)) continue;
    const p = n.parentElement;
    if (!p || done.has(p)) continue;
    done.add(p);
    const tag = p.tagName;
    if (SKIP.has(tag) || SKIP.has(tag.toLowerCase())) continue;
    const cs = getComputedStyle(p);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
    const r = p.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    const cls = (typeof p.className === 'string' ? p.className : '').trim().split(/\s+/);
    const ident = cls.some(c => IDENT.indexOf(c) >= 0);
    const sel = tag.toLowerCase() + (p.id ? '#' + p.id : '') + (cls.length ? '.' + cls.join('.') : '');
    const item = {sel, text: t.slice(0, 70), wb: cs.wordBreak, ws: cs.whiteSpace,
                  sw: p.scrollWidth, cw: p.clientWidth, sh: p.scrollHeight, ch: p.clientHeight,
                  ov: cs.overflow, ovx: cs.overflowX, ovy: cs.overflowY, clamp: cs.webkitLineClamp};
    if (!ident && cs.whiteSpace !== 'nowrap' && cs.wordBreak !== 'keep-all') bad.push(item);
    const cutX = item.sw > item.cw + 1 && (cs.overflowX !== 'visible' || cs.overflow !== 'visible');
    const cutY = item.sh > item.ch + 1 && (cs.overflowY !== 'visible' || cs.overflow !== 'visible');
    if (!ident && (cutX || cutY)) clip.push(item);
  }
  return {bad, clip,
          docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          docY: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}"""


def scan(pg, tag):
    d = pg.evaluate(SCAN)
    chk('%s · 한글 글자 모두 어절 단위 줄바꿈(keep-all)' % tag, not d['bad'],
        [(x['sel'], x['wb'], x['text'][:24]) for x in d['bad']][:6])
    chk('%s · 잘려서 안 보이는 한글 문장 없음' % tag, not d['clip'],
        [(x['sel'], x['sw'], x['cw'], x['sh'], x['ch'], x['text'][:24]) for x in d['clip']][:6])
    chk('%s · 화면이 가로로 넘치지 않음' % tag, d['docX'] <= 0, d['docX'])
    return d


def wait_ready(pg):
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=15000)


def open_teacher(pg):
    pg.click('#lGoTeacher')
    pg.fill('#lTPin', '2561')
    pg.click('#lTOk')
    wait_ready(pg)
    pg.wait_for_timeout(1400)


def open_student(pg, phone='1000'):
    pg.click('#lGoOpen')
    pass_entry_any(pg)
    pg.wait_for_selector('#lNameList .lname-tx', timeout=15000)
    pg.locator('#lNameList .lname').first.click()
    pg.fill('#lAuthPhone', phone)
    pg.click('#lAuthOk')
    pg.wait_for_timeout(1500)


def hw_rows(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#roster .card')).map(c => ({
        name: (c.querySelector('.name')||{}).value,
        row: !!(c.querySelector('.hw') && !c.querySelector('.hw').hidden),
        add: !!(c.querySelector('.hw-add') && !c.querySelector('.hw-add').hidden),
        txt: (c.querySelector('.hw-text') ? c.querySelector('.hw-text').textContent : '')
    }))""")


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name), full_page=True)
    return os.path.join(SHOTS, name)


with sync_playwright() as p:
    br = p.chromium.launch()

    for (vw, vh) in ((360, 800), (390, 844)):
        tag0 = '%dx%d' % (vw, vh)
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
            tag = '%s %s' % (tag0, scheme)

            # ── 1) 입장 화면
            scan(pg, tag + ' 입장')
            lnote = pg.inner_text('.lnote')
            chk('%s 입장 · 안내 문구 온전' % tag, '친구들 도장도 함께 보입니다' in lnote, lnote)
            if scheme == 'light':
                shot(pg, 'landing-%s.png' % tag0)
            pg.click('#lGoReg'); pass_entry_any(pg); pg.wait_for_timeout(250)
            scan(pg, tag + ' 등록')
            pg.click('#lRegBack'); pg.click('#lGoOpen'); pass_entry_any(pg); pg.wait_for_timeout(700)
            scan(pg, tag + ' 수첩 열기')
            pg.locator('#lNameList .lname').first.click(); pg.wait_for_timeout(250)
            scan(pg, tag + ' 본인 확인')
            if scheme == 'light':
                shot(pg, 'landing-open-%s.png' % tag0)
            pg.click('#lAuthBack'); pg.click('#lOpenBack'); pg.wait_for_timeout(200)

            # ── 2) 선생님 주간 수첩 — 과제 줄은 적은 학생만
            open_teacher(pg)
            goto_fixture_week(pg)
            scan(pg, tag + ' 선생님 주간')
            rows = hw_rows(pg)
            chk('%s 선생님 · 과제 적은 학생만 과제 줄 보임' % tag,
                [r['name'] for r in rows if r['row']] == ['김하늘'], rows)
            chk('%s 선생님 · 옛 기본 문구(하루 20분 …)는 빈 과제로 숨김' % tag,
                not [r for r in rows if r['name'] == '박서준' and r['row']], rows)
            chk('%s 선생님 · 빈 과제 카드에도 「과제 넣기」 단추 없음' % tag,
                sum(1 for r in rows if r['add']) == 0, sum(1 for r in rows if r['add']))
            chk('%s 선생님 · 긴 과제도 잘리지 않고 글자로 보임' % tag,
                any(r['txt'] == LONG_HW for r in rows), [r['txt'] for r in rows])
            # 시범 연주 제목·부제가 잘리지 않는다
            dp = pg.evaluate("""() => {
                const m = document.querySelector('.dp-main'), s = document.querySelector('.dp-sub');
                return {m: m ? m.textContent : '', mcut: m ? (m.scrollWidth > m.clientWidth + 1) : null,
                        s: s ? s.textContent : '', scut: s ? (s.scrollWidth > s.clientWidth + 1) : null};
            }""")
            chk('%s 선생님 · 시범 연주 제목 잘림 없음' % tag, dp['mcut'] is False, dp['m'])
            chk('%s 선생님 · 시범 연주 부제(긴 제목) 잘림 없음' % tag,
                dp['scut'] is False and LONG_TITLE in dp['s'], dp['s'])
            if scheme == 'light':
                shot(pg, 'teacher-week-%s.png' % tag0)

            # ── 3) 과제 설명: 없을 때(선생님은 적기 단추만, 학생은 아무것도 없음)
            chk('%s 선생님 · 과제 설명 없음 → 적기 단추' % tag,
                pg.locator('#demoDescAdd').count() == 1 and pg.inner_text('#demoDescAdd') == '✎ 이번 주 과제 설명 적기',
                pg.inner_text('#demoDescAdd') if pg.locator('#demoDescAdd').count() else '')
            chk('%s 선생님 · 과제 설명 없음 → 설명 상자 없음' % tag,
                pg.locator('#demoDescBox').count() == 0)

            # ── 4) 시범 연주·자료 폼과 시트들
            pg.click('#demoVid'); pg.wait_for_timeout(300); scan(pg, tag + ' 영상 올리기 폼')
            if scheme == 'light':
                shot(pg, 'teacher-video-form-%s.png' % tag0)
            pg.click('#demoVid'); pg.wait_for_timeout(250)          # 영상 폼(파일 + 링크 칸)을 다시 연다
            scan(pg, tag + ' 영상 링크 칸')
            pg.click('#demoVid'); pg.wait_for_timeout(200)
            pg.click('#demoFileBtn'); pg.wait_for_timeout(300); scan(pg, tag + ' 자료 올리기 폼')
            pg.click('#demoFileBtn'); pg.wait_for_timeout(200)
            # 도구 버튼 3개가 카드 밖으로 넘치지 않는지
            tools = pg.evaluate("""() => {
                const h = document.querySelector('.demo-head').getBoundingClientRect();
                return Array.from(document.querySelectorAll('.demo-tools .demo-ext')).filter(b=>!b.hidden)
                  .map(b => { const r = b.getBoundingClientRect();
                              return {t: b.textContent, right: r.right, head: h.right, cut: r.right > h.right + 1,
                                      l: r.left, hl: h.left}; });
            }""")
            chk('%s 선생님 · 시범 연주 도구 버튼이 카드 안에 들어옴' % tag,
                all(not t['cut'] and t['l'] >= t['hl'] - 1 for t in tools), tools)

            pg.click('.card .eval-btn'); pg.wait_for_timeout(300); scan(pg, tag + ' 평가 시트')
            if scheme == 'light':
                shot(pg, 'eval-sheet-%s.png' % tag0)
            pg.click('#evalCancel'); pg.wait_for_timeout(200)
            pg.click('.card .move-btn'); pg.wait_for_timeout(700); scan(pg, tag + ' 반 옮기기 시트')
            if scheme == 'light':
                shot(pg, 'move-sheet-%s.png' % tag0)
            pg.click('#moveCancel'); pg.wait_for_timeout(200)
            pg.click('#weekSchedBtn'); pg.wait_for_timeout(400); scan(pg, tag + ' 일정 시트')
            if scheme == 'light':
                shot(pg, 'sched-sheet-%s.png' % tag0)
            note = pg.inner_text('#schedPrevBox')
            chk('%s 일정 시트 · 미리보기 문장 온전' % tag, '처럼 보입니다' in note, note)
            pg.click('#schedCancel'); pg.wait_for_timeout(200)

            # ── 5) 월말 평가
            pg.click('#tabMonth'); pg.wait_for_timeout(600); scan(pg, tag + ' 월말 평가')
            gm = pg.inner_text('#monthSum')
            chk('%s 월말 · 합계 문장 온전' % tag, '평가 도장' in gm, gm)
            if scheme == 'light':
                shot(pg, 'month-%s.png' % tag0)
            pg.click('#tabWeek'); pg.wait_for_timeout(300)

            # ── 5-1) 빈 반(학생 없음) 월말 안내 · 내보내기 확인 문구 · 하단 공유 문구 · 긴 알림
            sh = pg.inner_text('.shared-note span')
            chk('%s 공유 안내 문장 온전' % tag, '친구들 도장이 함께 보입니다' in sh and '서로 격려해 주세요' in sh, sh)
            chk('%s 「퇴학」이라는 말이 화면에 없음' % tag, '퇴학' not in pg.inner_text('body'))
            pg.click('.card .phone-reset')
            pg.wait_for_selector('#expModal:not([hidden])', timeout=5000); pg.wait_for_timeout(300)
            chk('%s 내보내기 확인 창이 열림(단추는 「내보내기」 그대로)' % tag,
                pg.locator('#expModal').is_visible()
                and pg.inner_text('.card .phone-reset') == '내보내기', pg.inner_text('.card .phone-reset'))
            chk('%s 내보내기 확인 창 질문·안내 문구' % tag,
                '반 명단에서 내보낼까요' in pg.inner_text('#expQ')
                and '연습 기록도 함께 지워집니다' in pg.inner_text('#expNote'), pg.inner_text('#expModal'))
            chk('%s 내보내기 확인 창에 [취소]·[내보내기]' % tag,
                pg.inner_text('#expCancel') == '취소' and pg.inner_text('#expOk') == '내보내기')
            scan(pg, tag + ' 내보내기 확인 창')
            ex = pg.evaluate("""() => {
                const sh = document.querySelector('#expModal .esheet'), r = sh.getBoundingClientRect();
                const bs = Array.from(document.querySelectorAll('#expModal .ebtn')).map(b => {
                  const q = b.getBoundingClientRect();
                  return {t: b.textContent, inside: q.left >= r.left - 0.5 && q.right <= r.right + 0.5
                            && q.top >= r.top - 0.5 && q.bottom <= r.bottom + 0.5,
                          cut: b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1};
                });
                return {btns: bs, scroll: sh.scrollHeight - sh.clientHeight};
            }""")
            chk('%s 내보내기 확인 창 · 두 단추가 창 안·글자 안 잘림' % tag,
                len(ex['btns']) == 2 and all(b['inside'] and not b['cut'] for b in ex['btns']), ex['btns'])
            chk('%s 내보내기 확인 창 · 스크롤 없이 한눈에' % tag, ex['scroll'] <= 0, ex['scroll'])
            pg.click('#expCancel'); pg.wait_for_timeout(300)
            chk('%s 내보내기 확인 창 [취소] → 닫히고 기록 그대로' % tag,
                not pg.locator('#expModal').is_visible() and kv.value('c:A:stu:0:name') == '김하늘',
                kv.value('c:A:stu:0:name'))
            pg.evaluate("""() => {
                const t = document.getElementById('toast');
                t.textContent = '캘린더 파일을 내려받았어요! 파일을 열어 ‘추가’를 누르시면 매일 12시·6시 알림이 등록됩니다.';
                t.hidden = false;
            }""")
            pg.wait_for_timeout(150)
            tst = pg.evaluate("""() => {
                const t = document.getElementById('toast'), r = t.getBoundingClientRect(), cs = getComputedStyle(t);
                return {cut: t.scrollWidth > t.clientWidth + 1, right: r.right, left: r.left, width: innerWidth,
                        wb: cs.wordBreak, h: r.height, lh: parseFloat(cs.lineHeight)};
            }""")
            chk('%s 긴 알림 문구가 화면 안에서 여러 줄로 보임' % tag,
                not tst['cut'] and tst['right'] <= tst['width'] + 1 and tst['left'] >= -1
                and tst['h'] > tst['lh'] * 1.5 and tst['wb'] == 'keep-all', tst)
            pg.evaluate("document.getElementById('toast').hidden = true")

            kv.delete('c:C:stu:0:name'); kv.delete('c:C:stu:0:phone')   # 빈 반 만들기
            pg.click('#classBar .cls-chip[data-cls=\"C\"]'); pg.wait_for_timeout(1800)
            pg.click('#tabMonth'); pg.wait_for_timeout(700)
            scan(pg, tag + ' 빈 반 월말')
            ge = pg.inner_text('#grapeGrid .gempty')
            chk('%s 빈 반 월말 안내 문장 온전' % tag, '등록된 학생이 없어요' in ge and '포도송이가 보여요' in ge, ge)
            pg.click('#tabWeek'); pg.wait_for_timeout(300)
            pg.click('#classBar .cls-chip[data-cls=\"A\"]'); pg.wait_for_timeout(1800)
            pg.wait_for_selector('#demoDescAdd, #demoDescBox', timeout=10000)

            # ── 6) 과제 설명 적기 → 저장 → 학생 화면
            pg.click('#demoDescAdd'); pg.wait_for_timeout(300)
            chk('%s 선생님 · 과제 설명 입력칸 열림' % tag, pg.locator('#demoDescIn').count() == 1)
            scan(pg, tag + ' 과제 설명 입력')
            pg.fill('#demoDescIn', DESC)
            pg.wait_for_timeout(150)
            chk('%s 선생님 · 글자 수 표시 %d/120' % (tag, len(DESC)), pg.inner_text('#demoDescCnt') == '%d/120' % len(DESC),
                pg.inner_text('#demoDescCnt'))
            pg.click('#demoDescSave'); pg.wait_for_timeout(500)
            chk('%s 선생님 · kv_store 에 과제 설명 저장' % tag, kv.value('c:A:demo:desc') == DESC, kv.value('c:A:demo:desc'))
            chk('%s 선생님 · 설명 상자에 그대로 보임' % tag,
                pg.inner_text('#demoDescTx').strip() == DESC.strip(), pg.inner_text('#demoDescTx'))
            scan(pg, tag + ' 과제 설명 있음(선생님)')
            box = pg.evaluate("""() => {
                const tx = document.querySelector('#demoDescTx'), d = document.querySelector('#demoDescBox');
                const cs = getComputedStyle(tx);
                return {cut: tx.scrollWidth > tx.clientWidth + 1, h: tx.getBoundingClientRect().height,
                        lh: parseFloat(cs.lineHeight), wb: cs.wordBreak,
                        right: d.getBoundingClientRect().right, win: window.innerWidth};
            }""")
            chk('%s 선생님 · 설명이 여러 줄로 온전히 보임' % tag,
                not box['cut'] and box['h'] > box['lh'] * 1.5 and box['wb'] == 'keep-all', box)
            if scheme == 'light':
                shot(pg, 'teacher-week-desc-%s.png' % tag0)

            # 학생 화면에서도 같은 설명이 보인다 (편집 단추는 없음)
            pg.click('#changeMe'); pg.wait_for_timeout(300)
            open_student(pg)
            scan(pg, tag + ' 학생 주간(설명 있음)')
            chk('%s 학생 · 과제 설명 보임' % tag,
                pg.locator('#demoDescBox').count() == 1 and pg.inner_text('#demoDescTx').strip() == DESC.strip(),
                pg.inner_text('#demoDescTx') if pg.locator('#demoDescBox').count() else '')
            chk('%s 학생 · 편집 단추는 안 보임' % tag,
                pg.locator('#demoDescEdit').count() == 0 and pg.locator('#demoDescAdd').count() == 0)
            rows = hw_rows(pg)
            chk('%s 학생 · 남의 카드 과제 줄 없음 / 내 카드만' % tag,
                all(not r['add'] for r in rows), [(r['name'], r['row'], r['add']) for r in rows])
            chk('%s 학생 · 내 카드 과제가 있으면 글자로 보임' % tag,
                rows[0]['row'] and rows[0]['txt'] == LONG_HW, rows[0])
            if scheme == 'light':
                shot(pg, 'student-week-desc-%s.png' % tag0)

            chk('%s JS 오류 없음' % tag, not errs, errs[:3])
            ctx.close()

    # ── 7) 설명 지우기 · 설명 있는 반/없는 반(360 한 번만)
    kv = MockKV(seed(with_desc=True))
    ctx = br.new_context(viewport={'width': 360, 'height': 800}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); kv.install(pg)
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(400)
    open_teacher(pg)
    chk('설명 있는 반: 선생님도 설명 그대로', pg.inner_text('#demoDescTx').strip() == DESC.strip())
    chk('설명 있는 반: 고치기 단추', pg.inner_text('#demoDescEdit') == '✎ 과제 설명 고치기', pg.inner_text('#demoDescEdit'))
    pg.click('#demoDescEdit'); pg.wait_for_timeout(300)
    chk('고치기 → 입력칸에 지금 설명', pg.input_value('#demoDescIn') == DESC)
    scan(pg, '360 설명 고치기 폼')
    shot(pg, 'teacher-desc-edit-360.png')
    pg.click('#demoDescClear'); pg.wait_for_timeout(500)
    chk('지우기 → kv 키 삭제', kv.value('c:A:demo:desc') is None, kv.value('c:A:demo:desc'))
    chk('지우기 → 설명 상자 사라짐', pg.locator('#demoDescBox').count() == 0)
    chk('지우기 → 적기 단추 다시 보임', pg.locator('#demoDescAdd').count() == 1)
    shot(pg, 'teacher-desc-cleared-360.png')

    # B반(설명 없음): 학생은 아무것도 안 보이고, 선생님만 적기 단추
    pg.click('#changeMe'); pg.wait_for_timeout(300)
    pg.click('#lGoTeacher'); pg.fill('#lTPin', '2561'); pg.click('#lTOk')
    wait_ready(pg); pg.wait_for_timeout(400)
    pg.click('#classBar .cls-chip[data-cls="B"]'); pg.wait_for_timeout(1800)
    chk('B반 선생님: 적기 단추 보임', pg.locator('#demoDescAdd').count() == 1)
    chk('B반 선생님: 설명 상자 없음', pg.locator('#demoDescBox').count() == 0)
    scan(pg, '360 B반(설명 없음·선생님)')
    shot(pg, 'teacher-B-no-desc-360.png')
    chk('B반 화면에 A반 설명이 새어 나오지 않음', DESC.split('\n')[0] not in pg.inner_text('#demoBody'),
        pg.inner_text('#demoBody')[:80])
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
