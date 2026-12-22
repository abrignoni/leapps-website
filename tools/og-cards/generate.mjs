// Generates 1200x630 Open Graph social cards for the LEAPPs blog.
// Reads blog/posts/index.json and writes blog/og/<slug>.png (+ default.png).
// Also writes each featured drawing as blog/art/<slug>.png, because email clients
// do not show SVG and the blog mailer uses the drawing as its picture.
// Run: node generate.mjs   (CI runs this on push; see .github/workflows/generate-blog.yml)

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import satori from 'satori';
import { Resvg } from '@resvg/resvg-js';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '..', '..');
const fontsDir = path.join(here, 'fonts');
const indexPath = path.join(repo, 'blog', 'posts', 'index.json');
const outDir = path.join(repo, 'blog', 'og');
const storiesDir = path.join(repo, 'tools', 'field-art', 'stories');
const artDir = path.join(repo, 'blog', 'art');

// Field guide palette and type, taken from css/field.css (light theme).
const PAPER = '#faf9f4';
const INK = '#152633';
const MUTED = '#52616a';
const CORAL = '#c23a20';
const STROKE = '#c6cac7';

// tool tag -> label shown in the coral kicker. The first tool tag in a post wins.
const TOOLS = {
  ileapp: 'iLEAPP',
  aleapp: 'ALEAPP',
  rleapp: 'RLEAPP',
  vleapp: 'VLEAPP',
  dleapp: 'DLEAPP',
  gleapp: 'GLEAPP',
  batch: 'Batch LEAPP',
  lava: 'LAVA',
  kdl: 'KDL',
  appwalk: 'AppWalk',
};

// woff copies of the site's own fonts (fonts/*.woff2), since satori cannot read woff2.
const fonts = [
  { name: 'DM Sans', data: fs.readFileSync(path.join(fontsDir, 'DMSans-ExtraBold.woff')), weight: 800, style: 'normal' },
  { name: 'Newsreader', data: fs.readFileSync(path.join(fontsDir, 'Newsreader-Regular.woff')), weight: 400, style: 'normal' },
  { name: 'Newsreader', data: fs.readFileSync(path.join(fontsDir, 'Newsreader-Italic.woff')), weight: 400, style: 'italic' },
  { name: 'IBM Plex Mono', data: fs.readFileSync(path.join(fontsDir, 'IBMPlexMono-Regular.woff')), weight: 400, style: 'normal' },
];

const mark = 'data:image/png;base64,' + fs.readFileSync(path.join(repo, 'img', 'field-guide', 'mark.png')).toString('base64');

// faint grid of small crosses, like the drawings on the site
function crossGrid() {
  let d = '';
  for (let x = 60; x < 1200; x += 60) for (let y = 60; y < 630; y += 60) d += `M${x - 4} ${y}h8M${x} ${y - 4}v8`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630"><path d="${d}" stroke="${STROKE}" stroke-width="1.3" opacity=".75"/></svg>`;
  return 'data:image/svg+xml;base64,' + Buffer.from(svg).toString('base64');
}
const GRID = crossGrid();

function fmtDate(iso) {
  const d = new Date(iso + 'T00:00:00Z');
  if (isNaN(d)) return '';
  return d.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' });
}

function toolFor(tags) {
  for (const tag of (Array.isArray(tags) ? tags : [])) {
    const label = TOOLS[String(tag).toLowerCase()];
    if (label) return label;
  }
  return null;
}

function titleSize(n) {
  if (n <= 26) return 104;
  if (n <= 42) return 90;
  if (n <= 60) return 76;
  return 64;
}

// minimal element helper
const el = (type, style, children, props = {}) => ({ type, props: { style, children, ...props } });

// title: a string, or an array of line elements; sizeText sets the size for arrays
function card({ kicker, title, sizeText, footerLeft }) {
  const size = titleSize((sizeText || title).length);

  const top = el('div', { display: 'flex', alignItems: 'center', justifyContent: 'space-between' }, [
    el('div', { display: 'flex', alignItems: 'center' }, [
      el('img', { width: 51, height: 51, marginRight: 10 }, null, { src: mark, width: 51, height: 51 }),
      el('div', { fontFamily: 'DM Sans', fontWeight: 800, fontSize: 40, color: INK, letterSpacing: -1.9 }, 'LEAPPs'),
    ]),
    el('div', { fontFamily: 'IBM Plex Mono', fontSize: 24, color: CORAL, letterSpacing: 2.5 }, kicker),
  ]);

  const titleEl = el('div', {
    display: 'flex', flexWrap: 'wrap', maxWidth: 1030,
    fontFamily: 'Newsreader', fontWeight: 400, fontSize: size, color: INK,
    lineHeight: 1.04, letterSpacing: -0.035 * size,
  }, title);

  const footer = el('div', { display: 'flex', flexDirection: 'column' }, [
    el('div', { width: '100%', height: 2, backgroundColor: INK, marginBottom: 20 }, null),
    el('div', { display: 'flex', flexDirection: 'row', justifyContent: 'space-between', fontFamily: 'IBM Plex Mono', fontSize: 23 }, [
      el('div', { color: MUTED }, footerLeft),
      el('div', { color: CORAL }, 'leapps.org'),
    ]),
  ]);

  return el('div', {
    display: 'flex', width: 1200, height: 630, padding: '62px 84px 56px',
    backgroundColor: PAPER, backgroundImage: `url(${GRID})`,
  }, [
    el('div', { display: 'flex', flexDirection: 'column', justifyContent: 'space-between', width: '100%' }, [top, titleEl, footer]),
  ]);
}

async function render(vdom, outPath) {
  const svg = await satori(vdom, { width: 1200, height: 630, fonts });
  const png = new Resvg(svg, { fitTo: { mode: 'width', value: 1200 } }).render().asPng();
  fs.writeFileSync(outPath, png);
}

// The drawing on paper, 1200 wide. Its labels use IBM Plex Mono only, as a ttf
// because resvg cannot read woff. No system fonts, so every machine draws the same.
function renderArt(svgPath, outPath) {
  const png = new Resvg(fs.readFileSync(svgPath, 'utf8'), {
    background: PAPER,
    fitTo: { mode: 'width', value: 1200 },
    font: {
      fontFiles: [path.join(fontsDir, 'IBMPlexMono-Regular.ttf')],
      loadSystemFonts: false,
      defaultFontFamily: 'IBM Plex Mono',
      monospaceFamily: 'IBM Plex Mono',
    },
  }).render().asPng();
  fs.writeFileSync(outPath, png);
}

async function main() {
  fs.mkdirSync(outDir, { recursive: true });
  const posts = JSON.parse(fs.readFileSync(indexPath, 'utf8'));

  let made = 0;
  for (const p of posts) {
    const tool = toolFor(p.tags);
    await render(card({
      kicker: tool ? `BLOG · ${tool}` : 'BLOG',
      title: p.title,
      footerLeft: `${p.author || 'LEAPPs'}${p.date ? ' · ' + fmtDate(p.date) : ''}`,
    }), path.join(outDir, `${p.slug}.png`));
    made++;
    console.log(`  card: ${p.slug}.png${tool ? '  (' + tool + ')' : ''}`);
  }

  // site-wide card: the OG image for non-blog pages, and the blog fallback.
  // The title is the homepage headline.
  await render(card({
    kicker: 'DIGITAL FORENSICS TOOLS',
    title: [
      el('div', { display: 'flex', width: '100%' }, 'Free tools for'),
      el('div', { display: 'flex', fontStyle: 'italic' }, 'digital forensics.'),
    ],
    sizeText: 'Free tools for digital forensics.',
    footerLeft: 'LEAPPs · Launcher · Probes · LAVA',
  }), path.join(outDir, 'default.png'));
  console.log('  card: default.png');

  fs.mkdirSync(artDir, { recursive: true });
  const drawings = fs.readdirSync(storiesDir).filter(f => f.endsWith('.svg')).sort();
  for (const f of drawings) {
    renderArt(path.join(storiesDir, f), path.join(artDir, f.replace(/\.svg$/, '.png')));
    console.log(`  drawing: ${f.replace(/\.svg$/, '.png')}`);
  }

  console.log(`\nGenerated ${made} post cards + default, ${drawings.length} drawings.`);
}

main().catch(e => { console.error(e); process.exit(1); });
