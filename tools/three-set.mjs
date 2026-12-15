// Small measured sets can be authored as editable solids. Use GLB for complex rigs.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

function triple(values, label) {
  if (!Array.isArray(values) || values.length !== 3 || !values.every(Number.isFinite))
    throw new Error('Expected three coordinates for ' + label);
  return new THREE.Vector3(...values);
}

function solid(spec) {
  const [x,y,z] = triple(spec.size, spec.name).toArray();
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
  if (!meshes) throw new Error('Empty 3D set');
  for (const name of Object.keys(textures)) {
    if (!nodes.get(name)?.isMesh) throw new Error('Unknown mesh '+name);
  }
  return {scene, animations:[], apply:frame => updates.forEach(update => update(frame))};
}
