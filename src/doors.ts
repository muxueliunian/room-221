import * as THREE from 'three';
import type { World } from './world';

interface Door { leaf: THREE.Object3D; x: number; z: number; near: number; open: number; now: number }

/** 走近阳台门、厕所门时自动打开，离开后关上。以后做点击开门时，改 target 即可。 */
export class Doors {
  private readonly list: Door[] = [];
  private readonly still = matchMedia('(prefers-reduced-motion: reduce)');

  constructor(world: World) {
    for (const d of world.manifest.doors) {
      const leaf = world.objects.get(d.node);
      if (leaf) this.list.push({ leaf, x: d.x, z: d.z, near: d.near, open: THREE.MathUtils.degToRad(Number(leaf.userData.open_deg ?? 90)), now: 0 });
    }
  }

  update(dt: number, p: THREE.Vector3, active: boolean) {
    for (const d of this.list) {
      const target = active && Math.hypot(p.x - d.x, p.z - d.z) < d.near + (d.now > 0.5 ? 0.25 : 0) ? 1 : 0;
      d.now = this.still.matches ? target : THREE.MathUtils.damp(d.now, target, 5, dt);
      d.leaf.rotation.y = d.open * d.now;
    }
  }
}
