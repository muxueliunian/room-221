// 压缩 Blender 导出的 GLB：合并顶点、按毫米级误差减面、量化、meshopt 压缩，再 gzip，存成 room.bin（手机用 room_lite.bin）。
// 然后检查一遍，全部合格才整体替换 public/models/；中途出错时原来的文件原样保留。
// 用法：node scripts/optimize.mjs [--work modeling/.work] [--out public/models] [--mm 0.4]
import { cpSync, existsSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync, gzipSync } from 'node:zlib';
import { Logger, NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, simplifyPrimitive, weld } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const opt = (name, def) => (process.argv.includes(`--${name}`) ? process.argv[process.argv.indexOf(`--${name}`) + 1] : def);
const work = opt('work', 'modeling/.work');
const out = opt('out', 'public/models');
const mm = Number(opt('mm', '0.4')); // 电脑版允许的减面误差，毫米
const mmLite = Number(opt('mm-lite', '1.8')); // 手机版
const raw = join(work, 'room_raw.glb');
const web = join(work, 'web');
const stop = (msg) => {
  console.error(`停止：${msg}\n${out} 没有改动。`);
  process.exit(1);
};
for (const f of [raw, join(web, 'manifest.json'), join(web, 'probes.bin'), ...['room', 'small', 'wet', 'move'].map((n) => join(web, `age_${n}.webp`))]) {
  if (!existsSync(f) || statSync(f).size < 1000) stop(`缺少 ${f}，请先完整运行一次 modeling/build.py`);
}
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
/** 这几样电脑版不减面：透明件的折射、椅子的细圆边全靠形体，减了就有棱角和缺口；手机版只轻轻减 */
const KEEP = new Set(['pet_clear', 'water', 'water_top', 'film_clear', 'water_bottle', 'cap_blue', 'chair_blue']);
/** 读原始模型，按误差减面、压缩，写成 file，返回前后面数 */
async function pack(mm, file, lite) {
  const doc = await io.read(raw);
  doc.setLogger(new Logger(Logger.Verbosity.ERROR));
  const root = doc.getRoot();
  const tris = () => root.listMeshes().flatMap((m) => m.listPrimitives()).reduce((n, p) => n + p.getIndices().getCount() / 3, 0);

  // 材质不合并：底色在网页里才贴上，不同的材质在这里可能长得一样
  await doc.transform(dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.MESH, PropertyType.TEXTURE] }), weld());
  const before = tris();
  for (const mesh of root.listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      if (prim.getIndices().getCount() < 900) continue;
      const keep = KEEP.has(prim.getMaterial()?.getName());
      if (keep && !lite) continue;
      const pos = prim.getAttribute('POSITION');
      const lo = pos.getMin([]);
      const size = Math.max(...pos.getMax([]).map((v, i) => v - lo[i]));
      simplifyPrimitive(prim, { simplifier: MeshoptSimplifier, ratio: 0.12, error: (keep ? mm / 3 : mm) / 1000 / size, lockBorder: false });
    }
  }
  const after = tris();

  // 贴图坐标是小数米，去掉用不到的尾数，压缩后小很多
  for (const mesh of root.listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      const uv = prim.getAttribute('TEXCOORD_0');
      if (uv) uv.setArray(Float32Array.from(uv.getArray(), (v) => Math.round(v * 2048) / 2048));
    }
  }

  // 量化会改写网格节点的变换。把网格挪到子节点，父节点只保留名字和转轴，以后做动画才不会错位。
  for (const node of root.listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    node.setMesh(null);
    node.addChild(doc.createNode(`${node.getName()}__mesh`).setMesh(mesh));
  }
  await doc.transform(
    prune({ keepAttributes: true, keepExtras: true }),
    meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 13, quantizeNormal: 8, quantizeTexcoord: 16 }),
  );
  writeFileSync(file, gzipSync(await io.writeBinary(doc), { level: 9 }));
  return [before, after];
}
const file = join(web, 'room.bin');
const lite = join(web, 'room_lite.bin');
const [before, after] = await pack(mm, file, false);
const [, afterLite] = await pack(mmLite, lite, true);

const manPath = join(web, 'manifest.json');
const man = JSON.parse(readFileSync(manPath, 'utf8'));
man.modelBytes = statSync(file).size;
man.modelBytesLite = statSync(lite).size;
man.triangles = Math.round(after);
writeFileSync(manPath, JSON.stringify(man) + '\n');

// 检查：每层光照、表面贴图齐全，门、灯、开关、能动的东西名字对得上，模型能重新读出来
const has = (f) => (existsSync(join(web, f)) && statSync(join(web, f)).size > 60) || stop(`缺少 ${f}，或者是空文件`);
for (const [l, atlases] of Object.entries(man.layers)) {
  for (const a of Object.keys(atlases)) {
    has(`light_${a}_${l}.webp`);
    has(`tint_${a}_${l}.webp`);
  }
}
for (const l of ['sky', 'sun', 'tube1', 'tube2', 'passage', 'bath', 'screens']) if (!man.layers[l]) stop(`缺少灯光层 ${l}`);
for (const [n, q] of Object.entries(man.sets)) {
  for (const t of ['', '_s']) {
    has(`detail/${n}${t}.webp`);
    if (q.color) has(`detail/${n}_c${t}.webp`);
  }
}
if (man.lightSize > 2048) for (const a of ['room', 'small', 'wet']) has(`age_${a}_2k.webp`);
const { MeshoptDecoder } = await import('meshoptimizer');
await MeshoptDecoder.ready;
const back = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).readBinary(gunzipSync(readFileSync(file)));
const names = new Set(back.getRoot().listNodes().map((n) => n.getName()));
const needed = [...man.doors.map((d) => d.node), ...man.bodies.flatMap((d) => [d.node, ...d.weld]), ...Object.keys(man.cloths), 'Rocker_Room', 'Rocker_Passage', 'Rocker_Bath', 'Knob_1', 'Knob_2', 'Fan_1_Blades', 'Fan_2_Blades'];
for (const n of needed) if (!names.has(n)) stop(`模型里没有 ${n}`);

// 整体替换：先写到旁边，再改名
const next = `${out}.new`;
const old = `${out}.old`;
rmSync(next, { recursive: true, force: true });
rmSync(old, { recursive: true, force: true });
cpSync(web, next, { recursive: true });
if (existsSync(out)) renameSync(out, old);
renameSync(next, out);
rmSync(old, { recursive: true, force: true });
const mb = (n) => `${(n / 1048576).toFixed(1)} MB`;
console.log(`三角面 ${Math.round(before)}；电脑版 ${Math.round(after)}，${mb(man.modelBytes)}；手机版 ${Math.round(afterLite)}，${mb(man.modelBytesLite)}。已更新 ${out}`);
