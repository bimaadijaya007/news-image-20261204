// Entry program for make.fun's "Sum up 4 December's world news in one image"
// (news-image-20261204). Node 22, standard library only, no network.
//
// The picture lives beside this file as entry.png (a PNG here, 1024x1024,
// 1,012,339 bytes — under the 1 MiB gate; the gate tells PNG from JPEG by
// magic bytes and accepts either under this name). This program copies it,
// byte for byte, to the output directory: /output in the grader, or
// $MAKEFUN_OUTPUT_DIR when set locally:
//
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
//
// After copying it re-reads the picture's header and prints one line per gate
// limit the picture breaks (1 MiB, 1024x1024), so a local run warns before a
// submission does. Two runs write identical bytes because the source file
// never changes.

import { copyFileSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const MAX_BYTES = 1_048_576;
const MAX_SIDE = 1024;

const source = new URL('./entry.png', import.meta.url);
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
mkdirSync(outDir, { recursive: true });
copyFileSync(source, join(outDir, 'entry.png'));

const buf = readFileSync(source);
const problems: string[] = [];
if (buf.length > MAX_BYTES) {
  problems.push(`entry.png is ${buf.length} bytes, over the ${MAX_BYTES}-byte cap`);
}
const dims = readDims(buf);
if (dims === null) {
  problems.push('entry.png starts with neither the PNG nor the JPEG magic bytes');
} else if (dims.width > MAX_SIDE || dims.height > MAX_SIDE) {
  problems.push(`entry.png is ${dims.width}x${dims.height}, over the ${MAX_SIDE}x${MAX_SIDE} cap`);
}
for (const p of problems) console.error(`gate: ${p}`);
if (problems.length === 0) {
  console.error(`gate: entry.png ok (${buf.length} bytes, ${dims?.width}x${dims?.height})`);
}

// Width and height from the header bytes: PNG stores them big-endian in the
// IHDR chunk right after the 8-byte signature; a JPEG needs its segments
// walked to the first start-of-frame marker.
function readDims(b: Buffer): { width: number; height: number } | null {
  const PNG_MAGIC = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (b.length >= 24 && PNG_MAGIC.every((v, i) => b[i] === v)) {
    return { width: b.readUInt32BE(16), height: b.readUInt32BE(20) };
  }
  if (b.length < 4 || b[0] !== 0xff || b[1] !== 0xd8) return null;
  let at = 2;
  while (at + 4 <= b.length) {
    if (b[at] !== 0xff) return null;
    const marker = b[at + 1]!;
    const len = b.readUInt16BE(at + 2);
    const isFrame = marker >= 0xc0 && marker <= 0xcf && marker !== 0xc4 && marker !== 0xc8 && marker !== 0xcc;
    if (isFrame) {
      if (at + 9 > b.length) return null;
      return { height: b.readUInt16BE(at + 5), width: b.readUInt16BE(at + 7) };
    }
    if (len < 2) return null;
    at += 2 + len;
  }
  return null;
}
