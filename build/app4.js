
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
  if (landScreen === 'open') renderLandNames();
  window.scrollTo(0, 0);
}

function showSheet(){
  if ($('landing')) $('landing').hidden = true;
  if ($('sheetEl')) $('sheetEl').hidden = false;
  window.scrollTo(0, 0);
}

function buildLandBars(){
  ['lRegClassBar', 'lOpenClassBar'].forEach(function(id){
    var bar = $(id);
    if (!bar) return;
    bar.textContent = '';
    CLASSES.forEach(function(c){
      var b = el('button', 'cls-chip' + (c === cls ? ' on' : ''), c + '반');
      b.type = 'button';
      b.setAttribute('data-cls', c);
      b.setAttribute('role', 'tab');
      b.setAttribute('aria-selected', c === cls ? 'true' : 'false');
      b.addEventListener('click', function(){ landPickClass(c); });
      bar.appendChild(b);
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
  buildAllCards();
  paintClassBar();
  paintLandBars();
}

function landPickClass(c){
  if (CLASSES.indexOf(c) < 0 || c === cls) return;
  useClass(c);
  if (landScreen === 'open') renderLandNames();
  fullLoad().then(function(){ if (landScreen === 'open') renderLandNames(); });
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
      err.textContent = clsName() + '에는 아직 등록된 이름이 없어요. 아래에서 내 이름을 먼저 등록해 주세요.';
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
  fullLoad().then(put, put);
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


/* 선생님: 학생 등록 해제 (두 번 눌러 확인) */
function resetRegistration(i){
  if (!isTeacher()) return;
  var c = cards[i];
  if (!c) return;
  if (!c.resetBtn._armed){
    c.resetBtn._armed = true;
    c.resetBtn.textContent = '한 번 더 누르면 해제';
    clearTimeout(c.resetBtn._t);
    c.resetBtn._t = setTimeout(function(){
      c.resetBtn._armed = false;
      c.resetBtn.textContent = '등록 해제';
    }, 4000);
    return;
  }
  clearTimeout(c.resetBtn._t);
  c.resetBtn._armed = false;
  c.resetBtn.textContent = '등록 해제';
  var nm = nameOf(i);
  store.del(phoneKey(i));
  toast(nm + ' 님의 등록을 해제했어요. 학생이 다시 등록할 수 있습니다.', 3400);
  layoutRoster();
  paintAll();
  placePractice();
  if (monthOn) paintMonth();
}

/* ═══════════════ 반 · 보기 전환 · 시작 ═══════════════ */
function buildClassBar(){
  ['classBar'].forEach(function(id){
    var bar = $(id);
    if (!bar) return;
    bar.textContent = '';
    CLASSES.forEach(function(c){
      var b = el('button', 'cls-chip' + (c === cls ? ' on' : ''), c + '반');
      b.type = 'button';
      b.setAttribute('data-cls', c);
      b.setAttribute('role', 'tab');
      b.setAttribute('aria-selected', c === cls ? 'true' : 'false');
      b.addEventListener('click', function(){ setClass(c); });
      bar.appendChild(b);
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
    }
  });
}
function setClass(c){
  if (CLASSES.indexOf(c) < 0 || c === cls) return;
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
        setIdentity(String(idx));
        return switched ? fullLoad().then(function(){ return true; }) : Promise.resolve(false);
      }
    }
  }
  return Promise.resolve(false);
}

function boot(){
  var c0 = recall('guitar_class');
  if (c0 && CLASSES.indexOf(c0) >= 0) cls = c0;
  buildClassBar();
  buildLandBars();
  buildAllCards();
  buildPractice();
  buildEvalGrid();
  paintWho();
  paintWeekHeader();
  setView('week');

  /* 지난번에 들어왔던 기기면 수첩으로, 처음이면 깨끗한 입장 화면으로 */
  var role0 = recall('guitar_last_role');
  if (role0 === 'teacher' || role0 === 'student') showSheet();
  else showLanding('home');

  fullLoad()
    .then(autoLogin)
    .then(function(){
      layoutRoster();
      paintWeekHeader();
      paintAll();
      placePractice();
      paintWho();
      paintDemo();
      if (monthOn) paintMonth();
      if (identity()) showSheet(); else showLanding('home');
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

/* ── 입장 화면 ── */
$('lGoReg').addEventListener('click', startLandReg);
$('lGoReg2').addEventListener('click', startLandReg);
$('lGoOpen').addEventListener('click', function(){ showLanding('open'); });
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
  fullLoad().then(function(){ repaintAfterSync(); toast('새로 불러왔어요.', 1800); });
});

boot();
})();
