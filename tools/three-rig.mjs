// One world unit is one metre. No browser or GPU is needed for camera and light tests.
import * as THREE from 'three';

function vector(value) {
  if (!Array.isArray(value) || value.length !== 3 || !value.every(Number.isFinite)) {
    throw new Error('Expected a three-coordinate world position');
  }
  return new THREE.Vector3(...value);
}

export function placeLights(scene, settings) {
  if (!Array.isArray(settings.lights) || !settings.lights.some(s=>s.intensity>0) ||
      !Number.isFinite(settings.exposure) || settings.exposure <= 0) throw new Error('Missing light or exposure');
  return settings.lights.map(spec => {
    if (!(Number.isFinite(spec.intensity) && spec.intensity >= 0)) throw new Error('Invalid intensity');
    if (![spec.color, spec.ground ?? '#000000'].every(c => /^#[a-f0-9]{6}$/i.test(c)))
      throw new Error('Use six-digit light colors');
    const {distance=0,angle=0.6,penumbra=0.5,normalBias=0.002} = spec;
    if (![distance,angle,penumbra,normalBias].every(Number.isFinite) ||
        distance < 0 || angle <= 0 || angle > Math.PI/2 || penumbra < 0 || penumbra > 1 ||
        normalBias < 0) throw new Error('Invalid light falloff, shadow bias or spot cone');
    const args = [spec.color, spec.intensity];
    let lamp;
    switch (spec.type) {
      case 'hemisphere': lamp = new THREE.HemisphereLight(spec.color, spec.ground, spec.intensity); break;
      case 'directional': lamp = new THREE.DirectionalLight(...args); break;
      case 'spot': lamp = new THREE.SpotLight(...args, spec.distance ?? 0, spec.angle ?? 0.6, spec.penumbra ?? 0.5); break;
      case 'point': lamp = new THREE.PointLight(...args, spec.distance ?? 0); break;
      default: throw new Error('Unknown light type');
    }
    lamp.name = spec.name;
    lamp.position.copy(vector(spec.position));
    if (lamp.target) {
      lamp.target.position.copy(vector(spec.target));
      if (lamp.position.equals(lamp.target.position)) throw new Error('Light at target');
      scene.add(lamp.target);
    }
    if (spec.shadows && lamp.shadow) {
      lamp.castShadow = true;
      lamp.shadow.mapSize.set(2048, 2048);
      lamp.shadow.normalBias = spec.normalBias ?? 0.002;
    }
    scene.add(lamp);
    return lamp;
  });
}

export function cameraTrack(keys) {
  if (!keys?.length || keys[0].frame !== 0) throw new Error('Begin at frame zero');
  const poses = keys.map((key, i) => {
    if (!Number.isInteger(key.frame) || (i && key.frame <= keys[i-1].frame)) throw new Error('Unordered frames');
    const position = vector(key.position);
    const look = vector(key.look);
    if (position.distanceTo(look) < 0.01) throw new Error('Camera intersects its target');
    const focus = key.focus ?? position.distanceTo(look);
    const aperture = key.aperture ?? 0.002;
    const maxblur = key.maxblur ?? 0.006;
    if (![focus,key.fov,aperture,maxblur].every(Number.isFinite) || !(focus > 0 && key.fov > 5 &&
      key.fov < 130 && aperture >= 0 && maxblur >= 0 && maxblur <= 0.04)) throw new Error('Invalid lens or depth of field');
    return {...key, position, look, focus, aperture, maxblur};
  });
  return function apply(camera, uniforms, frame) {
    const index = poses.findIndex(k => k.frame >= frame);
    const end = index < 0 ? poses.length-1 : index;
    const b = poses[end], a = poses[Math.max(0, end-1)];
    const t = a === b ? 1 : THREE.MathUtils.clamp((frame-a.frame)/(b.frame-a.frame), 0, 1);
    const u = a.linear ? t : t*t*(3-2*t);
    const mix = k => THREE.MathUtils.lerp(a[k],b[k],u);
    camera.position.lerpVectors(a.position,b.position,u);
    const target = a.look.clone().lerp(b.look,u);
    if (camera.position.distanceTo(target) < 0.01) throw new Error('Camera crosses target');
    camera.lookAt(target);
    camera.fov = mix('fov');
    camera.updateProjectionMatrix();
    for (const k of ['focus','aperture','maxblur']) uniforms[k].value = mix(k);
  };
}
