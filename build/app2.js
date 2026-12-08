
/* ═══════════════ 주(週) 상태 ═══════════════ */
var baseMonday = mondayOf(new Date());
var weekOffset = parseInt(sess.get('week:offset') || '0', 10);
if (isNaN(weekOffset) || Math.abs(weekOffset) > 260) weekOffset = 0;
var weekDates = [], weekKeys = [];
var todayKey = dkey(new Date());

function buildWeek(){
  var start = addDays(baseMonday, weekOffset * 7);
  weekDates = []; weekKeys = [];
  for (var i = 0; i < 7; i++){
    var d = addDays(start, i);
    weekDates.push(d);
    weekKeys.push(dkey(d));
  }
}
buildWeek();

function relText(){
  if (weekOffset === 0) return '이번 주';
  if (weekOffset === -1) return '지난주';
  if (weekOffset === 1) return '다음 주';
  return weekOffset < 0 ? (-weekOffset) + '주 전' : weekOffset + '주 후';
}
function weekCntOf(i){
  var sum = 0;
  for (var j = 0; j < 7; j++) sum += cntOf(i, weekKeys[j]);
  return sum;
}
function countFor(i){
  var n = 0;
  for (var j = 0; j < 7; j++) if (tickOf(i, weekKeys[j])) n++;
  return n;
}

/* ═══════════════ 보이는 학생 ═══════════════ */
function visibleIdx(){
  var a = [], i;
  var me = myIndex();
  if (isTeacher()){
    for (i = 0; i < PER; i++) if (isReg(i)) a.push(i);
  } else {
    if (me >= 0) a.push(me);
    for (i = 0; i < PER; i++) if (i !== me && isReg(i)) a.push(i);
  }
  return a;
}
function emptyIdx(){
  var a = [], i;
  for (i = 0; i < PER; i++) if (!isReg(i)) a.push(i);
  return a;
}

/* ═══════════════ 카드 만들기 ═══════════════ */
var cards = [];
var rosterEl = $('roster');
var emptyArea = $('emptyArea');
var rosterSig = '';

function buildCard(i){
  var card = el('article', 'card');
  card.setAttribute('data-i', i);

  /* 위 줄 */
  var top = el('div', 'ctop');
  var num = el('span', 'num', String(i + 1));
  var metag = el('span', 'metag', '나');
  metag.hidden = true;
  /* 이름도 여러 줄로 늘어나는 입력칸(textarea) — 좁은 세로 화면에서 긴 이름이 잘리지 않게 */
  var name = document.createElement('textarea');
  name.className = 'name';
  name.rows = 1;
  name.maxLength = 40;
  name.autocomplete = 'off';
  name.spellcheck = false;
  name.setAttribute('aria-label', '학생 ' + (i + 1) + ' 이름');
  var count = el('span', 'count');
  var countB = document.createElement('b');
  var countI = el('i', '', '/7');
  countI.style.fontStyle = 'normal';
  var countMin = el('span', 'count-min', '');
  count.appendChild(countB); count.appendChild(countI); count.appendChild(countMin);
  top.appendChild(num); top.appendChild(metag); top.appendChild(name);
  top.appendChild(count);

  /* 선생님 줄 */
  var trow = el('div', 'trow');
  trow.hidden = true;
  var evalBtn = document.createElement('button');
  evalBtn.type = 'button';
  evalBtn.className = 'eval-btn';
  evalBtn.textContent = '평가 도장 찍기';
  evalBtn.addEventListener('click', function(){ openEval(i); });
  var moveBtn = document.createElement('button');
  moveBtn.type = 'button';
  moveBtn.className = 'move-btn';
  moveBtn.textContent = '반 옮기기';
  moveBtn.addEventListener('click', function(){ openMove(i); });
  var phoneRow = el('span', 'phone-row');
  var phoneTx = el('b', '', '');
  var resetBtn = document.createElement('button');
  resetBtn.type = 'button';
  resetBtn.className = 'phone-reset';
  resetBtn.textContent = '퇴학(내보내기)';
  resetBtn.addEventListener('click', function(){ resetRegistration(i); });
  phoneRow.appendChild(phoneTx);
  phoneRow.appendChild(resetBtn);
  trow.appendChild(evalBtn);
  trow.appendChild(moveBtn);
  trow.appendChild(phoneRow);

  /* 과제 — 비어 있으면 그 줄은 그리지 않는다(적은 사람만 보임) */
  var hw = el('div', 'hw');
  var hwLabel = el('span', 'hw-label', '과제');
  /* 여러 줄로 늘어나는 입력칸(textarea) — 긴 과제도 잘리지 않고 다 보인다 */
  var hwInput = document.createElement('textarea');
  hwInput.className = 'hw-input';
  hwInput.rows = 1;
  hwInput.maxLength = 40;
  hwInput.autocomplete = 'off';
  hwInput.spellcheck = false;
  hwInput.setAttribute('aria-label', '학생 ' + (i + 1) + ' 이번 주 과제');
  var hwText = el('span', 'hw-text', '');
  hw.appendChild(hwLabel); hw.appendChild(hwInput); hw.appendChild(hwText);
  var hwAdd = document.createElement('button');
  hwAdd.type = 'button';
  hwAdd.className = 'hw-add';
  hwAdd.textContent = '＋ 과제 넣기';
  hwAdd.setAttribute('aria-label', '학생 ' + (i + 1) + ' 이번 주 과제 넣기');
  hwAdd.addEventListener('click', function(){
    if (!isTeacher()) return;
    hw.hidden = false;
    hwAdd.hidden = true;
    hwInput.value = '';
    fitGrow(hwInput);
    try { hwInput.focus(); } catch(e){}
  });

  /* 요일 도장 */
  var days = el('div', 'days');
  days.setAttribute('role', 'group');
  days.setAttribute('aria-label', '요일별 도장');
  var dayEls = [];
  for (var j = 0; j < 7; j++){
    (function(j){
      var day = el('div', 'day');
      if (j === 0) day.classList.add('classday');
      var dow = el('span', 'dow', DAYS_NAME[j]);
      var dnum = el('span', 'dnum', '');
      var btn = document.createElement('button');
      btn.className = 'stampbtn';
      btn.type = 'button';
      btn.appendChild(el('span', 'ring'));
      btn.addEventListener('click', function(){ toggleTick(i, j); });
      var dmin = el('span', 'dmin', '');
      day.appendChild(dow); day.appendChild(dnum); day.appendChild(btn); day.appendChild(dmin);
      days.appendChild(day);
      dayEls.push({ root: day, dow: dow, dnum: dnum, btn: btn, dmin: dmin });
    })(j);
  }

  /* 녹음 */
  var rec = el('div', 'rec');
  var empty = el('div', 'rec-line');
  var recBtn = document.createElement('button');
  recBtn.type = 'button';
  recBtn.className = 'rec-btn';
  recBtn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5a2.75 2.75 0 0 1 2.75 2.75v5.5a2.75 2.75 0 0 1-5.5 0v-5.5A2.75 2.75 0 0 1 12 3.5Z"/><path d="M5.8 11.2a6.2 6.2 0 0 0 12.4 0M12 17.4V21M9 21h6"/></svg><span>녹음</span>';
  recBtn.addEventListener('click', function(){ toggleRecord(i); });
  var emptyNote = el('span', 'rec-note', '아직 녹음이 없어요 · 40초 안쪽 권장');
  empty.appendChild(recBtn); empty.appendChild(emptyNote);

  var has = el('div', 'has');
  has.hidden = true;
  var playerRow = el('div', 'rec-line');
  var playBtn = document.createElement('button');
  playBtn.type = 'button';
  playBtn.className = 'play';
  playBtn.setAttribute('aria-label', '녹음 재생');
  playBtn.innerHTML = '<svg class="ico-play" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.2v13.6L19 12z"/></svg>' +
                      '<svg class="ico-pause" viewBox="0 0 24 24" aria-hidden="true" style="display:none"><path d="M7 5h3.4v14H7zM13.6 5H17v14h-3.4z"/></svg>';
  playBtn.addEventListener('click', function(){ togglePlay(i); });
  var track = el('div', 'ptrack');
  var fill = el('div', 'pfill');
  track.appendChild(fill);
  var dur = el('span', 'dur', '0:00');
  playerRow.appendChild(playBtn); playerRow.appendChild(track); playerRow.appendChild(dur);

  var meta = el('div', 'rec-meta');
  var when = el('span', 'when', '');
  var size = el('span', 'size', '');
  meta.appendChild(when); meta.appendChild(size);

  var actions = el('div', 'rec-actions');
  var again = el('button', 'chip', '다시 녹음');
  again.type = 'button';
  again.addEventListener('click', function(){ toggleRecord(i); });
  var delBtn = el('button', 'chip', '지우기');
  delBtn.type = 'button';
  var delArmed = false, delTimer = null;
  delBtn.addEventListener('click', function(){
    if (!delArmed){
      delArmed = true;
      delBtn.classList.add('warn');
      delBtn.textContent = '한 번 더 누르면 지워요';
      clearTimeout(delTimer);
      delTimer = setTimeout(function(){
        delArmed = false;
        delBtn.classList.remove('warn');
        delBtn.textContent = '지우기';
      }, 4000);
      return;
    }
    clearTimeout(delTimer);
    delArmed = false;
    delBtn.classList.remove('warn');
    delBtn.textContent = '지우기';
    deleteAudio(i);
  });
  actions.appendChild(again); actions.appendChild(delBtn);
  has.appendChild(playerRow); has.appendChild(meta); has.appendChild(actions);

  var msg = el('p', 'msg', '');
  msg.hidden = true;
  msg.setAttribute('aria-live', 'polite');

  rec.appendChild(empty); rec.appendChild(has); rec.appendChild(msg);

  /* 선생님 평가 도장 */
  var mark = document.createElement('button');
  mark.type = 'button';
  mark.className = 'mark';
  mark.hidden = true;
  mark.addEventListener('click', function(){
    if (!isTeacher()) return;
    openEval(i);
  });

  var memo = el('div', 'memo');
  memo.hidden = true;
  var memoTx = el('span', 'tx', '');
  memo.appendChild(el('span', 'pen', '✎')); memo.appendChild(memoTx);

  /* 질문(학생) · 답변(선생님) — 내용이 없으면 칸 자체를 그리지 않는다 */
  var qa = el('div', 'qa');
  qa.hidden = true;

  card.appendChild(top);
  card.appendChild(trow);
  card.appendChild(hw);
  card.appendChild(hwAdd);
  card.appendChild(qa);
  card.appendChild(days);
  card.appendChild(rec);
  card.appendChild(memo);
  card.appendChild(mark);

  cards[i] = {
    root: card, name: name, hw: hwInput, hwRow: hw, hwText: hwText, hwAdd: hwAdd,
    qa: qa, qaSig: '',
    countB: countB, count: count,
    countMin: countMin, metag: metag, days: dayEls,
    empty: empty, has: has, rec: rec, play: playBtn, fill: fill, dur: dur,
    when: when, size: size, msg: msg, durTotal: 0, msgTimer: null,
    mark: mark, markId: '',
    memo: memo, memoTx: memoTx,
    trow: trow, evalBtn: evalBtn, moveBtn: moveBtn, phoneRow: phoneRow, phoneTx: phoneTx, resetBtn: resetBtn,
    recBtn: recBtn, recNote: emptyNote, again: again, delBtn: delBtn, audioSrc: ''
  };

  name.addEventListener('input', function(){
    if (!canEdit(i)) return;
    fitGrow(name);
    scheduleSave(nameKey(i), name.value);
    paintWho();
  });
  /* 한 줄 이름 칸이라 Enter 는 저장(포커스 내보내기)로 쓴다 */
  name.addEventListener('keydown', function(e){
    if (e.key === 'Enter'){ e.preventDefault(); name.blur(); }
  });
  name.addEventListener('blur', function(){
    if (!canEdit(i)) return;
    var v = name.value.trim();
    name.value = v;
    fitGrow(name);
    flushSave(nameKey(i), v);
    paintWho();
  });
  hwInput.addEventListener('input', function(){
    if (!isTeacher()) return;
    fitGrow(hwInput);
    scheduleSave(hwKey(i), hwInput.value);
  });
  /* 한 줄짜리 과제 칸이라 Enter 는 저장(포커스 내보내기)로 쓴다 */
  hwInput.addEventListener('keydown', function(e){
    if (e.key === 'Enter'){ e.preventDefault(); hwInput.blur(); }
  });
  hwInput.addEventListener('blur', function(){
    if (!isTeacher()) return;
    var v = hwInput.value.trim();
    hwInput.value = v;
    flushSave(hwKey(i), v);
    paintCard(i);
  });
}

/* ═══════════════ 질문(학생) · 답변(선생님) ═══════════════
   c:{반}:stu:{i}:q  학생이 남긴 질문
   c:{반}:stu:{i}:a  선생님 답변
   학생은 자기 카드에서만 질문을 쓰고 고치고 지울 수 있고, 남의 카드에는 보이지 않는다.
   선생님은 질문을 읽고 답변을 달거나 지울 수 있다. 어느 쪽도 없으면 칸을 그리지 않는다. */
var QA_MAX = 200;
var qaEditQ = {};    /* i -> true  (질문 쓰는 중) */
var qaEditA = {};    /* i -> true  (답변 쓰는 중) */
var qaArmed = {};    /* i -> 'q' | 'a' 두 번 눌러 지우기 */

function qOf(i){ var v = store.get(qKey(i)); return v === null ? '' : String(v).trim(); }
function ansOf(i){ var v = store.get(ansKey(i)); return v === null ? '' : String(v).trim(); }

function qaBtn(text, cls, id, onClick){
  var b = el('button', 'tbtn' + (cls ? ' ' + cls : ''), text);
  b.type = 'button';
  if (id) b.id = id;
  b.addEventListener('click', onClick);
  return b;
}

function qaBox(i){
  var ta = document.createElement('textarea');
  ta.className = 'qa-in';
  ta.rows = 1;
  ta.maxLength = QA_MAX;
  ta.autocomplete = 'off';
  ta.spellcheck = false;
  ta.id = 'qaIn' + i;
  return ta;
}

function paintQA(i, force){
  var c = cards[i];
  if (!c || !c.qa) return;
  var q = qOf(i), a = ansOf(i);
  var mine = (myIndex() === i);
  var teach = isTeacher();
  var edQ = !!qaEditQ[i], edA = !!qaEditA[i];
  var sig = [q, a, mine, teach, edQ, edA, qaArmed[i] || ''].join('\u0001');
  if (!force && c.qaSig === sig) return;
  /* 쓰는 중이면 다시 그리지 않는다(동기화가 겹쳐도 쓴 글이 날아가지 않게) */
  if (!force && (edQ || edA) && c.qa.querySelector('.qa-in')) return;
  c.qaSig = sig;

  var box = c.qa;
  box.textContent = '';
  var empty = (!q && !a && !edQ && !edA);
  /* 남의 카드이거나, 내 카드가 아닌데 아무 내용도 없으면 빈 칸을 만들지 않는다 */
  if (!mine && (!teach || empty)){ box.hidden = true; return; }
  box.hidden = false;

  /* ── 질문이 아직 없을 때: 내 카드에만 작은 「질문하기」 ── */
  if (!q && !edQ){
    if (mine && !teach){
      var ask = el('button', 'qa-ask', '💬 질문하기');
      ask.type = 'button';
      ask.id = 'qaAsk' + i;
      ask.setAttribute('aria-label', '선생님께 질문하기');
      ask.addEventListener('click', function(){
        qaEditQ[i] = true;
        paintQA(i, true);
      });
      box.appendChild(ask);
      return;
    }
    box.hidden = true;
    return;
  }

  /* ── 질문 ── */
  if (!edQ){
    box.appendChild(el('p', 'qa-label', (mine && !teach) ? '💬 내 질문' : '💬 학생 질문'));
    box.appendChild(el('p', 'qa-text', q));
    if (mine && !teach){
      var qt = el('div', 'qa-tools');
      var qe = el('button', 'qa-mini', '✎ 질문 고치기');
      qe.type = 'button';
      qe.id = 'qaEdit' + i;
      qe.addEventListener('click', function(){ qaEditQ[i] = true; paintQA(i, true); });
      var qd = el('button', 'qa-mini' + (qaArmed[i] === 'q' ? ' armed' : ''), qaArmed[i] === 'q' ? '정말 지울까요?' : '질문 지우기');
      qd.type = 'button';
      qd.id = 'qaDel' + i;
      qd.addEventListener('click', function(){
        if (qaArmed[i] !== 'q'){
          qaArmed[i] = 'q';
          paintQA(i, true);
          setTimeout(function(){ if (qaArmed[i] === 'q'){ qaArmed[i] = ''; paintQA(i, true); } }, 4000);
          return;
        }
        qaArmed[i] = '';
        store.del(qKey(i));
        store.del(ansKey(i));      /* 질문을 지우면 답변도 함께 지운다 */
        qaEditQ[i] = false;
        qaEditA[i] = false;
        paintQA(i, true);
        toast('질문을 지웠어요.', 2400);
      });
      qt.appendChild(qe); qt.appendChild(qd);
      box.appendChild(qt);
    }
  } else {
    box.appendChild(el('p', 'qa-label', '💬 내 질문'));
    var ta = qaBox(i);
    ta.value = q;
    ta.placeholder = '예: 코드 전환이 잘 안 돼요. 어떻게 연습하면 좋을까요?';
    ta.setAttribute('aria-label', '선생님께 남길 질문');
    box.appendChild(ta);
    var cnt = el('p', 'qa-cnt', q.length + '/' + QA_MAX);
    box.appendChild(cnt);
    ta.addEventListener('input', function(){
      if (ta.value.length > QA_MAX) ta.value = ta.value.slice(0, QA_MAX);
      cnt.textContent = ta.value.length + '/' + QA_MAX;
      fitGrow(ta);
    });
    fitGrow(ta);
    var btns = el('div', 'qa-btns');
    var ok = qaBtn('질문 보내기', 'primary', 'qaSave' + i, function(){
      var v = String(ta.value || '').replace(/\s+$/, '');
      v = v.slice(0, QA_MAX);
      if (v) store.set(qKey(i), v); else store.del(qKey(i));
      qaEditQ[i] = false;
      paintQA(i, true);
      toast(v ? '질문을 남겼어요. 선생님이 보시면 답을 달아 주십니다.' : '질문을 비웠어요.', 3200);
    });
    var cancel = qaBtn('닫기', '', 'qaCancel' + i, function(){ qaEditQ[i] = false; paintQA(i, true); });
    btns.appendChild(ok); btns.appendChild(cancel);
    box.appendChild(btns);
    var hint = el('p', 'qa-hint', '여기에 적은 질문은 선생님과 나만 봅니다.');
    box.appendChild(hint);
    setTimeout(function(){ try { if (document.activeElement !== ta) ta.focus({ preventScroll: true }); } catch(e){} }, 40);
  }

  /* ── 답변 ── */
  if (edA){
    box.appendChild(el('p', 'qa-label ans', '선생님 답변 쓰기'));
    var aa = qaBox(i);
    aa.value = a;
    aa.id = 'qaAnsIn' + i;
    aa.placeholder = '예: 코드는 한 번에 한 마디씩, 천천히 바꿔 보세요.';
    aa.setAttribute('aria-label', '학생 질문에 답변');
    box.appendChild(aa);
    var acnt = el('p', 'qa-cnt', a.length + '/' + QA_MAX);
    box.appendChild(acnt);
    aa.addEventListener('input', function(){
      if (aa.value.length > QA_MAX) aa.value = aa.value.slice(0, QA_MAX);
      acnt.textContent = aa.value.length + '/' + QA_MAX;
      fitGrow(aa);
    });
    fitGrow(aa);
    var abtns = el('div', 'qa-btns');
    var aok = qaBtn('답변 저장', 'primary', 'qaAnsSave' + i, function(){
      var v = String(aa.value || '').replace(/\s+$/, '').slice(0, QA_MAX);
      if (v) store.set(ansKey(i), v); else store.del(ansKey(i));
      qaEditA[i] = false;
      paintQA(i, true);
      toast(v ? '답변을 남겼어요.' : '답변을 비웠어요.', 2600);
    });
    var acancel = qaBtn('닫기', '', 'qaAnsCancel' + i, function(){ qaEditA[i] = false; paintQA(i, true); });
    abtns.appendChild(aok); abtns.appendChild(acancel);
    box.appendChild(abtns);
    setTimeout(function(){ try { if (document.activeElement !== aa) aa.focus({ preventScroll: true }); } catch(e){} }, 40);
    return;
  }

  if (a){
    var ab = el('div', 'qa-ans');
    ab.appendChild(el('p', 'qa-label ans', '선생님 답변'));
    ab.appendChild(el('p', 'qa-text', a));
    if (teach){
      var at = el('div', 'qa-tools');
      var ae = el('button', 'qa-mini', '✎ 답변 고치기');
      ae.type = 'button';
      ae.id = 'qaAnsEdit' + i;
      ae.addEventListener('click', function(){ qaEditA[i] = true; paintQA(i, true); });
      var ad = el('button', 'qa-mini' + (qaArmed[i] === 'a' ? ' armed' : ''), qaArmed[i] === 'a' ? '정말 지울까요?' : '답변 지우기');
      ad.type = 'button';
      ad.id = 'qaAnsDel' + i;
      ad.addEventListener('click', function(){
        if (qaArmed[i] !== 'a'){
          qaArmed[i] = 'a';
          paintQA(i, true);
          setTimeout(function(){ if (qaArmed[i] === 'a'){ qaArmed[i] = ''; paintQA(i, true); } }, 4000);
          return;
        }
        qaArmed[i] = '';
        store.del(ansKey(i));
        paintQA(i, true);
        toast('답변을 지웠어요.', 2400);
      });
      at.appendChild(ae); at.appendChild(ad);
      ab.appendChild(at);
    }
    box.appendChild(ab);
  } else if (teach){
    var addA = el('button', 'qa-mini ans-add', '✎ 답변하기');
    addA.type = 'button';
    addA.id = 'qaAnsAdd' + i;
    addA.addEventListener('click', function(){ qaEditA[i] = true; paintQA(i, true); });
    box.appendChild(addA);
  }
}

function buildAllCards(){
  cards = [];
  for (var i = 0; i < PER; i++) buildCard(i);
  rosterSig = '';
}

/* 보이는 학생만 배치 (학생은 내 카드 + 등록된 친구, 선생님은 등록 + 빈 자리 접기) */
function layoutRoster(){
  var vis = visibleIdx();
  var sig = cls + '|' + (isTeacher() ? 'T' : 'S') + '|' + vis.join(',');
  if (sig === rosterSig) return false;
  rosterSig = sig;
  rosterEl.textContent = '';
  emptyArea.textContent = '';

  for (var i = 0; i < PER; i++){
    if (cards[i] && cards[i].root.parentNode) cards[i].root.parentNode.removeChild(cards[i].root);
  }
  vis.forEach(function(i){ rosterEl.appendChild(cards[i].root); });

  var empt = emptyIdx();
  if (isTeacher() && empt.length){
    var fold = document.createElement('details');
    fold.className = 'empty-fold';
    var sum = document.createElement('summary');
    sum.textContent = '미등록 빈 자리 ' + empt.length + '개';
    fold.appendChild(sum);
    empt.forEach(function(i){ fold.appendChild(cards[i].root); });
    emptyArea.appendChild(fold);
  }
  return true;
}

/* ═══════════════ 칠하기 ═══════════════ */
function paintCard(i){
  var c = cards[i];
  if (!c) return;
  var editable = canEdit(i);
  var me = myIndex();
  var cardIsMe = (me === i);
  c.root.classList.toggle('me', cardIsMe);
  c.root.classList.toggle('ro', !editable);
  c.metag.hidden = !cardIsMe;

  var nm = nameOf(i);
  if (document.activeElement !== c.name && c.name.value !== nm){ c.name.value = nm; fitGrow(c.name); }
  /* 글꼴이 커졌거나 칸이 좁아져 두 줄이 필요한 이름은 높이를 다시 맞춘다 */
  else if (c.name.scrollHeight > c.name.clientHeight + 1) fitGrow(c.name);
  c.name.readOnly = !editable;

  /* 과제는 선생님만 적는다 — 학생에게는 읽기만(적힌 과제가 있을 때만 줄이 보인다) */
  var hwEditable = isTeacher();
  var hw = hwOf(i);
  var hwEmpty = !hw;
  var hwEditing = (document.activeElement === c.hw);
  c.hwRow.hidden = hwEmpty && !hwEditing;
  c.hw.hidden = !hwEditable;
  c.hwText.hidden = hwEditable || hwEmpty;
  c.hwAdd.hidden = !hwEditable || !hwEmpty || hwEditing;
  if (!hwEditing && c.hw.value !== hw) c.hw.value = hw;
  if (c.hwText.textContent !== hw) c.hwText.textContent = hw;
  c.hw.readOnly = !hwEditable;
  if (hwEditable && !hwEmpty) fitGrow(c.hw);
  try { paintQA(i); } catch(e){}

  var n = 0, wcnt = 0;
  for (var j = 0; j < 7; j++){
    var d = weekDates[j], key = weekKeys[j];
    var on = tickOf(i, key);
    var m = cntOf(i, key);
    var isToday = (key === todayKey);
    var isFuture = (key > todayKey);
    var day = c.days[j];
    day.root.classList.toggle('today', isToday);
    day.root.classList.toggle('future', isFuture);
    day.dnum.textContent = String(d.getDate());
    day.btn.classList.toggle('on', on);
    day.btn.disabled = !editable;
    day.btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    day.btn.setAttribute('aria-label',
      (d.getMonth()+1) + '월 ' + d.getDate() + '일 ' + DAYS_NAME[j] + '요일 도장' + (on ? ', 찍힘' : '') +
      (m > 0 ? ', ' + m + '번 연습' : ''));
    if (on) n++;
    wcnt += m;
    day.dmin.textContent = m > 0 ? m + '번' : '';
  }
  c.countB.textContent = String(n);
  c.count.classList.toggle('full', n === 7);
  c.countMin.textContent = wcnt > 0 ? ' · ' + wcnt + '번' : '';

  /* 선생님 줄 */
  c.trow.hidden = !isTeacher();
  if (isTeacher()){
    var ph = phoneOf(i);
    c.phoneTx.textContent = ph ? maskPhone(ph) : '미등록';
    c.resetBtn.hidden = !ph;
    c.moveBtn.hidden = !ph;
    var b = badgeById(store.get(evalBadgeKey(i, weekKeys[0])) || '');
    c.evalBtn.textContent = b ? '도장 바꾸기' : '평가 도장 찍기';
    c.evalBtn.classList.toggle('set', !!b);
  }

  c.recBtn.disabled = !editable;
  c.recBtn.hidden = !editable;
  c.recNote.hidden = !editable;
  c.again.hidden = !editable;
  c.delBtn.hidden = !editable;

  paintAudio(i);
  paintEval(i);
}

function paintAll(){
  for (var i = 0; i < PER; i++){
    if (!cards[i]) continue;
    try { paintCard(i); } catch(e){}
  }
  try { updateLedger(); } catch(e){}
  try { paintPractice(); } catch(e){}
  try { paintClassBar(); } catch(e){}    /* 반 칩 둘째 줄 인원수도 명단과 함께 맞춘다 */
}

function paintWeekHeader(){
  var a = weekDates[0], b = weekDates[6];
  $('weekBadge').textContent = relText();
  $('weekRange').textContent = (a.getMonth()+1) + '월 ' + a.getDate() + '일 ~ ' + (b.getMonth()+1) + '월 ' + b.getDate() + '일';
  var yr = a.getFullYear() === b.getFullYear()
    ? a.getFullYear() + '년'
    : a.getFullYear() + '–' + b.getFullYear() + '년';
  $('weekSub').textContent = yr + ' · ' + clsName() + ' · ' + schedLine();
  if ($('weekSchedBtn')) $('weekSchedBtn').hidden = !isTeacher();
  $('backToday').hidden = weekOffset === 0;
  $('ledgerLabel').textContent = weekOffset === 0 ? '이번 주 도장' : '이 주 도장';
  $('totalMinLabel').textContent = weekOffset === 0 ? '이번 주 전체 연습' : '이 주 전체 연습';
}

function updateLedger(){
  var vis = visibleIdx();
  var total = 0, full = 0, recs = 0, reps = 0;
  for (var vi = 0; vi < vis.length; vi++){
    var i = vis[vi];
    var n = countFor(i);
    total += n;
    if (n === 7) full++;
    reps += weekCntOf(i);
    if (recMeta(i)) recs++;
  }
  $('totalStamps').textContent = String(total);
  $('totalMax').textContent = '/' + (vis.length * 7);
  $('totalCount').textContent = String(reps);
  $('fullCount').textContent = String(full);
  $('fullOf').textContent = (vis.length || 0) + '명 중 · 7일 모두';
  $('audioStat').textContent = recs ? ('녹음 ' + recs + '건') : '녹음 없음';
}

function paintWho(){
  var me = myIndex();
  var who = $('whoName'), btn = $('changeMe');
  if (isTeacher()){
    who.textContent = '선생님 모드 · ' + clsName() + ' 전체 학생 관리';
    btn.hidden = false;
    btn.textContent = '역할 바꾸기';
    return;
  }
  if (me < 0){
    who.textContent = '이름을 골라 주세요';
    btn.hidden = true;
    return;
  }
  who.textContent = liveName(me) + ' 님 · ' + clsName();
  btn.hidden = false;
  btn.textContent = '이름 바꾸기';
}

/* ═══════════════ 저장 도우미 ═══════════════ */
var saveTimers = {};
function scheduleSave(k, v){
  clearTimeout(saveTimers[k]);
  saveTimers[k] = setTimeout(function(){ flushSave(k, v); }, 350);
}
function flushSave(k, v){
  clearTimeout(saveTimers[k]);
  delete saveTimers[k];
  store.set(k, v);
}
function toast(text, ms){
  var t = $('toast');
  t.textContent = text;
  t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(function(){ t.hidden = true; }, ms || 6000);
}
function flashMsg(i, text, ok){
  var c = cards[i];
  if (!c) return;
  c.msg.textContent = text;
  c.msg.hidden = false;
  c.msg.classList.toggle('ok', !!ok);
  clearTimeout(c.msgTimer);
  c.msgTimer = setTimeout(function(){ c.msg.hidden = true; }, 6500);
}

/* ═══════════════ 요일 도장 ═══════════════ */
function toggleTick(i, j){
  if (!canEdit(i)){ toast('내 카드에서만 도장을 찍을 수 있어요.', 3000); return; }
  var k = tickKey(i, weekKeys[j]);
  if (store.get(k)) store.del(k);
  else store.set(k, '1');
  paintCard(i);
  updateLedger();
}

/* ═══════════════ 오늘 연습 (내 카드) ═══════════════ */
var pracEl = null, pracNumB = null, pracGoalIn = null, pracHint = null, pracRow = null;
var pracGoalLine = null, pracLockLine = null;
var pracBtns = [];
var pr = { who: -1, goal: 3 };

function buildPractice(){
  pracEl = el('div', 'prac');
  var top = el('div', 'prac-top');
  var title = el('span', 'prac-title');
  title.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.4"/><path d="M12 2.9v3M12 18.1v3M2.9 12h3M18.1 12h3"/></svg>';
  title.appendChild(document.createTextNode('오늘 연습'));
  var num = el('span', 'prac-num');
  pracNumB = el('b', '', '0');
  num.appendChild(pracNumB);
  num.appendChild(document.createTextNode(' /'));
  pracGoalIn = document.createElement('input');
  pracGoalIn.className = 'prac-in';
  pracGoalIn.type = 'text';
  pracGoalIn.inputMode = 'numeric';
  pracGoalIn.maxLength = 1;
  pracGoalIn.autocomplete = 'off';
  pracGoalIn.setAttribute('aria-label', '하루 목표 연습 횟수(1~9번)');
  num.appendChild(pracGoalIn);
  num.appendChild(document.createTextNode('번'));
  top.appendChild(title); top.appendChild(num);

  pracRow = el('div', 'prac-row');
  pracRow.setAttribute('role', 'group');
  pracRow.setAttribute('aria-label', '오늘 연습 도장');

  pracHint = el('p', 'prac-hint', '');
  pracGoalLine = el('span', 'prac-hint-line', '');
  pracLockLine = el('span', 'prac-lock', '');
  pracLockLine.hidden = true;
  pracHint.appendChild(pracGoalLine);
  pracHint.appendChild(pracLockLine);

  pracEl.appendChild(top);
  pracEl.appendChild(pracRow);
  pracEl.appendChild(buildRoll());
  pracEl.appendChild(pracHint);

  pracGoalIn.addEventListener('input', function(){
    pracGoalIn.value = pracGoalIn.value.replace(/[^0-9]/g, '').slice(0, 1);
  });
  pracGoalIn.addEventListener('keydown', function(e){
    if (e.key === 'Enter'){ e.preventDefault(); pracGoalIn.blur(); }
  });
  pracGoalIn.addEventListener('blur', function(){
    var n = parseInt(pracGoalIn.value, 10);
    if (isNaN(n) || n < 1) n = 1;
    n = Math.min(9, n);
    pracGoalIn.value = String(n);
    if (pr.who < 0) return;
    var prev = pr.goal;
    pr.goal = n;
    if (prev !== n){
      store.set(goalKey(pr.who), String(n));
      buildPracStamps();
      paintPractice();
      toast('하루 목표를 ' + n + '번으로 바꿨어요.', 2200);
    }
  });
}
function buildPracStamps(){
  pracRow.textContent = '';
  pracBtns = [];
  for (var k = 1; k <= pr.goal; k++){
    (function(k){
      var b = el('button', 'pstamp');
      b.type = 'button';
      b.setAttribute('data-k', String(k));
      b.appendChild(el('span', 'no', String(k)));
      b.appendChild(el('span', 'bn', '번'));
      b.addEventListener('click', function(){ togglePrac(k); });
      pracRow.appendChild(b);
      pracBtns.push(b);
    })(k);
  }
}

/* ═══════════════ 쇠공 굴리기 (오늘 연습 진행 무대) ═══════════════ */
var SVGNS = 'http://www.w3.org/2000/svg';
var ROLL_W = 322, ROLL_H = 76;
var ROLL_X0 = 48, ROLL_X1 = 278;     /* 출발선 · 정상 */
var ROLL_R = 12.5;                    /* 쇠공 반지름 */
var ROLL_HIP = -19, ROLL_HIPY = -10.5;
var ROLL_MS = 1100;                   /* 한 단계 굴러가는 시간 */
var roll = { el:null, svg:null, g:null, spin:null, legs:[], marks:null, sparks:null,
             goal:0, pos:0, anim:null, raf:0, phase:0, done:false, ready:false };

function svnode(tag, attrs, parent){
  var n = document.createElementNS(SVGNS, tag);
  if (attrs) for (var k in attrs) n.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(n);
  return n;
}
function rollGroundY(x){ return 61 - (x - ROLL_X0) / (ROLL_X1 - ROLL_X0) * 14; }
function rollXAt(p){
  var g = roll.goal > 0 ? roll.goal : 1;
  p = Math.max(0, Math.min(g, p));
  return ROLL_X0 + (ROLL_X1 - ROLL_X0) * p / g;
}
function rollTrack(a, b){
  return 'M ' + a + ' ' + rollGroundY(a).toFixed(1) + ' L ' + b + ' ' + rollGroundY(b).toFixed(1);
}
function starPath(cx, cy, r){
  var pts = [];
  for (var i = 0; i < 10; i++){
    var a = -Math.PI / 2 + i * Math.PI / 5;
    var rr = (i % 2) ? r * 0.44 : r;
    pts.push((cx + Math.cos(a) * rr).toFixed(1) + ',' + (cy + Math.sin(a) * rr).toFixed(1));
  }
  return 'M ' + pts.join(' L ') + ' Z';
}

function buildRoll(){
  var wrap = el('div', 'roll');
  var svg = svnode('svg', {
    viewBox: '0 0 ' + ROLL_W + ' ' + ROLL_H, 'class': 'roll-svg',
    preserveAspectRatio: 'xMidYMid meet', 'aria-hidden': 'true', focusable: 'false'
  });
  var defs = svnode('defs', null, svg);
  var rock = svnode('linearGradient', { id:'rollRockG', x1:'0', y1:'0', x2:'0.75', y2:'1' }, defs);
  svnode('stop', { offset:'0%', 'stop-color':'#c6cfd8' }, rock);
  svnode('stop', { offset:'30%', 'stop-color':'#8d97a5' }, rock);
  svnode('stop', { offset:'64%', 'stop-color':'#4d5765' }, rock);
  svnode('stop', { offset:'100%', 'stop-color':'#252b33' }, rock);
  var gloss = svnode('radialGradient', { id:'rollGlossG', cx:'0.33', cy:'0.24', r:'0.5' }, defs);
  svnode('stop', { offset:'0%', 'stop-color':'#ffffff', 'stop-opacity':'.72' }, gloss);
  svnode('stop', { offset:'100%', 'stop-color':'#ffffff', 'stop-opacity':'0' }, gloss);
  var hill = svnode('linearGradient', { id:'rollHillG', x1:'0', y1:'0', x2:'0', y2:'1' }, defs);
  svnode('stop', { offset:'0%', 'stop-color':'#1d2942', 'stop-opacity':'.075' }, hill);
  svnode('stop', { offset:'100%', 'stop-color':'#1d2942', 'stop-opacity':'0' }, hill);

  /* 비탈길 */
  svnode('path', { d: rollTrack(16, ROLL_W - 22) + ' L ' + (ROLL_W - 22) + ' ' + ROLL_H + ' L 16 ' + ROLL_H + ' Z',
                   fill:'url(#rollHillG)' }, svg);
  svnode('path', { d: rollTrack(16, ROLL_W - 22), 'class':'roll-road-bed' }, svg);
  svnode('path', { d: rollTrack(16, ROLL_W - 22), 'class':'roll-road' }, svg);

  /* 출발선 */
  var sx = ROLL_X0 - 17, sy = rollGroundY(sx);
  svnode('path', { d:'M ' + sx + ' ' + (sy + 1).toFixed(1) + ' L ' + sx + ' ' + (sy - 14).toFixed(1), 'class':'roll-start' }, svg);
  svnode('circle', { cx: sx, cy: (sy + 1.4).toFixed(1), r:'1.8', 'class':'roll-start-dot' }, svg);

  roll.marks = svnode('g', null, svg);
  roll.sparks = svnode('g', { 'class':'roll-sparks' }, svg);
  [[248,19,4.6],[258,9,3.8],[267,26,4.2],[282,14,5],[291,27,3.6],[303,20,4]].forEach(function(p, k){
    var st = svnode('path', { d: starPath(p[0], p[1], p[2]), 'class':'roll-spark' }, roll.sparks);
    st.style.animationDelay = (k * 0.13).toFixed(2) + 's';
  });

  /* 사람 + 쇠공 */
  var g = svnode('g', { 'class':'roll-team' }, svg);
  svnode('ellipse', { cx:'-7', cy:'1.2', rx:'17', ry:'2.5', 'class':'roll-shadow' }, g);

  var person = svnode('g', { 'class':'roll-person' }, g);
  roll.legs = [];
  var l0 = svnode('line', { x1: ROLL_HIP, y1: ROLL_HIPY, x2: ROLL_HIP - 2.4, y2: -0.4, 'class':'roll-leg' }, person);
  var l1 = svnode('line', { x1: ROLL_HIP, y1: ROLL_HIPY, x2: ROLL_HIP + 2.4, y2: -0.4, 'class':'roll-leg' }, person);
  roll.legs = [l0, l1];
  svnode('rect', { x: ROLL_HIP - 2.6, y: -22.2, width:'5.2', height:'13.2', rx:'2.6', 'class':'roll-body' }, person);
  svnode('circle', { cx: ROLL_HIP, cy: -25.4, r:'3.7', 'class':'roll-head' }, person);
  svnode('path', { d:'M ' + (ROLL_HIP + 1) + ' -18.6 C ' + (ROLL_HIP + 6) + ' -17.6, -12 -16.4, -8.6 -14.6', 'class':'roll-arm' }, person);
  svnode('path', { d:'M ' + (ROLL_HIP + 1) + ' -16.2 C ' + (ROLL_HIP + 6) + ' -15.2, -12 -14, -7.8 -12.2', 'class':'roll-arm' }, person);

  var spin = svnode('g', { 'class':'roll-rock-g' }, g);
  svnode('circle', { cx:'0', cy: -ROLL_R, r: ROLL_R, fill:'url(#rollRockG)', 'class':'roll-rock' }, spin);
  svnode('circle', { cx:'0', cy: -ROLL_R, r: ROLL_R, fill:'url(#rollGlossG)' }, spin);
  svnode('circle', { cx:'-4.2', cy: -ROLL_R - 4.8, r:'1.5', 'class':'roll-bolt' }, spin);
  svnode('circle', { cx:'4.8', cy: -ROLL_R + 3.4, r:'1.5', 'class':'roll-bolt' }, spin);
  svnode('circle', { cx:'-2', cy: -ROLL_R + 6.6, r:'1.15', 'class':'roll-bolt' }, spin);
  svnode('path', { d:'M ' + (-ROLL_R + 2) + ' ' + (-ROLL_R - 6.4) + ' q 6 -3.2 11 -1', 'class':'roll-seam' }, spin);
  svnode('path', { d:'M ' + (-ROLL_R + 2.6) + ' ' + (-ROLL_R + 7.4) + ' q 7 2.6 12 -0.6', 'class':'roll-seam' }, spin);

  roll.svg = svg; roll.g = g; roll.spin = spin;
  wrap.appendChild(svg);
  roll.el = wrap;
  return wrap;
}

function drawRollMarks(){
  var m = roll.marks;
  if (!m) return;
  m.textContent = '';
  var g = roll.goal;
  for (var k = 1; k <= g; k++){
    var at = rollXAt(k);
    var last = (k === g);
    /* 깃발은 서는 자리(공 앞)를 피해 오른쪽에 세운다 */
    var x = at + (last ? 22 : 17);
    var y = rollGroundY(x);
    var poleH = last ? 24 : 16;
    var top = y - poleH;
    svnode('line', { x1: x, y1: y - 1, x2: x, y2: top, 'class':'roll-pole' }, m);
    if (last){
      svnode('ellipse', { cx: x, cy: y, rx:'6.5', ry:'1.7', 'class':'roll-summit' }, m);
      svnode('path', { d:'M ' + x + ' ' + top + ' l 14 4.2 l -14 4.2 z', 'class':'roll-flag goal' }, m);
      var st = svnode('text', { x: (x + 5.4).toFixed(1), y: (top + 6.2).toFixed(1), 'class':'roll-goal-star' }, m);
      st.textContent = '★';
    } else {
      svnode('path', { d:'M ' + x + ' ' + top + ' l 9.4 2.7 l -9.4 2.7 z', 'class':'roll-flag' }, m);
      var tx = svnode('text', { x: x.toFixed(1), y: (top - 3).toFixed(1), 'class':'roll-markno' }, m);
      tx.textContent = String(k);
    }
  }
}

function placeRoll(p, walking){
  if (!roll.g) return;
  var gx = rollXAt(p), gy = rollGroundY(gx);
  roll.g.setAttribute('transform', 'translate(' + gx.toFixed(1) + ',' + gy.toFixed(1) + ')');
  var ang = ((gx - ROLL_X0) / ROLL_R) * (180 / Math.PI);
  roll.spin.setAttribute('transform', 'rotate(' + ang.toFixed(1) + ',0,' + (-ROLL_R) + ')');
  var sw = walking ? Math.sin(roll.phase) * 3.3 : 0;
  if (roll.legs[0]){
    roll.legs[0].setAttribute('x2', (ROLL_HIP - 2.2 - sw).toFixed(2));
    roll.legs[1].setAttribute('x2', (ROLL_HIP + 2.2 + sw).toFixed(2));
  }
  var done = (roll.goal > 0 && p >= roll.goal - 0.001);
  if (done !== roll.done){
    roll.done = done;
    if (roll.el) roll.el.classList.toggle('done', done);
  }
}

function syncRoll(n, goal){
  if (!roll.svg) return;
  if (!roll.ready || roll.goal !== goal){
    /* 처음 그리거나 목표 횟수가 바뀔 때는 애니메이션 없이 그 자리에 */
    roll.goal = goal;
    drawRollMarks();
    roll.pos = n;
    placeRoll(n, false);
    roll.ready = true;
    return;
  }
  if (roll.anim){ if (roll.anim.to !== n) startRoll(n); return; }
  if (Math.abs(roll.pos - n) > 0.002) startRoll(n);
}

function startRoll(to){
  to = Math.max(0, Math.min(roll.goal, to));
  if (Math.abs(roll.pos - to) < 0.002){ placeRoll(to, false); return; }
  var still = false;
  try { still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch(e){}
  if (still){ roll.pos = to; placeRoll(to, false); return; }
  roll.anim = { from: roll.pos, to: to, t0: (window.performance && performance.now ? performance.now() : Date.now()) };
  if (!roll.raf) roll.raf = requestAnimationFrame(rollFrame);
}

function rollFrame(now){
  var a = roll.anim;
  if (!a){ roll.raf = 0; return; }
  var t = Math.min(1, (now - a.t0) / ROLL_MS);
  var e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  var p = a.from + (a.to - a.from) * e;
  var d = Math.abs(p - roll.pos);
  roll.phase += d * 2.1;
  roll.pos = p;
  placeRoll(p, d > 0.0008);
  if (t < 1){ roll.raf = requestAnimationFrame(rollFrame); }
  else {
    roll.pos = a.to; roll.anim = null; roll.raf = 0; roll.phase = 0;
    placeRoll(a.to, false);
  }
}

function placePractice(){
  if (!pracEl) return;
  if (pracEl.parentNode) pracEl.parentNode.removeChild(pracEl);
  var me = myIndex();
  if (isTeacher() || me < 0 || !cards[me]){ pr.who = -1; return; }
  pr.who = me;
  pr.goal = goalOf(me);
  buildPracStamps();
  cards[me].root.insertBefore(pracEl, cards[me].hwRow);
  paintPractice();
}
function paintPractice(){
  if (!pracEl || !pracEl.parentNode || pr.who < 0) return;
  var n = cntOf(pr.who, todayKey);
  var goal = pr.goal;
  pracNumB.textContent = String(n);
  pracNumB.classList.toggle('done', n >= goal);
  if (document.activeElement !== pracGoalIn) pracGoalIn.value = String(goal);
  var wait = stampWaitLeft(pr.who, todayKey);
  for (var k = 0; k < pracBtns.length; k++){
    var no = k + 1;
    var on = no <= n;
    var locked = !on && no === n + 1 && wait > 0;
    var later = !on && no > n + 1;
    pracBtns[k].classList.toggle('on', on);
    pracBtns[k].classList.toggle('locked', locked);
    pracBtns[k].classList.toggle('later', later);
    pracBtns[k].setAttribute('aria-pressed', on ? 'true' : 'false');
    pracBtns[k].setAttribute('aria-label', '오늘 ' + no + '번째 연습 도장' +
      (on ? ', 찍힘' : (later ? ', 아직 차례 아님(' + (n + 1) + '번부터)' :
       (locked ? ', ' + waitText(wait) + ' 찍을 수 있어요' : ''))));
  }
  if (goal > n){
    pracGoalLine.textContent = '오늘 ' + (goal - n) + '번 더 하면 요일 도장까지!';
    pracHint.classList.remove('done');
  } else {
    pracGoalLine.textContent = '오늘 ' + goal + '번 완료! 요일 도장도 찍혔어요.';
    pracHint.classList.add('done');
  }
  if (wait > 0 && n < goal){
    pracLockLine.hidden = false;
    pracLockLine.textContent = '⏳ 다음 도장은 ' + waitText(wait) + ' 찍을 수 있어요 (1시간 간격)';
  } else {
    pracLockLine.hidden = true;
    pracLockLine.textContent = '';
  }
  syncRoll(n, goal);
}
function storeCnt(i, date, n){
  n = Math.max(0, Math.min(99, Math.floor(n)));
  if (n > 0) store.set(cntKey(i, date), String(n));
  else store.del(cntKey(i, date));
  return true;
}
function togglePrac(k){
  var i = pr.who;
  if (i < 0) return;
  var cur = cntOf(i, todayKey);
  if (k > cur + 1){
    toast('순서대로 ' + (cur + 1) + '번부터 하나씩 찍어 주세요.', 2600);
    paintPractice();
    return;
  }
  var next = (cur >= k) ? (k - 1) : k;
  if (next === cur) return;
  if (next > cur && cur >= 1){
    var wait = stampWaitLeft(i, todayKey);
    if (wait > 0){
      toast('1시간 간격으로 찍을 수 있어요. ' + waitText(wait, true) + ' 다시 눌러 주세요.', 4200);
      paintPractice();
      return;
    }
  }
  storeCnt(i, todayKey, next);
  if (next > cur) store.set(cntTimeKey(i, todayKey), String(Date.now()));
  else if (next === 0) store.del(cntTimeKey(i, todayKey));
  paintCard(i);
  updateLedger();
  paintPractice();
  if (next > cur && pracBtns[next - 1]){
    var b = pracBtns[next - 1];
    b.classList.remove('hit');
    void b.offsetWidth;
    b.classList.add('hit');
  }
  if (pr.goal > 0 && next >= pr.goal && !tickOf(i, todayKey)){
    store.set(tickKey(i, todayKey), '1');
    paintCard(i);
    updateLedger();
    paintPractice();
    toast('오늘 ' + pr.goal + '번 연습 완료! 오늘 도장도 찍었어요.', 3400);
  }
}
