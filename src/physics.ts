import * as CANNON from 'cannon-es';
import * as THREE from 'three';
import type { BodySpec, Manifest } from './types';

/** 刚体：椅子、箱子、瓶子、鞋。固定的家具和墙是一堆方盒。平时全睡着，碰到才醒。 */
export interface Item {
  spec: BodySpec;
  body: CANNON.Body;
  /** 跟着一起动的画面物件，和各自相对刚体的位置 */
  parts: { node: THREE.Object3D; off: THREE.Matrix4 }[];
  home: { p: CANNON.Vec3; q: CANNON.Quaternion };
  /** 太重、抬不动，只能在地上拖 */
  heavy: boolean;
}

const STEP = 1 / 90;
const PLAYER_R = 0.19;

export class Physics {
  readonly items: Item[] = [];
  readonly world = new CANNON.World({ gravity: new CANNON.Vec3(0, -9.82, 0) });
  /** 有东西在动 */
  active = false;
  private readonly byBody = new Map<CANNON.Body, Item>();
  private readonly apart = new Map<string, [CANNON.Body, CANNON.Body]>();
  private apart0: [string, [CANNON.Body, CANNON.Body]][] = [];
  private acc = 0;
  private held: { item: Item; local: CANNON.Vec3; target: CANNON.Vec3; yaw: number } | null = null;

  constructor(man: Manifest, objects: Map<string, THREE.Object3D>) {
    const w = this.world;
    w.allowSleep = true;
    w.broadphase = new CANNON.SAPBroadphase(w);
    (w.solver as CANNON.GSSolver).iterations = 14;
    const ground = new CANNON.Material('ground');
    const thing = new CANNON.Material('thing');
    const wheel = new CANNON.Material('wheel');
    w.defaultContactMaterial.friction = 0.45;
    w.defaultContactMaterial.restitution = 0.08;
    const pair = (a: CANNON.Material, b: CANNON.Material, friction: number, restitution: number) =>
      w.addContactMaterial(new CANNON.ContactMaterial(a, b, { friction, restitution, contactEquationStiffness: 2e7, contactEquationRelaxation: 4, frictionEquationRelaxation: 4 }));
    pair(thing, ground, 0.42, 0.12);
    pair(thing, thing, 0.4, 0.08);
    pair(wheel, ground, 0.02, 0);
    pair(wheel, thing, 0.1, 0);

    for (const [x0, x1, y0, y1, z0, z1] of man.solids) {
      const b = new CANNON.Body({ type: CANNON.Body.STATIC, material: ground });
      b.addShape(new CANNON.Box(new CANNON.Vec3((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)));
      b.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
      w.addBody(b);
    }
    const plane = new CANNON.Body({ type: CANNON.Body.STATIC, material: ground });
    plane.addShape(new CANNON.Plane());
    plane.quaternion.setFromEuler(-Math.PI / 2, 0, 0);
    plane.position.y = -0.031; // 阳台比屋里低 3 厘米；屋里的地面在 solids 里
    w.addBody(plane);

    for (const spec of man.bodies) {
      const node = objects.get(spec.node);
      if (!node) continue;
      // 质心：按体积取平均，椅子压低一点才站得稳
      const c = new THREE.Vector3();
      let vol = 0;
      for (const b of spec.boxes) {
        const v = b[3] * b[4] * b[5];
        c.addScaledVector(new THREE.Vector3(b[0], b[1], b[2]), v);
        vol += v;
      }
      c.divideScalar(vol);
      if (spec.kind === 'chair') c.set(c.x * 0.3, 0.36, c.z * 0.3);
      if (spec.kind === 'office') c.set(c.x * 0.3, 0.3, c.z * 0.3);
      if (spec.node.startsWith('Suitcase')) c.y *= 0.8;
      const body = new CANNON.Body({
        mass: spec.mass,
        material: spec.kind === 'office' ? wheel : thing,
        linearDamping: spec.kind === 'office' ? 0.55 : 0.08,
        angularDamping: spec.kind === 'office' ? 0.6 : spec.kind === 'round' ? 0.15 : 0.25,
        allowSleep: true,
        sleepSpeedLimit: 0.06,
        sleepTimeLimit: 0.6,
      });
      for (const b of spec.boxes) {
        const at = new CANNON.Vec3(b[0] - c.x, b[1] - c.y, b[2] - c.z);
        const q = new CANNON.Quaternion().setFromAxisAngle(new CANNON.Vec3(0, 1, 0), b[6]);
        if (spec.kind === 'round') {
          const r = Math.min(b[3], b[5]);
          body.addShape(new CANNON.Cylinder(r, r, b[4] * 2, 12), at, q);
        } else body.addShape(new CANNON.Box(new CANNON.Vec3(b[3], b[4], b[5])), at, q);
      }
      body.position.set(node.position.x + c.x, node.position.y + c.y, node.position.z + c.z);
      const base = new THREE.Matrix4().makeTranslation(-body.position.x, -body.position.y, -body.position.z);
      const parts = [spec.node, ...spec.weld].flatMap((n) => {
        const o = objects.get(n);
        if (!o) return [];
        o.updateMatrix();
        o.matrixAutoUpdate = false;
        return [{ node: o, off: base.clone().multiply(o.matrix) }];
      });
      const item: Item = { spec, body, parts, home: { p: body.position.clone(), q: body.quaternion.clone() }, heavy: spec.mass > 2.6 && spec.node !== 'Backpack' };
      if (item.heavy) {
        body.angularFactor.set(0, 1, 0); // 椅子和箱子只在地上滑、转，不会翻倒，省得参观时挡一地
        body.updateMassProperties();
      }
      body.sleep();
      w.addBody(body);
      this.byBody.set(body, item);
      this.items.push(item);
    }
    this.ignoreTouching();
  }

  /** 搭景时有些东西本来就挨着、略微嵌在一起（外套压着椅子、书包靠着箱子），一醒就会互相弹开。
   * 这些横向的重叠先不算碰撞，等它们分开过一次再恢复。 */
  private ignoreTouching() {
    const w = this.world;
    for (const it of this.items) it.body.wakeUp();
    w.step(1e-4);
    const held = new Set<string>(); // 靠它托着的不能忽略，不然会掉下去
    const key = (a: CANNON.Body, b: CANNON.Body) => (a.id < b.id ? `${a.id},${b.id}` : `${b.id},${a.id}`);
    for (const c of w.contacts) {
      const a = c.bi.position.vadd(c.ri);
      const b = c.bj.position.vadd(c.rj);
      const [low, top] = c.bi.position.y < c.bj.position.y ? [c.bi, c.bj] : [c.bj, c.bi];
      const deep = -b.vsub(a).dot(c.ni);
      if (Math.abs(c.ni.y) > 0.75 && a.y < top.position.y - 0.003 && top.type === CANNON.Body.DYNAMIC) held.add(key(low, top));
      else if (deep > 0.003) this.apart.set(key(low, top), [low, top]);
    }
    for (const k of held) this.apart.delete(k);
    this.apart0 = [...this.apart];
    const old = w.broadphase.needBroadphaseCollision.bind(w.broadphase);
    w.broadphase.needBroadphaseCollision = (a, b) => old(a, b) && !this.apart.has(key(a, b));
    this.reset();
  }

  /** 从射线找到碰到的第一样东西 */
  pick(from: THREE.Vector3, dir: THREE.Vector3, far: number): { item: Item | null; dist: number; point: THREE.Vector3 } | null {
    const a = new CANNON.Vec3(from.x, from.y, from.z);
    const b = new CANNON.Vec3(from.x + dir.x * far, from.y + dir.y * far, from.z + dir.z * far);
    const r = new CANNON.RaycastResult();
    this.world.raycastClosest(a, b, { skipBackfaces: true }, r);
    if (!r.hasHit || !r.body) return null;
    const p = r.hitPointWorld;
    return { item: this.byBody.get(r.body) ?? null, dist: a.distanceTo(p), point: new THREE.Vector3(p.x, p.y, p.z) };
  }

  grab(item: Item, point: THREE.Vector3) {
    const local = item.body.pointToLocalFrame(new CANNON.Vec3(point.x, point.y, point.z));
    this.held = { item, local, target: new CANNON.Vec3(point.x, point.y, point.z), yaw: 0 };
    item.body.wakeUp();
    this.active = true;
  }

  drag(p: THREE.Vector3) {
    this.held?.target.set(p.x, p.y, p.z);
  }

  drop() {
    const h = this.held;
    this.held = null;
    if (h) {
      const v = h.item.body.velocity;
      const s = v.length();
      if (s > 3.2) v.scale(3.2 / s, v);
    }
  }

  get holding() {
    return this.held?.item ?? null;
  }

  private pull() {
    const h = this.held;
    if (!h) return;
    const b = h.item.body;
    b.wakeUp();
    const at = b.pointToWorldFrame(h.local);
    const d = h.target.vsub(at);
    const lim = h.item.heavy ? 1.6 : 3.4;
    const want = d.scale(h.item.heavy ? 9 : 14);
    if (h.item.heavy) want.y = 0;
    const l = want.length();
    if (l > lim) want.scale(lim / l, want);
    if (h.item.heavy) {
      // 在地上拖：保持直立，抓着的那一边先动，自己会转
      const r = at.vsub(b.position);
      b.velocity.x += (want.x - b.velocity.x) * 0.35;
      b.velocity.z += (want.z - b.velocity.z) * 0.35;
      const turn = (r.z * want.x - r.x * want.z) * 2.2;
      b.angularVelocity.y += (turn - b.angularVelocity.y) * 0.25;
      b.angularVelocity.x *= 0.5;
      b.angularVelocity.z *= 0.5;
    } else {
      b.velocity.x += (want.x - b.velocity.x) * 0.5;
      b.velocity.y += (want.y - b.velocity.y) * 0.5;
      b.velocity.z += (want.z - b.velocity.z) * 0.5;
      b.angularVelocity.scale(0.90, b.angularVelocity);
    }
  }

  /** 人走过来：推得动的推开，推不动的挡住人。pos 会被改成不穿进去的位置 */
  push(pos: THREE.Vector3, vel: THREE.Vector2) {
    const q = new CANNON.Vec3();
    const l = new CANNON.Vec3();
    for (const it of this.items) {
      const b = it.body;
      if (Math.hypot(b.position.x - pos.x, b.position.z - pos.z) > b.boundingRadius + PLAYER_R) continue;
      if (this.held?.item === it) continue;
      for (let i = 0; i < b.shapes.length; i++) {
        const s = b.shapes[i];
        const e = s instanceof CANNON.Box ? s.halfExtents : new CANNON.Vec3((s as CANNON.Cylinder).radiusTop, (s as CANNON.Cylinder).height / 2, (s as CANNON.Cylinder).radiusTop);
        // 身体当成几个球：脚踝、膝、腰、胸
        for (const y of [0.16, 0.45, 0.8, 1.15]) {
          q.set(pos.x, pos.y + y, pos.z);
          b.pointToLocalFrame(q, l);
          l.vsub(b.shapeOffsets[i], l);
          b.shapeOrientations[i].inverse().vmult(l, l);
          const c = new CANNON.Vec3(Math.max(-e.x, Math.min(e.x, l.x)), Math.max(-e.y, Math.min(e.y, l.y)), Math.max(-e.z, Math.min(e.z, l.z)));
          const d = l.vsub(c);
          const len = d.length();
          if (len >= PLAYER_R || len < 1e-5) continue;
          b.shapeOrientations[i].vmult(d, d);
          b.quaternion.vmult(d, d);
          const h = Math.hypot(d.x, d.z);
          if (h < 1e-4) continue;
          const nx = d.x / h;
          const nz = d.z / h;
          const into = Math.max(0, -(vel.x * nx + vel.y * nz)); // 朝它走的速度
          const give = it.spec.mass > 8 ? 0.55 : 0.85;
          b.wakeUp();
          this.active = true;
          const have = -(b.velocity.x * nx + b.velocity.z * nz);
          if (have < into * give) {
            b.velocity.x -= nx * (into * give - have);
            b.velocity.z -= nz * (into * give - have);
            if (!it.heavy) b.velocity.y += into * 0.08;
            else b.angularVelocity.y += ((q.z - b.position.z) * nx - (q.x - b.position.x) * nz) * into * 0.8;
          }
          const out = Math.min(PLAYER_R - len, 0.03);
          pos.x += nx * out;
          pos.z += nz * out;
        }
      }
    }
  }

  reset() {
    this.held = null;
    for (const [k, v] of this.apart0) this.apart.set(k, v);
    for (const it of this.items) {
      it.body.position.copy(it.home.p);
      it.body.quaternion.copy(it.home.q);
      it.body.velocity.setZero();
      it.body.angularVelocity.setZero();
      this.show(it);
    }
    for (const it of this.items) it.body.sleep();
  }

  private show(it: Item) {
    const b = it.body;
    const m = new THREE.Matrix4().compose(new THREE.Vector3(b.position.x, b.position.y, b.position.z), new THREE.Quaternion(b.quaternion.x, b.quaternion.y, b.quaternion.z, b.quaternion.w), new THREE.Vector3(1, 1, 1));
    for (const p of it.parts) {
      p.node.matrix.multiplyMatrices(m, p.off);
      p.node.matrixWorldNeedsUpdate = true;
    }
  }

  /** 返回这一帧有没有东西动过 */
  update(dt: number) {
    if (!this.active) return false;
    this.acc = Math.min(this.acc + dt, 0.06);
    while (this.acc >= STEP) {
      this.acc -= STEP;
      this.pull();
      for (const it of this.items) {
        const v = it.body.velocity;
        const s = v.length();
        if (s > 5) v.scale(5 / s, v); // 卡在一起时不要弹飞
        const a = it.body.angularVelocity;
        const t = a.length();
        if (t > 14) a.scale(14 / t, a);
        if (it.spec.kind === 'office') a.y *= 0.985;
      }
      this.world.step(STEP);
    }
    for (const [k, [a, b]] of this.apart) if (!a.aabb.overlaps(b.aabb)) this.apart.delete(k);
    let any = false;
    for (const it of this.items) {
      if (it.body.sleepState === CANNON.Body.SLEEPING) continue;
      any = true;
      if (it.body.position.y < -1) {
        it.body.position.copy(it.home.p); // 万一漏下去，放回原处
        it.body.velocity.setZero();
      }
      this.show(it);
    }
    if (!any && !this.held) this.active = false;
    return any;
  }
}
