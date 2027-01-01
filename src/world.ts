import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';
import { CLEAR, clearMaterial } from './clear';
import type { Detail, Manifest } from './types';

const ATLASES = ['room', 'small', 'wet'] as const;
/** 窗外的树：只给眼睛看，不参与照明 */
const OUTSIDE = new Set(['foliage', 'leaves']);
type Atlas = (typeof ATLASES)[number];

const url = (f: string) => `${import.meta.env.BASE_URL}models/${f}`;

/** 环境贴图只负责反光，漫反射全部来自烘焙好的光照贴图；反光按房间盒子做视差校正。 */
function patchShaders(m: Manifest) {
  const main = m.rooms[0];
  const f = (n: number) => n.toFixed(4);
  const chunk = THREE.ShaderChunk as unknown as Record<string, string>;
  const src = chunk.envmap_physical_pars_fragment;
  const a = src.replace('return PI * envMapColor.rgb * envMapIntensity;', `
			#ifdef USE_LIGHTMAP
				return vec3( 0.0 );
			#else
				return PI * envMapColor.rgb * envMapIntensity;
			#endif`);
  const anchor = 'vec4 envMapColor = textureLod( envMap, envMapRotation * reflectVec, roughnessToMip( roughness ) );';
  const b = a.replace(anchor, `
			#ifdef USE_LIGHTMAP
				vec3 roomMin = vec3( ${f(main.x0)}, 0.0, ${f(main.z0)} );
				vec3 roomMax = vec3( ${f(main.x1)}, ${f(m.height)}, ${f(main.z1)} );
				vec3 wPos = cameraPosition - transpose( mat3( viewMatrix ) ) * vViewPosition;
				if ( all( greaterThan( wPos, roomMin - 0.05 ) ) && all( lessThan( wPos, roomMax + 0.05 ) ) ) {
					vec3 inv = 1.0 / reflectVec;
					vec3 far = max( ( roomMax - wPos ) * inv, ( roomMin - wPos ) * inv );
					float d = min( min( far.x, far.y ), far.z );
					reflectVec = normalize( wPos + reflectVec * d - vec3( ${f((main.x0 + main.x1) / 2)}, 1.5, ${f((main.z0 + main.z1) / 2)} ) );
				}
			#endif
			${anchor}`);
  if (a === src || b === a) console.warn('three.js 着色器结构有变化，反光校正未生效');
  chunk.envmap_physical_pars_fragment = b;

  // 光照贴图没有方向，法线贴图照不出来。这里按“光从上方和视线方向来”给一点明暗，布纹、木纹、压花才看得见。
  const lm = chunk.lights_fragment_maps;
  const c = lm.replace('irradiance += lightMapIrradiance;', `
		#ifdef USE_NORMALMAP
			vec3 bumpDir = normalize( ( viewMatrix * vec4( 0.25, 0.85, 0.3, 0.0 ) ).xyz + geometryViewDir * 0.7 );
			lightMapIrradiance *= clamp( 1.0 + 0.8 * dot( normal - nonPerturbedNormal, bumpDir ), 0.45, 1.5 );
		#endif
		#ifdef CLOTH
			lightMapIrradiance *= 1.0 + 0.45 * pow( 1.0 - saturate( dot( nonPerturbedNormal, geometryViewDir ) ), 3.0 );
		#endif
		irradiance += lightMapIrradiance;`);
  if (c === lm) console.warn('three.js 着色器结构有变化，表面细节未生效');
  chunk.lights_fragment_maps = c;

  // 抗锯齿时，边缘像素的贴图坐标会被外推到三角形外面，正好采到隔壁别的物体的光照，接缝上就出现断断续续的黑线。
  // centroid 让坐标始终落在三角形里面。
  for (const k of ['uv_pars_vertex', 'uv_pars_fragment']) {
    const u = chunk[k].replace('varying vec2 vLightMapUv;', 'centroid varying vec2 vLightMapUv;');
    if (u === chunk[k]) console.warn('three.js 着色器结构有变化，接缝处理未生效');
    chunk[k] = u;
  }

  // 和 Blender 里出图用的 AgX“中高对比”接近
  const tm = chunk.tonemapping_pars_fragment;
  const e = tm.replace('color = agxDefaultContrastApprox( color );', `color = agxDefaultContrastApprox( color );
	color = pow( max( color, vec3( 0.0 ) ), vec3( 1.16 ) );
	color = max( mix( vec3( dot( color, vec3( 0.2126, 0.7152, 0.0722 ) ) ), color, 1.12 ), vec3( 0.0 ) );`);
  if (e === tm) console.warn('three.js 着色器结构有变化，色调对比未生效');
  chunk.tonemapping_pars_fragment = e;
}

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
  setOverview(on: boolean): void;
  /** 进房间以后再换成高清的光照贴图，不耽误首次打开。 */
  refine(): Promise<void>;
}

/** lite：手机用的版本，模型面数少一些，光照贴图也只用小号 */
export async function loadWorld(renderer: THREE.WebGLRenderer, lite: boolean, progress: (v: number) => void): Promise<World> {
  const res = await fetch(url('manifest.json'));
  if (!res.ok) throw new Error(`manifest ${res.status}`);
  const manifest = (await res.json()) as Manifest;
  patchShaders(manifest);

  const textures = new THREE.TextureLoader();
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const lights = {} as Record<Atlas, THREE.Texture>;
  let lit = 0;
  let model = 0;
  const tick = () => progress(model * 0.8 + (lit / ATLASES.length) * 0.2);
  const small = manifest.lightSize > 2048 ? '_2k' : '';
  const lightJobs = ATLASES.map(async (n) => {
    const t = await textures.loadAsync(url(`light_${n}${small}.webp`));
    t.flipY = false;
    t.colorSpace = THREE.SRGBColorSpace;
    t.channel = 1;
    t.generateMipmaps = false; // 缩小图会把相邻小块的光混在一起；光照本来就平滑，不需要
    t.minFilter = THREE.LinearFilter;
    lights[n] = t;
    lit++;
    tick();
  });

  // 表面细节：法线、粗糙度、磨损，都是小张平铺贴图
  const names = new Set(Object.values(manifest.details).map((d) => d.n));
  const detail = new Map<string, THREE.Texture>();
  const detailJobs = [...names, 'smudge', 'wear'].map(async (n) => {
    const t = await textures.loadAsync(url(`detail/${n}.webp`));
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.flipY = false;
    t.anisotropy = maxAniso;
    if (n === 'wear') t.colorSpace = THREE.SRGBColorSpace;
    detail.set(n, t);
  });
  const tiled = (n: string, r: [number, number]) => {
    const t = detail.get(n)!.clone();
    t.repeat.set(r[0], r[1]);
    return t;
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
    tick();
  }).then((b) => loader.parseAsync(b, url('')));
  const [gltf] = await Promise.all([gltfJob, ...lightJobs, ...detailJobs]);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#c9d6da');
  const objects = new Map<string, THREE.Object3D>();
  const mats = new Map<string, THREE.Material>();
  const glassy: THREE.ShaderMaterial[] = [];

  for (const top of [...gltf.scene.children]) {
    objects.set(top.name, top);
    const atlas = top.userData.atlas as Atlas | 'none' | undefined;
    top.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const src = mesh.material as THREE.MeshStandardMaterial;
      const id = `${src.name}|${atlas}`;
      let mat = mats.get(id);
      if (!mat) {
        // 瓶子标签的里层夹在标签和瓶身之间，烘不到光；只从瓶子里面看得到，给一个固定的浅色
        mat = CLEAR[src.name] ? clear(src.name) : src.name === 'label_back' ? new THREE.MeshBasicMaterial({ color: 0x626c76, side: THREE.BackSide }) : OUTSIDE.has(src.name) ? new THREE.MeshBasicMaterial({ map: src.map ?? src.emissiveMap, toneMapped: false, alphaTest: src.name === 'leaves' ? 0.45 : 0, side: THREE.DoubleSide }) : makeMaterial(src, atlas);
        mat.name = src.name;
        const map = (mat as THREE.MeshStandardMaterial).map;
        if (map) map.anisotropy = maxAniso;
        mats.set(id, mat);
      }
      mesh.material = mat;
    });
    scene.add(top);
  }

  function clear(name: string) {
    const m = clearMaterial(name, manifest, lite);
    glassy.push(m);
    return m;
  }

  function makeMaterial(src: THREE.MeshStandardMaterial, atlas?: Atlas | 'none') {
    const m = src.clone();
    m.side = THREE.FrontSide;
    if (atlas && atlas !== 'none') {
      m.lightMap = lights[atlas];
      m.lightMapIntensity = Math.PI * manifest.lightScale;
    }
    m.envMapIntensity = atlas === 'wet' ? 0.45 : 1;
    const d: Detail | undefined = manifest.details[src.name];
    if (d && atlas !== 'none') {
      m.normalMap = tiled(d.n, d.r);
      m.normalScale.set(d.k, d.k);
      m.roughnessMap = tiled('smudge', d.s);
      if (d.flat && !m.map) m.map = tiled('wear', d.w);
      if (d.cloth) {
        // 布料：边缘有一圈绒毛的微光，几乎不反光
        m.defines = { ...m.defines, CLOTH: '' };
        m.envMapIntensity *= 0.35;
      }
    }
    if (m.transparent && !m.map && m.opacity > 0.95) {
      m.transparent = false;
      m.depthWrite = true;
    } // 磨砂玻璃几乎不透，按不透明画更省
    if (m.transparent) {
      m.depthWrite = false;
      m.envMapIntensity = 0.7;
    } else {
      // 几乎正侧对着镜头的面深度变化极陡，会从接缝里抢到前面来，露出薄布里层、拼缝侧面的暗色，看着就是断断续续的细黑线。
      // 按坡度把它们往后推一个像素，正对镜头的面不受影响。
      m.polygonOffset = true;
      m.polygonOffsetFactor = 1;
    }
    return m;
  }

  // 在主房间中央拍一张环境图，用来做地砖、铁架、塑料的反光
  const main = manifest.rooms[0];
  const target = new THREE.WebGLCubeRenderTarget(lite ? 256 : 512, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const cube = new THREE.CubeCamera(0.05, 20, target);
  cube.position.set((main.x0 + main.x1) / 2, 1.5, (main.z0 + main.z1) / 2);
  for (const m of glassy) m.visible = false;
  cube.update(renderer, scene);
  for (const m of glassy) {
    m.visible = true;
    m.uniforms.env.value = target.texture;
  }
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromCubemap(target.texture).texture;
  pmrem.dispose();

  const upper = [...objects].filter(([n]) => /^(Ceiling|Light_|Fan_|AirCond|Backdrop|Corridor)/.test(n)).map(([, o]) => o);
  const roofs: THREE.Mesh[] = [];
  scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (mesh.isMesh && (mesh.material as THREE.Material).name === 'ceiling') roofs.push(mesh);
  });
  const day = scene.background;
  const dark = new THREE.Color('#2b3238');
  return {
    scene,
    manifest,
    objects,
    setOverview(on) {
      for (const o of [...upper, ...roofs]) o.visible = !on;
      scene.background = on ? dark : day;
    },
    async refine() {
      if (!small || lite || renderer.capabilities.maxTextureSize < manifest.lightSize) return;
      for (const n of ATLASES) {
        const full = await textures.loadAsync(url(`light_${n}.webp`));
        const t = lights[n];
        t.dispose(); // 尺寸变了，显存里的旧图要先放掉
        t.source = full.source;
        t.needsUpdate = true;
        await new Promise((r) => setTimeout(r, 300));
      }
    },
  };
}
