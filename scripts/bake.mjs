// 一条命令做完：搭建并烘焙 -> 压缩 -> 检查能不能走通。任何一步出错就停下，public/models/ 保持原样。
// 用法：npm run bake -- [--size 4096] [--samples 128]，参数原样交给 modeling/build.py
// 中途断了（关机、报错、按了 Ctrl+C），用同样的参数再运行一次就会接着烘
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';

const python = ['modeling/.venv/Scripts/python.exe', 'modeling/.venv/bin/python'].find((p) => existsSync(p));
if (!python) {
  console.error('没有找到 modeling/.venv，请先按 README 建好 Python 环境。');
  process.exit(1);
}
const run = (title, cmd, args) => {
  console.log(`\n== ${title}`);
  const r = spawnSync(cmd, args, { stdio: 'inherit', env: { ...process.env, PYTHONUTF8: '1' } });
  if (r.status !== 0) {
    console.error(`\n“${title}”没有成功，已停止。${title === '搭建和烘焙' ? '再运行一次同样的命令，会从没做完的那一步接着烘。' : ''}`);
    process.exit(1);
  }
};
const t = Date.now();
run('搭建和烘焙', resolve(python), ['modeling/build.py', ...process.argv.slice(2)]);
run('压缩和检查文件', process.execPath, ['scripts/optimize.mjs']);
run('检查能不能走到每个房间', process.execPath, ['scripts/check-walk.mjs']);
console.log(`\n全部完成，用了 ${Math.round((Date.now() - t) / 60000)} 分钟。npm run dev 可以先看效果。`);
