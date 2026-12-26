#!/usr/bin/env node
/**
 * Render 3D studio mannequin form clips.
 *
 *   node scripts/form-studio/render.mjs
 *   node scripts/form-studio/render.mjs --only kettlebell-swing
 *   node scripts/form-studio/render.mjs --sheets /tmp/form-sheets
 *   node scripts/form-studio/render.mjs --stills /tmp/hero --only wall-sit
 */
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdir, readFile, writeFile, rm } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');
const OUT = path.join(ROOT, 'public/form-demos');
const FPS = 30;
const FRAMES = 96; // 3.2 s
const WGER_KEEP = new Set([
  'goblet-squat.webm',
  'flat-dumbbell-bench-press.webm',
  'incline-press.webm',
  'dumbbell-curl.webm',
  'hip-thrust.webm',
]);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.png': 'image/png',
  '.wasm': 'application/wasm',
};

function parseArgs(argv) {
  const only = [];
  let sheets = null;
  let stills = null;
  let stillsOnly = false;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--only') only.push(argv[++i]);
    else if (a === '--sheets') sheets = argv[++i];
    else if (a === '--stills') stills = argv[++i];
    else if (a === '--stills-only') stillsOnly = true;
    else if (a === '--help') {
      console.log('Usage: node scripts/form-studio/render.mjs [--only slug] [--sheets dir] [--stills dir]');
      process.exit(0);
    }
  }
  return { only, sheets, stills, stillsOnly };
}

function startServer() {
  const server = createServer(async (req, res) => {
    const url = decodeURIComponent((req.url || '/').split('?')[0]);
    const rel = url === '/' ? '/studio.html' : url;
    const file = path.normalize(path.join(HERE, rel));
    if (!file.startsWith(HERE)) {
      res.writeHead(403);
      res.end();
      return;
    }
    try {
      const data = await readFile(file);
      res.writeHead(200, { 'content-type': MIME[path.extname(file)] || 'application/octet-stream' });
      res.end(data);
    } catch {
      res.writeHead(404);
      res.end('not found');
    }
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve(server));
  });
}

function run(cmd, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(cmd, args, { stdio: 'inherit' });
    child.on('exit', (code) => (code === 0 ? resolve() : reject(new Error(`${cmd} exited ${code}`))));
  });
}

async function encode(folder, dest) {
  await run('ffmpeg', [
    '-y', '-framerate', String(FPS), '-i', path.join(folder, 'f_%03d.png'),
    '-an', '-map_metadata', '-1',
    '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuv420p',
    '-crf', '34', '-b:v', '0', '-row-mt', '1', '-cpu-used', '4', '-deadline', 'good',
    dest,
  ]);
}

async function writePng(dataUrl, dest) {
  const b64 = dataUrl.split(',')[1];
  await writeFile(dest, Buffer.from(b64, 'base64'));
}

async function renderClip(page, slug, dest, stillDir) {
  const tmp = path.join('/tmp', `form-studio-${slug}-${Date.now()}`);
  await mkdir(tmp, { recursive: true });
  const keys = await page.evaluate((s) => window.studio.keys[s], slug);
  for (let i = 0; i < FRAMES; i++) {
    const t = i / FRAMES;
    await page.evaluate(({ slug, t }) => window.studio.render(slug, t), { slug, t });
    const dataUrl = await page.evaluate(() => window.studio.capture());
    await writePng(dataUrl, path.join(tmp, `f_${String(i).padStart(3, '0')}.png`));
  }
  if (dest) await encode(tmp, dest);
  if (stillDir) {
    await mkdir(stillDir, { recursive: true });
    const picks = (keys || [0, 0.25, 0.5, 0.75]).map((k) => Math.min(FRAMES - 1, Math.round(k * FRAMES) % FRAMES));
    for (let n = 0; n < picks.length; n++) {
      const src = path.join(tmp, `f_${String(picks[n]).padStart(3, '0')}.png`);
      await writeFile(path.join(stillDir, `${slug}-${n + 1}.png`), await readFile(src));
    }
  }
  await rm(tmp, { recursive: true, force: true });
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const server = await startServer();
  const { port } = server.address();
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || '/usr/local/bin/google-chrome',
    args: [
      '--no-sandbox',
      '--disable-gpu-sandbox',
      '--use-gl=angle',
      '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--ignore-gpu-blocklist',
    ],
  });
  const page = await browser.newPage({ viewport: { width: 720, height: 405 }, deviceScaleFactor: 1 });
  page.on('pageerror', (err) => console.error('pageerror', err));
  page.on('console', (msg) => {
    if (msg.type() === 'error') console.error('console', msg.text());
  });
  await page.goto(`http://127.0.0.1:${port}/studio.html`, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => window.studioReady === true, { timeout: 20000 });

  const slugs = await page.evaluate(() => window.studio.slugs);
  const wanted = args.only.length ? slugs.filter((s) => args.only.includes(s)) : slugs;
  if (args.only.length && wanted.length !== args.only.length) {
    const missing = args.only.filter((s) => !slugs.includes(s));
    throw new Error(`unknown slug(s): ${missing.join(', ')}`);
  }

  await mkdir(OUT, { recursive: true });
  for (const slug of wanted) {
    const dest = path.join(OUT, `${slug}.webm`);
    if (WGER_KEEP.has(path.basename(dest))) throw new Error(`refusing to overwrite filmed clip ${dest}`);
    const stillDir = args.stills || args.sheets;
    if (args.stillsOnly) {
      await renderClip(page, slug, null, stillDir);
      console.log(`${slug.padEnd(48)} stills`);
    } else {
      await renderClip(page, slug, dest, stillDir);
      console.log(`${path.basename(dest).padEnd(48)} rendered`);
    }
  }

  await browser.close();
  server.close();

  if (args.sheets && !args.only.length) {
    await writeContactSheets(args.sheets, slugs);
  }
}

async function writeContactSheets(sheetDir, slugs) {
  const py = `
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
sheet_dir = Path(${JSON.stringify(sheetDir)})
slugs = ${JSON.stringify(slugs)}
W, H, label_h = 720, 405, 28
groups = [slugs[0:10], slugs[10:20], slugs[20:]]
font = ImageFont.load_default()
for path in (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
):
    try:
        font = ImageFont.truetype(path, 18)
        break
    except OSError:
        pass
for n, group in enumerate(groups, 1):
    sheet = Image.new("RGB", (W * 4, (H + label_h) * len(group)), (13, 17, 23))
    draw = ImageDraw.Draw(sheet)
    for row, slug in enumerate(group):
        y = row * (H + label_h)
        draw.text((12, y + 6), slug, fill=(242, 244, 247), font=font)
        for i in range(4):
            src = sheet_dir / f"{slug}-{i+1}.png"
            if src.exists():
                sheet.paste(Image.open(src).convert("RGB"), (i * W, y + label_h))
    dest = sheet_dir / f"sheet-{n}.png"
    sheet.save(dest)
    print(dest)
`;
  await run('python3', ['-c', py]);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
