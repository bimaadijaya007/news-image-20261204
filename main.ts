// Entry point for the make.fun competition "news-image-20261204"
// (Sum up 4 December's world news in one image).
//
// The entry is a single finished front-page image, entry.png, which
// sits next to this file in the repository.  The composition itself
// was produced by build/compose.py from the illustrations in assets/;
// this program's job is only to deliver the image to the output
// directory the harness points at, and to sanity-check the bytes it
// delivers so a truncated or wrong file can never be submitted.
//
// Runtime contract (from the competition kit):
//   - Node 22, standard library only, no network access.
//   - The program writes exactly one file: <output>/entry.png
//   - The output directory comes from MAKEFUN_OUTPUT_DIR when set,
//     and defaults to /output.
//   - Running the program twice yields byte-identical output, which
//     holds trivially here because the source image never changes.

import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const SIZE_CAP = 1_048_576; // 1 MiB, the competition's hard limit

function sourceImagePath(): string {
  const here = dirname(fileURLToPath(import.meta.url));
  return join(here, "entry.png");
}

function outputDirectory(): string {
  const fromEnv = process.env.MAKEFUN_OUTPUT_DIR;
  return fromEnv && fromEnv.length > 0 ? fromEnv : "/output";
}

function looksLikeImage(bytes: Buffer): boolean {
  // PNG files start with 89 50 4E 47, JPEG files with FF D8 FF.
  if (bytes.length >= 4) {
    const png = bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47;
    const jpeg = bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff;
    return png || jpeg;
  }
  return false;
}

function main(): void {
  const src = sourceImagePath();
  const outDir = outputDirectory();
  const dest = join(outDir, "entry.png");

  mkdirSync(outDir, { recursive: true });
  copyFileSync(src, dest);

  const delivered = readFileSync(dest);
  if (!looksLikeImage(delivered)) {
    throw new Error("delivered entry.png is neither PNG nor JPEG data");
  }
  if (delivered.length > SIZE_CAP) {
    throw new Error(`delivered entry.png is ${delivered.length} bytes, over the 1 MiB cap`);
  }
  console.log(`entry.png delivered to ${dest} (${delivered.length} bytes)`);
}

main();
