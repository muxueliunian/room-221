import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import type { Detail, Manifest, RoomBox } from './types';

/** 表面贴图：每种材质一张大图、一张细图，都是四格灰度（两个方向的斜率、粗糙度、明暗），载入后拼成一张 RGBA。
 * 首屏先用 256 的小图，进房间以后换成大图；换的时候所有用到它的材质一起更新。 */
export class Surfaces {
  private readonly slots = new Map<string, { value: THREE.Texture | null }>();
  private readonly quad = new FullScreenQuad(
    new THREE.ShaderMaterial({
      depthTest: false,
      depthWrite: false,
      uniforms: { t: { value: null }, h: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }',
      fragmentShader: `varying vec2 vUv; uniform sampler2D t; uniform float h;
        float g( vec2 o ) { return texture2D( t, clamp( vUv, h, 1.0 - h ) * 0.5 + o ).r; }
        void main() { gl_FragColor = vec4( g( vec2( 0.0 ) ), g( vec2( 0.5, 0.0 ) ), g( vec2( 0.0, 0.5 ) ), g( vec2( 0.5 ) ) ); }`,
    }),
  );
  private readonly loader = new THREE.TextureLoader();
  private readonly aniso: number;

  constructor(
    private readonly gl: THREE.WebGLRenderer,
    readonly man: Manifest,
    private readonly url: (f: string) => string,
    private readonly lite: boolean,
  ) {
    this.aniso = Math.min(lite ? 4 : 12, gl.capabilities.getMaxAnisotropy());
  }

  slot(name: string) {
    let s = this.slots.get(name);
    if (!s) this.slots.set(name, (s = { value: null }));
    return s;
  }

  private async one(name: string, tag: string) {
    const color = name.endsWith('_c');
    const t = await this.loader.loadAsync(this.url(`detail/${name}${tag}.webp`));
    const img = t.image as HTMLImageElement;
    if (color && this.lite && img.width > 1024) {
      // 手机显存小，颜色图缩一半
      const c = document.createElement('canvas');
      c.width = c.height = 1024;
      c.getContext('2d')!.drawImage(img, 0, 0, 1024, 1024);
      (t as THREE.Texture).image = c;
    }
    t.flipY = false;
    const slot = this.slot(name);
    const old = slot.value;
    if (color) {
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = this.aniso;
      slot.value = t;
    } else {
      t.generateMipmaps = false;
      t.minFilter = THREE.LinearFilter;
      const w = (t.image as HTMLImageElement).width;
      const rt = new THREE.WebGLRenderTarget(w / 2, w / 2, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: this.aniso });
      const m = this.quad.material as THREE.ShaderMaterial;
      m.uniforms.t.value = t;
      m.uniforms.h.value = 1 / w;
      const keep = this.gl.getRenderTarget();
      this.gl.setRenderTarget(rt);
      this.quad.render(this.gl);
      this.gl.setRenderTarget(keep);
      t.dispose();
      slot.value = rt.texture;
      rt.texture.userData.rt = rt;
    }
    const r = old?.userData.rt as THREE.WebGLRenderTarget | undefined;
    if (r) r.dispose();
    else old?.dispose();
  }

  private names() {
    return Object.entries(this.man.sets).flatMap(([n, s]) => (s.color ? [n, `${n}_c`] : [n]));
  }

  get count() {
    return this.names().length;
  }

  async loadSmall(tick: () => void) {
    await Promise.all(this.names().map((n) => this.one(n, '_s').then(tick)));
  }

  /** 先换离得近、看得多的大面，再换其他的 */
  async refine(wait: () => Promise<void>) {
    const first = ['M_laminate', 'M_stone', 'M_steel', 'M_wall', 'm_wood', 'm_powder', 'M_bamboo', 'm_terry', 'm_cotton', 'm_linen', 'm_grain', 'M_cloth', 'M_wear'];
    const rank = (n: string) => {
      const i = first.indexOf(n.replace(/_c$/, ''));
      return i < 0 ? 99 : i;
    };
    for (const n of this.names().sort((a, b) => rank(a) - rank(b))) {
      if (this.lite && rank(n) === 99 && !n.endsWith('_c')) continue; // 手机只换主要的，省显存
      await this.one(n, '').catch(() => {}); // 一张没下载成就继续用小图，不耽误别的
      await wait();
    }
  }
}

/** 所有材质共用的量：取光点、接触阴影、每个房间的环境亮度 */
export interface Shared {
  probe: Record<string, THREE.IUniform>;
  contact: Record<string, THREE.IUniform>;
  lite: boolean;
}

/** 一个房间的反光环境：在房间中央拍的环境图 */
export interface Zone { box: RoomBox; eye: THREE.Vector3; lum: { value: number }; env: THREE.Texture | null; mats: Set<THREE.MeshStandardMaterial> }

const PARS = /* glsl */ `
varying vec2 vM;
varying vec3 vWP;
uniform vec3 uZoneLo, uZoneHi, uZoneEye;
uniform float uZoneLum;
uniform highp sampler3D uProbe, uDir;
uniform vec3 uPLo, uPSize, uPN;
uniform vec2 uAdapt;
#ifdef SURF
uniform sampler2D tM, tS;
uniform vec4 uM, uS;      // 一遍多少米、斜率、粗糙度平均、明暗平均
uniform vec2 uK;          // 大图、细图的强度
#endif
#ifdef BASE
uniform sampler2D tC;
#endif
#ifdef TILE
uniform vec3 uTile, uGrout;
float groutK;
vec2 tileId;
float hash( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
float vnoise( vec2 p ) { vec2 i = floor( p ), f = p - i; f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( hash( i ), hash( i + vec2( 1.0, 0.0 ) ), f.x ), mix( hash( i + vec2( 0.0, 1.0 ) ), hash( i + vec2( 1.0, 1.0 ) ), f.x ), f.y ); }
#endif
uniform sampler2D uColumn, uNear;
uniform vec4 uField;      // 阴影图覆盖的范围：x0, z0, 1/宽, 1/长

vec3 wdir( vec3 v ) { return normalize( ( vec4( v, 0.0 ) * viewMatrix ).xyz ); }
float lumOf( vec3 c ) { return dot( c, vec3( 0.3, 0.6, 0.1 ) ); }
vec3 pFace( vec3 t, float f ) { vec3 c = ( t * ( uPN - 1.0 ) + 0.5 ) / uPN; c.z = ( c.z + f ) / 6.0; return texture( uProbe, c ).rgb; }
vec3 pAt( vec3 p ) { return clamp( ( p - uPLo ) / uPSize, 0.0, 1.0 ); }
/** 某个位置、朝某个方向的面能收到多少光 */
vec3 probeLight( vec3 p, vec3 n ) {
	vec3 t = pAt( p ), q = n * n;
	return q.x * pFace( t, n.x > 0.0 ? 0.0 : 1.0 ) + q.y * pFace( t, n.y > 0.0 ? 2.0 : 3.0 ) + q.z * pFace( t, n.z > 0.0 ? 4.0 : 5.0 );
}
vec4 probeDir( vec3 p ) { vec3 t = pAt( p ); return texture( uDir, ( t * ( uPN - 1.0 ) + 0.5 ) / uPN ); }

#ifndef MOVE
/** 会动的东西在固定物件上留下的影子。uColumn 存每个位置上方会动物件的最低点和最高点，朝光来的方向走几步看有没有被挡住。 */
float contact( vec3 p, vec3 n, vec3 toLight ) {
	vec2 u0 = ( p.xz - uField.xy ) * uField.zw;
	if ( texture2D( uNear, u0 ).r < 0.5 ) return 1.0;
	float rnd = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) * 2.4;
	vec3 ax = normalize( abs( n.y ) < 0.9 ? cross( n, vec3( 0.0, 1.0, 0.0 ) ) : vec3( 1.0, 0.0, 0.0 ) );
	vec3 ay = cross( n, ax );
	vec3 main = normalize( n * 0.7 + toLight );
	float s = 0.0, w = 0.0;
	for ( int i = 0; i < TAPS; i ++ ) {
		float k = ( float( i ) + 0.5 ) / float( TAPS );
		float a = float( i ) * 2.39996 + rnd;
		float r = sqrt( k );
		vec3 d = ax * cos( a ) * r + ay * sin( a ) * r + n * sqrt( 1.0 - k * 0.92 );
		d = normalize( d + main * 0.9 );
		float far = mix( 0.015, 0.34, fract( k * 5.0 + 0.37 ) * fract( k * 5.0 + 0.37 ) );
		vec3 q = p + n * 0.004 + d * far;
		vec2 c = texture2D( uColumn, ( q.xz - uField.xy ) * uField.zw ).rg;
		float g = 1.0 / ( 1.0 + far * 11.0 );
		s += g * smoothstep( c.x - 0.016, c.x + 0.006, q.y ) * ( 1.0 - smoothstep( - c.y - 0.006, - c.y + 0.016, q.y ) );
		w += g;
	}
	s = min( s / w * 1.7, 1.0 );
	return 1.0 - 0.92 * s / ( 0.35 + 0.65 * s );
}
#endif
`;

const MAP = /* glsl */ `
vec2 uvM = vM, uvS = vM;
vec2 gMx = dFdx( vM ), gMy = dFdy( vM );
float shade = 1.0, roughAdd = 0.0;
vec2 slope = vec2( 0.0 );
#ifdef TILE
	tileId = floor( vM / uTile.xy );
	vec2 inT = vM - tileId * uTile.xy;
	float h1 = hash( tileId + 3.7 ), h2 = hash( tileId.yx + 11.3 );
	uvM = inT + vec2( h1, h2 ) * 7.0;
	vec2 e2 = min( inT, uTile.xy - inT );
	vec2 fw = max( abs( gMx ) + abs( gMy ), vec2( 1e-5 ) );
	vec2 gk = clamp( ( uTile.z * 0.5 - e2 ) / fw + 0.5, 0.0, 1.0 ) * min( vec2( 1.0 ), uTile.z / fw + 0.25 );
	groutK = max( gk.x, gk.y );
	vec2 bev = ( 1.0 - smoothstep( vec2( 0.0 ), vec2( 0.0016 ), e2 - uTile.z * 0.5 ) ) * sign( inT - uTile.xy * 0.5 );
	slope = vec2( h1 - 0.5, h2 - 0.5 ) * 0.006 - bev * 0.30 * ( 1.0 - groutK );
#endif
#ifdef BASE
	diffuseColor.rgb *= textureGrad( tC, uvM / uM.x, gMx / uM.x, gMy / uM.x ).rgb;
#endif
#ifdef SURF
	vec4 mA = textureGrad( tM, uvM / uM.x, gMx / uM.x, gMy / uM.x );
	vec4 mB = textureGrad( tS, uvS / uS.x, gMx / uS.x, gMy / uS.x );
	slope += ( mA.xy * 2.0 - 1.0 ) * uM.y * uK.x + ( mB.xy * 2.0 - 1.0 ) * uS.y * uK.y;
	shade = ( 1.0 + ( mA.a * 2.0 - uM.w ) * uK.x ) * ( 1.0 + ( mB.a * 2.0 - uS.w ) * uK.y );
	roughAdd = ( mA.b - uM.z ) * uK.x + ( mB.b - uS.z ) * uK.y;
#endif
#ifdef TILE
	diffuseColor.rgb *= ( 1.0 + ( h1 - 0.5 ) * 0.07 ) * mix( vec3( 1.0 ), vec3( 1.0, 0.955, 0.865 ), h2 * h2 );
	float gD = vnoise( vM * 9.0 ) * 0.6 + vnoise( vM * 37.0 ) * 0.4;
	float gE = min( max( min( e2.x, e2.y ) - uTile.z * 0.5, 0.0 ), 0.05 );
	// 缝边上积的灰：离缝越近越脏，一段一段深浅不同
	float silt = ( exp( - gE / 0.0035 ) * 0.34 + exp( - gE / 0.014 ) * 0.16 ) * smoothstep( 0.18, 0.75, gD );
	diffuseColor.rgb = mix( diffuseColor.rgb, uGrout * 0.8, silt );
	diffuseColor.rgb = mix( diffuseColor.rgb, uGrout * ( 0.45 + 0.95 * gD ), groutK );
	roughAdd += silt * 0.6;
	roughAdd += groutK * 0.7;
#endif
diffuseColor.rgb *= max( shade, 0.0 );
`;

const NORMAL = /* glsl */ `
#ifdef SURF
{
	vec3 q0 = dFdx( - vViewPosition ), q1 = dFdy( - vViewPosition );
	vec3 N = normal, a = cross( q1, N ), b = cross( N, q0 );
	vec3 T = a * gMx.x + b * gMy.x, B = a * gMx.y + b * gMy.y;
	float d = max( dot( T, T ), dot( B, B ) );
	float k = d == 0.0 ? 0.0 : inversesqrt( d );
	normal = normalize( T * k * slope.x + B * k * slope.y + N );
}
#endif
`;

const LIGHT = /* glsl */ `
vec3 nG = wdir( nonPerturbedNormal ), nP = wdir( geometryNormal );
vec4 pd = probeDir( vWP + nG * 0.05 );
float eG = max( 1.0 + dot( pd.xyz, nG ), 0.3 ), eP = max( 1.0 + dot( pd.xyz, nP ), 0.05 );
// 光从哪边来由取光点得知，起伏的纹理朝着光的一面亮、背着光的一面暗；再加一点从侧上方来的直射成分
float relief = clamp( eP / eG, 0.25, 2.4 );
vec3 mainDir = normalize( pd.xyz + nG * 0.35 );
relief *= clamp( 1.0 + 0.55 * dot( nP - nG, mainDir ), 0.5, 1.6 );
#ifdef USE_LIGHTMAP
	vec3 own = texture2D( lightMap, vLightMapUv ).rgb;
#else
	vec3 own = vec3( 0.7071 );
#endif
#ifdef MOVE
	#ifdef THIN
		// 窗帘、毛巾贴着窗和墙：往屋里挪一点取光，不然一道褶子取到窗外、一道取到屋里，亮暗会像撕开的纸
		vec3 at = clamp( vWP, uZoneLo + 0.24, uZoneHi - 0.24 ), nT = normalize( nG * vec3( 1.0, 1.0, 0.75 ) );
		vec3 li = mix( probeLight( at, nT ), ( probeLight( at, vec3( 0.0, 0.0, 1.0 ) ) + probeLight( at, vec3( 1.0, 0.0, 0.0 ) ) + probeLight( at, vec3( - 1.0, 0.0, 0.0 ) ) ) / 3.0, 0.35 ) * own * own * 2.0;
	#else
		vec3 li = probeLight( vWP + nG * 0.06, nG ) * own * own * 2.0;
	#endif
	#ifdef THIN
		li += probeLight( at, - nG ) * own * own * 2.0 * 0.18;
	#endif
#else
	vec3 li = own;
	li *= contact( vWP, nG, normalize( pd.xyz + 1e-4 ) );
#endif
#ifdef CLOTH
	relief *= 1.0 + 0.45 * pow( 1.0 - saturate( dot( nonPerturbedNormal, geometryViewDir ) ), 3.0 );
#endif
// 人眼和手机都会分区适应：一个画面里亮处收一点、暗处提一点，不会一边死白一边死黑
float liL = max( lumOf( li ), 1e-7 );
// 再暗的角落也有墙面互相反来的一点光，烘焙图的 8 位精度记不下，这里补上
li += vec3( 0.9, 1.0, 1.12 ) * uAdapt.x * 0.014;
liL += uAdapt.x * 0.014;
float liK = uAdapt.x / liL;
vec3 liSeen = li * ( liK > 1.0 ? pow( min( liK, 300.0 ), uAdapt.y ) : pow( max( liK, 0.1 ), 0.42 ) );
irradiance += liSeen * PI * relief;
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
	float specK = lumOf( li ) / max( uZoneLum, 1e-5 ) * 1.5;
	specK = specK / ( 1.0 + max( specK - 0.6, 0.0 ) );
	radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * specK;
#endif
`;

/** 环境图按房间盒子做视差校正 */
const IBL = 'vec4 envMapColor = textureLod( envMap, envMapRotation * reflectVec, roughnessToMip( roughness ) );';

/** 和 Blender 里出图用的 AgX“中高对比”接近；接缝处理见 README */
export function patchChunks() {
  const c = THREE.ShaderChunk as unknown as Record<string, string>;
  const edit = (k: string, a: string, b: string) => {
    if (!c[k].includes(a)) console.warn(`three.js 着色器结构有变化：${k}`);
    c[k] = c[k].replace(a, b);
  };
  edit('tonemapping_pars_fragment', 'color = agxDefaultContrastApprox( color );', `color = agxDefaultContrastApprox( color );
	color = pow( max( color, vec3( 0.0 ) ), vec3( 1.1 ) );
	color = max( mix( vec3( dot( color, vec3( 0.2126, 0.7152, 0.0722 ) ) ), color, 1.12 ), vec3( 0.0 ) );`);
  // 抗锯齿时，边缘像素的贴图坐标会被外推到三角形外面，正好采到隔壁别的物体的光照，接缝上就出现断断续续的黑线。centroid 让坐标始终落在三角形里面。
  for (const k of ['uv_pars_vertex', 'uv_pars_fragment']) edit(k, 'varying vec2 vLightMapUv;', 'centroid varying vec2 vLightMapUv;');
}

/** 给标准材质接上：按米铺的贴图、合成后的光照、取光点、接触阴影 */
export function dress(m: THREE.MeshStandardMaterial, d: Detail | undefined, surfaces: Surfaces, shared: Shared, zone: Zone, move: boolean, thin: boolean) {
  const def: Record<string, string | number> = { ...m.defines, TAPS: shared.lite ? 8 : 26 };
  const u: Record<string, THREE.IUniform> = {
    ...shared.probe,
    ...shared.contact,
    uZoneLo: { value: new THREE.Vector3(zone.box.x0, 0, zone.box.z0) },
    uZoneHi: { value: new THREE.Vector3(zone.box.x1, surfaces.man.height, zone.box.z1) },
    uZoneEye: { value: zone.eye },
    uZoneLum: zone.lum,
  };
  const metres = { value: new THREE.Vector2(1, 1) };
  if (move) def.MOVE = '';
  if (thin) def.THIN = '';
  if (d) {
    metres.value.fromArray(d.uv);
    def.SURF = '';
    const a = surfaces.man.sets[d.M];
    const b = surfaces.man.sets[d.m];
    Object.assign(u, {
      tM: surfaces.slot(d.M), tS: surfaces.slot(d.m), uK: { value: new THREE.Vector2(d.kM, d.km) },
      uM: { value: new THREE.Vector4(a.size, a.k, a.rough, a.mul) }, uS: { value: new THREE.Vector4(b.size, b.k, b.rough, b.mul) },
    });
    if (d.base) {
      def.BASE = '';
      u.tC = surfaces.slot(`${d.M}_c`);
    }
    if (d.tile) {
      def.TILE = '';
      u.uTile = { value: new THREE.Vector3(...d.tile.slice(0, 3)) };
      u.uGrout = { value: new THREE.Color(...(d.tile.slice(3) as [number, number, number])) };
    }
    if (d.cloth) def.CLOTH = '';
  }
  m.defines = def;
  m.customProgramCacheKey = () => Object.keys(def).join();
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u, { uMetres: metres });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vM;\nvarying vec3 vWP;\nuniform vec2 uMetres;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvM = uv * uMetres;\nvWP = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\n${PARS}`)
      .replace('#include <envmap_physical_pars_fragment>', THREE.ShaderChunk.envmap_physical_pars_fragment.replace(IBL, `
			vec3 inv = 1.0 / reflectVec;
			vec3 far = max( ( uZoneHi - vWP ) * inv, ( uZoneLo - vWP ) * inv );
			reflectVec = normalize( vWP + reflectVec * max( min( min( far.x, far.y ), far.z ), 0.0 ) - uZoneEye );
			${IBL}`))
      .replace('#include <map_fragment>', `#include <map_fragment>\n${MAP}`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp( roughness + roughAdd, 0.05, 1.0 );')
      .replace('#include <normal_fragment_maps>', NORMAL)
      .replace('#include <lights_fragment_maps>', LIGHT);
  };
}
