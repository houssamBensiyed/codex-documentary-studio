import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {cameraTrack,placeLights} from '../tools/three-rig.mjs';
import {stage} from '../tools/three-scene.mjs';

const key = {frame:0,position:[0,1,4],look:[0,1,0],fov:40,focus:4,aperture:0.003,maxblur:0.005};
test('Three.js rig interpolates position, field of view, focus and blur without drawing a frame',()=>{
  assert.equal(typeof stage,'function');
  const camera=new THREE.PerspectiveCamera();
  const uniforms={focus:{},aperture:{},maxblur:{}};
  const apply=cameraTrack([key,{...key,frame:48,position:[2,1,2],fov:50,focus:2,aperture:0.001}]);
  apply(camera,uniforms,24);
  assert.deepEqual(camera.position.toArray(),[1,1,3]);
  assert.equal(camera.fov,45);
  assert.equal(uniforms.focus.value,3);
  assert.equal(uniforms.aperture.value,0.002);
  apply(camera,uniforms,120);
  assert.deepEqual(camera.position.toArray(),[2,1,2]);
});
test('Invalid focus, frame order, lens and position are rejected',()=>{
  for (const bad of [{frame:1},{focus:-1},{maxblur:0.7},{position:key.look},{fov:200}]) {
    assert.throws(()=>cameraTrack([{...key,...bad}]));
  }
  assert.throws(()=>cameraTrack([key,key]));
});
test('Light direction, falloff and shadows come from lighting plan',()=>{
  const scene=new THREE.Scene();
  const [lamp]=placeLights(scene,{exposure:1,lights:[{name:'Window',color:'#fce2bd',
    position:[-1,3,1],type:'spot',intensity:35,target:[0,0,1],distance:9,shadows:true}]});
  assert.equal(lamp.castShadow,true);
  assert.deepEqual(lamp.target.position.toArray(),[0,0,1]);
  assert.equal(lamp.distance,9);
  assert.equal(scene.children.includes(lamp.target),true);
  assert.throws(()=>placeLights(scene,{exposure:1,lights:[{type:'invalid',intensity:1}]}));
});

import {readFileSync} from 'node:fs';
import {buildSet} from '../tools/three-set.mjs';

function fixture(name) {
  return JSON.parse(readFileSync(new URL('../examples/harbour/shots/V01.'+name+'.json',import.meta.url)));
}

test('The harbour set really occludes the ticket and reveals it on cue',()=>{
  const {scene, apply} = buildSet(fixture('scene'),240);
  const move = cameraTrack(fixture('camera').keys);
  const camera = new THREE.PerspectiveCamera(40,16/9,0.01,1000);
  const point = new THREE.Vector3();
  for (const frame of [0,78,239,0]) {
    apply(frame);
    move(camera,{focus:{},aperture:{},maxblur:{}},frame);
    scene.updateMatrixWorld(true);
    camera.updateMatrixWorld(true);
    const ticket = scene.getObjectByName('Stock');
    ticket.getWorldPosition(point);
    const ray = new THREE.Raycaster(camera.position,point.clone().sub(camera.position).normalize());
    assert.equal(ray.intersectObject(scene,true)[0].object.name,frame===0?'DeskLip':'Stock');
    assert.equal(point.x,frame===0?-0.035:0);
    const projected = point.clone().project(camera);
    assert.ok(Math.abs(projected.x)<1 && Math.abs(projected.y)<1);
  }
});

test('Set validation rejects broken geometry, parentage and motion even on dry run',()=>{
  for (const delta of [{size:[1,-1,2]},{name:'Desk'},{parent:'nonexistent'},
                       {keys:[{frame:0},{frame:240}]},{material:'missing'}]) {
    const plan = fixture('scene');
    Object.assign(plan.objects[0],delta);
    assert.throws(()=>buildSet(plan,240));
  }
  assert.equal(buildSet({file:'set.glb',clips:['wave']},240),null);
  assert.throws(()=>buildSet({file:'set.glb',objects:[]},240));
  assert.throws(()=>buildSet({objects:[]},240));
});

import {lightTrack} from '../tools/three-rig.mjs';

test('Soft shadow, bounce, atmosphere and light envelopes survive reverse proof seeks',()=>{
  const settings=fixture('lights');
  const scene=new THREE.Scene();
  const lamps=placeLights(scene,settings);
  const key=lamps.find(l=>l.name==='Window');
  const sample=lightTrack(lamps,settings,240);
  assert.equal(scene.fog.density,settings.haze);
  assert.equal(scene.environmentIntensity,settings.environment);
  assert.equal(key.shadow.radius,4);
  assert.equal(key.shadow.camera.near,0.5);
  for (const [frame,power] of [[78,17],[0,12],[39,14.5],[239,17]]) {
    sample(frame);
    assert.equal(key.intensity,power);
  }
  assert.throws(()=>lightTrack(lamps,settings,78));
  settings.lights[1].radius=-1;
  assert.throws(()=>placeLights(scene,settings));
  assert.throws(()=>placeLights(scene,{...settings,haze:-1}));
});

test('Material grain is deterministic and lettering requires a real parent',()=>{
  const plan=fixture('scene');
  const paper=()=>buildSet(plan,240).scene.getObjectByName('Stock').material.map;
  assert.deepEqual(paper().image.data,paper().image.data);
  plan.print[0].parent='Missing';
  assert.throws(()=>buildSet(plan,240),/lettering/);
  plan.materials.paper.grain=3;
  assert.throws(()=>buildSet(plan,240),/grain/);
});

test('Paper planes have an explicit XY size and face forward', () => {
  const plan = {materials:{paper:{color:'#ffffff'}}, objects:[
    {name:'stock',shape:'box',size:[2,3,0.02],material:'paper',position:[0,0,0]},
    {name:'art',parent:'stock',shape:'plane',size:[2,3,0],material:'paper',position:[0,0,0.011]}
  ], textures:{art:'art.png'}};
  const set = buildSet(plan,24);
  const art = set.scene.getObjectByName('art');
  assert.equal(art.geometry.parameters.width,2);
  assert.equal(art.geometry.parameters.height,3);
  assert.equal(art.geometry.attributes.normal.getZ(0),1);
  assert.throws(()=>buildSet({...plan,objects:[plan.objects[0],{...plan.objects[1],size:[2,3,1]}]},24));
});

test('Implicit focus tracks off-axis movement and camera up is deterministic', () => {
  const camera = new THREE.PerspectiveCamera();
  const uniforms = Object.fromEntries(['focus','aperture','maxblur'].map(k=>[k,{value:0}]));
  const apply = cameraTrack([
    {frame:0,position:[-2,1,2],look:[0,0,0],fov:40,linear:true},
    {frame:10,position:[2,1,2],look:[0,0,0],fov:40}
  ],[0,0,-1]);
  apply(camera,uniforms,5);
  assert.ok(Math.abs(uniforms.focus.value-Math.sqrt(5))<1e-10);
  const q = camera.quaternion.clone();
  apply(camera,uniforms,10); apply(camera,uniforms,5);
  assert.ok(q.angleTo(camera.quaternion)<1e-7);
  assert.throws(()=>cameraTrack([{frame:0,position:[0,1,0],look:[0,0,0],fov:40}],[0,0,0]));
});

test('Light position and target tracks seek absolutely and reject invalid paths', () => {
  const settings={exposure:1,lights:[{type:'spot',color:'#ffffff',intensity:1,position:[0,2,2],target:[0,0,0],keys:[
    {frame:0,intensity:1}, {frame:10,intensity:2,position:[2,2,2],target:[1,0,0]}
  ]}]};
  const lamps=placeLights(new THREE.Scene(),settings);
  const apply=lightTrack(lamps,settings,11);
  apply(5); const position=lamps[0].position.clone(), target=lamps[0].target.position.clone();
  apply(10); apply(0); apply(5);
  assert.ok(position.equals(lamps[0].position)); assert.ok(target.equals(lamps[0].target.position));
  const bad = structuredClone(settings); bad.lights[0].keys[1].position=[NaN,0,0];
  assert.throws(()=>lightTrack(lamps,bad,11));
  bad.lights[0].keys[1].position=[1,0,0];
  assert.throws(()=>lightTrack(lamps,bad,11));
});
