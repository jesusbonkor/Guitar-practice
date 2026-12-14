#!/usr/bin/env python3
"""세로 화면(320×640 · 360×800 · 390×844) × 글꼴 100%·125% 전수 검수.

- 반 칩이 「A반」/「3명」 두 줄로 서고, 어느 폭에서도 잘리거나 넘치지 않는지
- 시범 연주 도구 줄에 「🎬 영상 올리기」·「📎 PDF/사진 올리기」 두 단추만 있고 줄 밖으로 넘치지 않는지
- 영상 폼 안에서 파일·링크를, 자료 폼 안에서 파일·링크 자료를 한곳에서 저장·수정·삭제할 수 있는지
- 화면마다 글자가 잘리거나 가로로 넘치는 곳이 없는지 (글이 든 칸은 어절 단위 줄바꿈)

운영 Supabase(kv_store·Storage)는 **절대 건드리지 않는다** — 모든 요청은
mock_supabase.MockKV 로 브라우저 안에서만 도는 가짜 저장소로 바뀐다(읽지도 않음).

    python3 test-narrow.py
"""
import json, os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from mock_supabase import MockKV
from entry_pin_util import pass_entry, pass_entry_any

BASE = os.path.dirname(os.path.abspath(__file__))
URL = 'file://' + os.path.join(BASE, 'index.html')
SHOTS = os.path.join(BASE, 'build', 'shots-narrow')
os.makedirs(SHOTS, exist_ok=True)

LONG = '김가나다라마바사아자차카타파하'
NAMES = ['김하늘', '박서준', '이서연', '최민준', '정예린', LONG]
LONG_HW = '하루 20분 · 코드 전환 50번 · 새 노래 「영일만 친구」 앞부분까지 천천히 익히기'
LONG_NOTE = '코드 전환이 많이 늘었어요. 다음 주에는 바레 코드를 천천히 익혀 봅시다.'
LONG_TITLE = '12월 둘째 주 시범 연주 · 아르페지오와 코드 전환을 천천히 함께 익혀 보기'
LONG_PDF = '12월 둘째 주 코드 전환 연습 악보 - 1과부터 4과까지.pdf'
DESC = '이번 주는 코드 전환 50번, 하루 20분씩 연습해 오세요.\n새 노래 「영일만 친구」 앞부분도 한 번씩 들어 봅시다.'
Q = '코드 전환이 잘 안 돼요.\n어느 정도 속도로 연습하면 좋을까요?'
A = '한 마디씩, 메트로놈 60에 맞춰 천천히 바꿔 보세요.'
YT = 'https://www.youtube.com/watch?v=abcdefghijk'
DRIVE = 'https://drive.google.com/file/d/xyz/view'
# 2026-12-14부터 질문·답변은 그 주의 월요일 날짜를 붙인 주간 키에 저장된다
WEEK = (datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday())).isoformat()
QK = 'c:A:stu:0:q:%s' % WEEK
AK = 'c:A:stu:0:a:%s' % WEEK

res = []


def chk(name, cond, detail=''):
    res.append((name, bool(cond), str(detail)))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))


def seed(with_link=True, with_desc=True):
    rows = {}
    for i, n in enumerate(NAMES):
        rows['c:A:stu:%d:name' % i] = n
        rows['c:A:stu:%d:phone' % i] = '0101234%04d' % (1000 + i)
    rows['c:A:stu:0:hw'] = LONG_HW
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
    if with_link:
        rows['c:A:demo:url'] = YT
        rows['c:A:demo:title'] = '유튜브 참고 연주 · 코드 전환'
    rows['c:A:demo:files'] = json.dumps([
        {'url': 'https://example.com/a.pdf', 'name': LONG_PDF, 'kind': 'pdf', 'size': 120000, 'at': 1},
        {'url': 'https://example.com/b.jpg', 'name': '칠판 사진.jpg', 'kind': 'image', 'size': 90000, 'at': 2},
        {'url': DRIVE, 'name': '구글 드라이브 악보 링크', 'kind': 'link', 'size': 0, 'at': 3},
    ])
    if with_desc:
        rows['c:A:demo:desc'] = DESC
    rows['c:A:ameta:0'] = json.dumps({'time': '2026-12-08T04:12:00.000Z', 'size': 210000})
    rows['c:A:audio:0'] = 'data:audio/webm;base64,AAAA'
    rows['c:B:stu:0:name'] = '윤지호'
    rows['c:B:stu:0:phone'] = '01055556666'
    rows['c:C:stu:0:name'] = '김ㅇㅇ'
    rows['c:C:stu:0:phone'] = '01044442222'
    return rows


# ── 글꼴 확대 125% (휴대폰 「큰 글꼴」 흉내) ─────────────────────────
# px 로 적힌 글자 크기를 실제 계산값 기준으로 1.25배 하고, 늘어난 글자에 맞춰
# 여러 줄 입력칸 높이를 다시 잡는다(새로 열었을 때와 같은 상태).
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
  /* 글꼴이 커진 뒤 높이를 새로 연 화면과 같은 상태로 다시 잡는다 */
  document.querySelectorAll('textarea').forEach(t => {
    const cs = getComputedStyle(t);
    if (cs.fieldSizing === 'content') { t.style.height = ''; return; }
    t.style.height = 'auto';
    const border = t.offsetHeight - t.clientHeight;
    const h = t.scrollHeight + (border > 0 ? border : 0);
    if (h > 0) t.style.height = h + 'px';
  });
}"""

# ── 화면 계측 ────────────────────────────────────────────────
#  (1) 글이 든 요소가 가로로 넘치는지 (scrollWidth > clientWidth)
#  (2) overflow 로 세로가 잘리는지 (감춘 글자)
#  (3) 여러 줄 입력칸이 글자보다 낮아 잘리는지
#  (4) 문서·요소가 화면 밖으로 나가는지
SCAN = r"""() => {
  const SKIP = new Set(['INPUT','TEXTAREA','SELECT','SCRIPT','STYLE','TITLE','OPTION']);
  const bad = [], cut = [], ta = [], wide = [];
  const done = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    const t = (n.textContent || '').replace(/\s+/g, ' ').trim();
    if (!t) continue;
    const p = n.parentElement;
    if (!p || done.has(p)) continue;
    done.add(p);
    if (SKIP.has(p.tagName)) continue;
    const cs = getComputedStyle(p);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
    const r = p.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    const cls = (typeof p.className === 'string' ? p.className : '').trim().split(/\s+/);
    const sel = p.tagName.toLowerCase() + (p.id ? '#' + p.id : '') + (cls.length && cls[0] ? '.' + cls.join('.') : '');
    const rec = {sel, text: t.slice(0, 48), sw: p.scrollWidth, cw: p.clientWidth,
                 sh: p.scrollHeight, ch: p.clientHeight, wb: cs.wordBreak};
    if (p.scrollWidth > p.clientWidth + 1) bad.push(rec);
    const hidy = cs.overflowY !== 'visible' || cs.overflow !== 'visible';
    const clamped = cs.webkitLineClamp && cs.webkitLineClamp !== 'none';
    if (p.scrollHeight > p.clientHeight + 1 && hidy && !clamped && !(p.scrollWidth > p.clientWidth + 1)) cut.push(rec);
  }
  document.querySelectorAll('textarea').forEach(t => {
    const cs = getComputedStyle(t);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !t.offsetParent) return;
    if (t.scrollHeight > t.clientHeight + 1) ta.push({sel: 'textarea.' + (t.className || ''), v: (t.value || '').slice(0, 24),
                                                      sh: t.scrollHeight, ch: t.clientHeight});
  });
  document.querySelectorAll('body *').forEach(e => {
    const r = e.getBoundingClientRect();
    if (!r.width) return;
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.position === 'fixed' || e.closest('svg')) return;
    if (e.closest('.demo-stage') || e.closest('.demo-lb')) return;
    if (r.right > innerWidth + 1 || r.left < -1){
      wide.push(e.tagName.toLowerCase() + '.' + (e.className || '').toString().split(' ')[0] +
                ' l=' + Math.round(r.left) + ' r=' + Math.round(r.right) + ' «' + (e.textContent || '').trim().slice(0, 16) + '»');
    }
  });
  return {bad, cut, ta, wide: wide.slice(0, 8), docX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}"""


def scan(pg, tag):
    d = pg.evaluate(SCAN)
    chk('%s · 가로로 넘치는 글자 없음' % tag, not d['bad'], [(x['sel'], x['sw'], x['cw'], x['text']) for x in d['bad']][:5])
    chk('%s · 잘려서 안 보이는 글자 없음' % tag, not d['cut'], [(x['sel'], x['sh'], x['ch'], x['text']) for x in d['cut']][:5])
    chk('%s · 입력칸 글자가 잘리지 않음' % tag, not d['ta'], d['ta'][:4])
    chk('%s · 화면 밖으로 나간 칸 없음' % tag, not d['wide'], d['wide'])
    chk('%s · 문서가 가로로 넘치지 않음' % tag, d['docX'] <= 0, d['docX'])
    return d


def font(pg, big):
    if big:
        pg.evaluate(BUMP)
        pg.wait_for_timeout(120)


def shot(pg, name, full=True):
    pg.screenshot(path=os.path.join(SHOTS, name), full_page=full)
    return name


def wait_ready(pg):
    pg.wait_for_function("() => document.documentElement.getAttribute('data-boot')==='ready'", timeout=15000)


def open_teacher(pg):
    pg.click('#lGoTeacher')
    pg.fill('#lTPin', '2561')
    pg.click('#lTOk')
    wait_ready(pg)
    pg.wait_for_timeout(1400)


CHIP = r"""() => Array.from(document.querySelectorAll('%s .cls-chip')).map(b => {
  const nm = b.querySelector('.cl-name'), nu = b.querySelector('.cl-num');
  const r = b.getBoundingClientRect(), a = nm ? nm.getBoundingClientRect() : null, c = nu ? nu.getBoundingClientRect() : null;
  return {name: nm ? nm.textContent : null, num: nu ? nu.textContent : null,
          two: !!(nm && nu),
          stacked: !!(a && c && c.top >= a.bottom - 0.5),
          cut: b.scrollWidth > b.clientWidth + 1,
          nameCut: nm ? nm.scrollWidth > nm.clientWidth + 1 : null,
          numCut: nu ? nu.scrollWidth > nu.clientWidth + 1 : null,
          inside: r.left >= -0.5 && r.right <= innerWidth + 0.5};
})"""

CARDGEO = r"""() => {
  const c = document.querySelector('#roster .card[data-i="0"]');
  if (!c) return {miss: true};
  const R = e => e.getBoundingClientRect();
  const tools = c.querySelector('.tbtns');
  const ev = c.querySelector('.eval-btn'), mv = c.querySelector('.move-btn'), rs = c.querySelector('.phone-reset');
  const row = c.querySelector('.phone-row'), ph = c.querySelector('.phone-row b');
  const cut = e => { const s = getComputedStyle(e);
    return {cut: e.scrollWidth > e.clientWidth + 1, sh: e.scrollHeight, ch: e.clientHeight,
            lh: parseFloat(s.lineHeight), fs: parseFloat(s.fontSize), txt: e.textContent.trim()}; };
  const a = cut(ev), b = cut(mv), d = cut(rs);
  return {
    eval: a.txt, move: b.txt, reset: d.txt,
    hasOldWord: document.body.innerText.indexOf('퇴학') >= 0,
    hwAdd: document.querySelectorAll('.hw-add').length,
    hwInput: document.querySelectorAll('.hw-input').length,
    hwText: (c.querySelector('.hw-text') || {}).textContent,
    contentLeft: R(c).left + parseFloat(getComputedStyle(c).paddingLeft),
    rowLeft: row ? R(row).left : null, phoneLeft: ph ? R(ph).left : null, phoneW: ph ? R(ph).width : null,
    toolsW: R(tools).width,
    evalW: R(ev).width, evalH: R(ev).height, evalTop: R(ev).top,
    moveW: R(mv).width, resetW: R(rs).width, moveH: R(mv).height, resetH: R(rs).height,
    moveTop: R(mv).top, resetTop: R(rs).top, moveRight: R(mv).right, resetLeft: R(rs).left,
    moveInside: R(mv).right <= R(tools).right + 0.5 && R(rs).right <= R(tools).right + 0.5
                && R(mv).left >= R(tools).left - 0.5,
    rows: [Math.round(a.sh - a.ch), Math.round(b.sh - b.ch), Math.round(d.sh - d.ch)],
    nowrap: !a.cut && !b.cut && !d.cut
            && Math.abs(a.sh - a.ch) <= 1 && Math.abs(b.sh - b.ch) <= 1 && Math.abs(d.sh - d.ch) <= 1
  };
}"""

# ── 내보내기 확인 창 계측 ──────────────────────────────────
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
  return {sheet: [Math.round(s.left), Math.round(s.right)], top: Math.round(s.top),
          bottom: Math.round(s.bottom), vw: innerWidth, vh: innerHeight,
          scroll: sh.scrollHeight - sh.clientHeight, btns,
          sameRow: btns.length === 2 ? Math.abs(btns[0].top - btns[1].top) <= 1 : false,
          text: sh.innerText};
}"""

# ── 요일 도장 7칸 계측(카드 밖으로 나가는지· 겹치는지) ────────────────
DAYSGEO = r"""() => {
  const c = document.querySelector('#roster .card[data-i="0"]');
  const R = e => e.getBoundingClientRect();
  const card = R(c), days = c.querySelector('.days');
  const rings = Array.from(c.querySelectorAll('.ring')).map(e => R(e));
  const btns = Array.from(c.querySelectorAll('.stampbtn')).map(e => R(e));
  const leak = [];
  c.querySelectorAll('.days *').forEach(e => {
    const r = R(e);
    if (!r.width) return;
    if (r.right > card.right - 1.5 || r.left < card.left + 1.5)
      leak.push((e.className || e.tagName) + ' ' + Math.round(r.left) + '..' + Math.round(r.right) +
                ' card ' + Math.round(card.left) + '..' + Math.round(card.right));
    if (r.bottom > card.bottom + 0.5) leak.push('아래로 넘침:' + (e.className || e.tagName));
  });
  return {
    n: rings.length,
    card: [Math.round(card.left), Math.round(card.right), Math.round(card.width)],
    daysOver: days.scrollWidth - days.clientWidth,
    overlaps: btns.slice(1).map((b, k) => Math.round(btns[k].right - b.left)),
    ringW: rings.map(r => Math.round(r.width * 10) / 10),
    ringH: rings.map(r => Math.round(r.height * 10) / 10),
    square: rings.every(r => Math.abs(r.width - r.height) <= 0.6),
    inside: rings.every(r => r.left >= card.left && r.right <= card.right),
    leak: leak.slice(0, 6),
    docX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

with sync_playwright() as p:
    br = p.chromium.launch()

    for (vw, vh) in ((320, 640), (360, 800), (390, 844)):
        for big in (False, True):
            kv = MockKV(seed())
            ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2,
                                 locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            kv.install(pg)
            pg.goto(URL, wait_until='load')
            pg.wait_for_timeout(400)
            tag = '%dx%d%s' % (vw, vh, ' 글꼴125%' if big else '')
            font(pg, big)

            # ── 1) 입장 화면
            scan(pg, tag + ' 입장')
            if not big:
                shot(pg, 'landing-%dx%d.png' % (vw, vh))
            pg.click('#lGoReg'); pass_entry_any(pg); pg.wait_for_timeout(300); font(pg, big)
            scan(pg, tag + ' 등록')
            reg = pg.evaluate(CHIP % '#lRegClassBar')
            chk('%s 등록 · 반 칩 3개가 두 줄(반 이름/인원)' % tag,
                len(reg) == 3 and all(c['two'] and c['stacked'] for c in reg), reg)
            chk('%s 등록 · 반 칩이 잘리거나 넘치지 않음' % tag,
                all(not c['cut'] and not c['nameCut'] and not c['numCut'] and c['inside'] for c in reg), reg)

            pg.click('#lRegBack'); pg.click('#lGoOpen'); pg.wait_for_timeout(900); font(pg, big)
            scan(pg, tag + ' 수첩 열기')
            opn = pg.evaluate(CHIP % '#lOpenClassBar')
            chk('%s 수첩 열기 · 반 칩 3개가 두 줄 + 인원 표시' % tag,
                len(opn) == 3 and all(c['two'] and c['stacked'] for c in opn) and opn[0]['num'] == '6명', opn)
            chk('%s 수첩 열기 · 반 칩이 잘리거나 넘치지 않음' % tag,
                all(not c['cut'] and not c['nameCut'] and not c['numCut'] and c['inside'] for c in opn), opn)
            if not big:
                shot(pg, 'landing-open-%dx%d.png' % (vw, vh))
            pg.locator('#lNameList .lname').first.click(); pg.wait_for_timeout(300); font(pg, big)
            scan(pg, tag + ' 본인 확인')
            pg.click('#lAuthBack'); pg.click('#lOpenBack'); pg.wait_for_timeout(250)

            # ── 2) 선생님 주간 수첩
            open_teacher(pg); font(pg, big)
            scan(pg, tag + ' 선생님 주간')
            bar = pg.evaluate(CHIP % '#classBar')
            chk('%s 선생님 · 상단 반 전환 칩도 두 줄' % tag,
                len(bar) == 3 and all(c['two'] and c['stacked'] for c in bar), bar)
            chk('%s 선생님 · 상단 반 칩 인원 표시(6명/1명/1명)' % tag,
                [c['num'] for c in bar] == ['6명', '1명', '1명'], [c['num'] for c in bar])
            chk('%s 선생님 · 상단 반 칩이 잘리거나 넘치지 않음' % tag,
                all(not c['cut'] and not c['nameCut'] and not c['numCut'] and c['inside'] for c in bar), bar)
            shot(pg, 'teacher-week-%dx%d%s.png' % (vw, vh, '-big' if big else ''))

            # ── 2-1) 학생 카드 선생님 줄: 전화 한 줄 · 평가 도장 한 줄 · 반 옮기기·내보내기 두 칸
            cg = pg.evaluate(CARDGEO)
            chk('%s 선생님 카드 · 단추 이름 「평가 도장 찍기」·「반 옮기기」·「내보내기」' % tag,
                cg.get('eval') in ('평가 도장 찍기', '도장 바꾸기') and cg.get('move') == '반 옮기기'
                and cg.get('reset') == '내보내기', cg)
            chk('%s 선생님 카드 · 화면 어디에도 「퇴학」 없음' % tag, cg.get('hasOldWord') is False, cg.get('hasOldWord'))
            chk('%s 선생님 카드 · 「＋ 과제 넣기」·학생별 과제 입력칸 없음' % tag,
                cg.get('hwAdd') == 0 and cg.get('hwInput') == 0, (cg.get('hwAdd'), cg.get('hwInput')))
            chk('%s 선생님 카드 · 예전 과제 값은 이번 주에는 안 보임(첫 주 12/07 에서만)' % tag,
                cg.get('hwText') in (None, ''), cg.get('hwText'))
            chk('%s 선생님 카드 · 전화번호가 카드 왼쪽에 가지런히' % tag,
                cg.get('rowLeft') is not None and cg['rowLeft'] <= cg['contentLeft'] + 2
                and cg['phoneLeft'] < cg['rowLeft'] + 70 and cg['phoneW'] > 40, cg)
            chk('%s 선생님 카드 · 평가 단추가 한 줄 전체 폭' % tag,
                abs(cg['evalW'] - cg['toolsW']) <= 2, (cg['evalW'], cg['toolsW']))
            chk('%s 선생님 카드 · 반 옮기기·내보내기가 같은 줄 두 칸' % tag,
                abs(cg['moveTop'] - cg['resetTop']) <= 1 and cg['moveRight'] <= cg['resetLeft'] + 1
                and abs(cg['moveW'] - cg['resetW']) <= 2 and abs(cg['moveH'] - cg['resetH']) <= 1
                and cg['moveTop'] >= cg['evalTop'] + cg['evalH'], cg)
            chk('%s 선생님 카드 · 세 단추가 줄 밖으로 넘치지 않음' % tag, cg['moveInside'] is True, cg)
            chk('%s 선생님 카드 · 세 단추 글자 잘림·줄바꿈 없음' % tag, cg['nowrap'] is True, cg['rows'])
            if vw == 320:
                pg.locator('#roster .card[data-i="0"]').screenshot(
                    path=os.path.join(SHOTS, 'teacher-card0-%dx%d%s.png' % (vw, vh, '-big' if big else '')))

            # ── 2-2) 요일 도장(월~일) 7칸: 겹치지 않고 카드 안에 들어오는지
            dg = pg.evaluate(DAYSGEO)
            chk('%s 선생님 카드 · 요일 도장 7개' % tag, dg['n'] == 7, dg['n'])
            chk('%s 선생님 카드 · 도장 동그라미가 서로 겹치지 않음' % tag,
                all(o <= 0.5 for o in dg['overlaps']), dg['overlaps'])
            chk('%s 선생님 카드 · 도장 동그라미가 카드 안에 들어옴' % tag, dg['inside'] is True, dg['ringW'])
            chk('%s 선생님 카드 · 도장 동그라미가 찌그러지지 않음(정원)' % tag, dg['square'] is True,
                (dg['ringW'], dg['ringH']))
            chk('%s 선생님 카드 · 도장·요일 글자가 카드 밖으로 안 나감' % tag,
                not dg['leak'] and dg['daysOver'] <= 0, (dg['leak'], dg['daysOver']))
            if vw == 320 and not big:
                pg.locator('#roster .card[data-i="0"] .days').screenshot(
                    path=os.path.join(SHOTS, 'teacher-card0-days-%dx%d.png' % (vw, vh)))

            # ── 2-3) 옛 무날짜 과제는 첫 주(2026-12-07) 화면에서만 읽기 전용 한 줄로 보인다
            if vw == 320 and not big:
                pg.click('#prevWeek'); pg.wait_for_timeout(900)
                hwv = pg.evaluate("() => { const c = document.querySelector('#roster .card[data-i=\"0\"]');"
                                 " const h = c.querySelector('.hw'), t = c.querySelector('.hw-text');"
                                 " return {hidden: !!h.hidden, text: t ? t.textContent.trim() : ''}; }")
                chk('%s · 옛 과제는 첫 주(12/07) 화면에서 읽기 전용 글자로 보임' % tag,
                    (not hwv['hidden']) and len(hwv['text']) > 0, hwv)
                chk('%s · 그 화면에도 과제 입력칸은 없음' % tag,
                    pg.locator('.hw-input').count() == 0 and pg.locator('.hw-add').count() == 0)
                pg.click('#backToday'); pg.wait_for_timeout(900)

            # 내보내기: 토스트가 아니라 확인 창(취소·내보내기)으로 묻는다
            pg.click('#roster .card[data-i="0"] .phone-reset')
            pg.wait_for_selector('#expModal:not([hidden])', timeout=5000)
            pg.wait_for_timeout(300); font(pg, big)
            chk('%s 선생님 카드 · 「내보내기」 → 확인 창 열림' % tag, pg.locator('#expModal').is_visible())
            chk('%s 선생님 카드 · 확인 창에 취소·내보내기 두 단추' % tag,
                pg.inner_text('#expCancel') == '취소' and pg.inner_text('#expOk') == '내보내기',
                (pg.inner_text('#expCancel'), pg.inner_text('#expOk')))
            chk('%s 선생님 카드 · 확인 창에 질문·안내 문구' % tag,
                '반 명단에서 내보낼까요' in pg.inner_text('#expQ')
                and '연습 기록도 함께 지워집니다' in pg.inner_text('#expNote'), pg.inner_text('#expModal'))
            chk('%s 선생님 카드 · 단추가 「정말요?」로 바뀌지 않고 토스트도 안 뜨다' % tag,
                pg.inner_text('#roster .card[data-i="0"] .phone-reset') == '내보내기'
                and pg.locator('#toast').is_hidden(),
                (pg.inner_text('#roster .card[data-i="0"] .phone-reset'), pg.locator('#toast').is_hidden()))
            eg = pg.evaluate(EXPGEO)
            chk('%s 확인 창 · 두 단추가 창 안에 들어옴·글자 잘림 없음' % tag,
                len(eg['btns']) == 2 and all(b['inside'] and not b['cut'] for b in eg['btns']), eg['btns'])
            chk('%s 확인 창 · 스크롤 없이 한눈에 들어옴' % tag, eg['scroll'] <= 0, eg['scroll'])
            chk('%s 확인 창 · 창이 화면 안에 있음' % tag,
                eg['top'] >= -1 and eg['bottom'] <= eg['vh'] + 1, (eg['top'], eg['bottom'], eg['vh']))
            chk('%s 확인 창 · 좁은 210px 에서는 두 단추를 위아래로' % tag,
                (eg['sameRow'] is True) if vw > 260 else (eg['sameRow'] is False), eg['btns'])
            scan(pg, tag + ' 내보내기 확인 창')
            if vw == 320 and big:
                pg.locator('#expModal .esheet').screenshot(
                    path=os.path.join(SHOTS, 'teacher-export-confirm-320x640-big.png'))
            pg.click('#expCancel'); pg.wait_for_timeout(300); font(pg, big)
            chk('%s 확인 창 · [취소] 를 누르면 닫히고 기록은 그대로' % tag,
                not pg.locator('#expModal').is_visible() and kv.value('c:A:stu:0:name') == '김하늘'
                and pg.inner_text('#roster .card[data-i="0"] .phone-reset') == '내보내기',
                kv.value('c:A:stu:0:name'))
            chk('%s 선생님 카드 · 확인 창을 닫은 뒤에도 단추 이름 「내보내기」' % tag,
                pg.inner_text('#roster .card[data-i="0"] .phone-reset') == '내보내기',
                pg.inner_text('#roster .card[data-i="0"] .phone-reset'))

            # ── 3) 시범 연주 도구 줄: 단추 2개만
            tools = pg.evaluate("""() => {
                const head = document.querySelector('.demo-head').getBoundingClientRect();
                const list = Array.from(document.querySelectorAll('.demo-tools button')).filter(b => !b.hidden);
                return {n: list.length, texts: list.map(b => b.textContent.trim()),
                        ext: document.querySelectorAll('.demo-tools .demo-ext').length,
                        legacyBtn: !!document.getElementById('demoExt'),
                        out: list.map(b => { const r = b.getBoundingClientRect();
                          return {t: b.textContent.trim(), right: r.right, left: r.left,
                                  headR: head.right, headL: head.left, cut: b.scrollWidth > b.clientWidth + 1}; }),
                        headL: head.left, headR: head.right,
                        headOver: document.querySelector('.demo-tools').scrollWidth - document.querySelector('.demo-tools').clientWidth};
            }""")
            chk('%s · 도구 단추가 「영상 올리기」·「PDF/사진 올리기」 2개만' % tag,
                tools['n'] == 2 and '영상 올리기' in tools['texts'][0] and 'PDF/사진 올리기' in tools['texts'][1], tools['texts'])
            chk('%s · 바깥 「외부 링크」 단추 없음' % tag, tools['legacyBtn'] is False and tools['ext'] == 2, tools)
            chk('%s · 도구 단추가 머리줄 안에 들어오고 글자 안 잘림' % tag,
                all((not t['cut']) and t['left'] >= tools['headL'] - 1 and t['right'] <= tools['headR'] + 1 for t in tools['out'])
                and tools['headOver'] <= 0, tools)

            # ── 4) 영상 폼: 파일 + 링크가 한곳에
            pg.click('#demoVid'); pg.wait_for_timeout(400); font(pg, big)
            scan(pg, tag + ' 영상 올리기 폼')
            vf = pg.evaluate("""() => ({
                file: !!document.getElementById('demoVidFile'),
                link: !!document.getElementById('demoLinkUrl'),
                linkVal: (document.getElementById('demoLinkUrl') || {}).value,
                titleVal: (document.getElementById('demoLinkTitle') || {}).value,
                save: !!document.getElementById('demoLinkSave'),
                del: !!document.getElementById('demoLinkDel'),
                secs: Array.from(document.querySelectorAll('.demo-sec .demo-sec-label')).map(e => e.textContent)
            })""")
            chk('%s · 영상 폼에 파일 칸과 링크 칸이 함께 있음' % tag,
                vf['file'] and vf['link'] and vf['save'], vf)
            chk('%s · 영상 폼이 기존 외부 링크 값(demo:url/title)을 그대로 불러옴' % tag,
                vf['linkVal'] == YT and vf['titleVal'] == '유튜브 참고 연주 · 코드 전환', vf)
            chk('%s · 영상 폼에 「올린 영상 지우기」·「링크 지우기」 있음' % tag,
                vf['del'] and pg.locator('#demoVidReset').count() == 1, vf['del'])
            if not big:
                shot(pg, 'video-form-%dx%d.png' % (vw, vh))

            # 링크 저장(수정) — 주소를 바꿔 저장
            new_link = 'https://youtu.be/NEWLINK123'
            pg.fill('#demoLinkUrl', new_link)
            pg.fill('#demoLinkTitle', '새로 붙인 유튜브 링크')
            pg.click('#demoLinkSave'); pg.wait_for_timeout(500); font(pg, big)
            chk('%s · 링크 저장 → kv_store demo:url/title 갱신' % tag,
                kv.value('c:A:demo:url') == new_link and kv.value('c:A:demo:title') == '새로 붙인 유튜브 링크',
                (kv.value('c:A:demo:url'), kv.value('c:A:demo:title')))
            chk('%s · 링크 저장 → 화면에 「새로 붙인 유튜브 링크」 링크로 보임' % tag,
                pg.locator('.demo-ext-link').count() == 1 and '새로 붙인 유튜브 링크' in pg.inner_text('.demo-ext-link')
                and pg.get_attribute('.demo-ext-link', 'href') == new_link, pg.inner_text('.demo-ext-link'))
            scan(pg, tag + ' 링크 저장 뒤')

            # 링크 지우기(두 번 눌러 확인)
            pg.click('#demoVid'); pg.wait_for_timeout(400); font(pg, big)
            pg.click('#demoLinkDel'); pg.wait_for_timeout(200)
            chk('%s · 링크 지우기 1번 → 확인 문구' % tag, '한 번 더' in pg.inner_text('#demoLinkDel'), pg.inner_text('#demoLinkDel'))
            img = shot(pg, 'video-form-armed-%dx%d%s.png' % (vw, vh, '-big' if big else '')) if (vw == 320 and not big) else None
            pg.click('#demoLinkDel'); pg.wait_for_timeout(500); font(pg, big)
            chk('%s · 링크 지우기 2번 → demo:url/title 삭제' % tag,
                kv.value('c:A:demo:url') is None and kv.value('c:A:demo:title') is None,
                (kv.value('c:A:demo:url'), kv.value('c:A:demo:title')))
            chk('%s · 링크 지운 뒤 화면에서 사라짐' % tag, pg.locator('.demo-ext-link').count() == 0)
            # 빈 링크 저장은 지우기로 처리(옛 동작 유지)
            pg.click('#demoLinkSave'); pg.wait_for_timeout(400)
            chk('%s · 링크 비운 채 저장해도 오류 없이 지워짐' % tag,
                (pg.locator('#demoLinkErr').count() == 0 or pg.locator('#demoLinkErr').is_hidden())
                and kv.value('c:A:demo:url') is None, kv.value('c:A:demo:url'))
            chk('%s · 빈 저장 뒤 링크 칸이 비워짐' % tag,
                pg.input_value('#demoLinkUrl') == '' and pg.input_value('#demoLinkTitle') == '',
                (pg.input_value('#demoLinkUrl'), pg.input_value('#demoLinkTitle')))

            # ── 5) 자료 폼: 파일 + 자료 링크
            pg.click('#demoFileBtn'); pg.wait_for_timeout(400); font(pg, big)
            scan(pg, tag + ' 자료 올리기 폼')
            ff = pg.evaluate("""() => ({
                file: !!document.getElementById('demoFilePick'),
                linkTitle: !!document.getElementById('demoFileLinkTitle'),
                linkUrl: !!document.getElementById('demoFileLinkUrl'),
                add: !!document.getElementById('demoFileLinkAdd'),
                secs: Array.from(document.querySelectorAll('.demo-sec .demo-sec-label')).map(e => e.textContent)
            })""")
            chk('%s · 자료 폼에 파일 칸과 자료 링크 칸이 함께 있음' % tag,
                ff['file'] and ff['linkTitle'] and ff['linkUrl'] and ff['add'], ff)
            if not big:
                shot(pg, 'files-form-%dx%d.png' % (vw, vh))
            # 주소 없이 제목만 → 오류
            pg.fill('#demoFileLinkTitle', '링크만 적은 자료')
            pg.click('#demoFileLinkAdd'); pg.wait_for_timeout(250)
            chk('%s · 자료 링크에 주소가 없으면 안내' % tag,
                not pg.locator('#demoFileLinkErr').is_hidden() and 'http' in pg.inner_text('#demoFileLinkErr'),
                pg.inner_text('#demoFileLinkErr'))
            # 정상 링크 추가
            pg.fill('#demoFileLinkUrl', 'https://example.com/handout.pdf')
            pg.fill('#demoFileLinkTitle', '12월 2주 나눠 준 악보')
            pg.click('#demoFileLinkAdd'); pg.wait_for_timeout(600); font(pg, big)
            files = json.loads(kv.value('c:A:demo:files'))
            chk('%s · 자료 링크 추가 → demo:files 에 kind=link 로 저장' % tag,
                any(f.get('kind') == 'link' and f.get('name') == '12월 2주 나눠 준 악보' for f in files), files)
            chk('%s · 자료 링크가 목록에 보이고 새 탭 주소가 맞음' % tag,
                pg.locator('.df-item.link').count() == 2
                and pg.locator('.df-item.link .df-open').last.get_attribute('href') == 'https://example.com/handout.pdf',
                pg.locator('.df-item.link').count())
            scan(pg, tag + ' 자료 링크 추가 뒤')
            if not big:
                shot(pg, 'demo-files-%dx%d.png' % (vw, vh))

            # 자료 링크 삭제(두 번)
            pg.locator('.df-item.link .df-del').last.click(); pg.wait_for_timeout(200)
            chk('%s · 자료 링크 삭제 1번 → 확인 문구' % tag,
                '정말 삭제' in pg.inner_text('.df-item.link .df-del >> nth=-1'), pg.inner_text('.df-item.link .df-del >> nth=-1'))
            pg.locator('.df-item.link .df-del').last.click(); pg.wait_for_timeout(600); font(pg, big)
            files = json.loads(kv.value('c:A:demo:files'))
            chk('%s · 자료 링크 삭제 2번 → 목록에서 빠짐' % tag,
                len(pg.locator('.df-item.link').all()) == 1
                and not any(f.get('name') == '12월 2주 나눠 준 악보' for f in files), files)

            # ── 6) 과제 설명 · 시트 · 월말 · 학생 화면
            pg.click('#demoDescEdit'); pg.wait_for_timeout(350); font(pg, big)
            scan(pg, tag + ' 과제 설명 폼')
            pg.click('#demoDescCancel'); pg.wait_for_timeout(250)
            pg.click('.card .eval-btn'); pg.wait_for_timeout(350); font(pg, big)
            scan(pg, tag + ' 평가 시트')
            pg.click('#evalCancel'); pg.wait_for_timeout(200)
            pg.click('.card .move-btn'); pg.wait_for_timeout(800); font(pg, big)
            scan(pg, tag + ' 반 옮기기 시트')
            pg.click('#moveCancel'); pg.wait_for_timeout(200)
            pg.click('#weekSchedBtn'); pg.wait_for_timeout(450); font(pg, big)
            scan(pg, tag + ' 일정 시트')
            pg.click('#schedCancel'); pg.wait_for_timeout(200)

            pg.click('#tabMonth'); pg.wait_for_timeout(700); font(pg, big)
            scan(pg, tag + ' 월말 포도송이')
            if not big:
                shot(pg, 'month-%dx%d.png' % (vw, vh))
            pg.click('#tabWeek'); pg.wait_for_timeout(250)

            kv.delete('c:C:stu:0:name'); kv.delete('c:C:stu:0:phone')
            pg.click('#classBar .cls-chip[data-cls="C"]'); pg.wait_for_timeout(1800); font(pg, big)
            chk('%s · 빈 반 칩도 「0명」 두 줄로 보임' % tag,
                pg.inner_text('#classBar .cls-chip[data-cls="C"]').replace('\n', '') == 'C반0명',
                pg.inner_text('#classBar .cls-chip[data-cls="C"]'))
            scan(pg, tag + ' 빈 반(선생님)')
            pg.click('#tabMonth'); pg.wait_for_timeout(700); font(pg, big)
            scan(pg, tag + ' 빈 반 월말')
            pg.click('#tabWeek'); pg.wait_for_timeout(200)
            pg.click('#classBar .cls-chip[data-cls="A"]'); pg.wait_for_timeout(1800); font(pg, big)

            # 학생 화면
            pg.click('#changeMe'); pg.wait_for_timeout(300)
            pg.click('#lGoOpen'); pg.wait_for_selector('#lNameList .lname-tx', timeout=15000)
            pg.locator('#lNameList .lname').first.click()
            pg.fill('#lAuthPhone', '1000'); pg.click('#lAuthOk')
            pg.wait_for_timeout(1600); font(pg, big)
            scan(pg, tag + ' 학생 주간')
            chk('%s · 학생에게는 도구 단추가 안 보임' % tag,
                pg.evaluate("() => Array.from(document.querySelectorAll('.demo-tools button')).every(b => b.hidden)"))
            if not big:
                shot(pg, 'student-week-%dx%d.png' % (vw, vh))

            # ── 8) 학생: 「＋ 과제 넣기」·학생별 과제 칸 없음 · 내 카드에만 「💬 질문하기」
            chk('%s · 학생 화면에 「＋ 과제 넣기」 없음' % tag,
                pg.locator('.hw-add:visible').count() == 0, pg.locator('.hw-add:visible').count())
            chk('%s · 학생 화면에 학생별 과제 입력칸 없음' % tag,
                pg.locator('.hw-input').count() == 0, pg.locator('.hw-input').count())
            chk('%s · 내 카드에만 「💬 질문하기」' % tag,
                pg.locator('.qa-ask:visible').count() == 1
                and pg.evaluate("() => !!document.querySelector('#roster .card[data-i=\"0\"] .qa-ask')"),
                pg.locator('.qa-ask:visible').count())
            chk('%s · 친구 카드에는 질문 칸이 없음(빈 칸 없음)' % tag,
                pg.evaluate("() => Array.from(document.querySelectorAll('#roster .card')).filter(c => c.getAttribute('data-i') !== '0')"
                            ".every(c => !c.querySelector('.qa') || c.querySelector('.qa').hidden)"))
            pg.locator('.qa-ask').first.click(); pg.wait_for_timeout(400); font(pg, big)
            scan(pg, tag + ' 질문 쓰기')
            chk('%s · 질문 입력칸이 여러 줄 textarea' % tag,
                pg.evaluate("() => { const t = document.querySelector('#qaIn0'); return !!t && t.tagName === 'TEXTAREA'; }"))
            pg.fill('#qaIn0', Q); pg.wait_for_timeout(250); font(pg, big)
            scan(pg, tag + ' 질문 두 줄 입력')
            pg.click('#qaSave0'); pg.wait_for_timeout(600); font(pg, big)
            chk('%s · 질문 저장 → %s' % (tag, QK), kv.value(QK) == Q, kv.value(QK))
            chk('%s · 질문이 내 카드에 여러 줄로 보임' % tag,
                pg.evaluate("() => { const t = document.querySelector('#roster .card[data-i=\"0\"] .qa-text'); return !!t && t.textContent === %r"
                            " && t.scrollWidth <= t.clientWidth + 1; }" % Q),
                pg.evaluate("() => (document.querySelector('#roster .card[data-i=\"0\"] .qa-text') || {}).textContent"))
            scan(pg, tag + ' 질문 있는 학생 카드')
            if not big:
                shot(pg, 'student-question-%dx%d.png' % (vw, vh))
            # 고치기
            pg.click('#qaEdit0'); pg.wait_for_timeout(350); font(pg, big)
            scan(pg, tag + ' 질문 고치기')
            chk('%s · 질문 고치기 칸에 지금 질문' % tag, pg.input_value('#qaIn0') == Q)
            pg.fill('#qaIn0', Q + ' (조금 더)')
            pg.click('#qaSave0'); pg.wait_for_timeout(500)
            chk('%s · 질문 고치기 저장' % tag, kv.value(QK) == Q + ' (조금 더)', kv.value(QK))
            pg.click('#qaEdit0'); pg.wait_for_timeout(300)
            pg.fill('#qaIn0', Q); pg.click('#qaSave0'); pg.wait_for_timeout(500)
            chk('%s · 질문 되돌리기' % tag, kv.value(QK) == Q)

            # ── 9) 선생님: 학생 질문을 읽고 「✎ 답변하기」
            pg.click('#changeMe'); pg.wait_for_timeout(400)
            open_teacher(pg); font(pg, big)
            scan(pg, tag + ' 선생님·질문 읽기')
            chk('%s · 선생님 카드에 학생 질문이 보임' % tag,
                pg.evaluate("() => { const t = document.querySelector('#roster .card[data-i=\"0\"] .qa-text'); return !!t && t.textContent === %r; }" % Q),
                pg.evaluate("() => (document.querySelector('#roster .card[data-i=\"0\"] .qa-text') || {}).textContent"))
            chk('%s · 선생님에게 「✎ 답변하기」 단추' % tag,
                pg.locator('#qaAnsAdd0').count() == 1 and pg.inner_text('#qaAnsAdd0') == '✎ 답변하기')
            pg.click('#qaAnsAdd0'); pg.wait_for_timeout(400); font(pg, big)
            scan(pg, tag + ' 답변 쓰기')
            pg.fill('#qaAnsIn0', A); pg.wait_for_timeout(200); font(pg, big)
            scan(pg, tag + ' 답변 두 줄 입력')
            pg.click('#qaAnsSave0'); pg.wait_for_timeout(600); font(pg, big)
            chk('%s · 답변 저장 → %s' % (tag, AK), kv.value(AK) == A, kv.value(AK))
            chk('%s · 선생님 카드에 답변 표시' % tag,
                pg.evaluate("() => { const b = document.querySelector('#roster .card[data-i=\"0\"] .qa-ans .qa-text'); return !!b && b.textContent === %r; }" % A))
            scan(pg, tag + ' 답변 있는 카드')
            if not big:
                shot(pg, 'teacher-answer-%dx%d.png' % (vw, vh))
            # 답변 고치기 → 되돌리기
            pg.click('#qaAnsEdit0'); pg.wait_for_timeout(350)
            chk('%s · 답변 고치기 칸에 지금 답변' % tag, pg.input_value('#qaAnsIn0') == A)
            pg.fill('#qaAnsIn0', A + ' 화이팅!')
            pg.click('#qaAnsSave0'); pg.wait_for_timeout(500)
            chk('%s · 답변 고치기 저장' % tag, kv.value(AK) == A + ' 화이팅!', kv.value(AK))
            pg.click('#qaAnsEdit0'); pg.wait_for_timeout(300)
            pg.fill('#qaAnsIn0', A); pg.click('#qaAnsSave0'); pg.wait_for_timeout(500)

            # ── 10) 학생으로 돌아와 답변 확인 → 질문 지우기(답변도 함께)
            pg.click('#changeMe'); pg.wait_for_timeout(350)
            pg.click('#lGoOpen'); pg.wait_for_selector('#lNameList .lname-tx', timeout=15000)
            pg.locator('#lNameList .lname').first.click()
            pg.fill('#lAuthPhone', '1000'); pg.click('#lAuthOk')
            pg.wait_for_timeout(1600); font(pg, big)
            chk('%s · 학생에게도 선생님 답변이 보임' % tag,
                pg.evaluate("() => { const b = document.querySelector('#roster .card[data-i=\"0\"] .qa-ans .qa-text'); return !!b && b.textContent === %r; }" % A),
                pg.evaluate("() => (document.querySelector('#roster .card[data-i=\"0\"] .qa-ans .qa-text') || {}).textContent"))
            scan(pg, tag + ' 학생·답변 확인')
            if not big:
                shot(pg, 'student-answer-%dx%d.png' % (vw, vh))
            pg.click('#qaDel0'); pg.wait_for_timeout(250); font(pg, big)
            chk('%s · 질문 지우기 1번 → 확인 문구' % tag, pg.inner_text('#qaDel0') == '정말 지울까요?', pg.inner_text('#qaDel0'))
            scan(pg, tag + ' 질문 지우기 확인')
            pg.click('#qaDel0'); pg.wait_for_timeout(600); font(pg, big)
            chk('%s · 질문 지우기 → q·a 모두 삭제' % tag,
                kv.value(QK) is None and kv.value(AK) is None,
                (kv.value(QK), kv.value(AK)))
            chk('%s · 질문 지운 뒤 「💬 질문하기」 다시 보임' % tag,
                pg.locator('.qa-ask:visible').count() == 1)
            chk('%s · 질문 지운 뒤 빈 칸 남지 않음' % tag,
                pg.evaluate("() => { const c = document.querySelector('#roster .card[data-i=\"0\"] .qa');"
                            " return !!c && !c.hidden && c.textContent.trim() === '💬 질문하기'; }"),
                pg.evaluate("() => (document.querySelector('#roster .card[data-i=\"0\"] .qa') || {}).textContent"))

            chk('%s · JS 류 없음' % tag, not errs, errs[:3])
            ctx.close()

    # ── 7) 링크 값이 아예 없던 반: 링크 칸이 비어 있고 저장하면 새로 생긴다
    kv = MockKV(seed(with_link=False))
    ctx = br.new_context(viewport={'width': 320, 'height': 640}, device_scale_factor=2,
                         locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); kv.install(pg)
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(400)
    open_teacher(pg)
    pg.click('#demoVid'); pg.wait_for_timeout(400)
    chk('링크 없던 반 · 링크 칸이 비어 있음', pg.input_value('#demoLinkUrl') == '', pg.input_value('#demoLinkUrl'))
    chk('링크 없던 반 · 「링크 지우기」는 숨김', pg.locator('#demoLinkDel').is_hidden())
    pg.fill('#demoLinkUrl', 'youtu.be/abc12345')
    pg.fill('#demoLinkTitle', '첫 유튜브 링크')
    pg.click('#demoLinkSave'); pg.wait_for_timeout(600)
    chk('링크 없던 반 · 주소만 넣어도 https:// 붙여 저장',
        kv.value('c:A:demo:url') == 'https://youtu.be/abc12345', kv.value('c:A:demo:url'))
    chk('링크 없던 반 · 저장 뒤 화면에 링크 표시', pg.locator('.demo-ext-link').count() == 1)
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
