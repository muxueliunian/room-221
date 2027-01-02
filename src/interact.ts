import * as CANNON from 'cannon-es';
import * as THREE from 'three';
import { Cloth } from './cloth';
import { type Item, Physics } from './physics';
import type { Player } from './player';
import type { World } from './world';

/** 一下就完成的动作：按开关、开关门、开关屏幕 */
interface Tap { node: THREE.Object3D; box: THREE.Box3; reach: number; label: () => string; run: () => void }
interface Leaf { node: THREE.Object3D; open: number; now: number; want: number; auto?: { x: number; z: number; near: number }; manual: 0 | 1 | null; body?: CANNON.Body }
interface Fan { head: THREE.Object3D; blades: THREE.Object3D; axis: THREE.Vector3; level: number; speed: number; angle: number; swing: number; at: THREE.Vector3; out: THREE.Vector3; knob?: THREE.Object3D; ghosts: THREE.Object3D[] }
type Hit = { dist: number; point: THREE.Vector3; label: string } & ({ kind: 'tap'; tap: Tap } | { kind: 'item'; item: Item } | { kind: 'cloth'; cloth: Cloth; i: number });

const REACH = 2.1;
const LEVELS = ['关', '低速', '高速'];
const LAMPS: Record<string, [string, string[]]> = {
  Rocker_Room: ['日光灯', ['tube1', 'tube2']],
  Rocker_Passage: ['通道灯', ['passage']],
  Rocker_Bath: ['厕所灯', ['bath']],
};
const SCREENS: Record<string, string> = { Monitor: '电竞显示器', GamingLaptop: '游戏本', Monitor_Right: '显示器', Laptop_Stand: '笔记本电脑' };

export class Interact {
  readonly physics: Physics;
  readonly cloths: Cloth[] = [];
  readonly fans: Fan[] = [];
  readonly screens = new Map<string, boolean>();
  /** 灯、风扇、屏幕有变化时通知面板 */
  onState?: () => void;
  /** 鼠标指着什么 */
  hover: Hit | null = null;
  enabled = false;

  private readonly taps: Tap[] = [];
  private readonly leaves: Leaf[] = [];
  private readonly still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private readonly ray = new THREE.Raycaster();
  private readonly mouse = new THREE.Vector2();
  private press: { id: number; x: number; y: number; hit: Hit | null; timer: number; touch: boolean } | null = null;
  private hold: { cloth?: Cloth; item?: Item; dist: number; lift: number } | null = null;
  private time = 0;
  private look = false;
  private seen = '';
  private nextLook = 0;

  constructor(
    private readonly world: World,
    private readonly player: Player,
    private readonly cam: THREE.PerspectiveCamera,
    private readonly el: HTMLCanvasElement,
    private readonly tag: HTMLElement,
  ) {
    const { manifest: man, objects, rig } = world;
    const get = (n: string) => objects.get(n);
    for (const d of man.doors) this.leaf(d.node, d);
    for (const [n, o] of objects) if (/^(EntryDoor_Leaf|Cabinet_(Lower|Upper)_)/.test(n) && o.userData.open_deg !== undefined) this.leaf(n);

    for (const [n, [label, layers]] of Object.entries(LAMPS)) {
      const o = get(n);
      if (!o) continue;
      this.tap(o, 1.9, 0.03, () => (rig.on[layers[0]] ? `关${label}` : `开${label}`), () => this.lamp(layers, !rig.on[layers[0]]));
    }
    for (const i of [1, 2]) {
      const head = get(`Fan_${i}_Head`);
      const blades = get(`Fan_${i}_Blades`);
      if (!head || !blades) continue;
      const s = blades.userData.spin as number[];
      const axis = new THREE.Vector3(s[0], s[2], -s[1]).normalize();
      blades.updateMatrixWorld();
      head.updateMatrixWorld();
      head.attach(blades);
      const fan: Fan = { head, blades, axis, level: 0, speed: 0, angle: 0, swing: i * 1.7, at: blades.getWorldPosition(new THREE.Vector3()), out: axis.clone().negate(), knob: get(`Knob_${i}`), ghosts: world.ghosts(blades, 6) };
      this.fans.push(fan);
      const act = () => this.setFan(fan, (fan.level + 1) % 3);
      const label = () => `风扇：${LEVELS[fan.level]}，按一下换到${LEVELS[(fan.level + 1) % 3]}`;
      this.tap(head, 2.6, 0.02, label, act);
      if (fan.knob) this.tap(fan.knob, 1.9, 0.022, label, act);
    }
    for (const [n, label] of Object.entries(SCREENS)) {
      const o = get(n);
      if (!o) continue;
      this.screens.set(n, true);
      this.tap(o, 2.1, 0, () => (this.screens.get(n) ? `关掉${label}` : `打开${label}`), () => this.screen(n, !this.screens.get(n)));
    }

    this.physics = new Physics(man, objects);
    for (const l of this.leaves) this.solidLeaf(l);
    for (const [n, c] of Object.entries(man.cloths)) {
      const o = get(n);
      if (o) this.cloths.push(new Cloth(n, o, c, man));
    }

    // 比走动和转头先拿到按下的事件
    el.addEventListener('pointerdown', (e) => this.down(e), true);
    addEventListener('pointermove', (e) => this.move(e));
    for (const t of ['pointerup', 'pointercancel'] as const) addEventListener(t, (e) => this.up(e), true);
    el.addEventListener('pointerleave', () => (this.look = false));
    el.addEventListener('wheel', (e) => {
      if (this.hold) this.hold.dist = THREE.MathUtils.clamp(this.hold.dist - Math.sign(e.deltaY) * 0.06, 0.35, REACH);
    }, { passive: true });
  }

  // ---------- 灯、风扇、屏幕、门 ----------
  lamp(layers: string[], on: boolean) {
    for (const l of layers) this.world.rig.set(l, on);
    this.onState?.();
  }
  setFan(f: Fan, level: number) {
    f.level = level;
    this.onState?.();
  }
  screen(n: string, on: boolean) {
    this.screens.set(n, on);
    this.world.setScreen(n, on);
    this.onState?.();
  }

  private tap(node: THREE.Object3D, reach: number, grow: number, label: () => string, run: () => void) {
    node.updateWorldMatrix(true, true);
    const inv = node.matrixWorld.clone().invert();
    const box = new THREE.Box3();
    node.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.geometry.computeBoundingBox();
      box.union(m.geometry.boundingBox!.clone().applyMatrix4(m.matrixWorld).applyMatrix4(inv));
    });
    this.taps.push({ node, box: box.expandByScalar(grow), reach, label, run });
  }

  private leaf(n: string, auto?: { x: number; z: number; near: number }) {
    const node = this.world.objects.get(n);
    if (!node) return;
    const l: Leaf = { node, open: THREE.MathUtils.degToRad(Number(node.userData.open_deg ?? 90)), now: 0, want: 0, auto, manual: null };
    this.leaves.push(l);
    const label = String(node.userData.label ?? '门');
    this.tap(node, 1.7, 0, () => (l.want ? `关上${label}` : `打开${label}`), () => {
      l.want = l.want ? 0 : 1;
      if (auto) l.manual = l.want as 0 | 1;
    });
  }

  /** 门扇也有实体，会把地上的东西推开 */
  private solidLeaf(l: Leaf) {
    const t = this.taps.find((q) => q.node === l.node)!;
    const s = t.box.getSize(new THREE.Vector3()).multiplyScalar(0.5);
    const c = t.box.getCenter(new THREE.Vector3());
    const b = new CANNON.Body({ type: CANNON.Body.KINEMATIC });
    const thin = (v: number) => Math.max(0.006, Math.min(v, v > 0.1 ? v - 0.01 : 0.018));
    b.addShape(new CANNON.Box(new CANNON.Vec3(thin(s.x), Math.max(0.01, s.y - 0.012), thin(s.z))), new CANNON.Vec3(c.x, c.y, c.z));
    b.position.set(l.node.position.x, l.node.position.y, l.node.position.z);
    this.physics.world.addBody(b);
    l.body = b;
  }

  // ---------- 指着什么 ----------
  private aim(x: number, y: number) {
    this.mouse.set((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2);
    this.cam.updateMatrixWorld();
    this.ray.setFromCamera(this.mouse, this.cam);
    return this.ray.ray;
  }

  private find(x: number, y: number): Hit | null {
    const r = this.aim(x, y);
    const solid = this.physics.pick(r.origin, r.direction, 3);
    let best: Hit | null = null;
    let lim = solid ? solid.dist : 3;
    if (solid?.item && solid.dist < REACH) {
      const it = solid.item;
      best = { kind: 'item', item: it, dist: solid.dist, point: solid.point, label: `${it.spec.label || '东西'}：${it.heavy ? '按住拖动' : '按住拿起来'}` };
    }
    for (const c of this.cloths) {
      const h = c.pick(r, Math.min(REACH, lim + 0.03));
      if (!h || (best && h.dist > best.dist)) continue;
      lim = Math.min(lim, h.dist);
      best = { kind: 'cloth', cloth: c, i: h.i, dist: h.dist, point: h.point, label: `${c.node.userData.label ?? '布'}：按住拉${c.name.startsWith('Towel') && c.hung ? '，用力能扯下来' : ''}` };
    }
    const inv = new THREE.Matrix4();
    const l = new THREE.Ray();
    const p = new THREE.Vector3();
    for (const t of this.taps) {
      t.node.updateWorldMatrix(true, false);
      l.copy(r).applyMatrix4(inv.copy(t.node.matrixWorld).invert());
      if (!l.intersectBox(t.box, p)) continue;
      p.applyMatrix4(t.node.matrixWorld);
      const d = p.distanceTo(r.origin);
      if (d > t.reach || d > lim + 0.05 || (best && best.kind !== 'item' && d > best.dist) || (best?.kind === 'item' && d > best.dist)) continue;
      best = { kind: 'tap', tap: t, dist: d, point: p.clone(), label: t.label() };
      lim = Math.min(lim, d);
    }
    return best;
  }

  private center() {
    return document.pointerLockElement === this.el ? ([innerWidth / 2, innerHeight / 2] as const) : null;
  }

  private down(e: PointerEvent) {
    if (!this.enabled || !this.player.enabled || this.press || (e.pointerType === 'mouse' && e.button !== 0)) return;
    const [x, y] = this.center() ?? [e.clientX, e.clientY];
    const hit = this.find(x, y);
    if (!hit) return;
    const touch = e.pointerType !== 'mouse';
    this.press = { id: e.pointerId, x, y, hit, timer: 0, touch };
    if (touch) {
      if (hit.kind !== 'tap' && this.player.inStick(x, y)) return void (this.press = null); // 左下角留给摇杆
      // 手指要留给转头和摇杆：停住一小会儿才算拿东西，马上滑走就是转头，点一下就是按开关
      if (hit.kind !== 'tap') this.press.timer = window.setTimeout(() => this.take(), 170);
      return;
    }
    if (hit.kind !== 'tap') this.take();
    else if (!this.center()) return; // 让转头也能从这里开始；没怎么移动就松手才算点
    e.stopImmediatePropagation();
    this.el.focus({ preventScroll: true });
    if (!this.center()) this.el.setPointerCapture(e.pointerId);
  }

  private take() {
    const h = this.press?.hit;
    if (!h || h.kind === 'tap') return;
    if (this.press!.touch) {
      this.player.letGo(this.press!.id);
      navigator.vibrate?.(12);
    }
    this.hold = { dist: h.dist, lift: 0 };
    if (h.kind === 'item') {
      this.hold.item = h.item;
      this.physics.grab(h.item, h.point);
    } else {
      this.hold.cloth = h.cloth;
      h.cloth.grab(h.i, h.point);
    }
    document.body.classList.add('holding');
  }

  private move(e: PointerEvent) {
    if (e.pointerType === 'mouse' && !this.press) {
      this.look = e.target === this.el;
      this.mx = e.clientX;
      this.my = e.clientY;
    }
    const p = this.press;
    if (!p || p.id !== e.pointerId) return;
    if (!this.hold && p.hit && Math.hypot(e.clientX - p.x, e.clientY - p.y) > (p.touch ? 9 : 5) && !this.center()) {
      clearTimeout(p.timer);
      p.hit = null; // 是在转头
    }
    if (this.hold) {
      p.x = e.clientX;
      p.y = e.clientY;
    }
    this.mx = e.clientX;
    this.my = e.clientY;
  }
  private mx = -1;
  private my = -1;

  private up(e: PointerEvent) {
    const p = this.press;
    if (!p || p.id !== e.pointerId) return;
    clearTimeout(p.timer);
    if (!this.hold && p.hit?.kind === 'tap' && e.type === 'pointerup') p.hit.tap.run();
    else if (!this.hold && p.hit && e.type === 'pointerup') this.nudge(p.hit);
    this.release();
  }

  /** 在东西上点一下：轻轻碰它 */
  private nudge(h: Hit) {
    if (h.kind === 'item') {
      const d = this.ray.ray.direction;
      h.item.body.wakeUp();
      h.item.body.applyImpulse(new CANNON.Vec3(d.x * h.item.spec.mass * 0.5, 0, d.z * h.item.spec.mass * 0.5), new CANNON.Vec3(0, 0, 0));
      this.physics.active = true;
    } else if (h.kind === 'cloth') h.cloth.poke(h.i, this.ray.ray.direction);
  }

  release() {
    if (this.press) clearTimeout(this.press.timer);
    this.press = null;
    if (this.hold?.item) this.physics.drop();
    this.hold?.cloth?.drop();
    this.hold = null;
    document.body.classList.remove('holding');
  }

  get holding() {
    return !!this.hold;
  }

  /** 全部放回原处 */
  reset() {
    this.release();
    this.physics.reset();
    for (const c of this.cloths) c.reset();
    for (const l of this.leaves) {
      l.want = 0;
      l.manual = null;
    }
    this.world.contact.dirty = true;
  }

  // ---------- 每帧 ----------
  update(dt: number, active: boolean) {
    this.time += dt;
    const p = this.player;
    if (this.hold) {
      const c = this.center();
      const [x, y] = c ?? [this.press!.x, this.press!.y];
      if (!c) {
        // 拿着东西时，指针靠近画面边缘就慢慢转头
        const nx = (x / innerWidth) * 2 - 1;
        const ny = (y / innerHeight) * 2 - 1;
        const edge = (v: number) => Math.sign(v) * Math.max(0, Math.abs(v) - 0.72) * 4.2;
        p.yaw -= edge(nx) * dt;
        p.pitch = THREE.MathUtils.clamp(p.pitch - edge(ny) * dt * 0.7, -1.3, 1.3);
      }
      const r = this.aim(x, y);
      const t = r.at(this.hold.dist, new THREE.Vector3());
      if (this.hold.item) this.physics.drag(t);
      this.hold.cloth?.drag(t);
    }
    if (this.physics.update(dt)) this.world.contact.dirty = true;

    const me = { x: p.pos.x, y: p.seated ? -9 : p.pos.y, z: p.pos.z, speed: active ? p.speed : 0 };
    for (const c of this.cloths) if (c.update(dt, me, this.wind, this.time)) this.world.contact.dirty = true;

    for (const l of this.leaves) {
      if (l.auto) {
        const d = Math.hypot(p.pos.x - l.auto.x, p.pos.z - l.auto.z);
        const near = active && !p.seated && d < l.auto.near + (l.now > 0.5 ? 0.25 : 0);
        if (l.manual === 0 && (!near || (d < 0.42 && p.speed > 0.4))) l.manual = null; // 关上以后走开，或者直接往门上走，就恢复自动
        l.want = l.manual ?? (near ? 1 : 0);
      }
      const was = l.now;
      l.now = this.still ? l.want : THREE.MathUtils.damp(l.now, l.want, 5, dt);
      if (Math.abs(l.now - l.want) < 0.0005) l.now = l.want;
      if (l.now === was) {
        if (l.body && l.body.angularVelocity.y) l.body.angularVelocity.set(0, 0, 0);
        continue;
      }
      l.node.rotation.y = l.open * l.now;
      if (l.body) {
        l.body.quaternion.setFromAxisAngle(new CANNON.Vec3(0, 1, 0), l.open * l.now);
        l.body.angularVelocity.set(0, dt > 0 ? (l.open * (l.now - was)) / dt : 0, 0);
        this.physics.active = true;
      }
      this.world.contact.dirty = true;
    }

    for (const t of this.taps) {
      const lamp = LAMPS[t.node.name];
      if (!lamp) continue;
      const want = this.world.rig.on[lamp[1][0]] ? 0 : 1;
      const s = t.node.userData.spin as number[] | undefined;
      const k = THREE.MathUtils.damp((t.node.userData.now as number) ?? 0, want, 30, dt);
      t.node.userData.now = k;
      if (s) t.node.quaternion.setFromAxisAngle(new THREE.Vector3(s[0], s[2], -s[1]).normalize(), THREE.MathUtils.degToRad(Number(t.node.userData.turn_deg ?? 7)) * k);
    }
    for (const f of this.fans) this.spin(f, dt);
    this.point(active);
  }

  private spin(f: Fan, dt: number) {
    const want = [0, 11, 19][f.level];
    f.speed += (want - f.speed) * (1 - Math.exp(-dt * (want > f.speed ? 0.9 : 0.38)));
    if (!want && f.speed < 0.08) f.speed = 0;
    if (f.knob) {
      const s = f.knob.userData.spin as number[] | undefined;
      const k = THREE.MathUtils.damp((f.knob.userData.now as number) ?? 0, f.level, 16, dt);
      f.knob.userData.now = k;
      if (s) f.knob.quaternion.setFromAxisAngle(new THREE.Vector3(s[0], s[2], -s[1]).normalize(), -k * 0.95);
    }
    if (!f.speed) return;
    f.angle += f.speed * dt;
    f.swing += dt * 0.55 * Math.min(1, f.speed / 8);
    f.head.rotation.y = Math.sin(f.swing) * 0.75 - Math.sin(1.7 * (this.fans.indexOf(f) + 1)) * 0.75;
    f.blades.quaternion.setFromAxisAngle(f.axis, f.angle);
    // 转快了眼睛看到的是一片半透明的影子
    const blur = f.speed > 6;
    f.blades.visible = !blur;
    f.ghosts.forEach((g, k) => {
      g.visible = blur;
      g.quaternion.setFromAxisAngle(f.axis, f.angle - (k / f.ghosts.length) * Math.min(f.speed * 0.07, 1.6));
    });
    f.out.copy(f.axis).negate().applyAxisAngle(new THREE.Vector3(0, 1, 0), f.head.rotation.y);
  }

  /** 某处的风有多大 */
  private readonly wind = (x: number, y: number, z: number, t: number) => {
    let s = 0;
    if (z > this.world.manifest.rooms[0].z1) return 0; // 风扇都在主房间，吹不到厕所
    for (const f of this.fans) {
      if (f.speed < 2) continue;
      const d = new THREE.Vector3(x, y, z).sub(f.at);
      const l = d.length();
      const c = d.dot(f.out) / l;
      s += (f.speed / 19) * Math.max(0, c - 0.45) * 2.2 * Math.exp(-l * 0.35) * (0.75 + 0.25 * Math.sin(t * 0.9));
    }
    return s;
  };

  /** 指着能动的东西时，旁边写上它能做什么 */
  private point(active: boolean) {
    const c = this.center();
    const on = active && this.enabled && !this.hold && !this.press && (c || this.look);
    if (on && this.time < this.nextLook) return;
    this.nextLook = this.time + 0.07;
    this.hover = on ? this.find(...((c ?? [this.mx, this.my]) as [number, number])) : null;
    const text = this.hover?.label ?? '';
    if (text !== this.seen) {
      this.seen = text;
      this.tag.textContent = text;
      this.tag.hidden = !text;
      this.el.classList.toggle('can', !!text);
      this.el.classList.toggle('press', this.hover?.kind === 'tap');
    }
    if (text) {
      const [x, y] = c ?? [this.mx, this.my];
      const left = Math.min(x + 16, innerWidth - this.tag.offsetWidth - 8);
      this.tag.style.transform = `translate(${left}px,${y + 20 > innerHeight - 90 ? y - 44 : y + 20}px)`;
    }
  }
}
