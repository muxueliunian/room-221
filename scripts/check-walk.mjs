// 用和网页相同的碰撞数据检查：从大门能不能走到每个房间。
import { readFileSync } from 'node:fs';

const m = JSON.parse(readFileSync('public/models/manifest.json', 'utf8'));
const R = 0.17;
const S = 0.03;
const boxes = m.colliders.filter((c) => c.y1 > 0.25 && c.y0 < 1.6);
const free = (x, z) =>
  !boxes.some((c) => {
    const dx = x - Math.max(c.x0, Math.min(x, c.x1));
    const dz = z - Math.max(c.z0, Math.min(z, c.z1));
    return dx * dx + dz * dz < R * R;
  });
const b = m.bounds;
const key = (i, j) => `${i},${j}`;
const cell = (p) => [Math.round((p.x - b.x0) / S), Math.round((p.z - b.z0) / S)];
const pos = ([i, j]) => [b.x0 + i * S, b.z0 + j * S];
const start = cell(m.places[0]);
const seen = new Set([key(...start)]);
const queue = [start];
while (queue.length) {
  const [i, j] = queue.pop();
  for (const [a, c] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const n = [i + a, j + c];
    const [x, z] = pos(n);
    if (x < b.x0 || x > b.x1 || z < b.z0 || z > b.z1 || seen.has(key(...n)) || !free(x, z)) continue;
    seen.add(key(...n));
    queue.push(n);
  }
}
let bad = 0;
for (const p of m.places) {
  const ok = free(p.x, p.z) && seen.has(key(...cell(p)));
  if (!ok) bad++;
  console.log(`${ok ? '通过' : '不通'}  ${p.name}`);
}
if (process.argv.includes('--map')) {
  for (let z = b.z0; z <= b.z1; z += 0.12) {
    let row = '';
    for (let x = b.x0; x <= b.x1; x += 0.06) row += seen.has(key(...cell({ x, z }))) ? '.' : '#';
    console.log(row);
  }
}
process.exit(bad ? 1 : 0);
