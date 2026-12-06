<script>
(function () {
/* The lens of proofbridge.nl, v7 (his 2026-12-06 14:03). Record: capture-inbox RECORD-lens-effect-2026-12-04.md and BUILD-RECORD B285.
   Headers in three bands by distance to the button, his own as they stand on his sites: far, the 19 observations of interactiondesign.nl
   (the problems); closer, the headers of interactiondesign.nl/setup (the method); at the button, two lines about the lens. The turn is
   split by the site's own rule. Lines on the rings: his own spoken words, verbatim, from the transcript of his talk of 2026-09-26
   (C125), as they stand in his own reading copy DENNIS-spoken.md (md5 50184912ade2af3c331195d5fe8ff19a); the number is the byte
   offset where each line starts. Brand names, real people, company names and characters left out. */
const OFF = matchMedia('(hover: none), (pointer: coarse), (max-width: 760px)');   /* off on mobile (his 2026-12-04 16:05) */
if (OFF.matches) return;
const bgc = document.getElementById('lf-bg'), cv = document.getElementById('lf-cv'); if (!bgc || !cv || !cv.getContext) return;
const bx = bgc.getContext('2d'), ctx = cv.getContext('2d');
const DATA = {"bands":[[["Your AI, my lens.",9,"proofbridge.nl, under the headline"],["A sparring partner, the start of a good UX conversation.",20,"interactiondesign.nl, the lens"]],[["Your expertise is the asset they cannot print.",28,"interactiondesign.nl/setup"],["Searching for my irrelevant to stay relevant.",28,"interactiondesign.nl/setup"],["AI doesn't say I don't know.",15,"interactiondesign.nl/setup"],["Nothing is true until validated.",16,"interactiondesign.nl/setup"],["The decisions have no knowledge.",-1,"interactiondesign.nl/setup"],["Instead of I ask, I do.",18,"interactiondesign.nl/setup"],["How do you bring the real world into AI?",32,"interactiondesign.nl/setup"]],[["DO YOU TRUST AI AS MUCH AS YOUR LAWYER?",16,"interactiondesign.nl, observation"],["THE TEACHER LET AI BUILD THE EXAM. EVERY STUDENT FAILED.",35,"interactiondesign.nl, observation"],["THE WHOLE DEPARTMENT. USELESS DURING THE FLOOD.",22,"interactiondesign.nl, observation"],["THEY ALREADY DECIDED THEY NEEDED AN APP.",21,"interactiondesign.nl, observation"],["HOW DO YOU KNOW IF YOUR AI MODELS ARE BASED ON THE RIGHT DATA?",16,"interactiondesign.nl, observation"],["2.5X FASTER CPU. NORMAL PEOPLE WON'T SEE IT.",17,"interactiondesign.nl, observation"],["SOMETHING GOES WRONG. AI CONFIRMS IT WAS EXACTLY THE INTENTION.",22,"interactiondesign.nl, observation"],["AI CAN'T TELL TIME FROM A CLOCK WITHOUT NUMBERS.",19,"interactiondesign.nl, observation"],["AI IS NOW THE DEVELOPER AND THE MANAGER. STILL NOT USER DRIVEN.",41,"interactiondesign.nl, observation"],["A DATA ERROR LIVED FOR A HUNDRED YEARS. THE STORY ABOUT IT IS ALSO WRONG.",40,"interactiondesign.nl, observation"],["THE CAUSE OF ULCERS WAS PROVEN IN 1984. PHARMA KEPT SELLING ANTACIDS.",40,"interactiondesign.nl, observation"],["BEST IN THE WORLD. $52 IN 43 MINUTES.",19,"interactiondesign.nl, observation"],["CUT 30% OF THE WORKFORCE WITH AI?",25,"interactiondesign.nl, observation"],["THE CLIENT IS HAPPY. THE PRODUCT IS NOT USED.",21,"interactiondesign.nl, observation"],["AI DOESN'T ASK WHAT IT IS MISSING.",15,"interactiondesign.nl, observation"],["FRESH FROM SCHOOL IS NOT EXPERIENCE.",18,"interactiondesign.nl, observation"],["THE ROUGH DIAMONDS ARE ALREADY IN THE ORGANISATION.",19,"interactiondesign.nl, observation"],["PROCUREMENT BUYS THE SOLUTION THAT SOUNDS REASONABLE ENOUGH.",30,"interactiondesign.nl, observation"],["NOT YOUR KEYS, NOT YOUR REASONING, NOT YOUR KNOWLEDGE.",35,"interactiondesign.nl, observation"]]],"frags":[["searching for my irrelevant to stay relevant",1119],["I decided to understand AI before I understood me",1168],["AI is like MP3",3624],["confident is not the same as correct",4464],["You have to bring your doubt yourself",4690],["The voices are flattening",5573],["knowledge is not truth",6697],["This sounds reasonable. This sounds like the truth",7642],["AI doesn't validate; AI rephrases",9985],["nothing is true until validated",10235],["I always needed to have multiple sources to reflect what is truth",10331],["lots of groundwork",10409],["go to people interviewing them",10443],["this room is basically an expert filter",10709],["AI is not the expert",11121],["everything keeps on sounding reasonable",11368],["The urgency is the lie",14437],["Verify by another channel",14913],["The technology gets smarter, but the defense did not change",15288],["Your expertise is the asset they cannot print",15425],["Money is easy to print",15607],["take what's useful and leave the rest",16231],["Don't fear, don't trust audit",16270],["AI is your junior",16558],["You're the expert in the room, always",16744],["The choice is whether you understand it before it does",17708],["what they can't teach you is hands-on work",21468],["Getting things done",21512],["if it's outside your expertise, you cannot audit it",22882],["it sounds reasonable, but it's maybe not factual",22943],["a recording studio of my expertise",25269],["I connect dots all the time",25308],["my expertise is looking outside of my compartment",31043],["The knowledge part is your expertise",32102],["My input needs to be raw because I don't like compression",34251],["It's always bottom-up, never top-down",35486]]};
const PAGE = '#111014', INK = '#ECECEC', TURN = '#FF6A00', PHI = (1 + Math.sqrt(5)) / 2, Q = Math.pow(PHI, .25);
const FONT = '"Libre Franklin", system-ui, sans-serif';
/* timing, in seconds: slow in, slow out, and a hold that is always 2 s once the header is complete */
const T = { headIn: 1.6, headOut: 1.8, headSwap: .9, hold: 2, ringsIn: 1.4, ringsOut: 2.2 };
const S = { size: 100, rings: 10, edges: .7, bg: .4 };
const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;          /* ease in and out */
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const hash = (a, b) => { let h = (a * 374761393 + b * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const GL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

/* his stills behind, faint, slow, grey */
const L = [{ src: '/assets/lens/grid.webp', op: .5, period: 0 }, { src: '/assets/lens/hall.webp', op: 1, period: 7 }, { src: '/assets/lens/language.webp', op: .8, period: 9 }, { src: '/assets/lens/silhouettes.webp', op: .5, period: 11 }];
L.forEach((l, i) => { l.phase = i * 1.7; l.el = new Image(); l.el.onload = () => { l.w = l.el.naturalWidth; l.h = l.el.naturalHeight; }; l.el.src = l.src; });

let W = 0, H = 0, D = 1, btn = [0, 0], CAP = .72, widths = {};
/* the cap height of the font, measured once it has loaded, so the rings can be set to it */
function metrics() {
  ctx.font = `500 100px ${FONT}`; const m = ctx.measureText('H'); if (m.actualBoundingBoxAscent) CAP = m.actualBoundingBoxAscent / 100;
  widths = {}; for (const k in UW) delete UW[k];
}
const UW = {}; function unitW(i) { if (!(i in UW)) UW[i] = (DATA.frags[i][0].toUpperCase() + '  ·  ').split('').reduce((s2, c) => s2 + adv(c), 0); return UW[i]; }
function adv(ch) { if (!(ch in widths)) { ctx.font = `500 100px ${FONT}`; widths[ch] = ctx.measureText(ch).width / 100; } return widths[ch]; }
function size() { D = Math.min(1.5, devicePixelRatio || 1); W = Math.round(innerWidth * D); H = Math.round(innerHeight * D); cv.width = bgc.width = W; cv.height = bgc.height = H; measure(); }
function measure() { const el = document.querySelector('.ways .btn'); if (!el) return; const b = el.getBoundingClientRect(); btn = [(b.left + b.width / 2) * D, (b.top + b.height / 2) * D]; }

/* areas: three bands by distance to the button, a 3 x 3 grid inside each band */
const orders = DATA.bands.map((b, k) => b.map((_, i) => i).sort((x, y) => hash(x, 5 + k) - hash(y, 5 + k)));
let visit = 0, band = 2, head = orders[2][0], zone = 0;   /* a header carries its own band: [band, head] change together */

/* one sequence for the header: idle, in, full, hold, out (and swap: out then in, for a new area while moving) */
const st = { phase: 'idle', ph: 0, pr: 0, holdUntil: 0, moving: false, stillSince: 0, stopAt: 0, completeAt: 0, holdAt: 0, outAt: 0, candZ: 0, candSince: 0 };
let tx = 0, ty = 0, lx = 0, ly = 0, sc = 1.2, last = performance.now(), t0 = last, rot = Array.from({ length: 16 }, (_, i) => hash(i, 7) * 6.28);
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
/* moving or still follows the hand, not the lens's glide: still means no pointer movement for 0.16 s */
let lastMove = -1e9, px0 = null, py0 = null;
function aim(x, y) { tx = x * D; ty = y * D; if (px0 !== null && Math.hypot(x - px0, y - py0) > 1.5) lastMove = performance.now(); px0 = x; py0 = y; }
addEventListener('pointermove', e => aim(e.clientX, e.clientY), { passive: true });
addEventListener('pointerdown', e => aim(e.clientX, e.clientY), { passive: true });

function wrap(text, maxW) { const ws = text.split(' '), out = []; let cur = ''; for (const w of ws) { const t = cur ? cur + ' ' + w : w; if (ctx.measureText(t).width > maxW && cur) { out.push(cur); cur = w; } else cur = t; } if (cur) out.push(cur); return out; }

let geo = [];   /* the rings of the last frame, kept for the check */
function frame(now) {
  if (OFF.matches) { requestAnimationFrame(frame); return; }
  const dt = Math.min(.05, (now - last) / 1000); last = now; const time = (now - t0) / 1000;
  /* the lens follows smoothly */
  const k = 1 - Math.exp(-dt * 9); lx += (tx - lx) * k; ly += (ty - ly) * k;
  const handMoving = now - lastMove < 160;
  if (handMoving && !st.moving) st.moving = true;
  else if (!handMoving && st.moving) { st.moving = false; st.stopAt = now; }

  /* scale: 1.2 at the button, phi^2 in the corners and far away; one number for the whole lens */
  const far = Math.max(...[[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => Math.hypot(x - btn[0], y - btn[1])));
  const away = Math.min(1, Math.hypot(lx - btn[0], ly - btn[1]) / (far * .8));
  const corner = Math.max(0, 1 - Math.min(...[[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => Math.hypot(lx - x, ly - y))) / (Math.hypot(W, H) * .3));
  const f = Math.max(away, corner), fe = smooth(f);
  const SMIN = 1.2, SMAX = PHI * PHI;
  if (st.moving || st.phase === 'idle') sc += (SMIN * Math.pow(SMAX / SMIN, fe) - sc) * (1 - Math.exp(-dt * 1.6));   /* the scale holds while the header holds */

  /* which header this area wants; it only changes while the lens moves, never while a header holds or falls */
  const b = f < .22 ? 0 : f < .5 ? 1 : 2, z = b * 10 + Math.min(2, Math.floor(lx / W * 3)) + 3 * Math.min(2, Math.floor(ly / H * 3));
  /* a new area counts only after 0.7 s in it, and a complete header stays at least 1.5 s before another may take its place:
     on the line between two areas the header no longer flips */
  if (z !== st.candZ) { st.candZ = z; st.candSince = now; }
  /* a header that is forming always finishes; a complete one makes way only after it has stood readable for 1.5 s */
  const settledArea = now - st.candSince > 700, mayGo = st.phase === 'idle' || st.ph < .05 || (st.phase === 'full' && now - st.completeAt > 1500);
  if (z !== zone && st.moving && settledArea && mayGo) { zone = z; visit++; const want = orders[b][visit % orders[b].length];
    if (st.phase === 'idle' || st.ph < .05) { band = b; head = want; } else if (b !== band || want !== head) { st.phase = 'swap'; st.next = [b, want]; } }

  /* the sequence */
  if (reduced) { st.phase = 'full'; st.ph = 1; st.pr = 1; }
  else {
    st.pr = clamp(st.pr + dt * (st.moving ? 1 / T.ringsIn : -1 / T.ringsOut));
    if (st.phase === 'swap') { st.ph -= dt / T.headSwap; if (st.ph <= 0) { st.ph = 0; [band, head] = st.next; st.phase = st.moving ? 'in' : 'idle'; } }
    else if (st.moving) {
      if (st.phase === 'idle' || st.phase === 'out') st.phase = 'in';
      if (st.phase === 'hold') st.phase = 'full';
      if (st.phase === 'in') { st.ph += dt / T.headIn; if (st.ph >= 1) { st.ph = 1; st.phase = 'full'; st.completeAt = now; } }
    } else {
      if (st.phase === 'full') { st.phase = 'hold'; st.holdAt = now; st.holdUntil = now + T.hold * 1000; }
      else if (st.phase === 'in' && st.ph >= .5) { st.ph += dt / T.headIn; if (st.ph >= 1) { st.ph = 1; st.completeAt = now; st.phase = 'hold'; st.holdAt = now; st.holdUntil = now + T.hold * 1000; } }   /* past half: it finishes, then holds */
      else if (st.phase === 'in') { st.phase = 'out'; st.outAt = now; }
      if (st.phase === 'hold' && now >= st.holdUntil) { st.phase = 'out'; st.outAt = now; }
      if (st.phase === 'out') { st.ph -= dt / T.headOut; if (st.ph <= 0) { st.ph = 0; st.phase = 'idle'; } }
    }
  }
  const eh = ease(st.ph), er = ease(st.pr);

  const U = S.size / 100 * D * Math.max(.75, Math.min(1, innerWidth / 1100)) * sc;
  const edge = Math.max(0, 1 - Math.min(lx, W - lx, ly, H - ly) / (150 * U * 1.4)) * S.edges;

  /* the stills */
  bx.globalAlpha = 1; bx.fillStyle = PAGE; bx.fillRect(0, 0, W, H);
  L.forEach(l => { if (!l.w) return; const fl = l.period ? .45 + .55 * (.5 + .5 * Math.sin(time * 2 * Math.PI / l.period + l.phase)) : 1;
    const kk = Math.max(W / l.w, H / l.h); bx.globalAlpha = S.bg * .7 * l.op * fl; bx.drawImage(l.el, (W - l.w * kk) / 2, (H - l.h * kk) / 2, l.w * kk, l.h * kk); });
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, W, H);

  /* the header block and the first ring around it */
  const [htext, hcut] = DATA.bands[band][head], fsH = 15 * U;
  ctx.font = `800 ${fsH}px ${FONT}`;
  const rows = wrap(htext, fsH * 13), lh = fsH * 1.15, bw = Math.max(...rows.map(r => ctx.measureText(r).width)), bh = rows.length * lh;
  const half = Math.hypot(bw / 2, bh / 2);
  /* golden alignment: each ring's baseline is Q = phi^(1/4) times the one inside it; between two baselines the cap height and the
     free space above it stand as phi : 1; the header keeps the same free space to the first ring as each ring keeps to the next */
  const rad1 = half / (1 - (1 - 1 / Q) / (PHI * PHI)), r0 = rad1 / Q;
  const n = Math.max(3, Math.round(3 + (S.rings - 3) * fe));
  const OUT = r0 * Math.pow(Q, n + 1);
  const veil = ctx.createRadialGradient(lx, ly, 0, lx, ly, OUT);
  veil.addColorStop(0, `rgba(17,16,20,${.55 + .35 * er})`); veil.addColorStop(clamp(r0 / OUT, 0, .9), `rgba(17,16,20,${.4 + .3 * er})`); veil.addColorStop(1, 'rgba(17,16,20,0)');
  ctx.fillStyle = veil; ctx.fillRect(0, 0, W, H);

  /* the rings: letters stand on the ring as on a baseline, tops outward, each advancing by its own width; the tracking is set so the
     line closes on itself without a seam */
  geo = [];
  ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  for (let r = 0; r < n; r++) {
    const rad = r0 * Math.pow(Q, r + 1), gap = rad * (Q - 1), cap = gap / PHI, fs = cap / CAP, free = gap - cap, below = rad * (1 - 1 / Q) / (PHI * PHI), q = n > 1 ? r / (n - 1) : 0;
    const done = smooth(er * (n + 1.5) - r * .85) * (1 - .45 * edge * q);
    rot[r] += (r % 2 ? 1 : -1) * (.03 + .16 * q) * (1 + 1.5 * edge) * (1.35 - er) * dt * (reduced ? 0 : 1);
    /* each ring takes the first of his lines, from its own starting point, that fits around it with room to breathe */
    const NF = DATA.frags.length, circ = 2 * Math.PI * rad, start = ((r * 7 + zone * 5 + visit) % NF + NF) % NF;
    let pick = -1; for (let c = 0; c < NF; c++) { const ii = (start + c) % NF; if (unitW(ii) * fs * 1.06 <= circ) { pick = ii; break; } }
    if (pick < 0) continue;
    const seq = (DATA.frags[pick][0].toUpperCase() + '  ·  ').split(''), unit = unitW(pick) * fs;
    const reps = Math.max(1, Math.floor(circ / (unit * 1.06))), track = (circ - reps * unit) / (reps * seq.length);   /* never squeezed */
    geo.push({ rad: rad / D, gap: gap / D, cap: cap / D, free: free / D, below: below / D, half: half / D, fs: fs / D, track: track / D, reps, closure: Math.abs(reps * (unit + track * seq.length) - circ) / D });
    const fade = 1 - Math.pow(q, 1.5) * .7;
    /* the dotted ring sits in the middle of the free space under this ring's baseline */
    ctx.globalAlpha = .1 * fade * (.4 + .6 * er); ctx.strokeStyle = INK; ctx.lineWidth = D; ctx.setLineDash([D, 6 * D]);
    ctx.beginPath(); ctx.arc(lx, ly, rad - below / 2, 0, Math.PI * 2); ctx.stroke(); ctx.setLineDash([]);
    ctx.font = `500 ${fs}px ${FONT}`; ctx.fillStyle = INK;
    const flick = Math.floor(time * (2.5 + 4 * edge));
    let s0 = 0;
    for (let rp = 0; rp < reps; rp++) for (let j = 0; j < seq.length; j++) {
      const ch = seq[j], w = adv(ch) * fs, mid = s0 + w / 2; s0 += w + track;
      if (ch === ' ') continue;
      const id = r * 4099 + rp * 997 + j, h1 = hash(id, 11), h2 = hash(id, 29), h3 = hash(id, 41);
      const vis = smooth((done - h1 * .75) / .25); if (vis <= .01 && h1 > .2) continue;
      const right = h2 < done, glyph = right ? ch : GL[Math.floor(hash(id + flick * 31, r) * 26)];
      const a = rot[r] + mid / rad, out = (1 - done) * (1 - done) * (8 + 46 * h3) * U;
      const x = lx + Math.cos(a) * rad + Math.cos(a + h3 * 6.28) * out, y = ly + Math.sin(a) * rad + Math.sin(a + h3 * 6.28) * out;
      ctx.globalAlpha = fade * (right ? .35 + .6 * done : .14 + .1 * edge) * Math.max(vis, .2);
      const ang = a + Math.PI / 2 + (1 - done) * (h3 - .5) * 1.1;
      ctx.setTransform(Math.cos(ang), Math.sin(ang), -Math.sin(ang), Math.cos(ang), x, y); ctx.fillText(glyph, 0, 0);
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
  }

  /* the header: every letter arrives on its own moment, all are in place when the sequence reaches 1, and leave the same way */
  ctx.font = `800 ${fsH}px ${FONT}`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  let idx = 0;
  rows.forEach((row, ri) => {
    const y0 = ly - bh / 2 + lh * (ri + .5); let x = lx - ctx.measureText(row).width / 2;
    for (const c of row) {
      const w = ctx.measureText(c).width, d = hash(idx, 77), hv = hash(idx, 91);
      const shown = smooth((eh - d * .4) / .6);
      if (c !== ' ' && shown > .01) {
        const settled = shown > .72, off = (1 - shown) * (1 - shown) * (30 + 80 * hv) * U, ang = (1 - shown) * (d - .5) * 1.2;
        const px = x + Math.cos(hv * 6.28) * off, py = y0 + Math.sin(hv * 6.28) * off - (1 - shown) * 16 * U;
        ctx.globalAlpha = shown; ctx.fillStyle = hcut >= 0 && idx >= hcut ? TURN : INK;
        ctx.setTransform(Math.cos(ang), Math.sin(ang), -Math.sin(ang), Math.cos(ang), px, py);
        ctx.fillText(settled ? c : GL[Math.floor(hash(idx, Math.floor(time * 8)) * 26)], 0, 0);
        ctx.setTransform(1, 0, 0, 1, 0, 0);
      }
      x += w; idx++;
    }
    idx++;
  });
  ctx.globalAlpha = 1;
  requestAnimationFrame(frame);
}

/* read-only view for the animation check (only with #lenscheck in the address) */
if (location.hash === '#lenscheck') window.__lens = { state: () => Object.assign({ head, band, zone, scale: sc, geo, Q, PHI, CAP, x: lx / D, y: ly / D }, st) };

let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { const ax = lx / W, ay = ly / H; size(); lx = tx = ax * W; ly = ty = ay * H; }, 200); });
(document.fonts ? document.fonts.ready : Promise.resolve()).then(() => { metrics(); measure(); });
size(); metrics(); lx = tx = W * .62; ly = ty = H * .55; requestAnimationFrame(frame);
})();
</script>
