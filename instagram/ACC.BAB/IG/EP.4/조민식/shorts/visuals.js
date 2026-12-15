// EP.4 쇼츠: 12월 31일에 같이 끝나는 ACC 무료 전시 3개. 장면 이름은 대본.md 의 ### 제목과 같다.
// 기간 · 장소 · 시간 출처: 정선아/exhibition-list.csv
window.VIS = {
  '훅': [
    { from: 0, type: 'text', fig: 'think', text: [['ACC 무료 전시 3개'], ['12/31에 같이 끝!', 'accent']] },
    { from: 1, type: 'big', fig: 'shock', top: '셋 다', main: '무료', color: 'good' },
  ],
  '미디어파사드': [
    { from: 0, type: 'card', n: '1', title: '미디어파사드' },
    { from: 1, type: 'list', title: '알아 둘 것', items: [[1, '아시아문화광장 미디어월'], [1.35, '16:00~17:00'], [1.7, '무료 · ~12/31']] },
  ],
  '몬순': [
    { from: 0, type: 'card', n: '2', title: '몬순으로 열린 세계' },
    { from: 1, type: 'text', fig: 'idle', text: [['동남아시아'], ['항구도시 이야기', 'accent']] },
    { from: 2, type: 'list', title: '알아 둘 것', items: [[2, '아시아문화박물관 상설전시실 2'], [2.5, '무료 · ~12/31']] },
  ],
  '빛의 숲': [
    { from: 0, type: 'card', n: '3', title: '빛의 숲' },
    { from: 1, type: 'text', fig: 'point', text: [['ACC가'], ['지어진 이야기', 'accent']], small: '건립 아카이브 전시' },
    { from: 2, type: 'list', title: '알아 둘 것', items: [[2, '문화정보원 건립아카이브실'], [2.5, '무료 · ~12/31']] },
  ],
  '마무리': [
    { from: 0, type: 'text', fig: 'sad', text: [['월요일은'], ['휴관', 'bad']], small: '12/21 · 12/28' },
    { from: 1, type: 'text', fig: 'hi', text: [['나한테 맞는 전시는'], ['프로필 링크에서', 'accent']], small: '@acc.bab' },
  ],
};
window.THEME = { accent: '#B5CDFB', bg: '#093076', bg2: '#1A5CFA' };

// ── 에밥 밥알 캐릭터 ──
// 도구 기본 캐릭터(engine/figure.js) 대신 에밥 밥알을 그린다. visuals.js 가 figure.js 다음에 불려서 덮어쓸 수 있다.
// 모양은 carousel-acc-mbti-bab.html 의 babal() SVG 를 canvas 로 옮긴 것 (원본 참고: ref/accbab-profile-babal.jpg)
// 약속: FIG.draw(컨텍스트, 표정, 시간, 강조색) → 발이 (0,0), 키 약 400
window.FIG = (() => {
  const INK = '#151922', S = 1.45;
  const BODY = new Path2D('M124 14 C 96 58, 50 130, 54 210 C 58 286, 106 324, 160 322 C 216 320, 256 282, 252 212 C 248 138, 192 68, 124 14 Z');
  const MOODS = {
    idle:  { eyes: 'dot',   mouth: 'smile', l: 'down', r: 'down' },
    happy: { eyes: 'happy', mouth: 'open',  l: 'up',   r: 'up' },
    hi:    { eyes: 'dot',   mouth: 'open',  l: 'down', r: 'up', wave: 1 },
    sad:   { eyes: 'sad',   mouth: 'frown', l: 'low',  r: 'low', sweat: 1, droop: 1 },
    think: { eyes: 'up',    mouth: 'wavy',  l: 'down', r: 'chin', sign: '?' },
    shock: { eyes: 'wide',  mouth: 'o',     l: 'up',   r: 'up', sign: '!' },
    point: { eyes: 'dot',   mouth: 'smile', l: 'down', r: 'up' },
  };
  // 팔 자리 [x, y, 회전도] (SVG 좌표)
  const ARM = { down: [54, 240, -30], low: [60, 262, -10], up: [44, 170, -60], chin: [196, 250, 20] };
  function arm(x, side, kind, t, wave) {
    let [ax, ay, rot] = ARM[kind];
    if (kind !== 'chin' && side > 0) { ax = 312 - ax; rot = -rot; }
    if (wave) rot += Math.sin(t * 9) * 18;
    x.save(); x.translate(ax, ay); x.rotate(rot * Math.PI / 180);
    x.fillStyle = '#fff'; x.strokeStyle = '#D5DEF0'; x.lineWidth = 3;
    x.beginPath(); x.ellipse(0, 0, 20, 15, 0, 0, 7); x.fill(); x.stroke(); x.restore();
  }
  const line = (x, pts, w = 7) => { x.strokeStyle = INK; x.lineWidth = w; x.lineCap = 'round'; x.beginPath(); pts(x); x.stroke(); };
  function draw(x, mood, t = 0, accent = '#ffd43b') {
    const m = MOODS[mood] || MOODS.idle, bob = Math.sin(t * 2.2) * 3 + (m.droop ? 4 : 0);
    x.save();
    x.fillStyle = 'rgba(0,0,0,.22)'; x.beginPath(); x.ellipse(0, 6, 120, 15, 0, 0, 7); x.fill();
    x.scale(S, S); x.translate(-157, -338);
    // 다리
    x.fillStyle = '#fff'; for (const lx of [128, 190]) { x.beginPath(); x.ellipse(lx, 326, 18, 12, 0, 0, 7); x.fill(); }
    x.translate(0, bob);
    // 몸
    x.fillStyle = '#fff'; x.fill(BODY);
    x.strokeStyle = '#E6ECF8'; x.lineWidth = 10; x.lineCap = 'round'; x.beginPath(); x.moveTo(110, 70); x.bezierCurveTo(92, 104, 78, 140, 76, 170); x.stroke();
    // 팔
    arm(x, -1, m.l, t, 0); arm(x, 1, m.r, t, m.wave);
    // 볼
    x.fillStyle = 'rgba(255,194,204,.9)'; for (const cx of [104, 210]) { x.beginPath(); x.ellipse(cx, 228, 14, 8, 0, 0, 7); x.fill(); }
    // 눈 (가끔 깜빡임)
    const blink = (t % 3.4) > 3.25 && m.eyes !== 'happy';
    x.fillStyle = INK;
    for (const ex of [128, 186]) {
      if (blink) { line(x, c => { c.moveTo(ex - 11, 200); c.lineTo(ex + 11, 200); }); continue; }
      if (m.eyes === 'dot') { x.beginPath(); x.arc(ex, 200, 10, 0, 7); x.fill(); }
      if (m.eyes === 'up') { x.beginPath(); x.arc(ex + 2, 194, 10, 0, 7); x.fill(); }
      if (m.eyes === 'happy') line(x, c => { c.moveTo(ex - 12, 202); c.quadraticCurveTo(ex, 186, ex + 12, 202); });
      if (m.eyes === 'sad') line(x, c => { c.moveTo(ex - 12, 196); c.quadraticCurveTo(ex, 210, ex + 12, 196); });
      if (m.eyes === 'wide') { x.beginPath(); x.arc(ex, 198, 15, 0, 7); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(ex + 5, 193, 5, 0, 7); x.fill(); x.fillStyle = INK; }
    }
    // 입
    if (m.mouth === 'smile') line(x, c => { c.moveTo(142, 228); c.quadraticCurveTo(157, 242, 172, 228); }, 6);
    if (m.mouth === 'frown') line(x, c => { c.moveTo(144, 240); c.quadraticCurveTo(157, 228, 170, 240); }, 6);
    if (m.mouth === 'wavy') line(x, c => { c.moveTo(136, 234); for (let i = 0; i < 4; i++) c.quadraticCurveTo(136 + i * 11 + 5.5, 234 + (i % 2 ? 8 : -8), 147 + i * 11, 234); }, 6);
    if (m.mouth === 'o') { x.beginPath(); x.ellipse(157, 238, 9, 12, 0, 0, 7); x.fill(); }
    if (m.mouth === 'open') {
      x.fillStyle = '#3A1F1F'; x.beginPath(); x.moveTo(136, 226); x.quadraticCurveTo(157, 268, 178, 226); x.closePath(); x.fill();
      x.fillStyle = '#F28B9B'; x.beginPath(); x.moveTo(146, 246); x.quadraticCurveTo(157, 256, 168, 246); x.closePath(); x.fill();
    }
    // 땀
    if (m.sweat) { x.fillStyle = '#BFE0FF'; x.beginPath(); x.moveTo(240, 120); x.quadraticCurveTo(228, 142, 240, 150); x.quadraticCurveTo(252, 142, 240, 120); x.fill(); }
    // ? ! 표시
    if (m.sign) {
      const k = 1 + Math.sin(t * 6) * 0.06;
      x.save(); x.translate(250, 40); x.rotate(0.18); x.scale(k, k);
      x.font = '900 88px Pretendard, "Malgun Gothic", sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
      x.lineWidth = 14; x.strokeStyle = '#0a0f1c'; x.strokeText(m.sign, 0, 0); x.fillStyle = accent; x.fillText(m.sign, 0, 0); x.restore();
    }
    x.restore();
  }
  return { draw, has: n => n in MOODS, moods: Object.keys(MOODS) };
})();
