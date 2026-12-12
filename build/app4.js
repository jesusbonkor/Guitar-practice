
/* ═══════════════ 🍇 월말 평가 ═══════════════ */
var monthOn = false;
var mCur = (function(){ var d = new Date(); return new Date(d.getFullYear(), d.getMonth(), 1); })();

function monthDays(){
  var y = mCur.getFullYear(), m = mCur.getMonth();
  var last = new Date(y, m + 1, 0).getDate();
  var a = [];
  for (var d = 1; d <= last; d++) a.push(new Date(y, m, d));
  return a;
}
function evalCountOf(i){
  var y = mCur.getFullYear(), m = mCur.getMonth();
  var first = new Date(y, m, 1), last = new Date(y, m + 1, 0);
  var wk = mondayOf(first), n = 0, guard = 0;
  while (wk <= last && guard++ < 8){
    if (store.get(evalBadgeKey(i, dkey(wk)))) n++;
    wk = addDays(wk, 7);
  }
  return n;
}
function esc(s){
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/* 포도송이: 그 달 날짜 수만큼 알, 요일 도장 = 익은 알 */
function grapeSVG(stats, name){
  var n = stats.length;
  var widths = [];
  var R = 0, sum = 0;
  while (sum + (R + 1) <= n){ R++; sum += R; }
  if (R < 1){ R = 1; sum = 0; widths = [1]; }
  else { for (var k = 0; k < R; k++) widths.push(R - k); }
  var extra = n - sum;
  for (var e = 0; e < extra; e++){
    widths[widths.length - 1 - (e % widths.length)] += 1;
  }

  var VBW = 118, VH = 132, y0 = 44, r = 6.1, dx = 13.2, dy = 12.3;
  var alive = 0;
  for (var q = 0; q < stats.length; q++) if (stats[q].tick) alive++;

  var o = '<svg viewBox="0 0 118 132" role="img" aria-label="' + esc(name + ' ' + (mCur.getMonth()+1) + '월 포도송이 ' + alive + '알') + '">';
  o += '<path d="M59 46 C57 32 59 24 67 15" stroke="#8a6a3f" stroke-width="3" fill="none" stroke-linecap="round"/>';
  o += '<path d="M58 42 C44 26 24 26 13 35 C24 46 45 48 58 42 Z" fill="#5f9e4a"/>';
  o += '<path d="M17 35 C30 34 44 36 55 41" stroke="#3d7a30" stroke-width="1.1" fill="none" opacity=".65" stroke-linecap="round"/>';

  var idx = 0;
  for (var row = 0; row < widths.length; row++){
    var w = widths[row];
    var y = y0 + row * dy;
    var x0 = (VBW - w * dx) / 2 + dx / 2;
    for (var col = 0; col < w; col++){
      var st = stats[idx] || null;
      idx++;
      if (!st) continue;
      var cx = (x0 + col * dx).toFixed(1);
      var cyy = (y + (col % 2 ? 0.8 : 0)).toFixed(1);
      var label = (mCur.getMonth()+1) + '월 ' + st.d.getDate() + '일 · ' +
                  (st.tick ? '도장' : (st.cnt > 0 ? ('연습 ' + st.cnt + '번') : '쉼'));
      o += '<g><title>' + esc(label) + '</title>';
      if (st.tick){
        o += '<circle cx="' + cx + '" cy="' + cyy + '" r="' + r + '" fill="url(#gRipe)"/>';
        o += '<circle cx="' + (cx - 1.9) + '" cy="' + (cyy - 2.1) + '" r="1.7" fill="#fff" opacity=".62"/>';
      } else if (st.cnt > 0){
        o += '<circle cx="' + cx + '" cy="' + cyy + '" r="' + r + '" fill="#b083cc" fill-opacity=".38" stroke="#b083cc" stroke-width="1" stroke-opacity=".85"/>';
      } else {
        o += '<circle cx="' + cx + '" cy="' + cyy + '" r="' + r + '" fill="#f2ebf8" stroke="#bda2d2" stroke-width="1.2" stroke-dasharray="2.2 2.2"/>';
      }
      o += '</g>';
    }
  }
  o += '</svg>';
  return o;
}

function paintMonth(){
  var y = mCur.getFullYear(), m = mCur.getMonth();
  $('monthLabel').textContent = y + '년 ' + (m + 1) + '월';
  var now = new Date();
  var diff = (y - now.getFullYear()) * 12 + (m - now.getMonth());
  $('monthBadge').textContent = diff === 0 ? '이번 달' : (diff === -1 ? '지난달' : (diff < 0 ? (-diff) + '개월 전' : diff + '개월 후'));
  $('monthSub').textContent = '🍇 ' + clsName() + ' 월말 평가 · ' + (m + 1) + '월 1일 ~ ' + new Date(y, m + 1, 0).getDate() + '일';

  var days = monthDays();
  var vis = visibleIdx();
  var grid = $('grapeGrid');
  grid.textContent = '';

  var sumAlive = 0, sumReps = 0, sumEval = 0, me = myIndex();
  vis.forEach(function(i){
    var stats = days.map(function(d){
      var dk = dkey(d);
      return { d: d, tick: tickOf(i, dk), cnt: cntOf(i, dk) };
    });
    var alive = 0, reps = 0;
    stats.forEach(function(s){ if (s.tick) alive++; reps += s.cnt; });
    var ev = evalCountOf(i);
    sumAlive += alive; sumReps += reps; sumEval += ev;

    var card = el('article', 'gcard' + (i === me ? ' me' : ''));
    card.setAttribute('data-i', i);
    var box = el('div', 'gbox');
    box.innerHTML = grapeSVG(stats, nameOf(i));
    card.appendChild(box);
    card.appendChild(el('p', 'gname', nameOf(i)));
    var meta = el('p', 'gmeta');
    meta.innerHTML = '<b>' + alive + '알</b> · 총 ' + reps + '번 연습';
    card.appendChild(meta);
    if (ev) card.appendChild(el('p', 'gbadge', '평가 도장 ' + ev + '개'));
    grid.appendChild(card);
  });

  $('monthSum').textContent = (m + 1) + '월 합계 · 도장 ' + sumAlive + '개 · 연습 ' + sumReps + '번 · 평가 도장 ' + sumEval + '개';
  if (!vis.length){
    var p = el('p', 'gempty', '이 반에 아직 등록된 학생이 없어요. 학생이 이름과 전화번호를 등록하면 여기에 포도송이가 보여요.');
    grid.appendChild(p);
  }
}

/* ═══════════════ 입장 화면 (등록 · 본인 확인 · 선생님) ═══════════════ */
var landScreen = 'home';
var landAuthSlot = -1;

function showLanding(name){
  landScreen = name || 'home';
  if ($('landing')) $('landing').hidden = false;
  if ($('sheetEl')) $('sheetEl').hidden = true;
  $('lHome').hidden = (landScreen !== 'home');
  $('lReg').hidden = (landScreen !== 'reg');
  $('lOpen').hidden = (landScreen !== 'open');
  $('lAuth').hidden = (landScreen !== 'auth');
  $('lTeacher').hidden = (landScreen !== 'teacher');
  paintLandBars();
  if (landScreen === 'open' || landScreen === 'reg') loadClassCounts(); else paintLandCounts();
  if (landScreen === 'open') renderLandNames();
  window.scrollTo(0, 0);
}

function showSheet(){
  if ($('landing')) $('landing').hidden = true;
  if ($('sheetEl')) $('sheetEl').hidden = false;
  window.scrollTo(0, 0);
}

/* 반 칩 한 개: 첫째 줄 반 이름, 둘째 줄 인원수 — 인원은 나중에 setChipCount 가 채운다 */
function makeClsChip(c, onClick){
  var b = el('button', 'cls-chip' + (c === cls ? ' on' : ''), '');
  b.type = 'button';
  b.setAttribute('data-cls', c);
  b.setAttribute('role', 'tab');
  b.setAttribute('aria-selected', c === cls ? 'true' : 'false');
  b.appendChild(el('span', 'cl-name', className(c)));
  b.appendChild(el('span', 'cl-num', ''));
  b.addEventListener('click', onClick);
  return b;
}

/* 지금 연 수첩의 반은 화면에 있는 명단이 가장 정확하다(등록·내보내기가 바로 반영) */
function liveClassCount(c){
  if (loadedCls === c){
    var n = 0;
    for (var i = 0; i < PER; i++) if (isReg(i)) n++;
    return n;
  }
  return classCounts ? (classCounts[c] || 0) : null;
}

/* 인원수를 둘째 줄에 (0명도 그대로 — 빈 반인지 바로 보이게). 아직 못 읽었으면 빈 줄 */
function setChipCount(btn){
  var num = btn.querySelector('.cl-num');
  if (!num) return;
  var c = btn.getAttribute('data-cls');
  var n = liveClassCount(c);
  num.textContent = (n === null) ? '' : (n + '명');
  num.classList.toggle('zero', (n !== null && n === 0));
  var name = btn.querySelector('.cl-name');
  btn.setAttribute('aria-label', (name ? name.textContent : c + '반') + (n === null ? '' : ' · ' + n + '명'));
}

function buildLandBars(){
  ['lRegClassBar', 'lOpenClassBar'].forEach(function(id){
    var bar = $(id);
    if (!bar) return;
    bar.textContent = '';
    CLASSES.forEach(function(c){
      var b = makeClsChip(c, function(){ landPickClass(c); });
      bar.appendChild(b);
      setChipCount(b);
    });
  });
}

function paintLandBars(){
  ['lRegClassBar', 'lOpenClassBar'].forEach(function(id){
    var bar = $(id);
    if (!bar) return;
    var kids = bar.children;
    for (var i = 0; i < kids.length; i++){
      var on = kids[i].getAttribute('data-cls') === cls;
      kids[i].classList.toggle('on', on);
      kids[i].setAttribute('aria-selected', on ? 'true' : 'false');
    }
  });
}

/* 반만 바꾸고 내용은 아직 안 읽음 */
function useClass(c){
  cls = c;
  remember('guitar_class', c);
  rosterSig = '';
  closeSched();
  buildAllCards();
  paintClassBar();
  paintLandBars();
}

function landPickClass(c){
  if (CLASSES.indexOf(c) < 0 || c === cls) return;
  /* 반을 바꾸면 그 반 입장 번호를 먼저 확인한다. 번호 창 안에서 다른 반을 고를 수도 있다 */
  enterClass(c, function(got){
    adoptLandClass(got);
    if (landScreen === 'open') renderLandNames();
    fullLoad().then(function(){ if (landScreen === 'open') renderLandNames(); });
  });
}

/* 입장 번호를 통과한 반으로 화면의 반을 맞춘다 (처음 고른 반 그대로면 아무 것도 하지 않는다) */
function adoptLandClass(c){
  if (!c || CLASSES.indexOf(c) < 0) return cls;
  if (c !== cls){
    useClass(c);
    /* 그 반 명단을 읽어 둔다 — 이름 목록이 '불러오는 중…'에 머물지 않게 */
    if (loadedCls !== cls) fullLoad().then(function(){ if (landScreen === 'open') renderLandNames(); });
  }
  return cls;
}

/* 이미 등록한 학생 이름만 (빈 자리 20개는 보이지 않음) */
function renderLandNames(){
  var box = $('lNameList');
  if (!box) return;
  var err = $('lOpenErr');
  var fresh = (loadedCls === cls);
  box.textContent = '';
  var list = [];
  for (var i = 0; i < PER; i++) if (isReg(i)) list.push(i);
  if (!list.length){
    if (fresh){
      var other = otherClassWithStudents();
      err.textContent = clsName() + '에는 아직 등록된 이름이 없어요.' +
        (other ? ' ' + className(other) + '에 ' + (classCounts ? (classCounts[other] || 0) : 0) + '명이 있어요 — 위에서 ' + className(other) + '을 눌러 보세요.' :
                 ' 아래에서 내 이름을 먼저 등록해 주세요.');
      err.hidden = false;
    } else {
      err.hidden = true;
      box.appendChild(el('p', 'lhint', '이름을 불러오는 중…'));
    }
    return;
  }
  err.hidden = true;
  list.forEach(function(i){
    var b = el('button', 'lname');
    b.type = 'button';
    b.setAttribute('data-i', String(i));
    b.appendChild(el('span', 'lnum', String(i + 1)));
    b.appendChild(el('span', 'lname-tx', nameOf(i)));
    b.appendChild(el('span', 'lchev', '›'));
    b.addEventListener('click', function(){ startLandAuth(i); });
    box.appendChild(b);
  });
}

/* 반별 학생 수(작은 읽기 1번). 반 이름 옆에 인원을 보여 주어
   "지금 고른 반에 학생이 없다"와 "학생이 아예 없다"를 헷갈리지 않게 한다. */
var classCounts = null;
function loadClassCounts(){
  classCounts = null;
  return fetch(TABLE + '?select=key&key=like.' + encodeURIComponent('c:*:stu:*:phone') + '&limit=1000',
               { headers: hdr(), cache:'no-store' })
    .then(function(r){ return r.ok ? r.json() : []; })
    .then(function(rows){
      var c = {};
      CLASSES.forEach(function(id){ c[id] = 0; });
      for (var i = 0; i < rows.length; i++){
        var m = /^c:([A-J]):stu:\d+:phone$/.exec(rows[i].key || '');
        if (m) c[m[1]] += 1;
      }
      classCounts = c;
      paintLandCounts();
      if (landScreen === 'open') renderLandNames();   /* 빈 반 안내에 인원수를 넣기 위해 */
      return c;
    })
    .catch(function(){ return null; });
}
function otherClassWithStudents(){
  if (!classCounts) return '';
  var best = '', n = 0;
  CLASSES.forEach(function(c){
    if (c === cls) return;
    var k = classCounts[c] || 0;
    if (k > n){ n = k; best = c; }
  });
  return best;
}
function paintLandCounts(){
  ['lRegClassBar', 'lOpenClassBar', 'classBar'].forEach(function(id){
    var bar = $(id);
    if (!bar) return;
    var kids = bar.children;
    for (var i = 0; i < kids.length; i++) setChipCount(kids[i]);
  });
}

function startLandAuth(i){
  if (!isReg(i)) return;
  landAuthSlot = i;
  $('lAuthTitle').textContent = nameOf(i) + ' · 본인 확인';
  $('lAuthPhone').value = '';
  $('lAuthErr').hidden = true;
  showLanding('auth');
  setTimeout(function(){ try { $('lAuthPhone').focus(); } catch(e){} }, 60);
}

function doLandAuth(){
  var i = landAuthSlot;
  if (i < 0 || !isReg(i)){ showLanding('open'); return; }
  var v = normPhone($('lAuthPhone').value);
  var reg = phoneOf(i);
  var ok = !!v && (v === reg || (v.length === 4 && reg.slice(-4) === v));
  if (!ok){
    $('lAuthErr').textContent = '등록한 번호와 달라요. 뒤 4자리만 넣어도 됩니다.';
    $('lAuthErr').hidden = false;
    return;
  }
  loginAsStudent(i);
}

function startLandReg(){
  enterClass(cls, function(got){ adoptLandClass(got); startLandRegNow(); });
}

function startLandRegNow(){
  $('lRegName').value = '';
  $('lRegPhone').value = '';
  $('lRegErr').hidden = true;
  $('lRegOk').disabled = false;
  $('lRegOk').textContent = '등록하고 들어가기';
  paintLandBars();
  showLanding('reg');
  setTimeout(function(){ try { $('lRegName').focus(); } catch(e){} }, 60);
}

/* 처음 온 학생: 고른 반의 첫 빈자리에 바로 배정 */
function doLandRegister(){
  var nm = $('lRegName').value.trim();
  var ph = normPhone($('lRegPhone').value);
  var err = $('lRegErr');
  err.hidden = true;
  if (!nm){ err.textContent = '이름을 넣어 주세요.'; err.hidden = false; return; }
  if (ph.length < 10 || ph.length > 11){
    err.textContent = '전화번호를 010-1234-5678 처럼 넣어 주세요.';
    err.hidden = false;
    return;
  }
  nm = nm.slice(0, 20);
  var okBtn = $('lRegOk');
  okBtn.disabled = true;
  okBtn.textContent = '등록하는 중…';
  function fail(msg){
    err.textContent = msg;
    err.hidden = false;
    okBtn.disabled = false;
    okBtn.textContent = '등록하고 들어가기';
  }
  function put(){
    var empt = emptyIdx();
    if (!empt.length){ fail(clsName() + ' 자리 20개가 모두 찼어요. 선생님께 빈자리를 부탁해 주세요.'); return; }
    for (var i = 0; i < PER; i++){
      if (isReg(i) && phoneOf(i) === ph){ fail('그 전화번호는 이미 ' + (i + 1) + '번으로 등록되어 있어요.'); return; }
    }
    var slot = empt[0];
    store.set(nameKey(slot), nm);
    store.set(phoneKey(slot), ph);
    okBtn.disabled = false;
    okBtn.textContent = '등록하고 들어가기';
    loginAsStudent(slot);
    toast(nm + ' 님, ' + clsName() + ' ' + (slot + 1) + '번으로 등록했어요.', 3400);
  }
  if (loadedCls === cls && loadedOnce){ put(); return; }
  /* 명단을 못 읽은 채로 등록하면 다른 학생 자리를 덮어쓸 수 있으니, 읽은 뒤에만 등록한다 */
  fullLoad().then(function(){
    if (loadedCls !== cls || !loadedOnce){ fail('학생 명단을 불러오지 못했어요. 연결을 확인하고 다시 눌러 주세요.'); return; }
    put();
  });
}

function doLandTeacher(){
  var pin = String(store.get('teacher:pin') || PIN_DEFAULT).trim() || PIN_DEFAULT;
  var v = $('lTPin').value.trim();
  if (v !== pin){
    $('lTErr').textContent = '비밀번호가 달라요. 다시 넣어 주세요.';
    $('lTErr').hidden = false;
    return;
  }
  $('lTPin').value = '';
  $('lTErr').hidden = true;
  loginAsTeacher();
}

/* 수첩 → 입장 화면으로 (역할 바꾸기 · 이름 바꾸기) */
function leaveToLanding(){
  var wasTeacher = isTeacher();
  setIdentity(null);
  sess.set('me', '');
  remember('guitar_last_role', '');
  if (wasTeacher) remember('guitar_teacher_ok', '');
  paintWho();
  showLanding('home');
}

function remember(k, v){ try { localStorage.setItem(k, v); } catch(e){} }
function recall(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }

function loginAsStudent(i){
  setIdentity(String(i));
  remember('guitar_my_slot', cls + ':' + i);
  remember('guitar_auth_phone', phoneOf(i));
  remember('guitar_last_role', 'student');
  remember('guitar_class', cls);
  showSheet();
  afterIdentity();
}
function loginAsTeacher(){
  setIdentity('teacher');
  remember('guitar_teacher_ok', '1');
  remember('guitar_last_role', 'teacher');
  remember('guitar_class', cls);
  showSheet();
  afterIdentity();
}
function afterIdentity(){
  showSheet();
  layoutRoster();
  paintWeekHeader();
  paintAll();
  placePractice();
  paintWho();
  paintDemo();
  if (monthOn) paintMonth();
}


/* ═══════════════ 선생님: 반 옮기기 · 내보내기 ═══════════════ */
function classPrefixOf(c){ return 'c:' + c + ':'; }

/* 'c:A:cnt:3:2026-12-08' → 3 (그 반의 학생 자리 번호). 학생 키가 아니면 -1 */
function slotOfKey(prefix, key){
  if (key.indexOf(prefix) !== 0) return -1;
  var rest = key.slice(prefix.length), m;
  m = /^(?:stu|cntTime|cnt|tick|eval):(\d+):/.exec(rest);
  if (m) return parseInt(m[1], 10);
  m = /^(?:audio|ameta):(\d+)$/.exec(rest);
  if (m) return parseInt(m[1], 10);
  return -1;
}
/* 같은 키를 다른 반·다른 자리로: c:A:cnt:3:… → c:B:cnt:5:… */
function rekeyTo(srcPrefix, dstPrefix, key, from, to){
  var rest = key.slice(srcPrefix.length);
  var pat = new RegExp('^(stu|cntTime|cnt|tick|eval|audio|ameta):' + from + '(:|$)');
  return dstPrefix + rest.replace(pat, function(all, head, tail){ return head + ':' + to + tail; });
}

/* 아직 서버로 못 보낸 입력·도장이 있으면 잠간 기다렸다가 진행 */
function waitOutbox(cb, left){
  if (!outbox.length){ cb(); return; }
  if (!left){ cb(); return; }
  setTimeout(function(){ waitOutbox(cb, left - 1); }, 160);
}

/* 그 반의 모든 키 이름 */
function fetchClassKeys(c, cb){
  var base = TABLE + '?select=key&key=like.' + encodeURIComponent(classPrefixOf(c) + '*') + '&order=key.asc&limit=1000';
  var keys = [];
  (function page(offset){
    fetch(base + '&offset=' + offset, { headers: hdr(), cache:'no-store' })
      .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function(batch){
        for (var i = 0; i < batch.length; i++) keys.push(batch[i].key);
        if (batch.length === 1000 && offset < 20000) page(offset + 1000);
        else cb(null, keys);
      })
      .catch(function(e){ cb(e); });
  })(0);
}

/* 그 반 그 자리의 값 있는 키 전부 (녹음 본문 포함) */
function fetchSlotRows(c, i, cb){
  var p = classPrefixOf(c);
  var urls = ['stu:', 'cnt:', 'cntTime:', 'tick:', 'eval:'].map(function(h){
    return TABLE + '?select=key,value&key=like.' + encodeURIComponent(p + h + i + ':*');
  });
  urls.push(TABLE + '?select=key,value&key=eq.' + encodeURIComponent(p + 'audio:' + i));
  urls.push(TABLE + '?select=key,value&key=eq.' + encodeURIComponent(p + 'ameta:' + i));
  var rows = [], at = 0;
  (function next(){
    if (at >= urls.length){ cb(null, rows); return; }
    var u = urls[at++];
    fetch(u, { headers: hdr(), cache:'no-store' })
      .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function(list){ rows = rows.concat(list || []); next(); })
      .catch(function(e){ cb(e); });
  })();
}

/* 아직 올리지 못한 변경을 값에 겹쳐 둔다 (방금 넣은 이름·방금 찍은 도장) */
function overlayPending(rows, c, i){
  var p = classPrefixOf(c), byKey = {}, out = [];
  for (var r = 0; r < rows.length; r++){
    if (byKey[rows[r].key] === undefined){ byKey[rows[r].key] = out.length; out.push({ key: rows[r].key, value: rows[r].value }); }
    else out[byKey[rows[r].key]].value = rows[r].value;
  }
  for (var o = 0; o < outbox.length; o++){
    var op = outbox[o];
    if (slotOfKey(p, op.key) !== i) continue;
    if (op.op === 'set'){
      if (byKey[op.key] === undefined){ byKey[op.key] = out.length; out.push({ key: op.key, value: op.value }); }
      else out[byKey[op.key]].value = op.value;
    } else if (byKey[op.key] !== undefined){
      out[byKey[op.key]].value = null;
    }
  }
  return out.filter(function(x){ return x.value !== null && x.value !== undefined; });
}

function upsertRows(rows, cb){
  var CH = 80, at = 0;
  (function next(){
    if (at >= rows.length){ cb(null); return; }
    var part = rows.slice(at, at + CH);
    at += CH;
    var now = new Date().toISOString();
    fetch(TABLE + '?on_conflict=key', {
      method:'POST',
      headers: hdr({ 'Content-Type':'application/json', 'Prefer':'resolution=merge-duplicates,return=minimal' }),
      body: JSON.stringify(part.map(function(r){ return { key: r.key, value: String(r.value), updated_at: now }; }))
    }).then(function(res){
      if (!res.ok) throw new Error('HTTP ' + res.status);
      next();
    }).catch(function(e){ cb(e); });
  })();
}

function deleteKeys(keys, cb){
  var CH = 40, at = 0;
  (function next(){
    if (at >= keys.length){ cb(null); return; }
    var part = keys.slice(at, at + CH);
    at += CH;
    var list = '(' + part.map(function(k){ return '"' + k.replace(/"/g, '\\"') + '"'; }).join(',') + ')';
    fetch(TABLE + '?key=in.' + encodeURIComponent(list), { method:'DELETE', headers: hdr() })
      .then(function(res){
        if (!res.ok) throw new Error('HTTP ' + res.status);
        next();
      }).catch(function(e){ cb(e); });
  })();
}

/* 그 반에 등록된 자리 (자리번호 → 전화번호) */
function fetchPhones(c, cb){
  fetch(TABLE + '?select=key,value&key=like.' + encodeURIComponent(classPrefixOf(c) + 'stu:*:phone'),
        { headers: hdr(), cache:'no-store' })
    .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function(rows){
      var map = {}, p = classPrefixOf(c);
      for (var k = 0; k < rows.length; k++){
        var i = slotOfKey(p, rows[k].key);
        var ph = normPhone(rows[k].value);
        if (i >= 0 && ph) map[i] = ph;
      }
      cb(null, map);
    })
    .catch(function(e){ cb(e); });
}
function emptyCountOf(map){
  var n = 0;
  for (var i = 0; i < PER; i++) if (!map[i]) n++;
  return n;
}
function repaintBoard(){
  layoutRoster();
  paintWeekHeader();
  paintAll();
  placePractice();
  paintWho();
  if (monthOn) paintMonth();
}

/* ── 반 옮기기 시트 ── */
var moveFor = -1, moveTo = '', moveBusy = false, moveOpen = false;
var moveTrigger = null;
var moveModal = $('moveModal');
var moveList = $('moveList');
var moveOk = $('moveOk');
var moveNote = $('moveNote');

function openMove(i){
  if (!isTeacher() || moveBusy) return;
  if (i < 0 || !cards[i] || !isReg(i)) return;
  moveFor = i; moveTo = '';
  moveTrigger = cards[i].moveBtn;
  $('moveTitle').textContent = nameOf(i) + ' · 반 옮기기';
  $('moveSub').textContent = '지금 ' + clsName() + ' ' + (i + 1) + '번 · 옮길 반을 골라 주세요';
  moveNote.classList.remove('bad');
  moveNote.textContent = '이름·전화번호·요일 도장·녹음·평가 기록이 그대로 함께 옮겨집니다.';
  moveBusy = false;
  paintMoveOk();
  moveModal.hidden = false;
  moveOpen = true;
  renderMoveList();
  setTimeout(function(){ try { $('moveClose').focus({ preventScroll: true }); } catch(e){} }, 50);
}

function renderMoveList(){
  moveList.textContent = '';
  CLASSES.forEach(function(c){
    if (c === cls) return;
    var b = el('button', 'mlcs');
    b.type = 'button';
    b.setAttribute('data-cls', c);
    b.appendChild(el('span', 'mlcs-name', className(c)));
    var sub = el('span', 'mlcs-sub', '빈 자리 확인 중…');
    b.appendChild(sub);
    b.disabled = true;
    b.addEventListener('click', function(){ if (!b.disabled) pickMoveClass(c); });
    moveList.appendChild(b);
    fetchPhones(c, function(err, map){
      if (!moveOpen || !b.parentNode) return;
      if (err){ sub.textContent = '확인하지 못했어요'; return; }
      var n = emptyCountOf(map);
      if (!n){
        sub.textContent = '빈 자리 없음';
        b.classList.add('full');
        b.disabled = true;
      } else {
        sub.textContent = '빈 자리 ' + n + '개';
        b.disabled = false;
        if (moveTo === c) b.classList.add('on');
      }
    });
  });
}

function pickMoveClass(c){
  moveTo = c;
  var kids = moveList.children;
  for (var k = 0; k < kids.length; k++) kids[k].classList.toggle('on', kids[k].getAttribute('data-cls') === c);
  moveNote.classList.remove('bad');
  moveNote.textContent = nameOf(moveFor) + ' 학생을 ' + className(c) + ' 첫 빈자리로 옮깁니다.';
  paintMoveOk();
}

function paintMoveOk(){
  moveOk.disabled = !moveTo || moveBusy;
  moveOk.textContent = moveBusy ? '옮기는 중…' : '옮기기';
}

function closeMove(){
  if (!moveOpen) return;
  moveOpen = false;
  moveFor = -1;
  moveTo = '';
  moveBusy = false;
  moveModal.hidden = true;
  paintMoveOk();
  if (moveTrigger && !moveTrigger.hidden){ try { moveTrigger.focus({ preventScroll: true }); } catch(e){} }
  moveTrigger = null;
}

function moveFail(msg){
  moveBusy = false;
  paintMoveOk();
  moveNote.classList.add('bad');
  moveNote.textContent = msg;
}

function doMove(){
  if (!isTeacher() || moveBusy || moveFor < 0 || !moveTo) return;
  var i = moveFor, to = moveTo, from = cls, nm = nameOf(i);
  moveBusy = true;
  paintMoveOk();
  moveNote.classList.remove('bad');
  moveNote.textContent = '옮기는 중… 잠시만 기다려 주세요.';

  waitOutbox(function(){
    fetchPhones(to, function(err, map){
      if (err){ moveFail('옮길 반의 빈자리를 확인하지 못했어요. 잠시 뒤 다시 해 주세요.'); return; }
      var slot = -1;
      for (var k = 0; k < PER; k++){ if (!map[k]){ slot = k; break; } }
      if (slot < 0){ moveFail(to + '반에 빈 자리가 없어요. 다른 반을 골라 주세요.'); return; }

      fetchSlotRows(from, i, function(err2, rows){
        if (err2){ moveFail('학생 기록을 불러오지 못했어요. 잠시 뒤 다시 해 주세요.'); return; }
        var src = overlayPending(rows || [], from, i);
        if (!src.length){ moveFail('옮길 기록을 찾지 못했어요. 새로고침한 뒤 다시 해 보세요.'); return; }

        var srcPrefix = classPrefixOf(from), dstPrefix = classPrefixOf(to);
        var dst = src.map(function(r){ return { key: rekeyTo(srcPrefix, dstPrefix, r.key, i, slot), value: r.value }; });
        var srcKeys = src.map(function(r){ return r.key; });
        moving = true;
        upsertRows(dst, function(err3){
          if (err3){
            moving = false;
            moveFail('옮겨 담지 못했어요 (' + err3.message + '). 잠시 뒤 다시 해 주세요.');
            return;
          }
          /* 새 반에 다 들어간 것을 확인한 뒤에만 원래 반 기록을 지운다 */
          fetchClassKeys(to, function(errV, dstKeys){
            var have = {}, miss = 0;
            for (var k2 = 0; k2 < (dstKeys || []).length; k2++) have[dstKeys[k2]] = true;
            for (var d2 = 0; d2 < dst.length; d2++) if (!have[dst[d2].key]) miss++;
            if (errV || miss){
              moving = false;
              moveFail('옮겨 담은 것이 확인되지 않아 원래 반 기록은 그대로 두었어요. 잠시 뒤 다시 해 주세요.' +
                       (miss ? ' (' + miss + '개 확인 안 됨)' : ''));
              return;
            }
            deleteKeys(srcKeys, function(err4){
              moving = false;
              for (var s = 0; s < srcKeys.length; s++){ delete memStore[srcKeys[s]]; delete kvMeta[srcKeys[s]]; }
              if (err4){
                closeMove();
                fullLoad().then(repaintBoard);
                toast('새 반에는 옮겼지만 원래 반 기록을 지우지 못했어요. 새로고침해 확인해 주세요.', 5200);
                return;
              }
              closeMove();
              fullLoad().then(repaintBoard);
              toast(nm + ' 학생을 ' + to + '반으로 옮겼어요.', 4000);
            });
          });
        });
      });
    });
  }, 40);
}

/* ── 내보내기: 확인 창(묻고 [취소]·[내보내기])에서 한 번 더 확인하고 그 자리의 기록을 모두 지운다 ── */
var expFor = -1, expIsOpen = false, expTrigger = null, expBusy = false;
var expModal = $('expModal'), expTitle = $('expTitle'), expOk = $('expOk'), expCancel = $('expCancel');

/* 학생 카드의 「내보내기」 → 바로 지우지 않고 확인 창을 연다 */
function resetRegistration(i){
  if (!isTeacher() || moving || expIsOpen) return;
  var c = cards[i];
  if (!c) return;
  expFor = i;
  expTrigger = c.resetBtn;
  expTitle.textContent = nameOf(i) + ' 학생';
  expBusy = false;
  expOk.disabled = false;
  expOk.textContent = '내보내기';
  expModal.hidden = false;
  expIsOpen = true;
  setTimeout(function(){ try { expCancel.focus({ preventScroll: true }); } catch(e){} }, 50);
}

function closeExport(){
  if (!expIsOpen) return;
  expIsOpen = false;
  expFor = -1;
  expBusy = false;
  expModal.hidden = true;
  if (expTrigger && !expTrigger.hidden){ try { expTrigger.focus({ preventScroll: true }); } catch(e){} }
  expTrigger = null;
}

function doExport(){
  if (!expIsOpen || expBusy || expFor < 0) return;
  var i = expFor, nm = nameOf(i), p = classPrefixOf(cls);
  expBusy = true;
  expOk.disabled = true;
  expOk.textContent = '내보내는 중…';
  /* 입력 중이던 저장 예약도 멈춘다 */
  Object.keys(saveTimers).forEach(function(k){
    if (slotOfKey(p, k) === i){ clearTimeout(saveTimers[k]); delete saveTimers[k]; }
  });
  moving = true;
  waitOutbox(function(){
    fetchClassKeys(cls, function(err, keys){
      if (err){
        moving = false;
        expBusy = false;
        expOk.disabled = false;
        expOk.textContent = '내보내기';
        toast('기록을 지우지 못했어요. 잠시 뒤 다시 해 주세요.', 4400);
        return;
      }
      var mine = keys.filter(function(k){ return slotOfKey(p, k) === i; });
      deleteKeys(mine, function(err2){
        moving = false;
        for (var k = 0; k < mine.length; k++){ delete memStore[mine[k]]; delete kvMeta[mine[k]]; }
        closeExport();
        if (err2){
          fullLoad().then(repaintBoard);
          toast('일부 기록을 지우지 못했어요. 새로고침해 확인해 주세요.', 5000);
          return;
        }
        fullLoad().then(repaintBoard);
        toast(nm + ' 학생을 내보냈어요. 이름·도장·녹음·평가까지 모두 지웠습니다.', 4600);
      });
    });
  }, 40);
}

/* ═══════════════ 선생님: 반 수업 일정 수정 ═══════════════ */
var schedModal = $('schedModal'), schedDayBox = $('schedDays');
var schedStartIn = $('schedStart'), schedEndIn = $('schedEnd');
var schedPreview = $('schedPreview'), schedErr = $('schedErr');
var schedPick = [], schedIsOpen = false, schedTrigger = null;

function buildSchedChips(){
  schedDayBox.textContent = '';
  for (var d = 0; d < 7; d++){
    var b = el('button', 'dchip');
    b.type = 'button';
    b.setAttribute('data-d', String(d));
    b.setAttribute('aria-pressed', 'false');
    b.textContent = DAYS_NAME[d];
    b.addEventListener('click', function(ev){
      var n = parseInt(ev.currentTarget.getAttribute('data-d'), 10);
      var at = schedPick.indexOf(n);
      if (at >= 0) schedPick.splice(at, 1); else schedPick.push(n);
      schedPick.sort(function(a, b){ return a - b; });
      paintSchedChips();
      paintSchedPreview();
    });
    schedDayBox.appendChild(b);
  }
}
function paintSchedChips(){
  var kids = schedDayBox.children;
  for (var i = 0; i < kids.length; i++){
    var on = schedPick.indexOf(parseInt(kids[i].getAttribute('data-d'), 10)) >= 0;
    kids[i].classList.toggle('on', on);
    kids[i].setAttribute('aria-pressed', on ? 'true' : 'false');
  }
}
function paintSchedPreview(){
  var s = hmOK(schedStartIn.value) || SCHED_DEF_START;
  var e = hmOK(schedEndIn.value) || SCHED_DEF_END;
  schedPreview.textContent = (schedPick.length ? schedDaysText(schedPick) + ' ' : '') + schedTimeText({ days: schedPick, start: s, end: e });
}
function schedFail(msg){
  schedErr.textContent = msg;
  schedErr.hidden = false;
}
function openSched(){
  if (!isTeacher() || schedIsOpen) return;
  var sc = schedOf(cls);
  schedPick = sc.days.slice();
  schedStartIn.value = sc.start;
  schedEndIn.value = sc.end;
  $('schedTitle').textContent = clsName() + ' 수업 일정';
  $('schedSub').textContent = '학생 화면에도 이 일정이 함께 보입니다.';
  schedErr.hidden = true;
  paintSchedChips();
  paintSchedPreview();
  schedTrigger = $('weekSchedBtn');
  schedIsOpen = true;
  schedModal.hidden = false;
  setTimeout(function(){ try { $('schedClose').focus({ preventScroll: true }); } catch(e){} }, 50);
}
function closeSched(){
  if (!schedIsOpen) return;
  schedIsOpen = false;
  schedModal.hidden = true;
  schedErr.hidden = true;
  if (schedTrigger && !schedTrigger.hidden){ try { schedTrigger.focus({ preventScroll: true }); } catch(e){} }
  schedTrigger = null;
}
function saveSched(){
  if (!isTeacher() || !schedIsOpen) return;
  if (!schedPick.length){ schedFail('수업 요일을 하나 이상 골라 주세요.'); return; }
  var s = hmOK(schedStartIn.value), e = hmOK(schedEndIn.value);
  if (!s || !e){ schedFail('시작 시간과 끝 시간을 모두 넣어 주세요.'); return; }
  store.set(schedKey(cls), JSON.stringify({ days: schedPick.slice(), start: s, end: e }));
  paintWeekHeader();
  toast(clsName() + ' 수업 일정을 바꿨어요 · ' + schedLine(), 3800);
  closeSched();
}

/* ═══════════════ 반 입장 번호: 학생이 넣는 창 ═══════════════ */
var entryModal = $('entryModal'), entryPinIn = $('entryPin'), entryErr = $('entryErr');
var entryGate = null;      /* { c: 'A', then: function } — 번호를 넣으면 이 일을 이어서 한다 */

/* 창 안의 반 선택 — 지금 쓰는 반(A반·B반·C반 …)을 모두 늘어놓는다 */
function buildEntryClassBar(){
  var bar = $('entryClassBar');
  if (!bar) return;
  bar.textContent = '';
  CLASSES.forEach(function(c){
    var b = el('button', 'cls-chip', '');
    b.type = 'button';
    b.setAttribute('data-cls', c);
    b.setAttribute('role', 'tab');
    b.appendChild(el('span', 'cl-name', className(c)));
    b.addEventListener('click', function(){ pickEntryClass(c); });
    bar.appendChild(b);
  });
  paintEntryClassBar();
}

function paintEntryClassBar(){
  var bar = $('entryClassBar');
  if (!bar) return;
  var kids = bar.children, cur = entryGate ? entryGate.c : '';
  for (var i = 0; i < kids.length; i++){
    var on = kids[i].getAttribute('data-cls') === cur;
    kids[i].classList.toggle('on', on);
    kids[i].setAttribute('aria-selected', on ? 'true' : 'false');
  }
}

function paintEntryPinHead(){
  var c = entryGate ? entryGate.c : cls;
  $('entryTitle').textContent = className(c) + ' 입장 번호';
  entryModal.setAttribute('data-cls', c);
  paintEntryClassBar();
}

/* 창에서 다른 반을 고르면 제목·번호가 그 반 것으로 바뀐다.
   그 반을 이 기기에서 이미 열어 둔 상태면 번호를 다시 묻지 않고 바로 들어간다. */
function pickEntryClass(c){
  if (!entryGate || CLASSES.indexOf(c) < 0 || c === entryGate.c) return;
  if (entryUnlocked(c)){
    entryGate.c = c;
    acceptEntry();
    return;
  }
  entryGate.c = c;
  paintEntryPinHead();
  entryPinIn.value = '';
  entryErr.hidden = true;
  try { entryPinIn.focus(); } catch(e){}
}

function openEntryPin(c, then){
  entryGate = { c: c, then: then };
  $('entrySub').textContent = '반을 확인하고 선생님이 알려 준 4자리 번호를 넣어 주세요.';
  entryPinIn.value = '';
  entryErr.hidden = true;
  $('entryOk').disabled = false;
  buildEntryClassBar();
  paintEntryPinHead();
  entryModal.hidden = false;
  setTimeout(function(){ try { entryPinIn.focus(); } catch(e){} }, 60);
}

function closeEntryPin(){
  entryGate = null;
  entryModal.hidden = true;
  entryPinIn.value = '';
  entryErr.hidden = true;
}

/* 번호를 통과했거나, 이미 열어 둔 반이라 그냥 들어갈 때 — 실제로 들어간 반을 넘긴다 */
function acceptEntry(){
  var g = entryGate;
  entryGate = null;
  entryModal.hidden = true;
  entryPinIn.value = '';
  entryErr.hidden = true;
  if (g && g.then) g.then(g.c);
}

function doEntryPin(){
  var g = entryGate;
  if (!g) return;
  var v = String(entryPinIn.value || '').replace(/[^0-9]/g, '');
  var pin = entryPinOf(g.c);
  if (v !== pin){
    entryErr.textContent = v.length < 4 ? '4자리 번호를 넣어 주세요.' : '번호가 달라요. 선생님께 다시 확인해 주세요.';
    entryErr.hidden = false;
    return;
  }
  remember(entryAuthKey(g.c), pin);   /* 이 기기는 다음부터 바로 들어간다 */
  acceptEntry();
}

/* ═══════════════ 선생님: 반별 입장 번호 설정 ═══════════════ */
var entrySetModal = $('entrySetModal'), entryPinRows = $('entryPinRows'), entrySetErr = $('entrySetErr');
var entrySetOn = false, entrySetTrigger = null, entrySetIn = {};

function buildEntryPinRows(){
  entryPinRows.textContent = '';
  entrySetIn = {};
  CLASSES.forEach(function(c){
    var row = el('div', 'pinrow');
    row.setAttribute('data-cls', c);
    row.appendChild(el('span', 'pinrow-cls', className(c)));
    var inp = document.createElement('input');
    inp.className = 'pinrow-in';
    inp.type = 'tel';
    inp.inputMode = 'numeric';
    inp.maxLength = 4;
    inp.autocomplete = 'off';
    inp.setAttribute('aria-label', c + '반 입장 번호 4자리');
    inp.addEventListener('input', function(){
      inp.value = String(inp.value || '').replace(/[^0-9]/g, '').slice(0, 4);
      inp.dataset.touched = '1';        /* 선생님이 손댄 칸은 저장값으로 덮지 않는다 */
      entrySetErr.hidden = true;
    });
    inp.addEventListener('keydown', function(e){ if (e.key === 'Enter'){ e.preventDefault(); saveEntrySet(); } });
    row.appendChild(inp);
    entrySetIn[c] = inp;
    entryPinRows.appendChild(row);
  });
}

function paintEntryPinRows(){
  CLASSES.forEach(function(c){
    var inp = entrySetIn[c];
    if (!inp) return;
    var pin = entryPinOf(c);
    if (inp.value === pin || inp.dataset.touched === '1') return;
    inp.value = pin;
  });
}

function openEntrySet(){
  if (!isTeacher() || entrySetOn) return;
  entrySetOn = true;
  entrySetTrigger = $('entryBtn');
  entrySetErr.hidden = true;
  buildEntryPinRows();
  paintEntryPinRows();
  entrySetModal.hidden = false;
  setTimeout(function(){ try { (entrySetIn[cls] || entrySetIn.A).focus({ preventScroll: true }); } catch(e){} }, 60);
  /* 저장된 번호가 있으면 그것으로 다시 칠한다 */
  loadEntryPins().then(function(){ if (entrySetOn) paintEntryPinRows(); });
}

function closeEntrySet(){
  if (!entrySetOn) return;
  entrySetOn = false;
  entrySetModal.hidden = true;
  entrySetErr.hidden = true;
  if (entrySetTrigger && !entrySetTrigger.hidden){ try { entrySetTrigger.focus({ preventScroll: true }); } catch(e){} }
  entrySetTrigger = null;
}

function saveEntrySet(){
  if (!isTeacher() || !entrySetOn) return;
  var vals = {}, bad = '';
  CLASSES.forEach(function(c){
    var inp = entrySetIn[c];
    var v = String((inp && inp.value) || '').replace(/[^0-9]/g, '');
    vals[c] = v;
    if (!bad && !/^[0-9]{4}$/.test(v)) bad = className(c) + ' 번호를 4자리 숫자로 넣어 주세요.';
  });
  if (bad){ entrySetErr.textContent = bad; entrySetErr.hidden = false; return; }
  var changed = [];
  CLASSES.forEach(function(c){
    if (vals[c] === entryPinOf(c)) return;
    store.set(entryPinKey(c), vals[c]);
    entryPins[c] = vals[c];
    remember(entryAuthKey(c), '');      /* 이 기기에 기억해 둔 지난 번호는 지운다 */
    changed.push(c);
  });
  if (!changed.length){
    entrySetErr.textContent = '바뀐 번호가 없어요.';
    entrySetErr.hidden = false;
    return;
  }
  toast('반별 입장 번호를 바꿨어요 · ' + changed.map(className).join('·'), 4600);
  closeEntrySet();
}

/* ═══════════════ 선생님: 반 관리 (반 이름 짓기 · 반 늘리기 · 빈 반 정리) ═══════════════ */
var classMgrModal = $('classMgrModal'), classMgrRows = $('classMgrRows'), classMgrErr = $('classMgrErr');
var classMgrOn = false, classMgrTrigger = null;
var classMgrDraft = [];      /* [{ id: 'D', name: '화요 기타반', del: false }] */

function openClassMgr(){
  if (!isTeacher() || classMgrOn) return;
  classMgrDraft = CLASSES.map(function(c){ return { id: c, name: className(c), del: false }; });
  classMgrOn = true;
  classMgrTrigger = $('classMgrBtn');
  classMgrErr.hidden = true;
  renderClassMgr();
  classMgrModal.hidden = false;
  setTimeout(function(){
    try { classMgrRows.querySelector('.cname-in').focus({ preventScroll: true }); } catch(e){}
  }, 60);
}

function closeClassMgr(){
  if (!classMgrOn) return;
  classMgrOn = false;
  classMgrModal.hidden = true;
  classMgrErr.hidden = true;
  if (classMgrTrigger && !classMgrTrigger.hidden){ try { classMgrTrigger.focus({ preventScroll: true }); } catch(e){} }
  classMgrTrigger = null;
}

function classMgrFail(msg){
  classMgrErr.textContent = msg;
  classMgrErr.hidden = false;
}

/* 초안에서 아직 쓰지 않는 첫 반(A→J). 다 쓰면 빈 글자 */
function nextFreeClassId(){
  for (var i = 0; i < CLASS_IDS.length; i++){
    var id = CLASS_IDS[i], used = false;
    for (var k = 0; k < classMgrDraft.length; k++){
      if (classMgrDraft[k].id === id && !classMgrDraft[k].del) used = true;
    }
    if (!used) return id;
  }
  return '';
}

/* 화면에 적힌 이름을 초안으로 옮긴다 — 반을 더하거나 지우기로 표시할 때 적던 이름이 사라지지 않게 */
function syncClassMgrDraft(){
  classMgrDraft.forEach(function(row){
    var inp = classMgrRows.querySelector('.cname-in[data-cls="' + row.id + '"]');
    if (inp) row.name = String(inp.value || '');
  });
}

function renderClassMgr(){
  syncClassMgrDraft();          /* 다시 그리기 전에 지금 적힌 이름을 초안으로 옮긴다 */
  classMgrRows.textContent = '';
  classMgrDraft.forEach(function(row){
    var wrap = el('div', 'cname-row' + (row.del ? ' dropped' : ''));
    wrap.setAttribute('data-cls', row.id);
    wrap.appendChild(el('span', 'cname-id', row.id));
    var inp = document.createElement('input');
    inp.className = 'cname-in';
    inp.type = 'text';
    inp.maxLength = 12;
    inp.autocomplete = 'off';
    inp.value = row.name;
    inp.setAttribute('data-cls', row.id);
    inp.setAttribute('aria-label', className(row.id) + ' 이름');
    inp.addEventListener('input', function(){ classMgrErr.hidden = true; });
    inp.addEventListener('keydown', function(e){ if (e.key === 'Enter'){ e.preventDefault(); saveClassMgr(); } });
    wrap.appendChild(inp);
    var del = el('button', 'cdel', row.del ? '되돌리기' : '지우기');
    del.type = 'button';
    del.setAttribute('aria-label', row.id + '반 ' + (row.del ? '지우기 취소' : '지우기'));
    del.addEventListener('click', function(){
      if (row.del){ row.del = false; classMgrErr.hidden = true; renderClassMgr(); return; }
      askDropClass(row);
    });
    wrap.appendChild(del);
    classMgrRows.appendChild(wrap);
  });
  paintClassMgrAdd();
}

function paintClassMgrAdd(){
  var add = $('classMgrAdd');
  if (!add) return;
  var free = nextFreeClassId();
  add.hidden = !free;
  add.disabled = !free;
  add.textContent = free ? ('＋ 반 추가 (' + free + '반)') : '반은 10개까지 만들 수 있어요';
}

/* 학생이 있는 반은 지우지 않는다 — 먼저 다른 반으로 옮기게 안내한다 */
function askDropClass(row){
  if (row.del) return;
  var live = 0;
  classMgrDraft.forEach(function(r){ if (!r.del) live++; });
  if (live <= 1){ classMgrFail('반이 하나는 있어야 해요.'); return; }
  fetchPhones(row.id, function(err, map){
    if (err){ classMgrFail('학생 명단을 확인하지 못했어요. 연결을 확인하고 다시 눌러 주세요.'); return; }
    var n = PER - emptyCountOf(map);
    if (n > 0){
      classMgrFail(className(row.id) + '에 학생 ' + n + '명이 있어 지울 수 없어요. 먼저 다른 반으로 옮겨 주세요.');
      return;
    }
    row.del = true;
    classMgrErr.hidden = true;
    renderClassMgr();
  });
}

function addClassRow(){
  var id = nextFreeClassId();
  if (!id){ classMgrFail('반은 10개까지 만들 수 있어요.'); return; }
  classMgrDraft.push({ id: id, name: id + '반', del: false });
  classMgrErr.hidden = true;
  renderClassMgr();
  var inp = classMgrRows.querySelector('.cname-in[data-cls="' + id + '"]');
  if (inp){
    try { inp.focus({ preventScroll: true }); inp.select(); } catch(e){}
    try {
      var sheet = classMgrModal.querySelector('.esheet');
      if (sheet) sheet.scrollTop = sheet.scrollHeight;
      inp.scrollIntoView({ block: 'center' });
    } catch(e){}
  }
}

function saveClassMgr(){
  if (!isTeacher() || !classMgrOn) return;
  var kept = [], names = {};
  classMgrDraft.forEach(function(row){
    if (row.del) return;
    var inp = classMgrRows.querySelector('.cname-in[data-cls="' + row.id + '"]');
    var raw = String((inp ? inp.value : row.name) || '').replace(/\s+/g, ' ').trim().slice(0, 12);
    kept.push(row.id);
    names[row.id] = raw || (row.id + '반');
  });
  if (!kept.length){ classMgrFail('반이 하나는 있어야 해요.'); return; }
  var listChanged = kept.join(',') !== CLASSES.join(',');
  var renamed = [];
  kept.forEach(function(id){ if (className(id) !== names[id]) renamed.push(id); });
  if (!listChanged && !renamed.length){
    classMgrFail('바뀐 것이 없어요. 반 이름을 고치거나 반을 더해 주세요.');
    return;
  }
  renamed.forEach(function(id){ store.set(classNameKey(id), names[id]); });
  if (listChanged) store.set(classesListKey(), JSON.stringify(kept));
  CLASSES = kept.slice(0);
  classNames = names;
  if (CLASSES.indexOf(cls) < 0) cls = CLASSES[0];
  closeClassMgr();
  rebuildClassUI();
  toast('반을 정리했어요 · ' + CLASSES.map(className).join('·'), 4600);
}

/* 반 목록·이름이 바뀐 뒤 화면 전체를 다시 그린다 */
function rebuildClassUI(){
  if (CLASSES.indexOf(cls) < 0) cls = CLASSES[0];
  buildAllCards();
  buildClassBar();
  buildLandBars();
  loadClassCounts();
  paintWeekHeader();
  paintWho();
  paintDemo();
  if (!isTeacher()) return;
  fullLoad().then(function(){
    layoutRoster();
    paintWeekHeader();
    paintAll();
    placePractice();
    paintWho();
    paintDemo();
    if (monthOn) paintMonth();
  });
}

/* ═══════════════ 반 · 보기 전환 · 시작 ═══════════════ */
function buildClassBar(){
  ['classBar'].forEach(function(id){
    var bar = $(id);
    if (!bar) return;
    bar.textContent = '';
    CLASSES.forEach(function(c){
      var b = makeClsChip(c, function(){ setClass(c); });
      bar.appendChild(b);
      setChipCount(b);
    });
  });
}
function paintClassBar(){
  ['classBar'].forEach(function(id){
    var bar = $(id);
    if (!bar) return;
    var kids = bar.children;
    for (var i = 0; i < kids.length; i++){
      var on = kids[i].getAttribute('data-cls') === cls;
      kids[i].classList.toggle('on', on);
      kids[i].setAttribute('aria-selected', on ? 'true' : 'false');
      setChipCount(kids[i]);
    }
  });
}
function setClass(c){
  if (CLASSES.indexOf(c) < 0 || c === cls) return;
  resetDemoView();
  useClass(c);
  if (isTeacher()){
    fullLoad().then(function(){
      layoutRoster();
      paintWeekHeader();
      paintAll();
      placePractice();
      paintWho();
      paintDemo();
      if (monthOn) paintMonth();
    });
    return;
  }
  /* 학생은 다른 반으로 옮기면 다시 들어와야 한다 */
  leaveToLanding();
}

/* 반을 바꾸면 이전 반의 영상·자료 화면은 바로 닫는다 */
function resetDemoView(){
  if (expIsOpen) closeExport();
  videoOpen = false;
  videoOwnCollapsed = false;
  demoPos = 0;
  demoPlaying = false;
  videoFormOpen = false;
  filesFormOpen = false;
  titleEditOpen = false;
  descOpen = false;
  videoDelArmed = false;
  clearTimeout(videoDelTimer);
  if (demoVid){ try { demoVid.pause(); } catch(e){} demoVid = null; }
  closeDemoLightbox();
}

function setView(v){
  monthOn = (v === 'month');
  $('viewWeek').hidden = monthOn;
  $('viewMonth').hidden = !monthOn;
  $('weekHead').hidden = monthOn;
  $('tabWeek').classList.toggle('on', !monthOn);
  $('tabMonth').classList.toggle('on', monthOn);
  $('tabWeek').setAttribute('aria-selected', monthOn ? 'false' : 'true');
  $('tabMonth').setAttribute('aria-selected', monthOn ? 'true' : 'false');
  if (monthOn){
    paintMonth();
    window.scrollTo(0, 0);
  } else {
    paintWeekHeader();
    paintAll();
    placePractice();
    window.scrollTo(0, 0);
  }
}

function autoLogin(){
  if (identity()) return Promise.resolve(false);
  var role = recall('guitar_last_role');
  var slot = recall('guitar_my_slot');
  var phone = normPhone(recall('guitar_auth_phone'));
  if (role === 'teacher' && recall('guitar_teacher_ok') === '1'){
    setIdentity('teacher');
    return Promise.resolve(false);
  }
  if (role === 'student' && slot){
    var p = String(slot).split(':');
    if (p.length === 2 && CLASSES.indexOf(p[0]) >= 0){
      var idx = parseInt(p[1], 10);
      var switched = (p[0] !== cls);
      if (switched){ cls = p[0]; paintClassBar(); buildAllCards(); }
      if (idx >= 0 && idx < PER && phoneOf(idx) && phoneOf(idx) === phone){
        /* 선생님이 그 반 입장 번호를 바꿨으면 이 기기도 새 번호를 넣어야 한다 */
        if (entryPinsOk && !entryUnlocked(p[0])) return Promise.resolve(false);
        setIdentity(String(idx));
        return switched ? fullLoad().then(function(){ return true; }) : Promise.resolve(false);
      }
    }
  }
  return Promise.resolve(false);
}

function boot(){
  var c0 = recall('guitar_class');
  if (c0 && CLASS_IDS.indexOf(c0) >= 0) cls = c0;
  /* 지난번에 들어왔던 기기면 수첩으로, 처음이면 깨끗한 입장 화면으로
     (반 목록을 읽는 동안 화면이 비어 있지 않게 먼저 그린다) */
  var role0 = recall('guitar_last_role');
  if (role0 === 'teacher' || role0 === 'student') showSheet();
  else showLanding('home');
  /* 반 목록(classes:list)을 먼저 읽어야 반 칩·반 이름·저장 접두어가 맞는다 */
  loadClasses().then(function(){
    if (c0 && CLASSES.indexOf(c0) >= 0) cls = c0;
    else if (CLASSES.indexOf(cls) < 0) cls = CLASSES[0];
    bootClasses();
  });
}

function bootClasses(){
  buildClassBar();
  buildLandBars();
  loadClassCounts();
  buildAllCards();
  buildPractice();
  buildEvalGrid();
  buildSchedChips();
  paintWho();
  paintWeekHeader();
  setView('week');

  fullLoad()
    .then(function(){ return loadEntryPins(); })
    .then(autoLogin)
    .then(function(){
      layoutRoster();
      paintWeekHeader();
      paintAll();
      placePractice();
      paintWho();
      paintDemo();
      if (monthOn) paintMonth();
      /* 이미 반을 고르거나 선생님 화면을 여는 중이면 그 화면을 그대로 둔다 */
      if (identity()) showSheet();
      else if (landScreen === '' || landScreen === 'home') showLanding('home');
      try { document.documentElement.setAttribute('data-boot', 'ready'); } catch(e){}
    })
    .catch(function(err){ try { console.error('boot', err); } catch(e){} });

  setInterval(function(){
    if (document.visibilityState !== 'visible') return;
    pollOnce(function(){ repaintAfterSync(); });
  }, POLL_MS);

  document.addEventListener('visibilitychange', function(){
    if (document.visibilityState === 'visible'){
      pollOnce(function(){ repaintAfterSync(); });
    }
  });
  window.addEventListener('focus', function(){
    pollOnce(function(){ repaintAfterSync(); });
  });
  setInterval(function(){
    if (!pracEl || !pracEl.parentNode || pr.who < 0) return;
    if (cntOf(pr.who, todayKey) < 1) return;
    paintPractice();
  }, 30000);
}

function repaintAfterSync(){
  var rebuilt = layoutRoster();
  paintWeekHeader();
  paintAll();
  if (rebuilt) placePractice();
  paintWho();
  if (monthOn) paintMonth();
}

/* 이벤트 단단 */
$('changeMe').addEventListener('click', leaveToLanding);

/* ── 내보내기 확인 창 ── */
expOk.addEventListener('click', doExport);
expCancel.addEventListener('click', closeExport);
$('expClose').addEventListener('click', closeExport);
expModal.addEventListener('click', function(ev){ if (ev.target === expModal) closeExport(); });
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !expModal.hidden){ ev.preventDefault(); closeExport(); }
});

/* ── 반 옮기기 시트 ── */
moveOk.addEventListener('click', doMove);
$('moveCancel').addEventListener('click', closeMove);
$('moveClose').addEventListener('click', closeMove);
moveModal.addEventListener('click', function(ev){ if (ev.target === moveModal) closeMove(); });
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !moveModal.hidden){ ev.preventDefault(); closeMove(); }
});

/* ── 반 수업 일정 시트 ── */
$('weekSchedBtn').addEventListener('click', openSched);
$('schedSave').addEventListener('click', saveSched);
$('schedCancel').addEventListener('click', closeSched);
$('schedClose').addEventListener('click', closeSched);
schedModal.addEventListener('click', function(ev){ if (ev.target === schedModal) closeSched(); });
['input', 'change'].forEach(function(evName){
  schedStartIn.addEventListener(evName, function(){ schedErr.hidden = true; paintSchedPreview(); });
  schedEndIn.addEventListener(evName, function(){ schedErr.hidden = true; paintSchedPreview(); });
});
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !schedModal.hidden){ ev.preventDefault(); closeSched(); }
});

/* ── 반 입장 번호: 학생이 넣는 창 ── */
$('entryOk').addEventListener('click', doEntryPin);
$('entryCancel').addEventListener('click', closeEntryPin);
$('entryClose').addEventListener('click', closeEntryPin);
entryModal.addEventListener('click', function(ev){ if (ev.target === entryModal) closeEntryPin(); });
entryPinIn.addEventListener('input', function(){
  entryPinIn.value = String(entryPinIn.value || '').replace(/[^0-9]/g, '').slice(0, 4);
  entryErr.hidden = true;
});
entryPinIn.addEventListener('keydown', function(e){ if (e.key === 'Enter'){ e.preventDefault(); doEntryPin(); } });
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !entryModal.hidden){ ev.preventDefault(); closeEntryPin(); }
});

/* ── 반 입장 번호: 선생님 설정 창 ── */
$('entryBtn').addEventListener('click', openEntrySet);
$('entrySetSave').addEventListener('click', saveEntrySet);
$('entrySetCancel').addEventListener('click', closeEntrySet);
$('entrySetClose').addEventListener('click', closeEntrySet);
entrySetModal.addEventListener('click', function(ev){ if (ev.target === entrySetModal) closeEntrySet(); });
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !entrySetModal.hidden){ ev.preventDefault(); closeEntrySet(); }
});

/* ── 반 관리 시트 ── */
$('classMgrBtn').addEventListener('click', openClassMgr);
$('classMgrSave').addEventListener('click', saveClassMgr);
$('classMgrCancel').addEventListener('click', closeClassMgr);
$('classMgrClose').addEventListener('click', closeClassMgr);
$('classMgrAdd').addEventListener('click', addClassRow);
classMgrModal.addEventListener('click', function(ev){ if (ev.target === classMgrModal) closeClassMgr(); });
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !classMgrModal.hidden){ ev.preventDefault(); closeClassMgr(); }
});

/* ── 입장 화면 ── */
$('lGoReg').addEventListener('click', startLandReg);
$('lGoReg2').addEventListener('click', startLandReg);
$('lGoOpen').addEventListener('click', function(){
  enterClass(cls, function(got){ adoptLandClass(got); showLanding('open'); });
});
$('lGoTeacher').addEventListener('click', function(){
  $('lTPin').value = '';
  $('lTErr').hidden = true;
  showLanding('teacher');
  setTimeout(function(){ try { $('lTPin').focus(); } catch(e){} }, 60);
});
$('lRegBack').addEventListener('click', function(){ showLanding('home'); });
$('lOpenBack').addEventListener('click', function(){ showLanding('home'); });
$('lTBack').addEventListener('click', function(){ showLanding('home'); });
$('lAuthBack').addEventListener('click', function(){ showLanding('open'); });
$('lRegOk').addEventListener('click', doLandRegister);
$('lRegName').addEventListener('keydown', function(e){ if (e.key === 'Enter'){ e.preventDefault(); doLandRegister(); } });
$('lRegPhone').addEventListener('keydown', function(e){ if (e.key === 'Enter'){ e.preventDefault(); doLandRegister(); } });
$('lAuthOk').addEventListener('click', doLandAuth);
$('lAuthPhone').addEventListener('keydown', function(e){ if (e.key === 'Enter'){ e.preventDefault(); doLandAuth(); } });
$('lTOk').addEventListener('click', doLandTeacher);
$('lTPin').addEventListener('keydown', function(e){ if (e.key === 'Enter'){ e.preventDefault(); doLandTeacher(); } });
$('tabWeek').addEventListener('click', function(){ if (monthOn) setView('week'); });
$('tabMonth').addEventListener('click', function(){ if (!monthOn) setView('month'); });
$('prevWeek').addEventListener('click', function(){
  weekOffset = Math.max(-260, weekOffset - 1);
  sess.set('week:offset', String(weekOffset));
  buildWeek(); paintWeekHeader(); paintAll(); placePractice(); window.scrollTo(0, 0);
});
$('nextWeek').addEventListener('click', function(){
  weekOffset = Math.min(260, weekOffset + 1);
  sess.set('week:offset', String(weekOffset));
  buildWeek(); paintWeekHeader(); paintAll(); placePractice(); window.scrollTo(0, 0);
});
$('backToday').addEventListener('click', function(){
  weekOffset = 0;
  sess.set('week:offset', '0');
  buildWeek(); paintWeekHeader(); paintAll(); placePractice(); window.scrollTo(0, 0);
});
$('prevMonth').addEventListener('click', function(){
  mCur = new Date(mCur.getFullYear(), mCur.getMonth() - 1, 1);
  paintMonth();
});
$('nextMonth').addEventListener('click', function(){
  mCur = new Date(mCur.getFullYear(), mCur.getMonth() + 1, 1);
  paintMonth();
});
$('refreshBtn').addEventListener('click', function(){
  toast('새로 불러오는 중…', 1600);
  fullLoad().then(function(){
    repaintAfterSync();
    if (lastLoadOk === false) toast('불러오지 못했어요 · 연결을 확인하고 다시 눌러 주세요', 2600);
    else toast('새로 불러왔어요.', 1800);
  });
});

boot();
})();
