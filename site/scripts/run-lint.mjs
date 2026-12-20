import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const lintScript = path.resolve(__dirname, '../../tools/lint_blog.py');
const extraArgs = process.argv.slice(2);

const candidates = process.platform === 'win32' ? ['python', 'py', 'python3'] : ['python3', 'python'];
let executed = false;

for (const cmd of candidates) {
  const res = spawnSync(cmd, [lintScript, ...extraArgs], { stdio: 'inherit', env: process.env });
  if (!res.error) {
    executed = true;
    process.exit(res.status ?? 0);
  }
}

if (!executed) {
  console.error('未能找到可用的 Python 解释器来运行 tools/lint_blog.py');
  process.exit(1);
}
