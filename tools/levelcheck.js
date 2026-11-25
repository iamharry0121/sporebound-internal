// Sporebound story-mode checker: proves each of the 7 story levels can be finished.
// Goal-directed best-first search over flings using the real physics (src/sim.js) on the
// real generated world (src/gen.js). Rolling and hopping are not even used: flings alone
// must reach the artifact, so the real game (which has more moves) is strictly easier.
//   node tools/levelcheck.js        all 7
//   node tools/levelcheck.js 7      level 7 only
globalThis.SB = require('../src/sim.js');
const GEN = require('../src/gen.js');
const ANG = 6, POWERS = [0.15, 0.25, 0.35, 0.45, 0.55, 0.7, 0.85, 1.0];
const CAP = 24;

function check(n) {
  const w = GEN.makeGenWorld(n);
  const goal = w.goal, start = w.start;
  const dist = p => Math.hypot(p.x - goal.x, p.y - goal.y);
  const key = p => Math.round(p.x / 14) + ',' + Math.round(p.y / 14);
  // best-first: every discovered resting spot stays available; expand the closest ones first
  const open = [{ x: start.x, y: start.y, flings: 0 }], seen = new Set([key(start)]);
  let best = dist(start), expanded = 0;
  while (open.length && expanded < 1600) {
    open.sort((a, b) => dist(a) - dist(b) + (a.flings - b.flings) * 4);
    const batch = open.splice(0, CAP);
    for (const p of batch) {
      expanded++;
      GEN.loadAround(w, p.x, p.y, 2);
      for (let a = 0; a < 360; a += ANG) for (const pw of POWERS) {
        const v = pw * SB.PHYS.VMAX, rad = a * Math.PI / 180;
        const r = SB.simulateShot(w, p.x, p.y, Math.cos(rad) * v, -Math.sin(rad) * v, 0, 900);
        if (r.r === 'goal') return { level: n + 1, name: w.L.info.name, ok: true, flings: p.flings + 1, expanded };
        if (r.r === 'rest') { const k = key(r); if (!seen.has(k)) { seen.add(k); open.push({ x: r.x, y: r.y, flings: p.flings + 1 }); best = Math.min(best, dist(r)); } }
      }
    }
  }
  return { level: n + 1, ok: false, reason: open.length ? 'budget' : 'stuck', best: Math.round(best / 16), expanded };
}
const only = process.argv[2] != null ? [+process.argv[2] - 1] : [...Array(GEN.STORY_LEVELS).keys()];
let fails = 0;
for (const n of only) {
  const t0 = Date.now(), r = check(n);
  if (!r.ok) fails++;
  console.log(JSON.stringify({ ...r, secs: ((Date.now() - t0) / 1000).toFixed(1) }));
}
process.exit(fails ? 1 : 0);
