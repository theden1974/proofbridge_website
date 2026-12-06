<script>
(function () {
/* Headers in three bands by distance to the button, his own as they stand on his sites: far, the 19 observations of interactiondesign.nl
   (the problems); closer, the headers of interactiondesign.nl/setup (the method); at the button, two lines about the lens. The turn is
   split by the site's own rule. Lines on the rings: his own spoken words, verbatim, from the transcript of his talk of 2026-09-26
   (C125), as they stand in his own reading copy DENNIS-spoken.md (md5 50184912ade2af3c331195d5fe8ff19a); the number is the byte
   offset where each line starts. Brand names, real people, company names and characters left out. */
const DATA = {"bands":[[["Your AI, my lens.",9,"proofbridge.nl, under the headline"],["A sparring partner, the start of a good UX conversation.",20,"interactiondesign.nl, the lens"]],[["Your expertise is the asset they cannot print.",28,"interactiondesign.nl/setup"],["Searching for my irrelevant to stay relevant.",28,"interactiondesign.nl/setup"],["AI doesn't say I don't know.",15,"interactiondesign.nl/setup"],["Nothing is true until validated.",16,"interactiondesign.nl/setup"],["The decisions have no knowledge.",-1,"interactiondesign.nl/setup"],["Instead of I ask, I do.",18,"interactiondesign.nl/setup"],["How do you bring the real world into AI?",32,"interactiondesign.nl/setup"]],[["DO YOU TRUST AI AS MUCH AS YOUR LAWYER?",16,"interactiondesign.nl, observation"],["THE TEACHER LET AI BUILD THE EXAM. EVERY STUDENT FAILED.",35,"interactiondesign.nl, observation"],["THE WHOLE DEPARTMENT. USELESS DURING THE FLOOD.",22,"interactiondesign.nl, observation"],["THEY ALREADY DECIDED THEY NEEDED AN APP.",21,"interactiondesign.nl, observation"],["HOW DO YOU KNOW IF YOUR AI MODELS ARE BASED ON THE RIGHT DATA?",16,"interactiondesign.nl, observation"],["2.5X FASTER CPU. NORMAL PEOPLE WON'T SEE IT.",17,"interactiondesign.nl, observation"],["SOMETHING GOES WRONG. AI CONFIRMS IT WAS EXACTLY THE INTENTION.",22,"interactiondesign.nl, observation"],["AI CAN'T TELL TIME FROM A CLOCK WITHOUT NUMBERS.",19,"interactiondesign.nl, observation"],["AI IS NOW THE DEVELOPER AND THE MANAGER. STILL NOT USER DRIVEN.",41,"interactiondesign.nl, observation"],["A DATA ERROR LIVED FOR A HUNDRED YEARS. THE STORY ABOUT IT IS ALSO WRONG.",40,"interactiondesign.nl, observation"],["THE CAUSE OF ULCERS WAS PROVEN IN 1984. PHARMA KEPT SELLING ANTACIDS.",40,"interactiondesign.nl, observation"],["BEST IN THE WORLD. $52 IN 43 MINUTES.",19,"interactiondesign.nl, observation"],["CUT 30% OF THE WORKFORCE WITH AI?",25,"interactiondesign.nl, observation"],["THE CLIENT IS HAPPY. THE PRODUCT IS NOT USED.",21,"interactiondesign.nl, observation"],["AI DOESN'T ASK WHAT IT IS MISSING.",15,"interactiondesign.nl, observation"],["FRESH FROM SCHOOL IS NOT EXPERIENCE.",18,"interactiondesign.nl, observation"],["THE ROUGH DIAMONDS ARE ALREADY IN THE ORGANISATION.",19,"interactiondesign.nl, observation"],["PROCUREMENT BUYS THE SOLUTION THAT SOUNDS REASONABLE ENOUGH.",30,"interactiondesign.nl, observation"],["NOT YOUR KEYS, NOT YOUR REASONING, NOT YOUR KNOWLEDGE.",35,"interactiondesign.nl, observation"]]],"frags":[["searching for my irrelevant to stay relevant",1119],["I decided to understand AI before I understood me",1168],["AI is like MP3",3624],["confident is not the same as correct",4464],["You have to bring your doubt yourself",4690],["The voices are flattening",5573],["knowledge is not truth",6697],["This sounds reasonable. This sounds like the truth",7642],["AI doesn't validate; AI rephrases",9985],["nothing is true until validated",10235],["I always needed to have multiple sources to reflect what is truth",10331],["lots of groundwork",10409],["go to people interviewing them",10443],["this room is basically an expert filter",10709],["AI is not the expert",11121],["everything keeps on sounding reasonable",11368],["The urgency is the lie",14437],["Verify by another channel",14913],["The technology gets smarter, but the defense did not change",15288],["Your expertise is the asset they cannot print",15425],["Money is easy to print",15607],["take what's useful and leave the rest",16231],["Don't fear, don't trust audit",16270],["AI is your junior",16558],["You're the expert in the room, always",16744],["The choice is whether you understand it before it does",17708],["what they can't teach you is hands-on work",21468],["Getting things done",21512],["if it's outside your expertise, you cannot audit it",22882],["it sounds reasonable, but it's maybe not factual",22943],["a recording studio of my expertise",25269],["I connect dots all the time",25308],["my expertise is looking outside of my compartment",31043],["The knowledge part is your expertise",32102],["My input needs to be raw because I don't like compression",34251],["It's always bottom-up, never top-down",35486]]};
const PAGE = '#111014', INK = '#ECECEC', TURN = '#FF6A00', PHI = (1 + Math.sqrt(5)) / 2;
/* the settings tried in the lens lab (proofbridge sandbox, v6 of 2026-12-04) */
const S = { size: 100, rings: 10, edges: .7, fall: .5, bg: .4 };

const OFF = matchMedia('(hover: none), (pointer: coarse), (max-width: 760px)');   /* off on mobile, as in the CSS */
if (OFF.matches) return;
const bgc = document.getElementById('lf-bg'), cv = document.getElementById('lf-cv'); if (!bgc || !cv || !cv.getContext) return;
const bx = bgc.getContext('2d'), ctx = cv.getContext('2d');
const L = [{ src: '/assets/lens/grid.webp', op: .5, period: 0 }, { src: '/assets/lens/hall.webp', op: 1, period: 7 }, { src: '/assets/lens/language.webp', op: .8, period: 9 }, { src: '/assets/lens/silhouettes.webp', op: .5, period: 11 }];
L.forEach((l, i) => { l.phase = i * 1.7; l.el = new Image(); l.el.onload = () => { l.w = l.el.naturalWidth; l.h = l.el.naturalHeight; }; l.el.src = l.src; });

let W = 0, H = 0, D = 1, btn = [0, 0], sc = PHI;
function size() { D = Math.min(1.5, devicePixelRatio || 1); W = Math.round(innerWidth * D); H = Math.round(innerHeight * D); cv.width = bgc.width = W; cv.height = bgc.height = H; measure(); }
function measure() { const el = document.querySelector('.ways .btn'); if (!el) return; const b = el.getBoundingClientRect(); btn = [(b.left + b.width / 2) * D, (b.top + b.height / 2) * D]; }
const hash = (a, b) => { let h = (a * 374761393 + b * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const GL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

/* areas: three bands by distance to the button, and a 3 x 3 grid inside each band; a new area brings the next header of its band */
const orders = DATA.bands.map((b, k) => b.map((_, i) => i).sort((x, y) => hash(x, 5 + k) - hash(y, 5 + k)));
let zone = -1, visit = 0, band = 2, head = 0, swap = 1;
let tx = 0, ty = 0, lx = 0, ly = 0, sp = 0, built = 0, hb = 0, holdUntil = 0, last = performance.now(), t0 = last, lastIn = -1e9, rot = [];
const coarse = matchMedia('(pointer: coarse)').matches, reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
function aim(x, y) { tx = x * D; ty = y * D; lastIn = performance.now(); }
addEventListener('pointermove', e => { aim(e.clientX, e.clientY); }, { passive: true });
addEventListener('pointerdown', e => { aim(e.clientX, e.clientY); }, { passive: true });
addEventListener('touchmove', e => { const t = e.touches[0]; if (t) aim(t.clientX, t.clientY); }, { passive: true });

function wrap(text, maxW) { const ws = text.split(' '), out = []; let cur = ''; for (const w of ws) { const t = cur ? cur + ' ' + w : w; if (ctx.measureText(t).width > maxW && cur) { out.push(cur); cur = w; } else cur = t; } if (cur) out.push(cur); return out; }

function frame(now) {
  if (OFF.matches) { requestAnimationFrame(frame); return; }   /* a desktop window made narrow: nothing is drawn */
  const dt = Math.min(.05, (now - last) / 1000); last = now; const T = (now - t0) / 1000;
  if (!reduced && coarse && now - lastIn > 3000) { tx = W * (.55 + .3 * Math.sin(T * .17)); ty = H * (.5 + .3 * Math.sin(T * .23 + 1)); }
  const plx = lx, ply = ly, k = 1 - Math.pow(.82, dt * 60); lx += (tx - lx) * k; ly += (ty - ly) * k;
  const v = Math.hypot(lx - plx, ly - ply) / D / Math.max(dt, .001); sp += (v - sp) * Math.min(1, dt * 6);
  /* moving completes, standing still lets it fall apart */
  const moving = sp > 25;
  if (reduced) built = 1; else built = Math.max(0, Math.min(1, built + dt * (moving ? .9 + Math.min(1, sp / 400) : -(.15 + 1.2 * S.fall))));

  /* the scale: one number for the whole lens, so nothing distorts. Distance to the button, as a share of the distance to the farthest
     corner, or closeness to any corner, sets it: 1.2 at the button, phi^2 in the corners, in even (geometric) steps between */
  const far = Math.max(...[[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => Math.hypot(x - btn[0], y - btn[1])));
  const away = Math.min(1, Math.hypot(lx - btn[0], ly - btn[1]) / (far * .8));
  const corner = Math.max(0, 1 - Math.min(...[[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => Math.hypot(lx - x, ly - y))) / (Math.hypot(W, H) * .3));
  const f = Math.max(away, corner), fe = f * f * (3 - 2 * f);   /* every corner blows the lens up, wherever the button is */
  const SMIN = 1.2, SMAX = PHI * PHI;   /* smallest at the button 20% up (his 14:30); the corners stay at phi^2 */
  sc += (SMIN * Math.pow(SMAX / SMIN, fe) - sc) * Math.min(1, dt * 3);
  /* which band and which area the lens is in */
  const b = f < .22 ? 0 : f < .5 ? 1 : 2;
  const z = b * 10 + Math.min(2, Math.floor(lx / W * 3)) + 3 * Math.min(2, Math.floor(ly / H * 3));
  if (z !== zone) { zone = z; visit++; band = b; head = orders[b][visit % orders[b].length]; swap = 0; }
  swap = Math.min(1, swap + dt * 1.6);
  /* once the header is complete it stays for 3 seconds (his 2026-12-06 15:15), then falls apart at the same pace as the rings */
  if (built >= .98 && swap >= 1) holdUntil = now + 3000;
  hb = now < holdUntil ? 1 : Math.max(built, hb - dt * (.15 + 1.2 * S.fall));

  const U = S.size / 100 * D * Math.max(.75, Math.min(1, innerWidth / 1100)) * sc;   /* the unit of the whole lens at this scale */
  const R = 150 * U;
  /* the edges: restless, never deformed */
  const edge = Math.max(0, 1 - Math.min(lx, W - lx, ly, H - ly) / (R * 1.4)) * S.edges;

  /* the field behind: his stills, slow, faint, grey */
  bx.globalAlpha = 1; bx.fillStyle = PAGE; bx.fillRect(0, 0, W, H);
  L.forEach((l, i) => {
    if (!l.w) return; const f = l.period ? .45 + .55 * (.5 + .5 * Math.sin(T * 2 * Math.PI / l.period + l.phase)) : 1;
    const kk = Math.max(W / l.w, H / l.h); bx.globalAlpha = S.bg * .7 * l.op * f; bx.drawImage(l.el, (W - l.w * kk) / 2, (H - l.h * kk) / 2, l.w * kk, l.h * kk);
  });
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, W, H);

  /* the header in the centre, and the room it needs */
  const [htext, hcut] = DATA.bands[band][head], fsH = 15 * U;
  ctx.font = `800 ${fsH}px "Libre Franklin", system-ui, sans-serif`;
  const rows = wrap(htext, fsH * 13), lh = fsH * 1.12, bw = Math.max(...rows.map(r => ctx.measureText(r).width)), bh = rows.length * lh;
  /* the content adapts to the scale, the proportions do not: fewer rings near the button, all of them far away */
  const inner = Math.hypot(bw / 2, bh / 2) + 1.2 * fsH, ratio = Math.pow(PHI, .25), n = Math.max(3, Math.round(3 + (S.rings - 3) * fe));
  while (rot.length < 14) rot.push(hash(rot.length, 7) * 6.28);
  const OUT = inner * Math.pow(ratio, n - 1);
  const veil = ctx.createRadialGradient(lx, ly, 0, lx, ly, OUT * 1.1);
  veil.addColorStop(0, `rgba(17,16,20,${.55 + .35 * built})`); veil.addColorStop(Math.min(.9, inner / OUT), `rgba(17,16,20,${.4 + .3 * built})`); veil.addColorStop(1, 'rgba(17,16,20,0)');
  ctx.fillStyle = veil; ctx.fillRect(0, 0, W, H);

  /* the rings: his spoken lines, one per ring, chosen by the area */
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  for (let r = 0; r < n; r++) {
    const rad = inner * Math.pow(ratio, r), q = n > 1 ? r / (n - 1) : 0;
    const done = Math.max(0, Math.min(1, built * (n + 1.5) - r * .85)) * (1 - .5 * edge * q);   /* the centre first; near the edges never quite settled */
    const spin = (r % 2 ? 1 : -1) * (.04 + .22 * q) * (1 + 2 * edge) * (reduced ? 0 : 1);
    rot[r] += spin * dt * (1.4 - built);
    const [line] = DATA.frags[(r * 7 + zone * 5 + visit) % DATA.frags.length], seq = (line.toUpperCase() + '  ·  ').split('');
    const fs = 10 * U * Math.pow(ratio, r * .5), step = fs * .8, count = Math.floor(2 * Math.PI * rad / step);
    const fade = 1 - Math.pow(q, 1.5) * .7;
    ctx.globalAlpha = .1 * fade * (.4 + .6 * built); ctx.strokeStyle = INK; ctx.lineWidth = D; ctx.setLineDash([D, 6 * D]);
    ctx.beginPath(); ctx.arc(lx, ly, rad, 0, Math.PI * 2); ctx.stroke(); ctx.setLineDash([]);
    ctx.font = `500 ${fs}px "Libre Franklin", system-ui, sans-serif`; ctx.fillStyle = INK;
    const flick = Math.floor(T * (3 + 6 * edge));
    for (let j = 0; j < count; j++) {
      const h1 = hash(r * 997 + j, 11), h2 = hash(r * 997 + j, 29), h3 = hash(r * 997 + j, 41);
      if (h1 > .2 + .8 * done) continue;
      const right = h2 < done, ch = right ? seq[j % seq.length] : GL[Math.floor(hash(j + flick * 31, r) * 26)];
      if (ch === ' ') continue;
      const a = rot[r] + j * step / rad, drift = (1 - done) * (10 + 50 * h3) * U;            /* falling apart: letters drift off their ring */
      const x = lx + Math.cos(a) * (rad + drift * Math.cos(h3 * 6.28)), y = ly + Math.sin(a) * (rad + drift * Math.sin(h3 * 6.28));
      ctx.globalAlpha = fade * (right ? .4 + .55 * done : .16 + .12 * edge);   /* no block behind the text: the rings run on, transparent */
      const ang = a + Math.PI / 2 + (1 - done) * (h3 - .5) * 1.2;
      ctx.setTransform(Math.cos(ang), Math.sin(ang), -Math.sin(ang), Math.cos(ang), x, y); ctx.fillText(ch, 0, 0);
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
  }

  /* the header: complete while the lens moves, falling apart when it stops; a new area scrambles it into the next one */
  const clash = 1;
  ctx.font = `800 ${fsH}px "Libre Franklin", system-ui, sans-serif`; ctx.textAlign = 'left';
  let idx = 0; const total = htext.length;
  rows.forEach((row, ri) => {
    const y0 = ly - bh / 2 + lh * (ri + .5); let x = lx - ctx.measureText(row).width / 2;
    for (const c of row) {
      const w = ctx.measureText(c).width, hh = hash(idx, 77), hv = hash(idx, 91);
      const shown = Math.max(0, Math.min(1, (hb - hh * .5) * 2)) * Math.min(1, swap * 1.4 + hh * .2);
      if (c !== ' ' && shown > .02) {
        const settled = shown > .85, off = (1 - shown) * (30 + 90 * hv) * U, ang = (1 - shown) * (hh - .5) * 1.6;
        const px = x + Math.cos(hv * 6.28) * off, py = y0 + Math.sin(hv * 6.28) * off - (1 - shown) * 20 * U;
        ctx.globalAlpha = (.2 + .8 * shown) * clash; ctx.fillStyle = hcut >= 0 && idx >= hcut ? TURN : INK;
        ctx.setTransform(Math.cos(ang), Math.sin(ang), -Math.sin(ang), Math.cos(ang), px, py);
        ctx.fillText(settled ? c : GL[Math.floor(hash(idx, Math.floor(T * 10)) * 26)], 0, 0);
        ctx.setTransform(1, 0, 0, 1, 0, 0);
      }
      x += w; idx++;
    }
    idx++;
  });
  ctx.globalAlpha = 1;
  requestAnimationFrame(frame);
}

let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { const ax = lx / W, ay = ly / H; size(); lx = tx = ax * W; ly = ty = ay * H; }, 200); });
document.fonts && document.fonts.ready.then(measure);
size(); lx = tx = W * (innerWidth > 760 ? .62 : .5); ly = ty = H * .55; requestAnimationFrame(frame);
})();
</script>
