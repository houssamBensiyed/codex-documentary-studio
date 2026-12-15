import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { buildSet } from './three-set.mjs';
import { cameraTrack, placeLights } from './three-rig.mjs';

export async function stage({ scenePlan, lighting, cameraPlan, disclosure, textures, frames }) {
  const renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
  renderer.setSize(1920,1080);
  renderer.shadowMap.enabled = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = lighting.exposure;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(lighting.background ?? '#10151d');
  const gltf = buildSet(scenePlan, frames) ?? await new GLTFLoader().loadAsync('/content/set.glb');
  scene.add(gltf.scene);
  gltf.scene.traverse(node => {
    if (node.isLight || node.isCamera) throw new Error('Leave camera and lights to their own rigs');
    if (node.isMesh) node.castShadow = node.receiveShadow = true;
  });
  for (const [name, url] of Object.entries(textures)) {
    const mesh = gltf.scene.getObjectByName(name);
    if (!mesh?.isMesh || Array.isArray(mesh.material)) throw new Error('Texture needs one named mesh: '+name);
    const texture = await new THREE.TextureLoader().loadAsync(url);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.flipY = false;
    mesh.material = mesh.material.clone();
    mesh.material.map = texture;
    mesh.material.alphaTest = 0.35;
    mesh.material.needsUpdate = true;
  }
  const mixer = new THREE.AnimationMixer(gltf.scene);
  for (const name of scenePlan.clips ?? []) {
    const clip = THREE.AnimationClip.findByName(gltf.animations, name);
    if (!clip) throw new Error('Missing animation '+name);
    const action = mixer.clipAction(clip);
    action.setLoop(THREE.LoopOnce,1);
    action.clampWhenFinished = true;
    action.play();
  }
  placeLights(scene,lighting);
  const camera = new THREE.PerspectiveCamera(40,16/9,0.01,1000);
  const apply = cameraTrack(cameraPlan.keys);
  const composer = new EffectComposer(renderer);
  // The composer renders into offscreen targets. Canvas antialias alone has no effect there.
  composer.renderTarget1.samples = composer.renderTarget2.samples = 4;
  composer.addPass(new RenderPass(scene,camera));
  const lens = new BokehPass(scene,camera,{focus:1,aperture:0.002,maxblur:0.006});
  composer.addPass(lens);
  composer.addPass(new OutputPass());
  const canvas = document.createElement('canvas');
  canvas.width = 1920;
  canvas.height = 1080;
  const ctx = canvas.getContext('2d');
  ctx.font = 'bold 44px sans-serif';
  if (ctx.measureText(disclosure).width > 1500) throw new Error('Shorten the reconstruction label');
  return frame => {
    gltf.apply?.(frame);
    mixer.setTime(frame/24);
    apply(camera,lens.uniforms,frame);
    lens.enabled = lens.uniforms.aperture.value > 0 && lens.uniforms.maxblur.value > 0;
    composer.render(1/24);
    ctx.drawImage(renderer.domElement,0,0);
    ctx.fillStyle = '#10151de0';
    ctx.fillRect(190,108,ctx.measureText(disclosure).width + 40,68);
    ctx.fillStyle = '#faf8ef';
    ctx.fillText(disclosure,210,157);
    return canvas.toDataURL('image/png').split(',')[1];
  };
}
