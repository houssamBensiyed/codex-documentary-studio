// Offline Three.js capture. Expose only the selected GLB, requested textures and runtime modules.
import { chromium } from 'playwright-core';
import { readFile, realpath, rename, writeFile, mkdir } from 'node:fs/promises';
import { existsSync, createReadStream } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, resolve, sep, delimiter } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn, execFileSync } from 'node:child_process';
import { once } from 'node:events';
import * as THREE from 'three';
import { buildSet } from './three-set.mjs';
import { cameraTrack, placeLights, lightTrack } from './three-rig.mjs';

const [project, id, mode] = process.argv.slice(2);
if (!project || !/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(id ?? '') || (mode && !['--check','--proof'].includes(mode))) {
  throw new Error('Use npm run render:3d -- PROJECT SHOT [--check|--proof]');
}
const root = await realpath(project);
const tools = dirname(fileURLToPath(import.meta.url));
const three = await realpath(resolve(tools,'../node_modules/three'));
async function inside(base, name) {
  const path = await realpath(resolve(base, name));
  if (!path.startsWith(base + sep)) throw new Error('File outside allowed directory');
  return path;
}
async function json(name) {
  return JSON.parse(await readFile(await inside(root,name+'.json'),'utf8'));
}
const shot = (await json('techniques')).find(s => s.mode === '3d' && s.id === id);
if (!shot || !shot.disclosure) throw new Error('Select a labelled 3D reconstruction');
// Match Python's round-to-even at exact half-frame boundaries.
function tick(seconds) {
  const f = seconds * 24;
  return f % 2 === 0.5 ? Math.floor(f) : Math.round(f);
}
const frames = tick(shot.end)-tick(shot.start);
const base = 'shots/'+id;
const scenePlan = await json(base+'.scene');
const lighting = await json(base+'.lights');
const cameraPlan = await json(base+'.camera');
const apply = cameraTrack(cameraPlan.keys, cameraPlan.up);
if (frames < 1 || cameraPlan.keys.at(-1).frame >= frames) throw new Error('Check frame range');
const uniforms = {focus:{},aperture:{},maxblur:{}};
const camera = new THREE.PerspectiveCamera();
for (let i=0; i<frames; i++) apply(camera,uniforms,i);
lightTrack(placeLights(new THREE.Scene(),lighting),lighting,frames);
buildSet(scenePlan, frames);
if (mode === '--check') {
  console.log('Set, camera and light plans checked for '+frames+' frames. Mesh and render checks remain.');
  process.exit(0);
}
// A dry plan check is free. Never load production assets or start a browser before approval.
const preflight = () => JSON.parse(execFileSync(process.env.STUDIO_PYTHON || 'python3',
  ['-m','studio.three',root,id], {cwd:resolve(tools,'..'),encoding:'utf8'}));
const job = preflight();
if (!mode && job.cached) {
  console.log('Reusing current Three.js render for '+id);
  process.exit(0);
}
const content = new Map();
if (scenePlan.file) content.set('/content/set.glb',await inside(root,scenePlan.file));
const textures = Object.create(null);
for (const [mesh,file] of Object.entries(job.textures)) {
  textures[mesh] = '/content/'+content.size+'.png';
  content.set(textures[mesh],await inside(root,file));
}
const executablePath = process.env.CHROMIUM_PATH || process.env.PATH.split(delimiter)
  .map(dir=>resolve(dir,'chromium')).find(existsSync);
const browser = await chromium.launch({executablePath,headless:true,
  args:['--enable-unsafe-swiftshader']});
try {
  const page = await browser.newPage();
  await page.route('**/*',async route => {
    const url = new URL(route.request().url());
    if (url.origin !== 'http://studio.local') return route.abort();
    const path = url.pathname;
    if (path === '/') return route.fulfill({contentType:'text/html',body:
      '<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>'});
    if (content.has(path)) return route.fulfill({path:content.get(path)});
    if (['/three-scene.mjs','/three-rig.mjs','/three-set.mjs'].includes(path))
      return route.fulfill({path:resolve(tools,path.slice(1)),contentType:'text/javascript'});
    if (path.startsWith('/three/') && path.endsWith('.js')) {
      const module = await inside(three,path.slice('/three/'.length));
      return route.fulfill({path:module,contentType:'text/javascript'});
    }
    return route.abort();
  });
  await page.goto('http://studio.local/');
  await page.evaluate(async data => {
    const {stage} = await import('/three-scene.mjs');
    window.drawFrame = await stage(data);
  },{scenePlan,lighting,cameraPlan,disclosure:shot.disclosure,textures,frames});
  if (mode === '--proof') {
    const folder = resolve(root,'out/proofs',id);
    await mkdir(folder,{recursive:true});
    const points = new Set([0,frames-1,...cameraPlan.keys.map(k=>k.frame)]);
    for (const track of [...lighting.lights, ...(scenePlan.objects ?? [])])
      for (const key of track.keys ?? []) points.add(key.frame);
    for (const choice of shot.choices) {
      const frame = Math.min(frames-1,Math.max(0,tick(choice.at)-tick(shot.start)));
      points.add(Math.max(0,frame-1));
      points.add(frame);
    }
    for (const frame of [...points].sort((a,b)=>a-b)) {
      const data = await page.evaluate(i=>window.drawFrame(i),frame);
      await writeFile(resolve(folder,frame+'.png'),Buffer.from(data,'base64'));
    }
    console.log(points.size+' proof frames in '+folder);
  } else {
    const temp = resolve(root,base+'.partial.mp4');
    const encoder = spawn('ffmpeg',['-v','error','-nostdin','-y','-f','image2pipe','-framerate','24',
      '-c:v','png','-i','-','-an','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',temp],
      {stdio:['pipe','ignore','inherit']});
    const closed = once(encoder,'close');
    try {
      for (let i=0; i<frames; i++) {
        const data = await page.evaluate(i=>window.drawFrame(i),i);
        if (!encoder.stdin.write(Buffer.from(data,'base64'))) await once(encoder.stdin,'drain');
      }
    } finally {
      encoder.stdin.end();
    }
    if ((await closed)[0] !== 0) throw new Error('FFmpeg failed');
    if (preflight().signature !== job.signature) throw new Error('Set changed during render');
    const hash = createHash('sha256');
    for await (const chunk of createReadStream(temp)) hash.update(chunk);
    const receipt = resolve(root,base+'.render.json');
    await writeFile(receipt+'.part',JSON.stringify({signature:job.signature,clip:hash.digest('hex')}));
    await rename(temp,resolve(root,base+'.mp4'));
    await rename(receipt+'.part',receipt);
  }
} finally {
  await browser.close();
}
