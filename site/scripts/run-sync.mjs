import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const syncScript = path.resolve(__dirname, '../../tools/sync_site.py');

const candidates = process.platform === 'win32' ? ['python', 'py', 'python3'] : ['python3', 'python'];
let executed = false;

for (const cmd of candidates) {
  const res = spawnSync(cmd, [syncScript], { stdio: 'inherit', env: process.env });
  if (!res.error) {
    executed = true;
    process.exit(res.status ?? 0);
  }
}

if (!executed) {
  console.error('未能找到可用的 Python 解释器来运行 tools/sync_site.py');
  process.exit(1);
}
