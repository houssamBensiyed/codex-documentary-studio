// Small measured sets can be authored as editable solids. Use GLB for complex rigs.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

function triple(values, label) {
  if (!Array.isArray(values) || values.length !== 3 || !values.every(Number.isFinite))
    throw new Error('Expected three coordinates for ' + label);
  return new THREE.Vector3(...values);
}

// Repeatable surface variation in material UV space. Mipmaps suppress crawling
// during a dolly. This affects the finish only, never illustration or evidence.
function grainMap(strength) {
  if (!Number.isFinite(strength) || strength < 0 || strength > 1)
    throw new Error('Invalid grain');
  const bytes = new Uint8Array(512*512*4);
  let seed = 11;
  for (let i=0; i<bytes.length; i+=4) {
    seed = Math.imul(seed,1664525) + 1013904223 >>> 0;
    const v = 255 - Math.round((seed>>>24)*strength);
    bytes.set([v,v,v,255],i);
  }
  const map = new THREE.DataTexture(bytes,512,512);
  map.generateMipmaps = true;
  map.minFilter = THREE.LinearMipmapLinearFilter;
  map.magFilter = THREE.LinearFilter;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.needsUpdate = true;
  return map;
}

function solid(spec) {
  const [x,y,z] = triple(spec.size, spec.name).toArray();
  // Plane lies in local XY, front facing +Z; size is [width,height,0].
  if (spec.shape === 'plane') {
    if (x <= 0 || y <= 0 || z !== 0) throw new Error('Plane size must be [width,height,0]');
    return new THREE.PlaneGeometry(x,y);
  }
  if (Math.min(x,y,z) <= 0) throw new Error('Positive dimensions required for '+spec.name);
  if (spec.shape === 'cylinder') return new THREE.CylinderGeometry(x, z, y, 48);
  if (spec.shape !== 'box') throw new Error('Unsupported solid '+spec.shape);
  const r = spec.bevel ?? 0;
  if (!Number.isFinite(r) || r < 0 || 2*r > Math.min(x,y,z)) throw new Error('Invalid bevel');
  return r ? new RoundedBoxGeometry(x,y,z,3,r) : new THREE.BoxGeometry(x,y,z);
}

function track(node, keys, frames) {
  if (!Array.isArray(keys) || keys[0]?.frame !== 0) throw new Error('Begin motion at frame zero');
  const poses = keys.map((key,i) => {
    if (!Number.isInteger(key.frame) || key.frame >= frames || (i && key.frame <= keys[i-1].frame))
      throw new Error('Unordered or out-of-range set motion');
    return {
      frame:key.frame,
      offset:triple(key.offset ?? [0,0,0], node.name),
      turn:triple(key.turn ?? [0,0,0], node.name),
      linear:key.linear
    };
  });
  const base = node.position.clone();
  const rotation = new THREE.Vector3(node.rotation.x, node.rotation.y, node.rotation.z);
  return frame => {
    const next = poses.findIndex(k => k.frame >= frame);
    const i = next < 0 ? poses.length-1 : next;
    const a = poses[Math.max(0,i-1)], b = poses[i];
    const t = a === b ? 1 : THREE.MathUtils.clamp((frame-a.frame)/(b.frame-a.frame),0,1);
    const u = a.linear ? t : t*t*(3-2*t);
    node.position.lerpVectors(a.offset,b.offset,u).add(base);
    const angles = new THREE.Vector3().lerpVectors(a.turn,b.turn,u).add(rotation);
    node.rotation.setFromVector3(angles);
  };
}

export function buildSet(plan, frames) {
  if (!Number.isInteger(frames) || frames < 1) throw new Error('Invalid set duration');
  const textures = plan.textures ?? {};
  if (typeof textures !== 'object' || Array.isArray(textures) ||
      !Object.values(textures).every(x => typeof x === 'string' && x))
    throw new Error('Use a mesh to texture layer map');
  const clips = plan.clips ?? [];
  if (!Array.isArray(clips) || clips.some(x => typeof x !== 'string' || !x.trim()) ||
      new Set(clips).size !== clips.length) throw new Error('Invalid animation clip names');
  if (!Array.isArray(plan.print ?? [])) throw new Error('Expected an array of lettering');
  for (const item of plan.print ?? []) {
    if (typeof item.parent !== 'string' || !item.parent.trim() || typeof item.text !== 'string' || !item.text.trim() ||
        ![item.width,item.height].every(v=>Number.isFinite(v) && v>0) ||
        !/^#[a-f0-9]{6}$/i.test(item.color)) throw new Error('Invalid physical lettering');
    const aspect = Math.round(1024 * item.height / item.width);
    if (aspect < 32 || aspect > 2048) throw new Error('Invalid lettering aspect');
    triple(item.position,'lettering');
    triple(item.rotation,'lettering');
  }
  if (plan.file !== undefined) {
    if (typeof plan.file !== 'string' || !plan.file.endsWith('.glb') || plan.objects !== undefined)
      throw new Error('Choose one GLB or an object list');
    return null;
  }
  if (!Array.isArray(plan.objects) || !plan.objects.length || clips.length)
    throw new Error('Provide named solids or a GLB for animation clips');
  const scene = new THREE.Group();
  const nodes = new Map(), materials = new Map(), updates = [];
  for (const [name, spec] of Object.entries(plan.materials ?? {})) {
    if (!/^#[a-f0-9]{6}$/i.test(spec.color) ||
        ![spec.roughness ?? 0.75, spec.metalness ?? 0].every(x => Number.isFinite(x) && x>=0 && x<=1))
      throw new Error('Invalid material '+name);
    materials.set(name, new THREE.MeshStandardMaterial({
      map:spec.grain !== undefined ? grainMap(spec.grain) : null,
      color:spec.color, roughness:spec.roughness ?? 0.75, metalness:spec.metalness ?? 0
    }));
  }
  let meshes = 0;
  for (const spec of plan.objects) {
    if (typeof spec.name !== 'string' || !spec.name.trim() || nodes.has(spec.name))
      throw new Error('Missing or duplicate object name');
    const parent = spec.parent === undefined ? scene : nodes.get(spec.parent);
    if (!parent) throw new Error('Define parent first for '+spec.name);
    let node;
    if (spec.shape === 'group') node = new THREE.Group();
    else {
      if (!materials.has(spec.material)) throw new Error('Missing material on '+spec.name);
      node = new THREE.Mesh(solid(spec), materials.get(spec.material));
      meshes++;
    }
    node.name = spec.name;
    node.position.copy(triple(spec.position, node.name));
    node.rotation.setFromVector3(triple(spec.rotation ?? [0,0,0], node.name));
    parent.add(node);
    nodes.set(node.name, node);
    if (spec.keys !== undefined) updates.push(track(node,spec.keys,frames));
  }
  for (const item of plan.print ?? []) {
    if (!nodes.has(item.parent)) throw new Error('Unknown lettering parent');
  }
  if (!meshes) throw new Error('Empty 3D set');
  for (const name of Object.keys(textures)) {
    if (!nodes.get(name)?.isMesh) throw new Error('Unknown mesh '+name);
  }
  return {scene, animations:[], apply:frame => updates.forEach(update => update(frame))};
}
