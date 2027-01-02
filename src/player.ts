import * as THREE from 'three';
import type { Collider, Manifest, Place, Seat } from './types';

const RADIUS = 0.17;
const EYE = 1.6;
const SPEED = 1.7;

/** 第一人称：鼠标/触屏转头，WASD/方向键/摇杆走动，圆柱对方盒碰撞。 */
export class Player {
  readonly pos = new THREE.Vector3();
  yaw = 0;
  pitch = 0;
  enabled = false;
  /** 坐在上铺时为真；这时只能转头 */
  seated = false;
  onStandUp?: () => void;
  /** 走动时推开挡路的东西，可能会改 pos */
  onStep?: (pos: THREE.Vector3, vel: THREE.Vector2) => void;
  private low = false;
  private eye = EYE;

  private readonly keys = new Set<string>();
  private readonly vel = new THREE.Vector2();
  private readonly solid: Collider[];
  private look: { id: number; x: number; y: number } | null = null;
  private walk: { id: number; x: number; y: number; dx: number; dy: number } | null = null;

  constructor(
    private readonly el: HTMLCanvasElement,
    private readonly stick: HTMLElement,
    private readonly man: Manifest,
  ) {
    this.solid = man.colliders.filter((c) => c.y1 > 0.25 && c.y0 < EYE);
    addEventListener('keydown', (e) => {
      if (!this.enabled || e.ctrlKey || e.metaKey || e.altKey || (e.target instanceof HTMLInputElement && e.code.startsWith('Arrow'))) return;
      if (e.code === 'KeyC' && !e.repeat) this.low = !this.low;
      if (/^(Key[WASDQE]|Arrow|Shift)/.test(e.code)) {
        this.keys.add(e.code);
        if (e.code.startsWith('Arrow')) e.preventDefault();
        this.standUp(e.code);
      }
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.release());
    document.addEventListener('visibilitychange', () => this.release());

    el.addEventListener('pointerdown', (e) => this.down(e));
    el.addEventListener('pointermove', (e) => this.move(e));
    for (const t of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) el.addEventListener(t, (e) => this.up(e));
    document.addEventListener('mousemove', (e) => {
      if (document.pointerLockElement === el) this.turn(e.movementX, e.movementY, 0.0022);
    });
    this.restStick();
    addEventListener('resize', () => this.restStick());
  }

  place(p: Place) {
    this.seated = false;
    this.pos.set(p.x, this.floorAt(p.x, p.z), p.z);
    this.yaw = THREE.MathUtils.degToRad(p.yaw);
    this.pitch = THREE.MathUtils.degToRad(p.pitch);
    this.vel.set(0, 0);
  }

  sit(s: Seat) {
    this.seated = true;
    this.low = false;
    this.eye = EYE;
    this.pos.set(s.x, s.y - EYE, s.z);
    this.yaw = THREE.MathUtils.degToRad(s.yaw);
    this.pitch = THREE.MathUtils.degToRad(s.pitch);
    this.vel.set(0, 0);
  }

  private standUp(code: string) {
    if (!this.seated || /^(KeyQ|KeyE|Shift)/.test(code)) return;
    const d = this.man.seat.down;
    this.place({ id: '', name: '', x: d.x, z: d.z, yaw: -90, pitch: 8 });
    this.onStandUp?.();
  }

  release() {
    this.keys.clear();
    this.look = this.walk = null;
    this.restStick();
  }

  /** 手指停住改成拿东西时，转头或走动让出这根手指 */
  letGo(id: number) {
    if (this.walk?.id === id) {
      this.walk = null;
      this.restStick();
    }
    if (this.look?.id === id) this.look = null;
  }

  get speed() {
    return this.seated ? 0 : this.vel.length();
  }

  private turn(dx: number, dy: number, k: number) {
    if (!this.enabled) return;
    this.yaw -= dx * k;
    this.pitch = THREE.MathUtils.clamp(this.pitch - dy * k, -1.45, 1.45);
  }

  /** 手指按在这里会变成走动摇杆 */
  inStick(x: number, y: number) {
    return !this.walk && x < innerWidth * 0.45 && y > innerHeight * 0.35;
  }

  private down(e: PointerEvent) {
    if (!this.enabled) return;
    this.el.focus({ preventScroll: true });
    if (e.pointerType === 'mouse') {
      if (e.button !== 0 || document.pointerLockElement === this.el) return;
      this.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
      this.el.classList.add('dragging');
    } else if (this.inStick(e.clientX, e.clientY)) {
      this.walk = { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 };
      this.stick.style.left = `${e.clientX}px`;
      this.stick.style.top = `${e.clientY}px`;
      this.standUp('KeyW');
    } else if (!this.look) {
      this.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    } else return;
    this.el.setPointerCapture(e.pointerId);
  }

  private move(e: PointerEvent) {
    if (this.walk?.id === e.pointerId) {
      const w = this.walk;
      const x = e.clientX - w.x;
      const y = e.clientY - w.y;
      const l = Math.max(1, Math.hypot(x, y) / 50);
      w.dx = x / l / 50;
      w.dy = y / l / 50;
      (this.stick.firstElementChild as HTMLElement).style.transform = `translate(${x / l}px,${y / l}px)`;
    } else if (this.look?.id === e.pointerId) {
      // 拖动时画面跟着手走
      this.turn(-(e.clientX - this.look.x), -(e.clientY - this.look.y), e.pointerType === 'mouse' ? 0.0032 : 0.0046);
      this.look.x = e.clientX;
      this.look.y = e.clientY;
    }
  }

  private up(e: PointerEvent) {
    if (this.walk?.id === e.pointerId) {
      this.walk = null;
      this.restStick();
    }
    if (this.look?.id === e.pointerId) {
      this.look = null;
      this.el.classList.remove('dragging');
    }
  }

  private restStick() {
    this.stick.style.left = '84px';
    this.stick.style.top = `${innerHeight - 156}px`;
    (this.stick.firstElementChild as HTMLElement).style.transform = '';
  }

  private floorAt(_x: number, z: number) {
    return z < -0.1 ? -0.03 : 0;
  }

  update(dt: number, cam: THREE.PerspectiveCamera) {
    const k = (...c: string[]) => (c.some((x) => this.keys.has(x)) ? 1 : 0);
    let x = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft');
    let z = k('KeyS', 'ArrowDown') - k('KeyW', 'ArrowUp');
    this.yaw += (k('KeyQ') - k('KeyE')) * dt * 1.6;
    if (this.walk) {
      x += this.walk.dx;
      z += this.walk.dy;
    }
    if (this.seated) x = z = 0;
    const l = Math.hypot(x, z);
    if (l > 1) {
      x /= l;
      z /= l;
    }
    const sp = SPEED * (k('ShiftLeft', 'ShiftRight') ? 1.8 : 1);
    const s = Math.sin(this.yaw);
    const c = Math.cos(this.yaw);
    const ease = 1 - Math.exp(-dt * 12);
    this.vel.x += ((x * c + z * s) * sp - this.vel.x) * ease;
    this.vel.y += ((z * c - x * s) * sp - this.vel.y) * ease;
    const steps = this.seated ? 0 : Math.max(1, Math.ceil((this.vel.length() * dt) / 0.05));
    for (let i = 0; i < steps; i++) {
      this.pos.x += (this.vel.x * dt) / steps;
      this.pos.z += (this.vel.y * dt) / steps;
      if (i % 2 === 0) this.onStep?.(this.pos, this.vel);
      this.collide();
    }
    if (!this.seated) this.pos.y += (this.floorAt(this.pos.x, this.pos.z) - this.pos.y) * Math.min(1, dt * 10);
    this.eye = THREE.MathUtils.damp(this.eye, this.low && !this.seated ? 0.85 : EYE, 9, dt);
    cam.position.set(this.pos.x, this.pos.y + this.eye, this.pos.z);
    cam.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
  }

  private collide() {
    for (let n = 0; n < 3; n++) {
      let hit = false;
      for (const b of this.solid) {
        const cx = THREE.MathUtils.clamp(this.pos.x, b.x0, b.x1);
        const cz = THREE.MathUtils.clamp(this.pos.z, b.z0, b.z1);
        const dx = this.pos.x - cx;
        const dz = this.pos.z - cz;
        const d2 = dx * dx + dz * dz;
        if (d2 >= RADIUS * RADIUS) continue;
        hit = true;
        if (d2 > 1e-9) {
          const d = Math.sqrt(d2);
          this.pos.x += (dx / d) * (RADIUS - d);
          this.pos.z += (dz / d) * (RADIUS - d);
        } else {
          const out = [this.pos.x - b.x0, b.x1 - this.pos.x, this.pos.z - b.z0, b.z1 - this.pos.z];
          const i = out.indexOf(Math.min(...out));
          if (i === 0) this.pos.x = b.x0 - RADIUS;
          else if (i === 1) this.pos.x = b.x1 + RADIUS;
          else if (i === 2) this.pos.z = b.z0 - RADIUS;
          else this.pos.z = b.z1 + RADIUS;
        }
      }
      if (!hit) break;
    }
    const b = this.man.bounds;
    this.pos.x = THREE.MathUtils.clamp(this.pos.x, b.x0, b.x1);
    this.pos.z = THREE.MathUtils.clamp(this.pos.z, b.z0, b.z1);
  }
}
