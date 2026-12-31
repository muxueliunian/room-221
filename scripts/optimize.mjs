// 压缩 Blender 导出的 GLB：合并顶点、按毫米级误差减面、量化、meshopt 压缩。
// 用法：node scripts/optimize.mjs <raw.glb> <输出目录> [允许误差(毫米)]
import { readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, simplifyPrimitive, weld } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const [raw = 'modeling/.work/room_raw.glb', out = 'public/models', mm = '0.6'] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(raw);
const root = doc.getRoot();
const tris = () => root.listMeshes().flatMap((m) => m.listPrimitives()).reduce((n, p) => n + p.getIndices().getCount() / 3, 0);

await doc.transform(dedup(), weld());
const before = tris();
for (const mesh of root.listMeshes()) {
  for (const prim of mesh.listPrimitives()) {
    if (prim.getIndices().getCount() < 900) continue;
    const pos = prim.getAttribute('POSITION');
    const lo = pos.getMin([]);
    const size = Math.max(...pos.getMax([]).map((v, i) => v - lo[i]));
    simplifyPrimitive(prim, { simplifier: MeshoptSimplifier, ratio: 0.2, error: Number(mm) / 1000 / size, lockBorder: false });
  }
}
const after = tris();

// 量化会改写网格节点的变换。把网格挪到子节点，父节点只保留名字和转轴，以后做动画才不会错位。
for (const node of root.listNodes()) {
  const mesh = node.getMesh();
  if (!mesh) continue;
  node.setMesh(null);
  node.addChild(doc.createNode(`${node.getName()}__mesh`).setMesh(mesh));
}
await doc.transform(
  prune({ keepAttributes: true, keepExtras: true }),
  meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 8, quantizeTexcoord: 14 }),
);
const file = join(out, 'room.glb');
await io.write(file, doc);

const manPath = join(out, 'manifest.json');
const man = JSON.parse(readFileSync(manPath, 'utf8'));
man.modelBytes = statSync(file).size;
man.triangles = after;
writeFileSync(manPath, JSON.stringify(man, null, 1) + '\n');
console.log(`三角面 ${Math.round(before)} -> ${Math.round(after)}，room.glb ${(man.modelBytes / 1048576).toFixed(2)} MB`);
