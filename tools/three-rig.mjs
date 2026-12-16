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
  const {environment=0, haze=0, background='#10151d'} = settings;
  if (![environment,haze].every(v => Number.isFinite(v) && v >= 0) ||
      !/^#[a-f0-9]{6}$/i.test(background)) throw new Error('Invalid environment or haze');
  scene.environmentIntensity = environment;
  if (haze) scene.fog = new THREE.FogExp2(background,haze);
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
    if (spec.shadows) {
      if (!lamp.shadow) throw new Error('This light cannot cast shadows');
      const {radius=1,near=0.05,far=spec.distance || 500} = spec;
      if (![radius,near,far].every(Number.isFinite) || radius < 0 || radius > 16 ||
          near <= 0 || far <= near || (distance && far !== distance))
        throw new Error('Invalid shadow radius or clipping range');
      lamp.shadow.radius = radius;
      lamp.shadow.camera.near = near;
      lamp.shadow.camera.far = far;
      lamp.shadow.camera.updateProjectionMatrix();
      lamp.castShadow = true;
      lamp.shadow.mapSize.set(2048, 2048);
      lamp.shadow.normalBias = spec.normalBias ?? 0.002;
    }
    scene.add(lamp);
    return lamp;
  });
}

export function cameraTrack(keys, up = [0,1,0]) {
  const cameraUp = vector(up);
  if (cameraUp.lengthSq() < 1e-12) throw new Error('Invalid camera up');
  cameraUp.normalize();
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
    return {...key, position, look, focus, aperture, maxblur, implicitFocus:key.focus === undefined};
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
    camera.up.copy(cameraUp);
    const direction = target.clone().sub(camera.position).normalize();
    if (Math.abs(direction.dot(cameraUp)) > 0.999999) throw new Error('Camera up is parallel to view');
    camera.lookAt(target);
    camera.fov = mix('fov');
    camera.updateProjectionMatrix();
    for (const k of ['focus','aperture','maxblur']) uniforms[k].value = mix(k);
    if (a.implicitFocus && b.implicitFocus) uniforms.focus.value = camera.position.distanceTo(target);
  };
}

// Sample at an absolute frame so proof renders and backward seeks match the movie.
export function lightTrack(lamps, settings, frames) {
  const tracks = settings.lights.map((spec,i) => {
    if (spec.keys === undefined) return;
    const keys = spec.keys;
    if (!Array.isArray(keys) || keys[0]?.frame !== 0 || keys.some((k,j) =>
        !Number.isInteger(k.frame) || k.frame >= frames || (j && k.frame <= keys[j-1].frame) ||
        !Number.isFinite(k.intensity) || k.intensity < 0)) throw new Error('Invalid light keys');
    const poses = keys.map(k => ({...k,
      position: vector(k.position ?? spec.position),
      target: lamps[i].target ? vector(k.target ?? spec.target) : null
    }));
    if (!lamps[i].target && keys.some(k => k.target !== undefined)) throw new Error('Light has no target');
    for (let j=0; j<poses.length; j++) {
      if (!poses[j].target) continue;
      const a = poses[j].position.clone().sub(poses[j].target);
      const b = j ? poses[j-1].position.clone().sub(poses[j-1].target) : a.clone();
      const delta = a.clone().sub(b);
      const t = delta.lengthSq() ? THREE.MathUtils.clamp(-b.dot(delta)/delta.lengthSq(),0,1) : 0;
      if (b.addScaledVector(delta,t).lengthSq() < 1e-12) throw new Error('Light at target');
    }
    return frame => {
      const next = poses.findIndex(k => k.frame >= frame);
      const j = next < 0 ? poses.length-1 : next;
      const a = poses[Math.max(0,j-1)], b = poses[j];
      const u = a === b ? 1 : THREE.MathUtils.smoothstep(frame,a.frame,b.frame);
      lamps[i].intensity = THREE.MathUtils.lerp(a.intensity,b.intensity,u);
      lamps[i].position.lerpVectors(a.position,b.position,u);
      if (a.target) lamps[i].target.position.lerpVectors(a.target,b.target,u);
    };
  });
  return frame => tracks.forEach(apply => apply?.(frame));
}
