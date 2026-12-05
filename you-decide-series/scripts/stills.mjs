// Render preview stills at given times: node scripts/stills.mjs <composition> <outdir> t1 t2 ... (seconds)
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';
const [comp, outDir, ...times] = process.argv.slice(2);
fs.mkdirSync(outDir, {recursive: true});
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const browserExecutable = fs.existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined;
const composition = await selectComposition({serveUrl, id: comp, inputProps: {}, browserExecutable});
for (const t of times) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(Number(t) * 30));
  await renderStill({serveUrl, composition, frame, output: path.join(outDir, `${comp}_${String(frame).padStart(4, '0')}.png`), scale: 0.4, browserExecutable});
}
console.log('done', times.length);
