import * as THREE from 'three';
import type { Manifest } from './types';

/** 透明塑料和水：不发白，只在边缘折出房间的明暗、在转折处反光。数值：
 * a 正对时的底色深度，e 侧面折射的强度，p 边缘宽窄（越小越宽），k 反光强度，ior 折射率，b 环境图模糊几级（越大反光越柔） */
interface Clear { a: number; e: number; p: number; k: number; ior: number; b: number }
export const CLEAR: Record<string, Clear> = {
  pet_clear: { a: 0.03, e: 0.6, p: 1.7, k: 1.3, ior: 1.2, b: 1 },
  water: { a: 0.05, e: 0.75, p: 1.3, k: 0.6, ior: 1.33, b: 1 },
  water_top: { a: 0.10, e: 0.6, p: 1.6, k: 1.6, ior: 1.33, b: 1 },
  water_bottle: { a: 0.04, e: 0.42, p: 1.8, k: 1.3, ior: 1.2, b: 1 },
  glass: { a: 0.02, e: 0, p: 2, k: 1, ior: 1, b: 0 },
  film_clear: { a: 0.03, e: 0.14, p: 1.6, k: 0.42, ior: 1.05, b: 2.5 },
};

const vert = `
varying vec3 vW;
varying vec3 vN;
void main() {
	vec4 w = modelMatrix * vec4( position, 1.0 );
	vW = w.xyz;
	vN = mat3( modelMatrix ) * normal;
	gl_Position = projectionMatrix * viewMatrix * w;
}`;

const frag = `
uniform samplerCube env;
uniform float a, e, p, k, ior, blur, gain;
uniform vec3 lo, hi, eye, tint;
uniform highp sampler3D uDir;
uniform vec3 uPLo, uPSize, uPN;
uniform float uZoneLum;
float local; // 这个位置比房间中央暗多少，反光和折射跟着收
varying vec3 vW;
varying vec3 vN;
// 环境图是在房间中央拍的，按房间盒子校正到这个位置
vec3 room( vec3 d ) {
	vec3 inv = 1.0 / d;
	vec3 f = max( ( hi - vW ) * inv, ( lo - vW ) * inv );
	vec3 c = textureCube( env, ( vW + d * min( min( f.x, f.y ), f.z ) - eye ) * vec3( -1.0, 1.0, 1.0 ), blur ).rgb * gain * local;
	return mix( vec3( dot( c, vec3( 0.3, 0.6, 0.1 ) ) ), c, 0.45 ); // 塑料和水本身没有颜色，周围木色收一收
}
void main() {
	vec3 t = clamp( ( vW - uPLo ) / uPSize, 0.0, 1.0 );
	local = pow( clamp( texture( uDir, ( t * ( uPN - 1.0 ) + 0.5 ) / uPN ).a / max( uZoneLum, 1e-5 ), 0.02, 1.4 ), 0.8 );
	vec3 N = normalize( vN );
	vec3 V = normalize( cameraPosition - vW );
	float nv = dot( N, V );
	if ( nv < 0.0 ) { N = - N; nv = - nv; }
	float rim = pow( 1.0 - nv, p );
	vec3 r = room( reflect( - V, N ) );
	float l = dot( r, vec3( 0.3, 0.6, 0.1 ) );
	vec3 c = r * ( 0.04 + 0.96 * pow( 1.0 - nv, 5.0 ) ) * k + r * min( l * l, 9.0 ) * 0.05 * k;
	float o = a + e * rim;
	c += room( refract( - V, N, 1.0 / ior ) ) * tint * o;
	gl_FragColor = vec4( c, o );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`;

export function clearMaterial(name: string, m: Manifest, lite: boolean, light: Record<string, THREE.IUniform>) {
  const c = CLEAR[name];
  const r = m.rooms[0];
  return new THREE.ShaderMaterial({
    vertexShader: vert,
    fragmentShader: frag,
    uniforms: {
      ...light,
      env: { value: null }, gain: { value: 1 }, a: { value: c.a }, e: { value: c.e }, p: { value: c.p }, k: { value: c.k }, ior: { value: c.ior }, blur: { value: c.b },
      lo: { value: new THREE.Vector3(r.x0, 0, r.z0) }, hi: { value: new THREE.Vector3(r.x1, m.height, r.z1) },
      eye: { value: new THREE.Vector3((r.x0 + r.x1) / 2, 1.5, (r.z0 + r.z1) / 2) }, tint: { value: new THREE.Color(0xe4ecf0) },
    },
    transparent: true,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    side: lite ? THREE.FrontSide : THREE.DoubleSide, // 手机只画朝外的一层
  });
}
