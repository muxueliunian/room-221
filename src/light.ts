import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';
import type { Manifest } from './types';

/** 每组灯单独烘了一份光照，这里按开关和时间把它们加起来，得到当前的光。 */
export const LAYERS = ['sky', 'sun', 'tube1', 'tube2', 'passage', 'bath', 'screens'] as const;
export type Layer = (typeof LAYERS)[number];
export const ATLASES = ['room', 'small', 'wet'] as const;
export type Atlas = (typeof ATLASES)[number];
const N = LAYERS.length;
/** 明暗图的编码，和 modeling/lib/bake.py 一致 */
const GAMMA = 3.5;

const vert = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }';

/** 一天里的天光和阳光：[小时, 天光颜色和强度, 阳光颜色和强度, 窗外画面的颜色] */
const DAY: [number, number[], number[], number[]][] = [
  [0, [0.0016, 0.0019, 0.003], [0, 0, 0], [0.012, 0.015, 0.024]],
  [4.8, [0.0016, 0.0019, 0.003], [0, 0, 0], [0.012, 0.015, 0.024]],
  [5.8, [0.12, 0.18, 0.34], [0, 0, 0], [0.07, 0.1, 0.17]],
  [7, [2, 2.08, 2.2], [0, 0, 0], [0.62, 0.66, 0.68]],
  [9, [3.6, 3.8, 4], [0, 0, 0], [0.96, 1, 1]],
  [14, [4, 4, 4], [0, 0, 0], [1, 1, 1]],
  [15.5, [3.8, 3.72, 3.52], [0.55, 0.54, 0.52], [1, 0.97, 0.9]],
  [16.8, [2.88, 2.64, 2.32], [1, 0.94, 0.86], [1, 0.88, 0.7]],
  [17.7, [1.36, 1.16, 1.08], [0.62, 0.45, 0.31], [0.78, 0.55, 0.4]],
  [18.3, [0.4, 0.44, 0.64], [0, 0, 0], [0.24, 0.23, 0.3]],
  [19.2, [0.048, 0.064, 0.128], [0, 0, 0], [0.04, 0.05, 0.085]],
  [20, [0.0016, 0.0019, 0.003], [0, 0, 0], [0.012, 0.015, 0.024]],
  [24, [0.0016, 0.0019, 0.003], [0, 0, 0], [0.012, 0.015, 0.024]],
];
function dayAt(h: number) {
  const i = Math.max(0, DAY.findIndex((d) => d[0] > h) - 1);
  const a = DAY[i];
  const b = DAY[Math.min(i + 1, DAY.length - 1)];
  const t = THREE.MathUtils.smoothstep(h, a[0], b[0]);
  const mix = (x: number[], y: number[]) => new THREE.Color(...(x.map((v, k) => v + (y[k] - v) * t) as [number, number, number]));
  return { sky: mix(a[1], b[1]), sun: mix(a[2], b[2]), view: mix(a[3], b[3]) };
}

interface Sheet { packs: THREE.WebGLRenderTarget[]; out: THREE.WebGLRenderTarget; mat: THREE.ShaderMaterial; size: number }

export class LightRig {
  /** 灯开着没有：tube1、tube2、passage、bath、screens */
  readonly on: Record<string, boolean> = { tube1: true, tube2: true, passage: true, bath: true, screens: true };
  /** 一组里开着几成，比如四块屏幕只开两块就是 0.5 */
  readonly part: Record<string, number> = { screens: 1 };
  hour = 14;
  /** 当前各层的实际强度，会慢慢跟上开关 */
  readonly now: THREE.Color[] = LAYERS.map(() => new THREE.Color(0, 0, 0));
  readonly view = new THREE.Color(1, 1, 1);
  readonly uniforms = {
    uProbe: { value: null as THREE.Data3DTexture | null },
    uDir: { value: null as THREE.Data3DTexture | null },
    uPLo: { value: new THREE.Vector3() },
    uPSize: { value: new THREE.Vector3() },
    uPN: { value: new THREE.Vector3() },
    /** 眼睛的局部适应：x 是当前看着正好的亮度，y 是暗处提亮的力度 */
    uAdapt: { value: new THREE.Vector2(1, 0) },
  };
  /** 光正在变的时候为真 */
  moving = false;
  onChange?: () => void;

  private readonly sheets = new Map<Atlas, Sheet>();
  private readonly quad = new FullScreenQuad();
  private readonly loaded = new Set<string>();
  private readonly grid: Float32Array[] = [];
  private cube!: Float32Array;
  private half!: Uint16Array;
  private halfDir!: Uint16Array;
  private readonly still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private readonly flicker = new Map<number, number>();
  private dirty = true;
  private readonly loader = new THREE.TextureLoader();

  constructor(
    private readonly gl: THREE.WebGLRenderer,
    private readonly man: Manifest,
    private readonly url: (f: string) => string,
  ) {}

  private async image(f: string) {
    const t = await this.loader.loadAsync(this.url(f));
    t.flipY = false;
    t.generateMipmaps = false;
    t.minFilter = THREE.LinearFilter;
    t.colorSpace = THREE.NoColorSpace;
    return t;
  }

  private blank?: THREE.Texture;

  private sheet(a: Atlas, size: number) {
    const rt = (type: THREE.TextureDataType, format: THREE.AnyPixelFormat) =>
      new THREE.WebGLRenderTarget(size, size, { type, format: format as never, depthBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    const packs = [0, 1].map(() => rt(THREE.UnsignedByteType, THREE.RGBAFormat));
    const keep = this.gl.getRenderTarget();
    const c = this.gl.getClearColor(new THREE.Color());
    const ca = this.gl.getClearAlpha();
    this.gl.setClearColor(0, 0);
    for (const p of packs) {
      this.gl.setRenderTarget(p);
      this.gl.clear();
    }
    this.gl.setClearColor(c, ca);
    this.gl.setRenderTarget(keep);
    const old = this.sheets.get(a);
    const out = old?.out ?? rt(THREE.UnsignedInt101111Type, THREE.RGBFormat);
    if (old) {
      out.setSize(size, size);
      for (const p of old.packs) p.dispose();
    }
    this.blank ??= Object.assign(new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1), { needsUpdate: true });
    const mat =
      old?.mat ??
      new THREE.ShaderMaterial({
        depthTest: false,
        depthWrite: false,
        uniforms: { px: { value: new THREE.Vector2() }, p0: { value: null }, p1: { value: null }, age: { value: this.blank }, w: { value: LAYERS.map(() => new THREE.Vector3()) }, tint: { value: LAYERS.map(() => this.blank) } },
        vertexShader: vert,
        fragmentShader: `
          varying vec2 vUv;
          uniform sampler2D p0, p1, age;
          uniform sampler2D tint[${N}];
          uniform vec3 w[${N}];
          uniform vec2 px;
          // 8 位的图在暗处一级就差百分之几，压缩还会留下 8 像素的方块。和周围只差一两级的像素一起取平均，台阶和方块就没了，真正的影子边不受影响
          vec4 even( sampler2D t ) {
            vec4 c = texture2D( t, vUv ), s = c, n = vec4( 1.0 );
            for ( int i = 0; i < 16; i ++ ) {
              float k = float( i ), a = k * 2.39996;
              vec4 q = texture2D( t, vUv + vec2( cos( a ), sin( a ) ) * px * ( 1.5 + 9.0 * sqrt( ( k + 0.5 ) / 16.0 ) ) );
              vec4 w = 1.0 - smoothstep( vec4( 1.6 / 255.0 ), vec4( 3.4 / 255.0 ), abs( q - c ) );
              s += q * w;
              n += w;
            }
            return s / n;
          }
          void main() {
            vec4 a = pow( even( p0 ), vec4( ${GAMMA} ) ), b = pow( even( p1 ), vec4( ${GAMMA} ) );
            vec3 s = vec3( 0.0 );
            ${LAYERS.map((_, i) => `if ( w[${i}].x + w[${i}].y + w[${i}].z > 0.0 ) s += w[${i}] * ${i < 4 ? 'a' : 'b'}.${'rgba'[i % 4]} * texture2D( tint[${i}], vUv ).rgb;`).join('\n')}
            vec3 d = texture2D( age, vUv ).rgb;
            gl_FragColor = vec4( s * d * d * 2.0, 1.0 );
          }`,
      });
    mat.uniforms.px.value.setScalar(1 / size);
    mat.uniforms.p0.value = packs[0].texture;
    mat.uniforms.p1.value = packs[1].texture;
    const s: Sheet = { packs, out, mat, size };
    this.sheets.set(a, s);
    return s;
  }

  /** 把一张灰度图写进四合一贴图的某个通道 */
  private put(s: Sheet, i: number, t: THREE.Texture) {
    const m = new THREE.ShaderMaterial({
      depthTest: false,
      depthWrite: false,
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneFactor,
      blendSrcAlpha: THREE.OneFactor,
      blendDstAlpha: THREE.OneFactor,
      uniforms: { t: { value: t }, k: { value: new THREE.Vector4(...[0, 1, 2, 3].map((c) => (c === i % 4 ? 1 : 0))) } },
      vertexShader: vert,
      fragmentShader: 'varying vec2 vUv; uniform sampler2D t; uniform vec4 k; void main() { gl_FragColor = k * texture2D( t, vUv ).r; }',
    });
    const keep = this.gl.getRenderTarget();
    const auto = this.gl.autoClear;
    this.gl.autoClear = false;
    this.gl.setRenderTarget(s.packs[i >> 2]);
    this.quad.material = m;
    this.quad.render(this.gl);
    this.gl.autoClear = auto;
    this.gl.setRenderTarget(keep);
    m.dispose();
    t.dispose();
  }

  texture(a: Atlas) {
    return this.sheets.get(a)!.out.texture;
  }

  /** 载入这几层。第一次调用前会先载入取光点和旧化层。 */
  async load(layers: readonly Layer[], tick?: () => void) {
    const small = this.man.lightSize > 2048 ? '_2k' : '';
    const size = Math.min(this.man.lightSize, 2048);
    const jobs: Promise<unknown>[] = [];
    if (!this.sheets.size) {
      for (const a of ATLASES) {
        const s = this.sheet(a, size);
        jobs.push(this.image(`age_${a}${small}.webp`).then((t) => ((s.mat.uniforms.age.value = t), tick?.())));
      }
      jobs.push(this.loadProbes().then(tick));
    }
    for (const l of layers) {
      const i = LAYERS.indexOf(l);
      for (const a of ATLASES) {
        if (this.man.layers[l]?.[a] === undefined || this.loaded.has(l)) continue;
        const s = this.sheets.get(a)!;
        jobs.push(
          this.image(`light_${a}_${l}${this.exists2k(l) ? small : ''}.webp`).then((t) => (this.put(s, i, t), tick?.())),
          this.image(`tint_${a}_${l}.webp`).then((t) => ((s.mat.uniforms.tint.value[i] = t), tick?.())),
        );
      }
    }
    await Promise.all(jobs);
    for (const l of layers) this.loaded.add(l);
    this.dirty = true;
  }

  /** 小灯那几层只烘一半大小，不一定有 _2k 版本 */
  private exists2k(l: Layer) {
    return !(['passage', 'bath', 'screens'].includes(l) && this.man.lightSize / 2 <= 2048);
  }

  static files(man: Manifest, layers: readonly Layer[]) {
    return ATLASES.length + 1 + 2 * layers.reduce((n, l) => n + Object.keys(man.layers[l] ?? {}).length, 0);
  }

  /** 进房间以后换成高清的光照贴图 */
  async refine(wait: () => Promise<void>) {
    if (this.man.lightSize <= 2048 || this.gl.capabilities.maxTextureSize < this.man.lightSize) return;
    for (const a of ATLASES) {
      const old = this.sheets.get(a)!;
      const files: [number, THREE.Texture][] = [];
      for (const l of LAYERS) if (this.man.layers[l]?.[a] !== undefined) files.push([LAYERS.indexOf(l), await this.image(`light_${a}_${l}.webp`)]);
      const age = await this.image(`age_${a}.webp`);
      await wait();
      const s = this.sheet(a, this.man.lightSize);
      for (const [i, t] of files) this.put(s, i, t);
      (old.mat.uniforms.age.value as THREE.Texture).dispose();
      s.mat.uniforms.age.value = age;
      this.compose([a]);
    }
  }

  private async loadProbes() {
    const p = this.man.probes;
    const raw = new Uint8Array(await (await fetch(this.url('probes.bin'))).arrayBuffer());
    const b = raw[0] === 0x1f && raw[1] === 0x8b ? gunzipSync(raw) : raw;
    const n = p.n[0] * p.n[1] * p.n[2];
    for (const l of LAYERS) {
      const k = p.layers.indexOf(l);
      const f = new Float32Array(n * 18);
      for (let i = 0; i < f.length; i++) f[i] = Math.pow(b[k * n * 18 + i] / 255, GAMMA) * p.scale[k];
      this.grid.push(f);
    }
    this.cube = new Float32Array(n * 18);
    this.half = new Uint16Array(n * 6 * 4);
    this.halfDir = new Uint16Array(n * 4);
    const tex = (d: Uint16Array, z: number) => {
      const t = new THREE.Data3DTexture(d as unknown as Uint16Array<ArrayBuffer>, p.n[0], p.n[1], z);
      t.type = THREE.HalfFloatType;
      t.format = THREE.RGBAFormat;
      t.minFilter = t.magFilter = THREE.LinearFilter;
      t.unpackAlignment = 1;
      return t;
    };
    const u = this.uniforms;
    u.uProbe.value = tex(this.half, p.n[2] * 6);
    u.uDir.value = tex(this.halfDir, p.n[2]);
    u.uPLo.value.fromArray(p.lo);
    u.uPSize.value.fromArray(p.hi).sub(u.uPLo.value);
    u.uPN.value.fromArray(p.n);
  }

  /** 各层该有多亮 */
  private target(i: number, out: THREE.Color) {
    const l = LAYERS[i];
    if (l === 'sky' || l === 'sun') return out.copy(dayAt(this.hour)[l]);
    const v = this.on[l] ? (this.part[l] ?? 1) : 0;
    return out.setRGB(v, v, v);
  }

  /** 拨开关。日光灯启动时闪两下 */
  set(l: string, on: boolean) {
    if (this.on[l] === on) return;
    this.on[l] = on;
    if (on && l.startsWith('tube') && !this.still) this.flicker.set(LAYERS.indexOf(l as Layer), 0);
  }

  update(dt: number, force = false) {
    const t = new THREE.Color();
    let change = this.dirty || force;
    this.moving = false;
    for (let i = 0; i < N; i++) {
      this.target(i, t);
      const c = this.now[i];
      const fl = this.flicker.get(i);
      if (fl !== undefined) {
        const s = fl + dt;
        // 启辉器：先亮一小下，灭，再亮起来
        const v = s < 0.07 ? 0.35 : s < 0.28 ? 0.02 : s < 0.34 ? 0.6 : s < 0.52 ? 0.05 : 0.72 + 0.28 * Math.min(1, (s - 0.52) / 0.9);
        if (s > 1.42) this.flicker.delete(i);
        else this.flicker.set(i, s);
        c.setRGB(v, v, v);
        change = this.moving = true;
        continue;
      }
      const d = Math.max(Math.abs(t.r - c.r), Math.abs(t.g - c.g), Math.abs(t.b - c.b));
      if (d === 0) continue;
      const k = force || d < 0.0004 ? 1 : 1 - Math.exp(-dt * (i < 2 ? 5 : 16));
      c.lerp(t, k);
      if (k === 1) c.copy(t);
      else this.moving = true;
      change = true;
    }
    if (!change) return false;
    this.dirty = false;
    const view = dayAt(this.hour).view;
    this.view.lerp(view, force ? 1 : 1 - Math.exp(-dt * 5));
    if (Math.abs(this.view.r - view.r) > 0.002) this.moving = true;
    this.compose(ATLASES);
    this.composeProbes();
    this.onChange?.();
    return true;
  }

  private compose(list: readonly Atlas[]) {
    const keep = this.gl.getRenderTarget();
    for (const a of list) {
      const s = this.sheets.get(a);
      if (!s) continue;
      LAYERS.forEach((l, i) => {
        const k = this.loaded.has(l) ? (this.man.layers[l]?.[a] ?? 0) : 0;
        const c = this.now[i];
        (s.mat.uniforms.w.value[i] as THREE.Vector3).set(c.r * k, c.g * k, c.b * k);
      });
      this.gl.setRenderTarget(s.out);
      this.quad.material = s.mat;
      this.quad.render(this.gl);
    }
    this.gl.setRenderTarget(keep);
  }

  private composeProbes() {
    const c = this.cube;
    c.fill(0);
    this.grid.forEach((g, i) => {
      const w = this.now[i];
      if (w.r + w.g + w.b <= 0) return;
      for (let q = 0; q < c.length; q += 3) {
        c[q] += g[q] * w.r;
        c[q + 1] += g[q + 1] * w.g;
        c[q + 2] += g[q + 2] * w.b;
      }
    });
    const H = THREE.DataUtils.toHalfFloat;
    const n = c.length / 18;
    for (let q = 0; q < n * 6; q++) {
      this.half[q * 4] = H(Math.min(c[q * 3], 60000));
      this.half[q * 4 + 1] = H(Math.min(c[q * 3 + 1], 60000));
      this.half[q * 4 + 2] = H(Math.min(c[q * 3 + 2], 60000));
      this.half[q * 4 + 3] = 15360;
    }
    const lum = (q: number) => 0.3 * c[q * 3] + 0.6 * c[q * 3 + 1] + 0.1 * c[q * 3 + 2];
    for (let q = 0; q < n; q++) {
      const e = [0, 1, 2, 3, 4, 5].map((f) => lum(f * n + q));
      const avg = Math.max((e[0] + e[1] + e[2] + e[3] + e[4] + e[5]) / 6, 1e-7);
      for (let k = 0; k < 3; k++) this.halfDir[q * 4 + k] = H((e[k * 2] - e[k * 2 + 1]) / 2 / avg);
      this.halfDir[q * 4 + 3] = H(avg);
    }
    this.uniforms.uProbe.value!.needsUpdate = true;
    this.uniforms.uDir.value!.needsUpdate = true;
  }

  /** 某个位置的平均亮度，用来让眼睛适应明暗 */
  brightness(p: THREE.Vector3) {
    const { n, lo, hi } = this.man.probes;
    const q = [p.x, p.y, p.z].map((v, k) => THREE.MathUtils.clamp(Math.round(((v - lo[k]) / (hi[k] - lo[k])) * (n[k] - 1)), 0, n[k] - 1));
    const at = (q[2] * n[1] + q[1]) * n[0] + q[0];
    const m = n[0] * n[1] * n[2];
    let s = 0;
    for (let f = 0; f < 6; f++) for (let k = 0; k < 3; k++) s += this.cube[(f * m + at) * 3 + k];
    return s / 18;
  }
}
