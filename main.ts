import { copyFileSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

// Offline entry: the judged artifact is the exact PNG committed alongside this file.
const image = new URL('./entry.png', import.meta.url);
const header = readFileSync(image);
const signature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
if (!header.subarray(0, 8).equals(signature)) throw new Error('Expected PNG');
if (statSync(image).size > 1048576 || header.readUInt32BE(16) > 1024 || header.readUInt32BE(20) > 1024) {
  throw new Error('Image exceeds bounty limits');
}
copyFileSync(image, join(process.env.MAKEFUN_OUTPUT_DIR ?? '/output', 'entry.png'));
