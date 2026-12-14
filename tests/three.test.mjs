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
