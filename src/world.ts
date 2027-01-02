import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';
import { CLEAR, clearMaterial } from './clear';
import { type Atlas, type Layer, LightRig } from './light';
import { ContactField } from './shadow';
import { dress, patchChunks, type Shared, Surfaces, type Zone } from './surface';
import type { Manifest, RoomBox } from './types';

/** 窗外的树：只给眼睛看，不参与照明 */
const OUTSIDE = new Set(['foliage', 'leaves']);
/** 自己发光的材质：亮度 */
const GLOW: Record<string, number> = { tube_light: 14, screen: 1.6, screen_game: 2.6, screen_laptop: 2.2, led_blue: 3 };
/** 薄布：背后的光能透过来一点 */
const THIN = new Set(['curtain', 'stripes', 'towel_blue', 'paper']);
/** 进门前只载入主房间用得上的光，其余的进去以后马上补上 */
const FIRST: Layer[] = ['sky', 'tube1', 'tube2'];

const url = (f: string) => `${import.meta.env.BASE_URL}models/${f}`;

/** 边下载边报告字节数；模型文件是 gzip 压过的 GLB，在这里解开。 */
async function download(from: string, got: (bytes: number) => void): Promise<ArrayBuffer> {
  const res = await fetch(from);
  if (!res.ok || !res.body) throw new Error(`${from} ${res.status}`);
  const parts: Uint8Array[] = [];
  let n = 0;
  for (const r = res.body.getReader(); ; ) {
    const { done, value } = await r.read();
    if (done) break;
    parts.push(value);
    got((n += value.length));
  }
  const all = new Uint8Array(n);
  let at = 0;
  for (const p of parts) {
    all.set(p, at);
    at += p.length;
  }
  const zipped = all[0] === 0x1f && all[1] === 0x8b; // 有的服务器会自动解开，那就直接用
  return (zipped ? gunzipSync(all) : all).buffer as ArrayBuffer;
}

export interface World {
  scene: THREE.Scene;
  manifest: Manifest;
  /** 具名物体：门、柜门、灯、椅子、窗帘、风扇等，原点就是转轴。 */
  objects: Map<string, THREE.Object3D>;
  rig: LightRig;
  contact: ContactField;
  setOverview(on: boolean): void;
  /** 每帧调用：推进灯光变化，光稳定后重拍反光环境。exposure 是当前曝光，eye 是人的位置 */
  update(dt: number, exposure: number, eye: THREE.Vector3): void;
  /** 某块屏幕开关 */
  setScreen(node: string, on: boolean): void;
  /** 复制出几份半透明的影子，给转起来的扇叶用 */
  ghosts(node: THREE.Object3D, n: number): THREE.Object3D[];
  /** 进房间以后再换成高清的贴图，不耽误首次打开。 */
  refine(): Promise<void>;
}

/** lite：手机用的版本，模型面数少一些，贴图也小 */
export async function loadWorld(renderer: THREE.WebGLRenderer, lite: boolean, progress: (v: number) => void): Promise<World> {
  const res = await fetch(url('manifest.json'));
  if (!res.ok) throw new Error(`manifest ${res.status}`);
  const manifest = (await res.json()) as Manifest;
  patchChunks();

  const rig = new LightRig(renderer, manifest, url);
  const surfaces = new Surfaces(renderer, manifest, url, lite);
  const contact = new ContactField(renderer, manifest, lite);
  const textures = new THREE.TextureLoader();
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());

  const total = LightRig.files(manifest, FIRST) + surfaces.count + 1;
  let files = 0;
  let model = 0;
  const show = () => progress(model * 0.7 + (files / total) * 0.3);
  const tick = () => {
    files++;
    show();
  };

  const loader = new GLTFLoader();
  // 有些页面的安全策略不允许 WebAssembly，这时改用纯 JS 解码
  const wasm = await Promise.resolve(MeshoptDecoder.ready).then(() => MeshoptDecoder.supported, () => false);
  // @ts-expect-error 包里没有给这个文件写类型
  loader.setMeshoptDecoder(wasm ? MeshoptDecoder : (await import('../node_modules/meshoptimizer/meshopt_decoder_reference.js')).MeshoptDecoder);
  loader.register((parser) => {
    // 用 <img> 解码贴图；有些页面的安全策略不允许 fetch(blob:)
    (parser as unknown as { textureLoader: THREE.Loader }).textureLoader = new THREE.TextureLoader();
    return { name: 'img-textures' };
  });
  const gltfJob = download(url(lite ? 'room_lite.bin' : 'room.bin'), (n) => {
    model = Math.min(1, n / ((lite ? manifest.modelBytesLite : manifest.modelBytes) || 1));
    show();
  }).then((b) => loader.parseAsync(b, url('')));
  const selfJob = textures.loadAsync(url('age_move.webp')).then((t) => {
    t.flipY = false;
    t.channel = 1;
    t.generateMipmaps = false;
    t.minFilter = THREE.LinearFilter;
    tick();
    return t;
  });
  const [gltf, self] = await Promise.all([gltfJob, selfJob, rig.load(FIRST, tick), surfaces.loadSmall(tick)]);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#c9d6da');
  const objects = new Map<string, THREE.Object3D>();
  const mats = new Map<string, THREE.Material>();
  const glassy: THREE.ShaderMaterial[] = [];
  const outside: THREE.MeshBasicMaterial[] = [];
  /** 发光的材质 -> 属于哪盏灯或哪块屏幕 */
  const glow: { mat: THREE.MeshStandardMaterial; key: string; k: number }[] = [];
  const shared: Shared = { probe: rig.uniforms, contact: contact.uniforms, lite };

  // 反光环境的拍摄点：大房间在中央，小房间在人能站的地方（中央可能正好是隔墙）
  const eyeOf = (b: RoomBox, i: number) => {
    const p = i && manifest.places.find((q) => q.x > b.x0 && q.x < b.x1 && q.z > b.z0 && q.z < b.z1);
    return p ? new THREE.Vector3(p.x, 1.5, p.z) : new THREE.Vector3((b.x0 + b.x1) / 2, 1.5, (b.z0 + b.z1) / 2);
  };
  const zones: Zone[] = manifest.rooms.map((box, i) => ({
    box, eye: eyeOf(box, i), lum: { value: 1 }, env: null, mats: new Set(),
  }));
  const zoneAt = (o: THREE.Object3D) => {
    const c = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3());
    return zones.find((z) => c.x >= z.box.x0 && c.x <= z.box.x1 && c.z >= z.box.z0 && c.z <= z.box.z1) ?? zones[0];
  };

  for (const a of ['room', 'small', 'wet'] as Atlas[]) rig.texture(a).channel = 1;
  for (const top of [...gltf.scene.children]) {
    objects.set(top.name, top);
    const atlas = top.userData.atlas as Atlas | 'move' | 'none' | undefined;
    const zone = zoneAt(top);
    top.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const src = mesh.material as THREE.MeshStandardMaterial;
      const lamp = GLOW[src.name] !== undefined;
      const id = `${src.name}|${atlas}|${zones.indexOf(zone)}|${lamp ? top.name : ''}`;
      let mat = mats.get(id);
      if (!mat) {
        mat = pick(src, atlas, zone, top.name);
        mat.name = src.name;
        const map = (mat as THREE.MeshStandardMaterial).map;
        if (map) map.anisotropy = maxAniso;
        mats.set(id, mat);
      }
      mesh.material = mat;
    });
    scene.add(top);
    if (atlas === 'move' && !/^(Fan_|Rocker_|Knob_|Cabinet_|\w+Door_Leaf|Water_|Jar_)/.test(top.name)) contact.add(top);
  }

  function pick(src: THREE.MeshStandardMaterial, atlas: string | undefined, zone: Zone, owner: string): THREE.Material {
    if (CLEAR[src.name]) {
      const m = clearMaterial(src.name, manifest, lite, { ...rig.uniforms, uZoneLum: zones[0].lum });
      glassy.push(m);
      return m;
    }
    // 瓶子标签的里层夹在标签和瓶身之间，只从瓶子里面看得到，给一个固定的浅色
    if (src.name === 'label_back') return new THREE.MeshBasicMaterial({ color: 0x626c76, side: THREE.BackSide });
    if (OUTSIDE.has(src.name)) {
      const m = new THREE.MeshBasicMaterial({ map: src.map ?? src.emissiveMap, toneMapped: false, alphaTest: src.name === 'leaves' ? 0.45 : 0, side: THREE.DoubleSide });
      outside.push(m);
      return m;
    }
    return makeMaterial(src, atlas, zone, owner);
  }

  function makeMaterial(src: THREE.MeshStandardMaterial, atlas: string | undefined, zone: Zone, owner: string) {
    const m = src.clone();
    m.side = THREE.FrontSide;
    m.emissiveIntensity = 0;
    if (GLOW[src.name] !== undefined) {
      if (src.name === 'tube_light') m.emissive.setRGB(1, 0.97, 0.9);
      glow.push({ mat: m, key: lampOf(owner), k: GLOW[src.name] });
    }
    if (atlas && atlas !== 'none') {
      const move = atlas === 'move';
      m.lightMap = move ? self : rig.texture(atlas as Atlas);
      const d = manifest.details[src.name];
      if (d?.cloth) m.userData.k = 0.35; // 布几乎不反光
      dress(m, d, surfaces, shared, zone, move, THIN.has(src.name));
    }
    zone.mats.add(m);
    if (m.transparent && !m.map && m.opacity > 0.95) {
      m.transparent = false;
      m.depthWrite = true;
    } // 磨砂玻璃几乎不透，按不透明画更省
    if (m.transparent) {
      m.depthWrite = false;
      m.userData.k = 0.7;
    } else {
      // 几乎正侧对着镜头的面深度变化极陡，会从接缝里抢到前面来，露出薄布里层、拼缝侧面的暗色，看着就是断断续续的细黑线。
      // 按坡度把它们往后推一个像素，正对镜头的面不受影响。
      m.polygonOffset = true;
      m.polygonOffsetFactor = 1;
    }
    m.dithering = true;
    return m;
  }

  // ---------- 厕所的镜子：看得到的时候才画一遍镜中的画面 ----------
  const mirrors: THREE.Object3D[] = [];
  scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || (mesh.material as THREE.Material).name !== 'mirror') return;
    const box = new THREE.Box3().setFromObject(mesh);
    const s = box.getSize(new THREE.Vector3());
    const c = box.getCenter(new THREE.Vector3());
    const thin = s.x < s.z ? 'x' : 'z';
    const z = zones.find((q) => c.x > q.box.x0 && c.x < q.box.x1 && c.z > q.box.z0 && c.z < q.box.z1) ?? zones[0];
    const side = Math.sign(z.eye[thin] - c[thin]);
    const r = new Reflector(new THREE.PlaneGeometry(thin === 'x' ? s.z : s.x, s.y), { textureWidth: lite ? 384 : 768, textureHeight: lite ? 512 : 1024, clipBias: 0.002, multisample: lite ? 0 : 4 });
    r.position.copy(c);
    r.position[thin] += side * (s[thin] / 2 + 0.0008);
    r.rotation.y = thin === 'x' ? (side * Math.PI) / 2 : side > 0 ? 0 : Math.PI;
    mirrors.push(r);
  });
  for (const r of mirrors) scene.add(r);

  // ---------- 灯、屏幕、窗外 ----------
  const screens = new Map(['Monitor', 'GamingLaptop', 'Monitor_Right', 'Laptop_Stand', 'Keyboard_Bunk'].map((n) => [n, 1]));
  function lampOf(n: string) {
    return n === 'Light_Tube_1' ? 'tube1' : n === 'Light_Tube_2' ? 'tube2' : n === 'Light_Passage' ? 'passage' : n === 'Light_Bath' ? 'bath' : n;
  }
  function glowUp(exposure: number) {
    const adapt = Math.pow(1.5 / exposure, 0.9); // 眼睛适应黑暗以后，屏幕看着不该白成一片
    for (const g of glow) {
      const i = ['sky', 'sun', 'tube1', 'tube2', 'passage', 'bath'].indexOf(g.key);
      const v = i >= 0 ? rig.now[i].r : (screens.get(g.key) ?? 1);
      g.mat.emissiveIntensity = g.k * v * (i >= 0 ? 1 : adapt);
    }
    for (const m of outside) m.color.copy(rig.view).multiplyScalar(Math.min(Math.max(exposure / 1.5, 1), 2.5) ** 0.6);
  }

  // ---------- 反光环境：每个房间在中央拍一张 ----------
  const size = lite ? 256 : 512;
  const target = zones.map((_, i) => (i === 0 ? new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }) : null));
  const tmp = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const pmrem = new THREE.PMREMGenerator(renderer);
  const baked = zones.map(() => null as THREE.WebGLRenderTarget | null);
  const seen = zones.map(() => 1); // 拍的时候有多亮
  function capture(i: number) {
    const z = zones[i];
    const t = target[i] ?? tmp;
    const cube = new THREE.CubeCamera(0.05, 20, t);
    cube.position.copy(z.eye);
    for (const m of glassy) m.visible = false;
    for (const m of mirrors) m.visible = false;
    const tone = renderer.toneMapping;
    renderer.toneMapping = THREE.NoToneMapping;
    cube.update(renderer, scene);
    renderer.toneMapping = tone;
    for (const m of glassy) m.visible = true;
    for (const m of mirrors) m.visible = true;
    const old = baked[i];
    baked[i] = pmrem.fromCubemap(t.texture);
    old?.dispose();
    z.env = baked[i]!.texture;
    seen[i] = Math.max(rig.brightness(z.eye), 1e-5);
    for (const m of z.mats) m.envMap = z.env;
    if (i === 0) for (const m of glassy) m.uniforms.env.value = t.texture;
    follow();
  }
  /** 灯正在变的时候来不及重拍，先按亮度比例调反光 */
  function follow() {
    zones.forEach((z, i) => {
      z.lum.value = Math.max(rig.brightness(z.eye), 1e-5);
      const k = z.lum.value / seen[i];
      for (const m of z.mats) m.envMapIntensity = ((m.userData.k as number) ?? 1) * k;
      if (i === 0) for (const m of glassy) m.uniforms.gain.value = k;
    });
  }

  rig.update(0, true);
  glowUp(1.5);
  contact.update();
  zones.forEach((_, i) => capture(i));
  zones.forEach((_, i) => capture(i)); // 第二遍带上第一遍的反光
  const queue = new Set<number>();
  let calm = 0;
  rig.onChange = () => {
    zones.forEach((_, i) => queue.add(i));
    calm = 0;
    follow();
  };

  const upper = [...objects].filter(([n]) => /^(Ceiling|Light_|Fan_|AirCond|Backdrop|Corridor)/.test(n)).map(([, o]) => o);
  const roofs: THREE.Mesh[] = [];
  scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (mesh.isMesh && (mesh.material as THREE.Material).name === 'ceiling') roofs.push(mesh);
  });
  const day = scene.background as THREE.Color;
  const dark = new THREE.Color('#2b3238');
  let top = false;
  return {
    scene,
    manifest,
    objects,
    rig,
    contact,
    setOverview(on) {
      top = on;
      for (const o of [...upper, ...roofs]) o.visible = !on;
      scene.background = on ? dark : day;
    },
    setScreen(node, on) {
      screens.set(node, on ? 1 : 0);
      const list = ['Monitor', 'GamingLaptop', 'Monitor_Right', 'Laptop_Stand'];
      rig.part.screens = list.reduce((n, k) => n + (screens.get(k) ?? 0), 0) / list.length;
    },
    update(dt, exposure, eye) {
      rig.update(dt);
      glowUp(exposure);
      rig.uniforms.uAdapt.value.set(0.75 / exposure, 0.28 + 0.13 * THREE.MathUtils.smoothstep(exposure, 1.3, 3.4));
      if (!top) (scene.background as THREE.Color).copy(rig.view).multiplyScalar(0.7);
      contact.update();
      if (rig.moving) calm = 0;
      else calm += dt;
      if (calm > 0.12 && queue.size && !top) {
        // 手机一次只重拍人所在的房间，别的等走进去再拍
        const i = lite ? zones.findIndex((z) => eye.x >= z.box.x0 && eye.x <= z.box.x1 && eye.z >= z.box.z0 && eye.z <= z.box.z1) : (queue.values().next().value as number);
        if (queue.delete(i)) capture(i);
      }
    },
    ghosts(node, n) {
      const copies = new Map<THREE.Material, THREE.MeshStandardMaterial>();
      return Array.from({ length: n }, () => {
        const g = node.clone();
        g.visible = false;
        g.traverse((o) => {
          const mesh = o as THREE.Mesh;
          if (!mesh.isMesh) return;
          const src = mesh.material as THREE.MeshStandardMaterial;
          let m = copies.get(src);
          if (!m) {
            m = src.clone();
            m.defines = { ...src.defines };
            m.onBeforeCompile = src.onBeforeCompile;
            m.customProgramCacheKey = src.customProgramCacheKey;
            Object.assign(m, { transparent: true, opacity: 0.2, depthWrite: false });
            copies.set(src, m);
            for (const z of zones) if (z.mats.has(src)) z.mats.add(m);
          }
          mesh.material = m;
        });
        node.parent!.add(g);
        return g;
      });
    },
    async refine() {
      const rest = () => new Promise<void>((r) => setTimeout(r, 60));
      await rig.load(['passage', 'bath', 'screens', 'sun']);
      await surfaces.refine(rest);
      if (!lite) await rig.refine(rest);
      zones.forEach((_, i) => queue.add(i));
    },
  };
}
