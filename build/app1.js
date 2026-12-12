(function(){
'use strict';

/* ═══════════════ 공용 설정 ═══════════════ */
var SUPA_URL = 'https://iprekzbmihikvpabeems.supabase.co';
var SUPA_KEY = 'sb_publishable_iux0uH1posnEOJhbFl8UbQ_lMARmWXB';
var TABLE = SUPA_URL + '/rest/v1/kv_store';

var NS = '';                      /* 저장소 키 이름 공간 — 백승국 님 사본은 'baek:' */
var CLASS_IDS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J'];   /* 반은 최대 10개 */
var CLASSES = ['A', 'B', 'C'];    /* 지금 쓰는 반 — kv_store classes:list (없으면 A·B·C) */
var classNames = {};              /* 반 표시 이름 — kv_store c:{반}:name (없으면 '{반}반') */
/* 화면에 보이는 반 이름 — 선생님이 지은 이름이 있으면 그것 */
function className(id){
  var n = classNames[id];
  n = (n == null ? '' : String(n)).trim();
  return n || (id + '반');
}
function classesListKey(){ return NS + 'classes:list'; }
function classNameKey(id){ return NS + 'c:' + id + ':name'; }
/* 반 입장 번호 기본값: A 1111 · B 2222 … I 9999 · J 0000 */
function entryDefPin(id){
  var i = CLASS_IDS.indexOf(id);
  if (i < 0) return '1111';
  if (i >= 9) return '0000';
  var d = String(i + 1);
  return d + d + d + d;
}
var PER = 20;
var DAYS_NAME = ['월','화','수','목','금','토','일'];
var LEGACY_HW = '하루 20분 · 코드 전환 50번';   /* 예전 기본값으로 저장된 값은 빈 과제로 본다(DB는 건드리지 않음) */
var MAX_BYTES = 500 * 1024;
var MAX_LABEL = '500KB';
var MAX_NOTE = 60;
var REC_MAX_MS = 45000;
var STAMP_GAP_MS = 3600000;
var PIN_DEFAULT = '2561';
var POLL_MS = 15000;
var FULL_EVERY = 4;              /* 폴 4번에 한 번은 전체 다시 읽기(삭제 반영) */

/* ═══════════════ 작은 도구 ═══════════════ */
function $(id){ return document.getElementById(id); }
function el(tag, cls, text){
  var n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
}
function pad(n){ return n < 10 ? '0' + n : '' + n; }
function dkey(d){ return d.getFullYear() + '-' + pad(d.getMonth()+1) + '-' + pad(d.getDate()); }
function mkey(d){ return d.getFullYear() + '-' + pad(d.getMonth()+1); }
function mondayOf(base){
  var d = new Date(base.getFullYear(), base.getMonth(), base.getDate());
  var w = (d.getDay() + 6) % 7;
  d.setDate(d.getDate() - w);
  return d;
}
function addDays(d, n){
  var x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  x.setDate(x.getDate() + n);
  return x;
}
function normPhone(v){ return String(v === null || v === undefined ? '' : v).replace(/[^0-9]/g, ''); }
function fmtPhone(p){
  p = normPhone(p);
  if (!p) return '';
  if (p.length === 11) return p.slice(0,3) + '-' + p.slice(3,7) + '-' + p.slice(7);
  if (p.length === 10) return p.slice(0,3) + '-' + p.slice(3,6) + '-' + p.slice(6);
  return p;
}
function maskPhone(p){
  var d = normPhone(p);
  if (d.length < 7) return d ? '****' : '';
  return fmtPhone(d).replace(/^([0-9]{2,3})-([0-9]{3,4})-/, function(m, a){ return a + '-****-'; });
}
function fmtKB(bytes){
  var kb = bytes / 1024;
  if (kb >= 1024) return (kb / 1024).toFixed(1) + 'MB';
  return Math.max(1, Math.round(kb)) + 'KB';
}
function dataBytes(url){ return Math.round(String(url || '').length * 3 / 4); }
function fmtDur(sec){
  if (!isFinite(sec) || sec < 0) return '0:00';
  return Math.floor(sec / 60) + ':' + pad(Math.floor(sec % 60));
}
function fmtWhen(iso){
  if (!iso) return '';
  var d = new Date(iso);
  if (isNaN(d.getTime())) return '';
  return (d.getMonth()+1) + '/' + d.getDate() + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
}

/* 입력칸(textarea)을 글자 길이에 맞춰 늘린다 — 세로 화면에서 글이 잘리지 않게
   field-sizing:content 를 아는 브라우저에서는 높이를 비워 두는 편이 안전하다:
   글꼴이 커져도(휴대폰 큰 글꼴) 브라우저가 스스로 높이를 다시 잡아 준다. */
function fitGrow(ta){
  if (!ta) return;
  var cs = window.getComputedStyle ? window.getComputedStyle(ta) : null;
  if (cs && cs.fieldSizing === 'content'){ ta.style.height = ''; return; }
  ta.style.height = 'auto';
  var border = ta.offsetHeight - ta.clientHeight;
  var h = ta.scrollHeight + (border > 0 ? border : 0);
  if (h > 0) ta.style.height = h + 'px';
}

/* ═══════════════ 저장소 (Supabase kv_store + 메모리 캐시) ═══════════════ */
var memStore = {};      /* key -> string  (화면이 읽는 유일한 곳) */
var kvMeta = {};        /* key -> updated_at  (녹음 변경 감지) */
var loadedOnce = false;
var loadedCls = '';      /* fullLoad 로 마지막에 읽어 둔 반 */
var syncing = false;
var moving = false;     /* 반 옮기기·내보내기 작업 중 (폴링 잠시 멈춤) */
var outbox = [];        /* {op:'set'|'del', key, value} */
var sending = false;
var retryTimer = null;
var pollTick = 0;
var lastSyncTs = '';

function hdr(extra){
  var h = { 'apikey': SUPA_KEY, 'Authorization': 'Bearer ' + SUPA_KEY };
  if (extra) for (var k in extra) h[k] = extra[k];
  return h;
}
var store = {
  get: function(k){ return Object.prototype.hasOwnProperty.call(memStore, k) ? memStore[k] : null; },
  set: function(k, v){ memStore[k] = String(v); push({ op:'set', key:k, value:String(v) }); },
  del: function(k){ delete memStore[k]; push({ op:'del', key:k }); }
};
function isPending(k){
  for (var i = 0; i < outbox.length; i++) if (outbox[i].key === k) return true;
  return false;
}
function push(op){
  outbox.push(op);
  setSync('saving');
  pump();
}
function pump(){
  if (sending || !outbox.length) return;
  var op = outbox[0];
  sending = true;
  var req;
  if (op.op === 'del'){
    req = fetch(TABLE + '?key=eq.' + encodeURIComponent(op.key), { method:'DELETE', headers: hdr() });
  } else {
    req = fetch(TABLE + '?on_conflict=key', {
      method:'POST',
      headers: hdr({ 'Content-Type':'application/json', 'Prefer':'resolution=merge-duplicates,return=minimal' }),
      body: JSON.stringify([{ key: op.key, value: op.value, updated_at: new Date().toISOString() }])
    });
  }
  req.then(function(res){
    if (!res.ok) throw new Error('HTTP ' + res.status);
    outbox.shift();
    sending = false;
    if (/:audio:\d+$/.test(op.key)) refreshAudioMeta(op.key);
    setSync(outbox.length ? 'saving' : 'ok');
    pump();
  }).catch(function(){
    sending = false;
    setSync('error');
    clearTimeout(retryTimer);
    retryTimer = setTimeout(pump, 3000);
  });
}
function refreshAudioMeta(key){
  fetch(TABLE + '?select=key,updated_at&key=eq.' + encodeURIComponent(key), { headers: hdr(), cache:'no-store' })
    .then(function(r){ return r.ok ? r.json() : []; })
    .then(function(rows){ if (rows && rows[0]) kvMeta[key] = rows[0].updated_at; })
    .catch(function(){});
}

function setSync(state){
  var note = $('syncNote');
  if (!note) return;
  var cls = 'sync-note';
  var txt = '';
  if (state === 'saving'){ txt = '저장 중…'; }
  else if (state === 'error' || state === 'offline'){ cls += ' bad'; txt = '연결이 끊겼어요 · 다시 시도합니다'; }
  else if (state === 'loading'){ txt = '불러오는 중…'; }
  else if (state === 'ok'){ txt = ''; }
  note.className = cls;
  note.textContent = txt;
}

/* 반 전환·새로고침이 폴링과 겹쳐도 읽기가 사라지지 않게 줄을 세운다.
   (예전에는 읽는 중이면 곧바로 false 를 돌려줘, 그 반의 학생이 아예 안 보였다) */
var loadPromise = null, queuedLoad = null, lastLoadOk = null;
function fullLoad(){
  if (moving) return Promise.resolve(false);
  if (loadPromise){
    if (!queuedLoad){
      var again = function(){ queuedLoad = null; return fullLoad(); };
      queuedLoad = loadPromise.then(again, again);
    }
    return queuedLoad;
  }
  /* 짧은 폴이 도는 중이면 끝날 때까지 기다렸다가 읽는다 */
  if (syncing){
    return new Promise(function(resolve){
      var wait = function(){
        if (syncing){ setTimeout(wait, 120); return; }
        resolve(fullLoad());
      };
      wait();
    });
  }
  loadPromise = fullLoadNow();
  var clear = function(){ loadPromise = null; };
  loadPromise.then(clear, clear);
  return loadPromise;
}

/* 전체 읽기: 고른 반의 모든 키(녹음 본문 제외) + 녹음 정보 */
function fullLoadNow(){
  if (syncing || moving) return Promise.resolve(false);
  syncing = true;
  setSync('loading');
  var changed = false;
  var base = TABLE + '?select=key,value,updated_at&key=like.' + encodeURIComponent(clsPrefix() + '*') + '&key=not.like.' + encodeURIComponent('*audio:*');
  var rows = [];
  function page(offset){
    return fetch(base + '&order=key.asc&limit=1000&offset=' + offset, { headers: hdr(), cache:'no-store' })
      .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function(batch){
        rows = rows.concat(batch);
        if (batch.length === 1000 && offset < 20000) return page(offset + 1000);
      });
  }
  return page(0)
    .then(function(){
      var seen = {};
      for (var i = 0; i < rows.length; i++){
        var row = rows[i];
        if (row.key.indexOf('audio:') >= 0) continue;
        seen[row.key] = true;
        if (row.updated_at && row.updated_at > lastSyncTs) lastSyncTs = row.updated_at;
        if (isPending(row.key)) continue;
        if (memStore[row.key] !== row.value){ memStore[row.key] = row.value; changed = true; }
      }
      /* 이 반에서 사라진 키 정리 */
      Object.keys(memStore).forEach(function(k){
        if (k.indexOf(clsPrefix()) !== 0) return;
        if (k.indexOf('audio:') >= 0) return;
        if (!seen[k] && !isPending(k)){ delete memStore[k]; changed = true; }
      });
      return loadAudioMeta(changed);
    })
    .then(function(ch){
      syncing = false; loadedOnce = true; loadedCls = cls; lastLoadOk = true; setSync('ok');
      return ch;
    })
    .catch(function(){
      syncing = false;
      lastLoadOk = false;
      setSync('error');
      return false;
    });
}

/* 녹음 정보(있음/없음, 시각)만 가볍게 */
function loadAudioMeta(changed){
  return fetch(TABLE + '?select=key,updated_at&key=like.' + encodeURIComponent('*audio:*') + '&key=like.' + encodeURIComponent(clsPrefix() + '*'),
               { headers: hdr(), cache:'no-store' })
    .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function(rows){
      var seen = {};
      for (var i = 0; i < rows.length; i++){
        var row = rows[i];
        if (!/:audio:\d+$/.test(row.key)) continue;
        seen[row.key] = true;
        if (isPending(row.key)) continue;
        if (kvMeta[row.key] !== row.updated_at){
          kvMeta[row.key] = row.updated_at;
          changed = true;
          if (memStore[row.key] !== undefined) delete memStore[row.key];   /* 다음 재생 때 새로 받는다 */
        }
      }
      Object.keys(kvMeta).forEach(function(k){
        if (k.indexOf(clsPrefix()) !== 0) return;
        if (!/:audio:\d+$/.test(k)) return;
        if (!seen[k] && !isPending(k)){ delete kvMeta[k]; delete memStore[k]; changed = true; }
      });
      return changed;
    });
}

/* 짧은 폴: 바뀐 것만 */
function pollOnce(rerender){
  if (syncing || moving) return;
  pollTick++;
  /* 이 반 자료를 아직 못 읽었으면(반 전환 직후 등) 짧은 폴 대신 전체를 읽는다 */
  if (!loadedOnce || loadedCls !== cls || pollTick % FULL_EVERY === 0){ fullLoad().then(function(ch){ if (ch && rerender) rerender(); }); return; }
  syncing = true;
  var changed = false;
  var since = lastSyncTs;
  var url = TABLE + '?select=key,value,updated_at&key=like.' + encodeURIComponent(clsPrefix() + '*') +
            '&key=not.like.' + encodeURIComponent('*audio:*');
  if (since){
    var d = new Date(since); d.setSeconds(d.getSeconds() - 2);
    url += '&updated_at=gt.' + encodeURIComponent(d.toISOString());
  }
  fetch(url + '&limit=1000', { headers: hdr(), cache:'no-store' })
    .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function(rows){
      for (var i = 0; i < rows.length; i++){
        var row = rows[i];
        if (row.updated_at && row.updated_at > lastSyncTs) lastSyncTs = row.updated_at;
        if (isPending(row.key)) continue;
        if (memStore[row.key] !== row.value){ memStore[row.key] = row.value; changed = true; }
      }
      return loadAudioMeta(changed);
    })
    .then(function(ch){
      syncing = false; setSync('ok');
      if (ch && rerender) rerender();
    })
    .catch(function(){ syncing = false; setSync('error'); });
}

/* ═══════════════ 반 · 키 이름 ═══════════════ */
var cls = 'A';
function clsPrefix(){ return 'c:' + cls + ':'; }
function nameKey(i){ return clsPrefix() + 'stu:' + i + ':name'; }
function phoneKey(i){ return clsPrefix() + 'stu:' + i + ':phone'; }
function hwKey(i){ return clsPrefix() + 'stu:' + i + ':hw'; }
function goalKey(i){ return clsPrefix() + 'stu:' + i + ':goal'; }
function qKey(i){ return clsPrefix() + 'stu:' + i + ':q'; }      /* 학생이 남긴 질문 */
function ansKey(i){ return clsPrefix() + 'stu:' + i + ':a'; }    /* 선생님 답변 */
function tickKey(i, date){ return clsPrefix() + 'tick:' + i + ':' + date; }
function cntKey(i, date){ return clsPrefix() + 'cnt:' + i + ':' + date; }
function cntTimeKey(i, date){ return clsPrefix() + 'cntTime:' + i + ':' + date; }
function audioKey(i){ return clsPrefix() + 'audio:' + i; }
function ametaKey(i){ return clsPrefix() + 'ameta:' + i; }
function evalBadgeKey(i, weekStart){ return clsPrefix() + 'eval:' + i + ':' + weekStart + ':badge'; }
function evalNoteKey(i, weekStart){ return clsPrefix() + 'eval:' + i + ':' + weekStart + ':note'; }
function clsName(){ return className(cls); }

/* ═══════════════ 반별 수업 일정 (c:{반}:sched) ═══════════════
   값: {"days":[0,2],"start":"18:00","end":"19:30"}  (days: 월=0 … 일=6)
   저장된 값이 없으면 월요일 오후 6:00–7:30 */
var SCHED_DEF_DAYS = [0];
var SCHED_DEF_START = '18:00';
var SCHED_DEF_END = '19:30';
function schedKey(c){ return 'c:' + (c || cls) + ':sched'; }
function hmOK(v){
  var m = /^(\d{1,2}):(\d{2})$/.exec(String(v === null || v === undefined ? '' : v).trim());
  if (!m) return '';
  var h = parseInt(m[1], 10), mi = parseInt(m[2], 10);
  if (isNaN(h) || isNaN(mi) || h > 23 || mi > 59) return '';
  return pad(h) + ':' + pad(mi);
}
function schedOf(c){
  var days = SCHED_DEF_DAYS.slice(), start = SCHED_DEF_START, end = SCHED_DEF_END;
  var raw = store.get(schedKey(c));
  if (raw){
    var o = null;
    try { o = JSON.parse(raw); } catch(e){ o = null; }
    if (o && typeof o === 'object'){
      if (Object.prototype.toString.call(o.days) === '[object Array]'){
        var picked = [];
        for (var i = 0; i < o.days.length; i++){
          var d = parseInt(o.days[i], 10);
          if (!isNaN(d) && d >= 0 && d <= 6 && picked.indexOf(d) < 0) picked.push(d);
        }
        picked.sort(function(a, b){ return a - b; });
        if (picked.length) days = picked;
      }
      start = hmOK(o.start) || start;
      end = hmOK(o.end) || end;
    }
  }
  return { days: days, start: start, end: end };
}
function hmLabel(hm){
  var p = String(hm || '').split(':');
  var h = parseInt(p[0], 10), mi = p.length > 1 ? p[1] : '00';
  if (isNaN(h)) return { ap: '오후', t: '6:00' };
  var ap = h < 12 ? '오전' : '오후';
  var h12 = h % 12;
  if (h12 === 0) h12 = 12;
  return { ap: ap, t: h12 + ':' + mi };
}
function schedTimeText(sc){
  var a = hmLabel(sc.start), b = hmLabel(sc.end);
  if (a.ap === b.ap) return a.ap + ' ' + a.t + '–' + b.t;
  return a.ap + ' ' + a.t + '–' + b.ap + ' ' + b.t;
}
function schedDaysText(days){
  if (!days || !days.length) return '';
  var names = [];
  for (var i = 0; i < days.length; i++) names.push(DAYS_NAME[days[i]]);
  return names.join('·') + '요일';
}
/* '월요일 오후 6:00–7:30' 처럼 */
function schedLine(c){
  var sc = schedOf(c), d = schedDaysText(sc.days);
  return (d ? d + ' ' : '') + schedTimeText(sc);
}
/* 좁은 화면(210px)용 — '월 오후 6:00–7:30' */
function schedDaysTextShort(days){
  if (!days || !days.length) return '';
  var names = [];
  for (var i = 0; i < days.length; i++) names.push(DAYS_NAME[days[i]]);
  return names.join('·');
}
function schedLineShort(c){
  var sc = schedOf(c), d = schedDaysTextShort(sc.days);
  return (d ? d + ' ' : '') + schedTimeText(sc);
}

/* ═══════════════ 반별 입장 번호 (c:{반}:entry:pin) ═══════════════
   학생이 반을 열 때 넣는 4자리 번호. 반마다 따로 있고 선생님 모드에서 바꾼다.
   저장된 값이 없으면 A반 1111 · B반 2222 · C반 3333 (D 4444 … I 9999 · J 0000).
   이 기기가 어느 반 번호를 넣었는지는 localStorage 에 그 번호 그대로 기억해 두어,
   선생님이 번호를 바꾸면 지난 번호와 달라져 새 번호를 다시 묻게 된다. */
var entryPins = {};        /* DB에서 읽은 반별 번호 (없는 반은 기본값을 쓴다) */
var entryPinsOk = false;   /* DB 읽기에 성공했는지 — 못 읽으면 잠그지 않는다 */

function entryPinKey(c){ return 'c:' + c + ':entry:pin'; }
function entryAuthKey(c){ return 'guitar_entry_' + c; }
function entryPinOf(c){
  var v = entryPins[c];
  v = (v === undefined || v === null) ? '' : String(v).trim();
  return /^[0-9]{4}$/.test(v) ? v : entryDefPin(c);
}
function entrySavedOf(c){ return recall(entryAuthKey(c)); }
function entryUnlocked(c){ var v = entrySavedOf(c); return !!v && v === entryPinOf(c); }

/* 세 반의 번호를 한 번에 읽는다(작은 읽기 1번) */
function loadEntryPins(){
  var rx = /^c:([A-J]):entry:pin$/;
  return fetch(TABLE + '?select=key,value&key=like.' + encodeURIComponent('c:*:entry:pin'),
               { headers: hdr(), cache:'no-store' })
    .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function(rows){
      var p = {};
      for (var i = 0; i < (rows || []).length; i++){
        var m = rx.exec(rows[i].key || '');
        if (m) p[m[1]] = rows[i].value;
      }
      entryPins = p;
      entryPinsOk = true;
      return p;
    })
    .catch(function(){ entryPinsOk = false; return entryPins; });
}

/* ═══════════════ 반 목록 (classes:list · c:{반}:name) ═══════════════
   반은 A~J 열 개까지 쓸 수 있고, 지금 쓰는 반은 kv_store classes:list 에 적는다.
   값이 없으면 예전 그대로 A·B·C 세 반으로 연다. 화면에 보이는 이름은
   c:{반}:name 에서 읽고, 없으면 '{반}반' 이다. */
var classesOk = false;
function parseClassesList(v){
  var out = [], parts = [], raw = String(v == null ? '' : v).trim();
  if (!raw) return out;
  try {
    var j = JSON.parse(raw);
    if (Object.prototype.toString.call(j) === '[object Array]') parts = j;
  } catch(e){ parts = null; }
  if (!parts) parts = raw.split(/[,\s]+/);
  for (var i = 0; i < parts.length && i < 100; i++){
    var id = String(parts[i] == null ? '' : parts[i]).trim().toUpperCase();
    if (CLASS_IDS.indexOf(id) >= 0 && out.indexOf(id) < 0 && out.length < CLASS_IDS.length) out.push(id);
  }
  return out;
}
function applyClasses(ids, names){
  CLASSES = (ids && ids.length) ? ids.slice(0) : ['A', 'B', 'C'];
  classNames = names || {};
  if (CLASSES.indexOf(cls) < 0) cls = CLASSES[0];
}
/* 반 목록과 반 이름을 한 번에 읽는다(작은 읽기 2번). 못 읽으면 A·B·C 기본값 그대로. */
function loadClasses(){
  var rx = new RegExp('^' + NS + 'c:([A-J]):name$');
  var q1 = fetch(TABLE + '?select=key,value&key=eq.' + encodeURIComponent(classesListKey()),
                 { headers: hdr(), cache:'no-store' })
    .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  var q2 = fetch(TABLE + '?select=key,value&key=like.' + encodeURIComponent(NS + 'c:*:name'),
                 { headers: hdr(), cache:'no-store' })
    .then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  return Promise.all([q1, q2])
    .then(function(rs){
      var listRow = rs[0] && rs[0][0];
      var ids = parseClassesList(listRow ? listRow.value : '');
      var nm = {}, rows = rs[1] || [];
      for (var i = 0; i < rows.length; i++){
        var m = rx.exec(rows[i].key || '');
        if (m) nm[m[1]] = String(rows[i].value || '');
      }
      applyClasses(ids, nm);
      classesOk = true;
      return CLASSES;
    })
    .catch(function(){ classesOk = false; return CLASSES; });
}

/* 반 하나를 열기 전 관문 — 이 기기가 그 반의 지금 번호를 넣었으면 그대로 통과.
   창 안에서 다른 반을 고를 수 있으므로, 실제로 들어간 반을 then(반) 으로 알려 준다. */
function enterClass(c, then){
  if (isTeacher()){ then(c); return; }
  loadEntryPins().then(function(){
    if (!entryPinsOk){ then(c); return; }       /* 저장소를 못 읽으면 잠그지 않는다(수첩도 못 여는 상황) */
    if (entryUnlocked(c)){ then(c); return; }
    openEntryPin(c, then);
  });
}

/* ═══════════════ 학생 정보 ═══════════════ */
function phoneOf(i){ return normPhone(store.get(phoneKey(i))); }
function isReg(i){ return !!phoneOf(i); }
function nameOf(i){
  var v = store.get(nameKey(i));
  var t = (v === null ? '' : String(v)).trim();
  return t || ('학생' + (i + 1));
}
function liveName(i){
  if (cards[i] && cards[i].name && canEdit(i)) {
    var t = String(cards[i].name.value || '').trim();
    if (t) return t;
  }
  return nameOf(i);
}
function hwOf(i){
  var v = store.get(hwKey(i));
  if (v === null) return '';
  var t = String(v).trim();
  if (t === LEGACY_HW) return '';   /* 옛 기본 문구는 적힌 과제로 치지 않는다 */
  return String(v);
}
function goalOf(i){
  var v = store.get(goalKey(i));
  var n = (v === null || String(v).trim() === '') ? 3 : parseInt(v, 10);
  if (isNaN(n)) n = 3;
  return Math.max(1, Math.min(9, n));
}
function cntOf(i, date){
  var n = parseInt(store.get(cntKey(i, date)) || '0', 10);
  if (isNaN(n) || n < 0) return 0;
  return Math.min(99, Math.floor(n));
}
function tickOf(i, date){ return !!store.get(tickKey(i, date)); }
function lastStampAt(i, date){
  var v = parseInt(store.get(cntTimeKey(i, date)) || '0', 10);
  if (isNaN(v) || v <= 0) return 0;
  return v;
}
function stampWaitLeft(i, date){
  if (cntOf(i, date) < 1) return 0;
  var t = lastStampAt(i, date);
  if (!t) return 0;
  var left = STAMP_GAP_MS - (Date.now() - t);
  return left <= 0 ? 0 : Math.min(STAMP_GAP_MS, left);
}
function waitText(left, forToast){
  var mins = Math.ceil(left / 60000);
  if (mins <= 1) return forToast ? '잠시 뒤(1분 이내)에' : '1분 이내에';
  return '약 ' + mins + '분 뒤에';
}

/* ═══════════════ 내가 누구인가 ═══════════════ */
var sess = {
  get: function(k){ try { return sessionStorage.getItem(k); } catch(e){ return null; } },
  set: function(k, v){ try { sessionStorage.setItem(k, v); } catch(e){} }
};
var meMem = null;
function identity(){
  var v = sess.get('me');
  return (v === null || v === undefined || v === '') ? meMem : v;
}
function setIdentity(v){ meMem = v; sess.set('me', v === null ? '' : String(v)); }
function isTeacher(){ return identity() === 'teacher'; }
function myIndex(){
  var v = identity();
  if (v === null || v === 'teacher') return -1;
  var n = parseInt(v, 10);
  return (isNaN(n) || n < 0 || n >= PER) ? -1 : n;
}
function canEdit(i){ return isTeacher() || myIndex() === i; }
