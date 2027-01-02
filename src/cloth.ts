import * as THREE from 'three';
import type { ClothSpec, Manifest } from './types';

/** 布料：粗网格上做位置约束（XPBD），画面用的细网格跟着它走。
 * 休息时的形状就是建模时算好的褶子，拉一下会动、会荡，放手以后垂回来；使劲拽能从夹子上扯下来。 */
const THICK = 0.007;

interface Bind { mesh: THREE.Mesh; tri: Uint32Array; w: Float32Array; off: Float32Array; nor: Float32Array; inv: THREE.Matrix4; pos: THREE.BufferAttribute; nrm: THREE.BufferAttribute }

export interface Mover { x: number; y: number; z: number; speed: number }

export class Cloth {
  readonly p: Float32Array;
  awake = false;
  /** 还挂着没有 */
  hung = true;
  private readonly v: Float32Array;
  private readonly o: Float32Array;
  private readonly home: Float32Array;
  private readonly im: Float32Array;
  private readonly im0: Float32Array;
  private readonly tri: number[];
  private readonly edges: Int32Array;
  private readonly rest: Float32Array;
  private readonly soft: Float32Array;
  private readonly binds: Bind[] = [];
  private readonly boxes: number[][];
  private readonly skip: Uint32Array;
  private readonly rods: number[][];
  private readonly rail = new Set<number>();
  private hold: { i: number; x: number; y: number; z: number; strain: number } | null = null;
  private calm = 0;
  /** 这一帧可能碰到的方盒 */
  private readonly near: number[] = [];
  readonly box = new THREE.Box3();

  constructor(
    readonly name: string,
    readonly node: THREE.Object3D,
    private readonly spec: ClothSpec,
    man: Manifest,
  ) {
    const n = spec.pos.length / 3;
    this.p = Float32Array.from(spec.pos);
    this.home = this.p.slice();
    this.o = this.p.slice();
    this.v = new Float32Array(n * 3);
    this.im = new Float32Array(n).fill(n / spec.mass);
    for (const i of spec.pins) this.im[i] = 0;
    this.im0 = this.im.slice();
    for (const i of spec.rail) this.rail.add(i);
    this.tri = spec.tri;

    // 约束：每条边保持长度；隔着一条边的两个对角点保持距离（抗弯，软）
    const seen = new Map<number, number>();
    const e: number[] = [];
    const soft: number[] = [];
    for (let t = 0; t < spec.tri.length; t += 3) {
      for (let k = 0; k < 3; k++) {
        const a = spec.tri[t + k];
        const b = spec.tri[t + ((k + 1) % 3)];
        const c = spec.tri[t + ((k + 2) % 3)];
        const key = Math.min(a, b) * n + Math.max(a, b);
        const d = seen.get(key);
        if (d === undefined) {
          seen.set(key, c);
          e.push(a, b);
          soft.push(1e-7);
        } else {
          e.push(c, d);
          soft.push(spec.rail.length ? 0.004 : 0.0016);
        }
      }
    }
    this.edges = Int32Array.from(e);
    this.soft = Float32Array.from(soft);
    this.rest = new Float32Array(soft.length);
    for (let i = 0; i < soft.length; i++) this.rest[i] = this.dist(e[i * 2], e[i * 2 + 1]);

    this.bounds();
    const near = this.box.clone().expandByVector(new THREE.Vector3(0.9, 0, 0.9));
    near.min.y = -0.1;
    this.boxes = man.solids.filter((b) => b[1] > near.min.x && b[0] < near.max.x && b[3] > near.min.y && b[2] < near.max.y && b[5] > near.min.z && b[4] < near.max.z).slice(0, 96);
    // 一开始就贴着或陷在里面的碰撞盒不管，免得一醒就被弹开
    this.skip = new Uint32Array(n * 3);
    for (let i = 0; i < n; i++) this.boxes.forEach((b, k) => this.inside(i, b, THICK * 1.3) && (this.skip[i * 3 + (k >> 5)] |= 1 << (k & 31)));
    this.rods = [...man.rods, ...(spec.rod ? [spec.rod] : [])].filter((r) => Math.hypot((r[0] + r[3]) / 2 - (near.min.x + near.max.x) / 2, (r[2] + r[5]) / 2 - (near.min.z + near.max.z) / 2) < 2);
    this.bind(new Set(spec.mats));
  }

  private dist(a: number, b: number) {
    const p = this.p;
    return Math.hypot(p[a * 3] - p[b * 3], p[a * 3 + 1] - p[b * 3 + 1], p[a * 3 + 2] - p[b * 3 + 2]);
  }

  private inside(i: number, b: number[], t: number) {
    const x = this.p[i * 3];
    const y = this.p[i * 3 + 1];
    const z = this.p[i * 3 + 2];
    return x > b[0] - t && x < b[1] + t && y > b[2] - t && y < b[3] + t && z > b[4] - t && z < b[5] + t;
  }

  private bounds() {
    this.box.makeEmpty();
    const q = new THREE.Vector3();
    for (let i = 0; i < this.p.length; i += 3) this.box.expandByPoint(q.fromArray(this.p, i));
  }

  /** 细网格的每个顶点记住自己贴着粗网格哪块三角形、离它多远 */
  private bind(mats: Set<string>) {
    this.node.updateWorldMatrix(true, true);
    const T = this.tri.length / 3;
    const cell = 0.08;
    const grid = new Map<string, number[]>();
    const key = (x: number, y: number, z: number) => `${Math.floor(x / cell)},${Math.floor(y / cell)},${Math.floor(z / cell)}`;
    const c = new THREE.Vector3();
    for (let t = 0; t < T; t++) {
      c.set(0, 0, 0);
      for (let k = 0; k < 3; k++) for (let a = 0; a < 3; a++) c.setComponent(a, c.getComponent(a) + this.p[this.tri[t * 3 + k] * 3 + a] / 3);
      const q = key(c.x, c.y, c.z);
      if (!grid.has(q)) grid.set(q, []);
      grid.get(q)!.push(t);
    }
    const A = new THREE.Vector3();
    const B = new THREE.Vector3();
    const C = new THREE.Vector3();
    const tri = new THREE.Triangle(A, B, C);
    const hit = new THREE.Vector3();
    const bar = new THREE.Vector3();
    const P = new THREE.Vector3();
    const N = new THREE.Vector3();
    const load = (t: number) => {
      A.fromArray(this.p, this.tri[t * 3] * 3);
      B.fromArray(this.p, this.tri[t * 3 + 1] * 3);
      C.fromArray(this.p, this.tri[t * 3 + 2] * 3);
    };
    this.node.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh || !mats.has((m.material as THREE.Material).name)) return;
      const src = m.geometry;
      const count = src.attributes.position.count;
      const g = new THREE.BufferGeometry();
      for (const [k, a] of Object.entries(src.attributes)) if (k !== 'position' && k !== 'normal') g.setAttribute(k, a);
      g.setIndex(src.index);
      const pos = new THREE.BufferAttribute(new Float32Array(count * 3), 3).setUsage(THREE.DynamicDrawUsage);
      const nrm = new THREE.BufferAttribute(new Float32Array(count * 3), 3).setUsage(THREE.DynamicDrawUsage);
      const b: Bind = { mesh: m, tri: new Uint32Array(count), w: new Float32Array(count * 3), off: new Float32Array(count * 3), nor: new Float32Array(count * 3), inv: m.matrixWorld.clone().invert(), pos, nrm };
      const nm = new THREE.Matrix3().getNormalMatrix(m.matrixWorld);
      for (let i = 0; i < count; i++) {
        P.fromBufferAttribute(src.attributes.position as THREE.BufferAttribute, i).applyMatrix4(m.matrixWorld);
        N.fromBufferAttribute(src.attributes.normal as THREE.BufferAttribute, i).applyMatrix3(nm).normalize();
        pos.setXYZ(i, P.x, P.y, P.z);
        nrm.setXYZ(i, N.x, N.y, N.z);
        let best = 1e9;
        let bt = 0;
        const gx = Math.floor(P.x / cell);
        const gy = Math.floor(P.y / cell);
        const gz = Math.floor(P.z / cell);
        for (let r = 1; r < 6 && best > 1e8; r++)
          for (let x = -r; x <= r; x++)
            for (let y = -r; y <= r; y++)
              for (let z = -r; z <= r; z++)
                for (const t of grid.get(`${gx + x},${gy + y},${gz + z}`) ?? []) {
                  load(t);
                  tri.closestPointToPoint(P, hit);
                  const d = hit.distanceToSquared(P);
                  if (d < best) {
                    best = d;
                    bt = t;
                  }
                }
        load(bt);
        tri.closestPointToPoint(P, hit);
        tri.getBarycoord(hit, bar);
        b.tri[i] = bt;
        bar.toArray(b.w, i * 3);
        const f = this.frame(bt);
        const d = P.sub(hit);
        b.off.set([d.dot(f[0]), d.dot(f[1]), d.dot(f[2])], i * 3);
        b.nor.set([N.dot(f[0]), N.dot(f[1]), N.dot(f[2])], i * 3);
      }
      g.setAttribute('position', pos);
      g.setAttribute('normal', nrm);
      m.geometry = g;
      m.frustumCulled = false;
      // 顶点直接存世界坐标
      m.matrixAutoUpdate = false;
      m.matrix.copy(m.parent!.matrixWorld).invert();
      m.updateMatrixWorld(true);
      this.binds.push(b);
    });
  }

  private readonly fr = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  private frame(t: number) {
    const p = this.p;
    const a = this.tri[t * 3] * 3;
    const b = this.tri[t * 3 + 1] * 3;
    const c = this.tri[t * 3 + 2] * 3;
    const [u, v, n] = this.fr;
    u.set(p[b] - p[a], p[b + 1] - p[a + 1], p[b + 2] - p[a + 2]);
    v.set(p[c] - p[a], p[c + 1] - p[a + 1], p[c + 2] - p[a + 2]);
    n.crossVectors(u, v).normalize();
    u.normalize();
    v.crossVectors(n, u);
    return this.fr;
  }

  private skin() {
    const T = this.tri.length / 3;
    const F = new Float32Array(T * 9);
    for (let t = 0; t < T; t++) {
      const [u, v, n] = this.frame(t);
      F.set([u.x, u.y, u.z, v.x, v.y, v.z, n.x, n.y, n.z], t * 9);
    }
    const p = this.p;
    for (const b of this.binds) {
      const P = b.pos.array as Float32Array;
      const N = b.nrm.array as Float32Array;
      for (let i = 0; i < b.tri.length; i++) {
        const t = b.tri[i];
        const q = i * 3;
        const f = t * 9;
        const A = this.tri[t * 3] * 3;
        const B = this.tri[t * 3 + 1] * 3;
        const C = this.tri[t * 3 + 2] * 3;
        for (let k = 0; k < 3; k++) {
          P[q + k] = p[A + k] * b.w[q] + p[B + k] * b.w[q + 1] + p[C + k] * b.w[q + 2] + F[f + k] * b.off[q] + F[f + 3 + k] * b.off[q + 1] + F[f + 6 + k] * b.off[q + 2];
          N[q + k] = F[f + k] * b.nor[q] + F[f + 3 + k] * b.nor[q + 1] + F[f + 6 + k] * b.nor[q + 2];
        }
      }
      b.pos.needsUpdate = b.nrm.needsUpdate = true;
    }
  }

  /** 射线碰到布没有 */
  pick(ray: THREE.Ray, far: number): { dist: number; i: number; point: THREE.Vector3 } | null {
    if (!ray.intersectsBox(this.box.clone().expandByScalar(0.02))) return null;
    const a = new THREE.Vector3();
    const b = new THREE.Vector3();
    const c = new THREE.Vector3();
    const h = new THREE.Vector3();
    let best: { dist: number; i: number; point: THREE.Vector3 } | null = null;
    for (let t = 0; t < this.tri.length; t += 3) {
      a.fromArray(this.p, this.tri[t] * 3);
      b.fromArray(this.p, this.tri[t + 1] * 3);
      c.fromArray(this.p, this.tri[t + 2] * 3);
      if (!ray.intersectTriangle(a, b, c, false, h)) continue;
      const d = h.distanceTo(ray.origin);
      if (d > far || (best && d >= best.dist)) continue;
      const k = [a, b, c].map((q) => q.distanceToSquared(h));
      best = { dist: d, i: this.tri[t + k.indexOf(Math.min(...k))], point: h.clone() };
    }
    return best;
  }

  grab(i: number, p: THREE.Vector3) {
    this.hold = { i, x: p.x, y: p.y, z: p.z, strain: 0 };
    this.wake();
  }
  drag(p: THREE.Vector3) {
    if (this.hold) Object.assign(this.hold, { x: p.x, y: p.y, z: p.z });
  }
  drop() {
    this.hold = null;
  }
  /** 点一下：往里推一把 */
  poke(i: number, d: THREE.Vector3) {
    const at = [0, 1, 2].map((k) => this.p[i * 3 + k]);
    for (let j = 0; j < this.im.length; j++) {
      if (!this.im[j]) continue;
      const r = Math.hypot(this.p[j * 3] - at[0], this.p[j * 3 + 1] - at[1], this.p[j * 3 + 2] - at[2]);
      const k = 1.5 * Math.exp(-(r * r) / 0.02);
      this.v[j * 3] += d.x * k;
      this.v[j * 3 + 1] += d.y * k;
      this.v[j * 3 + 2] += d.z * k;
    }
    this.wake();
  }
  wake() {
    this.awake = true;
    this.calm = 0;
  }
  reset() {
    this.hold = null;
    this.p.set(this.home);
    this.v.fill(0);
    this.im.set(this.im0);
    this.hung = true;
    this.awake = false;
    this.bounds();
    this.skin();
  }

  /** 返回这一帧动了没有。me 是人，wind 是风扇吹来的风 */
  update(dt: number, me: Mover, wind: (x: number, y: number, z: number, t: number) => number, time: number) {
    const c = this.box;
    const near = me.x > c.min.x - 0.35 && me.x < c.max.x + 0.35 && me.z > c.min.z - 0.35 && me.z < c.max.z + 0.35 && me.y < c.max.y;
    if (near && me.speed > 0.15) this.wake();
    const blow = !this.hung ? 0 : wind((c.min.x + c.max.x) / 2, (c.min.y + c.max.y) / 2, (c.min.z + c.max.z) / 2, time);
    if (Math.abs(blow) > 0.02) this.wake();
    if (!this.awake) return false;
    // 只是被风吹着的时候慢半拍地飘，省一半计算；步长不能放大，不然布会像橡皮一样拉长
    const SUB = blow && !this.hold && !near ? 4 : 8;
    const h = Math.min(dt, 1 / 40) / 8;
    const { p, o, v, im } = this;
    const n = im.length;
    const E = this.edges;
    this.near.length = 0;
    const m0 = 0.06;
    this.boxes.forEach((b, k) => {
      if (b[1] > c.min.x - m0 && b[0] < c.max.x + m0 && b[3] > c.min.y - m0 && b[2] < c.max.y + m0 && b[5] > c.min.z - m0 && b[4] < c.max.z + m0) this.near.push(k);
    });
    let fast = 0;
    for (let s = 0; s < SUB; s++) {
      for (let i = 0; i < n; i++) {
        const q = i * 3;
        o[q] = p[q];
        o[q + 1] = p[q + 1];
        o[q + 2] = p[q + 2];
        if (im[i] === 0) continue;
        const rail = this.rail.has(i);
        if (!rail) v[q + 1] -= 9.8 * h;
        if (blow) {
          const g = blow * (0.6 + 0.6 * Math.sin(time * 2.1 + p[q + 1] * 5 + p[q + 2] * 3));
          v[q] += g * h * 2.2;
          v[q + 2] += g * h * 1.4 * Math.sin(time * 1.3 + p[q] * 4);
        }
        p[q] += v[q] * h;
        p[q + 1] += v[q + 1] * h;
        p[q + 2] += v[q + 2] * h;
      }
      if (this.hold) {
        const q = this.hold.i * 3;
        const k = 0.25;
        const dx = this.hold.x - p[q];
        const dy = this.hold.y - p[q + 1];
        const dz = this.hold.z - p[q + 2];
        const l = Math.hypot(dx, dy, dz);
        const m = l > 0.02 ? 0.02 / l : 1; // 一小步最多拉 2 厘米，不会穿
        p[q] += dx * k * m;
        p[q + 1] += dy * k * m;
        p[q + 2] += dz * k * m;
        this.hold.strain = l;
      }
      for (let c2 = 0; c2 < this.rest.length; c2++) {
        const a = E[c2 * 2];
        const b = E[c2 * 2 + 1];
        const wa = im[a];
        const wb = im[b];
        if (wa + wb === 0) continue;
        const qa = a * 3;
        const qb = b * 3;
        const x = p[qa] - p[qb];
        const y = p[qa + 1] - p[qb + 1];
        const z = p[qa + 2] - p[qb + 2];
        const l = Math.sqrt(x * x + y * y + z * z);
        if (l < 1e-7) continue;
        const k = (l - this.rest[c2]) / (wa + wb + this.soft[c2] / (h * h)) / l;
        p[qa] -= x * k * wa;
        p[qa + 1] -= y * k * wa;
        p[qa + 2] -= z * k * wa;
        p[qb] += x * k * wb;
        p[qb + 1] += y * k * wb;
        p[qb + 2] += z * k * wb;
      }
      for (let i = 0; i < n; i++) {
        if (im[i] === 0) continue;
        const q = i * 3;
        if (this.rail.has(i)) {
          // 挂环只能沿杆子滑，有一点涩
          p[q + 1] = this.home[q + 1];
          p[q + 2] = this.home[q + 2];
          const sp = this.spec.span!;
          const lo = sp[0] < 0 ? sp[0] - 0.02 : 0.47;
          const hi = sp[0] < 0 ? -0.5 : sp[1] + 0.06;
          p[q] = Math.max(lo, Math.min(hi, o[q] + (p[q] - o[q]) * 0.95));
          if (Math.abs(p[q] - o[q]) < 9e-5) p[q] = o[q];
          continue;
        }
        this.collide(i, me);
      }
      const damp = Math.exp(-h * (this.hung ? 1.6 : 2.6));
      for (let q = 0; q < p.length; q++) v[q] = ((p[q] - o[q]) / h) * damp;
    }
    for (let q = 0; q < v.length; q++) fast = Math.max(fast, Math.abs(v[q]));
    // 拽得太狠，夹子松开
    if (this.hold && this.spec.tear && this.hung && this.hold.strain > 0.28) {
      for (const i of this.spec.pins) this.im[i] = n / this.spec.mass;
      this.hung = false;
    }
    this.calm = fast < 0.035 && !this.hold ? this.calm + dt : 0;
    if (this.calm > 0.5) {
      this.awake = false;
      v.fill(0);
    }
    this.bounds();
    this.skin();
    return true;
  }

  private collide(i: number, me: Mover) {
    const { p, o } = this;
    const q = i * 3;
    let hit = false;
    for (const k of this.near) {
      const b = this.boxes[k];
      const x = p[q];
      const y = p[q + 1];
      const z = p[q + 2];
      if (x < b[0] - THICK || x > b[1] + THICK || y < b[2] - THICK || y > b[3] + THICK || z < b[4] - THICK || z > b[5] + THICK) {
        if (this.skip[q + (k >> 5)] & (1 << (k & 31))) this.skip[q + (k >> 5)] &= ~(1 << (k & 31)); // 离开过一次，以后就照常碰撞
        continue;
      }
      if (this.skip[q + (k >> 5)] & (1 << (k & 31))) continue;
      const d = [x - b[0] + THICK, b[1] + THICK - x, y - b[2] + THICK, b[3] + THICK - y, z - b[4] + THICK, b[5] + THICK - z];
      const m = Math.min(...d);
      const j = d.indexOf(m);
      if (m > 0.08) continue;
      p[q + (j >> 1)] += j & 1 ? m : -m;
      hit = true;
    }
    for (const r of this.rods) hit = this.capsule(q, r[0], r[1], r[2], r[3], r[4], r[5], r[6] + THICK) || hit;
    hit = this.capsule(q, me.x, me.y + 0.1, me.z, me.x, me.y + 1.5, me.z, 0.2) || hit;
    if (p[q + 1] < 0.006) {
      p[q + 1] = 0.006;
      hit = true;
    }
    if (hit) {
      // 摩擦
      for (let k = 0; k < 3; k++) p[q + k] -= (p[q + k] - o[q + k]) * 0.35;
    }
  }

  private capsule(q: number, ax: number, ay: number, az: number, bx: number, by: number, bz: number, r: number) {
    const p = this.p;
    const ux = bx - ax;
    const uy = by - ay;
    const uz = bz - az;
    const t = Math.max(0, Math.min(1, ((p[q] - ax) * ux + (p[q + 1] - ay) * uy + (p[q + 2] - az) * uz) / (ux * ux + uy * uy + uz * uz)));
    const x = p[q] - ax - ux * t;
    const y = p[q + 1] - ay - uy * t;
    const z = p[q + 2] - az - uz * t;
    const l = Math.sqrt(x * x + y * y + z * z);
    if (l >= r || l < 1e-6) return false;
    const k = (r - l) / l;
    p[q] += x * k;
    p[q + 1] += y * k;
    p[q + 2] += z * k;
    return true;
  }
}
