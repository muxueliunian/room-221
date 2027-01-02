import * as THREE from 'three';
import type { Manifest } from './types';

/** 会动的东西的影子：从上往下看，记下每个位置上会动物件的最低点和最高点，固定物件的着色器据此算遮挡（见 surface.ts 的 contact）。
 * 只在有东西动的时候重画。 */
export class ContactField {
  readonly uniforms: Record<string, THREE.IUniform>;
  private readonly rt: THREE.WebGLRenderTarget;
  private readonly cam: THREE.OrthographicCamera;
  private readonly mat = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    depthTest: false,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendEquation: THREE.MinEquation,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneFactor,
    vertexShader: 'varying float y; void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); y = w.y; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: 'varying float y; void main() { gl_FragColor = vec4( y, - y, 0.0, 1.0 ); }',
  });
  private readonly near: THREE.DataTexture;
  private readonly nw: number;
  private readonly nh: number;
  private readonly list: THREE.Object3D[] = [];
  private readonly scene = new THREE.Scene();
  dirty = true;

  constructor(
    private readonly gl: THREE.WebGLRenderer,
    private readonly man: Manifest,
    lite: boolean,
  ) {
    const b = man.bounds;
    const w = b.x1 - b.x0;
    const h = b.z1 - b.z0;
    const px = lite ? 110 : 200;
    this.rt = new THREE.WebGLRenderTarget(Math.round(w * px), Math.round(h * px), { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false });
    this.cam = new THREE.OrthographicCamera(w / 2, -w / 2, h / 2, -h / 2, 0.1, 20);
    this.cam.position.set((b.x0 + b.x1) / 2, 10, (b.z0 + b.z1) / 2);
    this.cam.up.set(0, 0, 1); // 让图的纵向和 z 同向
    this.cam.lookAt(this.cam.position.x, 0, this.cam.position.z);
    this.cam.updateMatrixWorld();
    this.nw = Math.ceil(w / 0.1);
    this.nh = Math.ceil(h / 0.1);
    this.near = new THREE.DataTexture(new Uint8Array(this.nw * this.nh), this.nw, this.nh, THREE.RedFormat);
    this.near.unpackAlignment = 1;
    this.uniforms = { uColumn: { value: this.rt.texture }, uNear: { value: this.near }, uField: { value: new THREE.Vector4(b.x0, b.z0, 1 / w, 1 / h) } };
  }

  add(o: THREE.Object3D) {
    this.list.push(o);
  }

  update() {
    if (!this.dirty) return;
    this.dirty = false;
    const b = this.man.bounds;
    const d = this.near.image.data as Uint8Array;
    d.fill(0);
    const box = new THREE.Box3();
    for (const o of this.list) {
      box.setFromObject(o);
      const i0 = Math.max(0, Math.floor((box.min.x - 0.4 - b.x0) / 0.1));
      const i1 = Math.min(this.nw - 1, Math.ceil((box.max.x + 0.4 - b.x0) / 0.1));
      const j0 = Math.max(0, Math.floor((box.min.z - 0.4 - b.z0) / 0.1));
      const j1 = Math.min(this.nh - 1, Math.ceil((box.max.z + 0.4 - b.z0) / 0.1));
      for (let j = j0; j <= j1; j++) d.fill(255, j * this.nw + i0, j * this.nw + i1 + 1);
    }
    this.near.needsUpdate = true;
    const keep = this.gl.getRenderTarget();
    const c = this.gl.getClearColor(new THREE.Color());
    const a = this.gl.getClearAlpha();
    this.gl.setRenderTarget(this.rt);
    this.gl.setClearColor(new THREE.Color(99, 99, 99), 1);
    this.gl.clear();
    const auto = this.gl.autoClear;
    this.gl.autoClear = false;
    this.scene.overrideMaterial = this.mat;
    // 借用原来的物件画一遍，不改动它们在场景里的归属
    const was = this.list.map((o) => o.parent);
    this.scene.children = this.list;
    this.scene.matrixWorldAutoUpdate = false;
    for (const o of this.list) o.updateWorldMatrix(true, true);
    this.gl.render(this.scene, this.cam);
    this.scene.children = [];
    this.list.forEach((o, i) => (o.parent = was[i]));
    this.gl.autoClear = auto;
    this.gl.setClearColor(c, a);
    this.gl.setRenderTarget(keep);
  }
}
