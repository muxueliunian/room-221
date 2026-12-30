import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Manifest } from './types';

const ATLASES = ['room', 'small', 'wet'] as const;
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
}

export interface World {
  scene: THREE.Scene;
  manifest: Manifest;
  /** 具名物体：门、柜门、灯、椅子、窗帘、风扇等，原点就是转轴。 */
  objects: Map<string, THREE.Object3D>;
  setOverview(on: boolean): void;
}

export async function loadWorld(renderer: THREE.WebGLRenderer, progress: (v: number) => void): Promise<World> {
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
  const lightJobs = ATLASES.map(async (n) => {
    const t = await textures.loadAsync(url(`light_${n}.webp`));
    t.flipY = false;
    t.colorSpace = THREE.SRGBColorSpace;
    t.channel = 1;
    t.anisotropy = 2;
    lights[n] = t;
    lit++;
    tick();
  });

  const loader = new GLTFLoader();
  loader.register((parser) => {
    // 用 <img> 解码贴图；有些页面的安全策略不允许 fetch(blob:)
    (parser as unknown as { textureLoader: THREE.Loader }).textureLoader = new THREE.TextureLoader();
    return { name: 'img-textures' };
  });
  const gltfJob = loader.loadAsync(url('room.glb'), (e) => {
    const total = manifest.modelBytes || e.total || 1;
    model = Math.min(1, e.loaded / total);
    tick();
  });
  const [gltf] = await Promise.all([gltfJob, ...lightJobs]);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#c9d6da');
  const objects = new Map<string, THREE.Object3D>();
  const mats = new Map<string, THREE.Material>();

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
        mat = src.name === 'foliage' ? new THREE.MeshBasicMaterial({ map: src.emissiveMap ?? src.map, toneMapped: false }) : makeMaterial(src, atlas);
        mat.name = src.name;
        const map = (mat as THREE.MeshStandardMaterial).map;
        if (map) map.anisotropy = maxAniso;
        mats.set(id, mat);
      }
      mesh.material = mat;
    });
    scene.add(top);
  }

  function makeMaterial(src: THREE.MeshStandardMaterial, atlas?: Atlas | 'none') {
    const m = src.clone();
    m.side = THREE.FrontSide;
    if (atlas && atlas !== 'none') {
      m.lightMap = lights[atlas];
      m.lightMapIntensity = Math.PI * manifest.lightScale;
    }
    m.envMapIntensity = atlas === 'wet' ? 0.45 : 1;
    if (m.transparent) {
      m.depthWrite = false;
      m.envMapIntensity = 0.7;
    }
    return m;
  }

  // 在主房间中央拍一张环境图，用来做地砖、铁架、塑料的反光
  const main = manifest.rooms[0];
  const target = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  const cube = new THREE.CubeCamera(0.05, 20, target);
  cube.position.set((main.x0 + main.x1) / 2, 1.5, (main.z0 + main.z1) / 2);
  cube.update(renderer, scene);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromCubemap(target.texture).texture;
  target.dispose();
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
  };
}
