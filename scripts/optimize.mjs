// 压缩 Blender 导出的 GLB：去重、量化。用法：node scripts/optimize.mjs <raw.glb> <输出目录>
import { readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, quantize, weld } from '@gltf-transform/functions';

const [raw = 'modeling/.work/room_raw.glb', out = 'public/models'] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(raw);

// 量化会改写网格节点的变换。把网格挪到子节点，父节点只保留名字和转轴，以后做动画才不会错位。
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  if (!mesh) continue;
  node.setMesh(null);
  node.addChild(doc.createNode(`${node.getName()}__mesh`).setMesh(mesh));
}

await doc.transform(
  dedup(),
  weld(),
  prune({ keepAttributes: true, keepExtras: true }),
  quantize({ quantizePosition: 14, quantizeNormal: 8, quantizeTexcoord: 16 }),
);
const file = join(out, 'room.glb');
await io.write(file, doc);

const manPath = join(out, 'manifest.json');
const man = JSON.parse(readFileSync(manPath, 'utf8'));
man.modelBytes = statSync(file).size;
writeFileSync(manPath, JSON.stringify(man, null, 1) + '\n');
console.log(`room.glb ${(man.modelBytes / 1048576).toFixed(2)} MB`);
