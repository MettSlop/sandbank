import { execSync } from 'child_process'; import fs from 'fs'; import { save } from './kit.mjs';
for (const f of ['a', 'b', 'c', 'd']) if (fs.existsSync(new URL(f + '.mjs', import.meta.url))) await import('./' + f + '.mjs');
const only = process.argv.slice(2); save(only.length ? only : null);
