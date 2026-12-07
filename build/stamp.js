  var BADGES = [
    { id:'great',  text:'참 잘했어요',       short:'참 잘했어요', rot:'-9deg' },
    { id:'good',   text:'수고했어요',        short:'수고했어요', rot:'-6deg' },
    { id:'effort', text:'조금 더 분발하세요', short:'조금만 더!', rot:'-12deg' },
    { id:'pity',   text:'아쉽네요',          short:'아쉽네요~', rot:'-7deg' }
  ];

  /* ── 평가 고무도장 그림 (인라인 SVG) ── */
  var INK = (function(){
    function f(n){ return (Math.round(n * 100) / 100).toString(); }
    function pt(cx, cy, r, a){ return [cx + r*Math.cos(a), cy + r*Math.sin(a)]; }
    /* 꽃잎(톱니) 테두리 – 바깥으로 부푼 호를 이어 붙임 */
    function scallop(cx, cy, r, n){
      var d = '', i, a0, p0, p1, chord;
      for (i = 0; i < n; i++){
        a0 = -Math.PI/2 + i * (2*Math.PI/n);
        p0 = pt(cx, cy, r, a0);
        p1 = pt(cx, cy, r, a0 + 2*Math.PI/n);
        chord = Math.hypot(p1[0]-p0[0], p1[1]-p0[1]);
        d += (i === 0 ? 'M' + f(p0[0]) + ' ' + f(p0[1]) : '') +
             'A' + f(chord*0.72) + ' ' + f(chord*0.72) + ' 0 0 1 ' + f(p1[0]) + ' ' + f(p1[1]);
      }
      return d + 'Z';
    }
    /* 구름(물결) 테두리 */
    function cloud(cx, cy, rx, ry, angs, bump){
      var P = [], i, a, d, p0, p1, chord;
      for (i = 0; i < angs.length; i++){
        a = angs[i] * Math.PI/180;
        P.push([cx + rx*Math.cos(a), cy + ry*Math.sin(a)]);
      }
      P.push(P[0]);
      d = 'M' + f(P[0][0]) + ' ' + f(P[0][1]);
      for (i = 0; i < P.length-1; i++){
        p0 = P[i]; p1 = P[i+1];
        chord = Math.hypot(p1[0]-p0[0], p1[1]-p0[1]);
        d += 'A' + f(chord*bump[i % bump.length]) + ' ' + f(chord*bump[i % bump.length]) +
             ' 0 0 1 ' + f(p1[0]) + ' ' + f(p1[1]);
      }
      return d + 'Z';
    }
    function star(cx, cy, R, r, rot){
      var d = '', i, a, rad;
      for (i = 0; i < 10; i++){
        a = -Math.PI/2 + rot + i * Math.PI/5;
        rad = (i % 2) ? r : R;
        d += (i ? 'L' : 'M') + f(cx + rad*Math.cos(a)) + ' ' + f(cy + rad*Math.sin(a));
      }
      return d + 'Z';
    }
    function spark(cx, cy, s){
      var r2 = s * 0.26;
      return 'M' + f(cx) + ' ' + f(cy-s) +
        'Q' + f(cx+r2) + ' ' + f(cy-r2) + ' ' + f(cx+s) + ' ' + f(cy) +
        'Q' + f(cx+r2) + ' ' + f(cy+r2) + ' ' + f(cx) + ' ' + f(cy+s) +
        'Q' + f(cx-r2) + ' ' + f(cy+r2) + ' ' + f(cx-s) + ' ' + f(cy) +
        'Q' + f(cx-r2) + ' ' + f(cy-r2) + ' ' + f(cx) + ' ' + f(cy-s) + 'Z';
    }
    function note(cx, cy, s, rot){
      var g = '<g transform="translate(' + f(cx) + ' ' + f(cy) + ') rotate(' + rot + ') scale(' + s + ')"' +
              ' fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">';
      g += '<ellipse cx="-6" cy="9" rx="5.6" ry="4.2" fill="currentColor" stroke="none" transform="rotate(-18 -6 9)"/>';
      g += '<path d="M0 9V-13" stroke-width="2.4"/>';
      g += '<path d="M0-13c6 1.4 9 4.4 9 9" stroke-width="2.4"/>';
      return g + '</g>';
    }
    return { f:f, scallop:scallop, cloud:cloud, star:star, spark:spark, note:note };
  })();

  function stampSvg(id){
    var o = '<svg viewBox="0 0 100 100" aria-hidden="true" focusable="false">' +
            '<g filter="url(#inkRough)">';
    if (id === 'great'){
      o += '<path d="' + INK.scallop(50, 50, 46, 24) + '" fill="currentColor" fill-opacity=".05" stroke="currentColor" stroke-width="3.2" stroke-linejoin="round"/>';
      o += '<circle cx="50" cy="50" r="38" fill="none" stroke="currentColor" stroke-width="1.3" stroke-dasharray="3.6 2.6" opacity=".8"/>';
      o += '<path d="' + INK.star(50, 30.5, 13.5, 6.2, 0) + '" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round"/>';
      o += '<circle cx="46.2" cy="29" r="1.55" fill="currentColor"/><circle cx="53.8" cy="29" r="1.55" fill="currentColor"/>';
      o += '<path d="M46.4 33.6q3.6 2.9 7.2 0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>';
      o += '<path d="' + INK.star(23.5, 27, 4.2, 1.7, -0.2) + '" fill="currentColor" opacity=".7"/>';
      o += '<path d="' + INK.star(76.5, 27, 4.2, 1.7, 0.2) + '" fill="currentColor" opacity=".7"/>';
      o += '<text x="50" y="61" text-anchor="middle" font-family="Jua, sans-serif" font-size="17.5" fill="currentColor">참 잘</text>';
      o += '<text x="50" y="78" text-anchor="middle" font-family="Jua, sans-serif" font-size="17.5" fill="currentColor">했어요!</text>';
    } else if (id === 'good'){
      var pick = 'M50 5C24 5 5 20 5 41c0 23 25 43 45 54 20-11 45-31 45-54C95 20 76 5 50 5Z';
      o += '<path d="' + pick + '" fill="currentColor" fill-opacity=".055" stroke="currentColor" stroke-width="3.2" stroke-linejoin="round"/>';
      o += '<path d="M50 13C28 13 13 25 13 41c0 20 21 37 37 46 16-9 37-26 37-46 0-16-15-28-37-28Z" fill="none" stroke="currentColor" stroke-width="1.2" opacity=".6" stroke-dasharray="3.4 2.4"/>';
      o += INK.note(50, 21, .55, -8);
      o += '<text x="50" y="51" text-anchor="middle" font-family="Jua, sans-serif" font-size="15.5" fill="currentColor">수고</text>';
      o += '<text x="50" y="67" text-anchor="middle" font-family="Jua, sans-serif" font-size="15.5" fill="currentColor">했어요!</text>';
    } else if (id === 'effort'){
      o += '<g transform="rotate(-13 50 50)">';
      o += '<ellipse cx="50" cy="50" rx="45" ry="31" fill="currentColor" fill-opacity=".06" stroke="currentColor" stroke-width="3.2"/>';
      o += '<ellipse cx="50" cy="50" rx="38" ry="24.5" fill="none" stroke="currentColor" stroke-width="1.2" stroke-dasharray="3.6 2.6" opacity=".72"/>';
      o += '</g>';
      o += '<path d="' + INK.spark(30, 39, 5.4) + '" fill="currentColor" opacity=".88"/>';
      o += '<path d="' + INK.spark(71, 35, 4) + '" fill="currentColor" opacity=".78"/>';
      o += '<text x="50" y="64" text-anchor="middle" font-family="Jua, sans-serif" font-size="17" fill="currentColor">조금만 더!</text>';
    } else if (id === 'pity'){
      var angs = [0, 38, 74, 110, 146, 180, 214, 250, 286, 322, 352];
      var bump = [0.66, 0.88, 0.7, 0.84, 0.68, 0.9, 0.7, 0.86, 0.68, 0.86, 0.7];
      o += '<path d="' + INK.cloud(50, 51, 45, 31, angs, bump) + '" fill="currentColor" fill-opacity=".055" stroke="currentColor" stroke-width="3.2" stroke-linejoin="round"/>';
      o += '<circle cx="38.5" cy="40" r="11.8" fill="none" stroke="currentColor" stroke-width="2.2"/>';
      o += '<circle cx="34.4" cy="38" r="1.7" fill="currentColor"/><circle cx="42.6" cy="38" r="1.7" fill="currentColor"/>';
      o += '<path d="M34.2 44.2q4.3 3 8.6 0" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>';
      o += '<path d="M56 28c0 0 5.8 6.8 5.8 10.9a5.8 5.8 0 0 1-11.6 0C50.2 34.8 56 28 56 28Z" fill="currentColor" opacity=".8"/>';
      o += '<text x="51" y="67" text-anchor="middle" font-family="Jua, sans-serif" font-size="15" fill="currentColor">아쉽네요~</text>';
    }
    return o + '</g></svg>';
  }

