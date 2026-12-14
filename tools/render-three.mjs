// Offline Three.js capture. Expose only the selected GLB, requested textures and runtime modules.
import { chromium } from 'playwright-core';
import { readFile, realpath, rename } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, resolve, sep, delimiter } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn, execFileSync } from 'node:child_process';
import { once } from 'node:events';
import * as THREE from 'three';
import { cameraTrack, placeLights } from './three-rig.mjs';

const [project, id, mode] = process.argv.slice(2);
if (!project || !/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(id ?? '') || (mode && mode !== '--check')) {
  throw new Error('Use npm run render:3d -- PROJECT SHOT [--check]');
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
const frames = Math.round(shot.end*24)-Math.round(shot.start*24);
const base = 'shots/'+id;
const scenePlan = await json(base+'.scene');
const lighting = await json(base+'.lights');
const cameraPlan = await json(base+'.camera');
const apply = cameraTrack(cameraPlan.keys);
if (frames < 1 || cameraPlan.keys.at(-1).frame >= frames) throw new Error('Check frame range');
const uniforms = {focus:{},aperture:{},maxblur:{}};
const camera = new THREE.PerspectiveCamera();
for (let i=0; i<frames; i++) apply(camera,uniforms,i);
placeLights(new THREE.Scene(),lighting);
if (mode === '--check') {
  console.log('Camera and light plans checked for '+frames+' frames. Mesh and render checks remain.');
  process.exit(0);
}
// A dry plan check is free. Never load production assets or start a browser before approval.
execFileSync(process.env.STUDIO_PYTHON || 'python3', ['-m','studio','clearance',root],
  {cwd:resolve(tools,'..'), stdio:'inherit'});
const set = await inside(root,scenePlan.file);
if (!set.endsWith('.glb')) throw new Error('Use a self-contained GLB');
const content = new Map([['/content/set.glb',set]]);
const textures = Object.create(null);
if (Object.keys(scenePlan.textures ?? {}).length) {
  const art = await json('out/'+id+'.layers');
  if (!art.ready) throw new Error('Finish the artwork first');
  for (const [mesh,layer] of Object.entries(scenePlan.textures)) {
    const entry = art.layers[layer];
    if (!entry || entry.reference_only) throw new Error('Use a finished texture layer');
    textures[mesh] = '/content/'+content.size+'.png';
    content.set(textures[mesh],await inside(root,entry.file));
  }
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
    if (['/three-scene.mjs','/three-rig.mjs'].includes(path))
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
  },{scenePlan,lighting,cameraPlan,disclosure:shot.disclosure,textures});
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
  await rename(temp,resolve(root,base+'.mp4'));
} finally {
  await browser.close();
}
