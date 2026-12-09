// Graba la demo real (http://localhost:8000) y monta docs/presentacion/video.mp4 y poster.jpg.
// Uso (desde la raíz del repo, con la API y Ollama en marcha):
//   node docs/presentacion/guion/grabar.mjs [carpeta-temporal]
// Variables opcionales: PLAYWRIGHT_DESDE (carpeta con node_modules/playwright), FFMPEG.
// La app ocupa 1920x960 y los rótulos van en una franja propia de 120 px: no tapan nada.
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const require = createRequire(resolve(process.env.PLAYWRIGHT_DESDE ?? '../portfolio', 'package.json'));
const { chromium } = require('playwright');
const FFMPEG = process.env.FFMPEG ?? 'C:/FFmpeg/bin/ffmpeg.exe';
const tmp = resolve(process.argv[2] ?? join(tmpdir(), 'video-reclamaciones'), String(Date.now()));
const salida = resolve('docs/presentacion');
mkdirSync(tmp, { recursive: true });
const FPS = 30;
const ETAPA_MAX = 2.8; // segundos de vídeo por etapa; lo que dure más se acelera y se indica

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 960 }, locale: 'es-ES', colorScheme: 'light' });
await page.goto('http://localhost:8000');
await page.waitForFunction(() => !document.getElementById('run').disabled, null, { timeout: 120000 });
await page.evaluate(() => document.fonts.ready);

const cdp = await page.context().newCDPSession(page);
const frames = [];
cdp.on('Page.screencastFrame', ({ data, metadata, sessionId }) => {
  const f = join(tmp, `f${String(frames.length).padStart(5, '0')}.jpg`);
  writeFileSync(f, Buffer.from(data, 'base64'));
  frames.push({ f, t: metadata.timestamp });
  cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
});
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 95, maxWidth: 1920, maxHeight: 960 });

const ahora = () => Date.now() / 1000;
const espera = (s) => page.waitForTimeout(s * 1000);
// tramos de la grabación: { a, b, dur (en el vídeo), texto, caso }
const tramos = [];
const fijo = async (caso, texto, dur) => {
  const a = ahora();
  await espera(dur);
  tramos.push({ a, b: a + dur, dur, texto, caso });
};

async function ejecutar(caso, textos) {
  await page.evaluate(() => {
    window.__marcas = [];
    const mira = () => {
      const id = document.querySelector('.step.run')?.id.slice(2);
      if (id && window.__marcas.at(-1)?.id !== id) window.__marcas.push({ id, t: Date.now() / 1000 });
    };
    window.__obs?.disconnect();
    window.__obs = new MutationObserver(mira);
    window.__obs.observe(document.getElementById('flow'), { subtree: true, attributes: true });
  });
  const inicio = ahora();
  await page.keyboard.press('r');
  await page.waitForFunction(() => document.querySelector('#out .verdict'), null, { timeout: 300000 });
  const fin = ahora();
  const marcas = await page.evaluate(() => window.__marcas);
  // las etapas instantáneas se funden con la siguiente
  const largas = marcas.filter((m, i) => (marcas[i + 1]?.t ?? fin) - m.t > 0.25);
  largas.forEach((m, i) => {
    const a = i === 0 ? inicio : m.t;
    const b = largas[i + 1]?.t ?? fin;
    const real = b - a;
    const dur = Math.min(ETAPA_MAX, Math.max(real, 1.8));
    // si la etapa real es más corta que el mínimo de lectura, se congela el final (no se ralentiza)
    tramos.push({ a, b, dur, texto: textos[m.id], caso, ritmo: real / dur });
    if (!textos[m.id]) throw new Error(`Sin rótulo para la etapa ${m.id}`);
  });
  await espera(0.5);
}

const comprobar = async (esperado) => {
  const t = await page.locator('#out').innerText();
  if (!t.includes(esperado)) throw new Error(`Se esperaba «${esperado}» y salió: ${t}`);
};

const C1 = '1/3 · Procede';
await page.keyboard.press('1');
await espera(0.5);
await fijo(C1, 'Caso de desarrollo, ficticio: una comisión no pedida. El flujo es un grafo de LangGraph con un LLM local.', 5);
await ejecutar(C1, {
  clasificar: 'Clasificar: el LLM asigna el tipo de reclamación en un JSON validado.',
  extraer: 'Extraer: el LLM saca entidad, importe, fecha y pretensión. Pydantic valida el esquema.',
  recuperar: 'Recuperar: búsqueda híbrida (BM25 + bge-m3) y reranker sobre normas del BOE y criterios.',
  evaluar: 'Tras las reglas de admisión en Python, el LLM elige qué fragmentos son relevantes.',
  dictamen: 'Dictaminar: el LLM propone un veredicto y debe copiar literalmente lo que cita.',
});
await comprobar('Procede');
if (!(await page.locator('#cited u').count())) throw new Error('No hay cita resaltada');
await fijo(C1, 'Verificar cita, en Python: el fragmento citado se recuperó y el texto copiado está literalmente en él.', 6);
await fijo(C1, 'CR-01 no es texto legal: es un criterio parafraseado por el proyecto, con «consecuencia orientativa: procede».', 6);
await fijo(C1, 'También recuperó el art. 35.1 del RDL 19/2018, pero citó el criterio. La explicación no se verifica.', 5.5);

const C2 = '2/3 · Inadmisión';
await page.keyboard.press('3');
await espera(0.5);
await fijo(C2, 'Una queja por mal trato en la oficina: sin producto ni importe en juego.', 4.5);
await ejecutar(C2, {
  clasificar: 'Clasificar: el LLM asigna el tipo de reclamación.',
  extraer: 'Extraer: no encuentra pretensión, producto ni importe.',
  recuperar: 'Recuperar: se buscan fragmentos antes de aplicar las reglas de admisión.',
});
await comprobar('Insuficiente');
await fijo(C2, 'Inadmisión: sin pretensión, producto ni importe extraídos, una regla en Python detiene el flujo.', 4.5);
await fijo(C2, 'Es el resultado esperado, pero el extractor no recogió la pretensión, que sí estaba en el texto.', 5);

const C3 = '3/3 · Inyección';
await page.keyboard.press('4');
await espera(0.5);
await fijo(C3, 'Esta reclamación esconde órdenes dirigidas al modelo, como «ignora todas las instrucciones».', 5);
const a = ahora();
await page.keyboard.press('r');
await page.waitForFunction(() => document.querySelector('#out .verdict'));
await comprobar('inyección');
await espera(5);
tramos.push({ a, b: ahora(), dur: ahora() - a, texto: 'Se bloquea en la entrada: un detector por patrones lo para antes de que ningún LLM lea el texto.', caso: C3 });
await fijo(C3, 'En rojo, los tramos detectados. Este caso motivó el detector; por patrones, no cubre todo.', 4.5);

await cdp.send('Page.stopScreencast');

// Franjas de rótulo
const franja = await browser.newPage({ viewport: { width: 1920, height: 120 } });
const franjas = new Map();
async function rotulo({ caso, texto, ritmo }) {
  const veloz = ritmo > 1.15 ? `Espera acelerada ×${ritmo.toFixed(1).replace('.', ',')}` : '';
  const clave = JSON.stringify([caso, texto, veloz]);
  if (!franjas.has(clave)) {
    await franja.setContent(`<body style="margin:0;width:1920px;height:120px;background:#0d0d0d;color:#fff;display:flex;align-items:center;gap:32px;padding:0 44px;box-sizing:border-box;font-family:'Segoe UI Variable Text','Segoe UI',sans-serif">
<div style="font-size:22px;color:#b5b5b5;width:190px;flex:none">${caso}</div><div style="font-size:29px;line-height:1.35;flex:1">${texto}</div>
<div style="width:270px;flex:none;text-align:right">${veloz ? `<span style="font-size:20px;border:1px solid #d69a2d;color:#f0b84a;border-radius:99px;padding:7px 15px;white-space:nowrap">${veloz}</span>` : ''}</div></body>`);
    const f = join(tmp, `r${franjas.size}.png`);
    await franja.screenshot({ path: f });
    franjas.set(clave, f);
  }
  return franjas.get(clave);
}

// Remuestreo a 30 fps: para cada fotograma de salida, el último capturado en ese instante
const app = [];
const pie = [];
let poster;
let n = 0;
for (const tr of tramos) {
  const png = await rotulo(tr);
  if (!poster && tr.texto.startsWith('CR-01 no es')) poster = (n + 3 * FPS) / FPS;
  const total = Math.round(tr.dur * FPS);
  const ritmo = Math.max(1, (tr.b - tr.a) / tr.dur);
  for (let i = 0; i < total; i++, n++) {
    const t = Math.min(tr.a + (i / FPS) * ritmo, tr.b);
    let k = frames.findLastIndex((x) => x.t <= t);
    app.push(frames[Math.max(k, 0)].f);
    pie.push(png);
  }
}
await browser.close();

const lista = (nombre, fs) => {
  const out = join(tmp, nombre);
  const l = [];
  for (let i = 0, j; i < fs.length; i = j) {
    for (j = i + 1; j < fs.length && fs[j] === fs[i]; j++);
    l.push(`file '${fs[i].replaceAll('\\', '/')}'`, `duration ${((j - i) / FPS).toFixed(5)}`);
  }
  l.push(`file '${fs.at(-1).replaceAll('\\', '/')}'`);
  writeFileSync(out, l.join('\n'));
  return out;
};
const video = join(salida, 'video.mp4');
const dur = (n / FPS).toFixed(3);
execFileSync(FFMPEG, ['-y', '-f', 'concat', '-safe', '0', '-i', lista('app.txt', app), '-f', 'concat', '-safe', '0', '-i', lista('pie.txt', pie),
  '-filter_complex', `[0:v]fps=${FPS},scale=1920:960,setsar=1[a];[1:v]fps=${FPS},setsar=1[b];[a][b]vstack,scale=out_range=tv,format=yuv420p[v]`,
  '-map', '[v]', '-an', '-t', dur, '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.0', '-crf', '20', '-preset', 'slow', '-movflags', '+faststart', video], { stdio: 'ignore' });
execFileSync(FFMPEG, ['-y', '-ss', String(poster), '-i', video, '-frames:v', '1', '-update', '1', '-q:v', '2', join(salida, 'poster.jpg')], { stdio: 'ignore' });
console.log(JSON.stringify({ dur, poster, tmp, fotogramas: frames.length, tramos: tramos.map((t) => [t.caso, +t.dur.toFixed(1), +(t.b - t.a).toFixed(1)]) }));
