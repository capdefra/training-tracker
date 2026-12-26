import * as THREE from 'three';
import { Mannequin } from './mannequin.js';
import { EXERCISES, exerciseBySlug } from './exercises.js';
import { makeBackdrop, makeBench, makeBox, makeDumbbell, makeFloor, makeKettlebell, makeMat, makeWall } from './props.js';

const W = 720;
const H = 405;

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.28;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0d1117);
scene.fog = new THREE.Fog(0x0d1117, 8.5, 14);

const camera = new THREE.PerspectiveCamera(32, W / H, 0.08, 40);

scene.add(makeBackdrop());
scene.add(makeFloor());

const hemi = new THREE.HemisphereLight(0xe4ebf4, 0x2a241c, 0.85);
scene.add(hemi);

const key = new THREE.DirectionalLight(0xfff1de, 2.15);
key.position.set(2.4, 4.2, 2.6);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
key.shadow.camera.near = 0.5;
key.shadow.camera.far = 12;
key.shadow.camera.left = -2.4;
key.shadow.camera.right = 2.4;
key.shadow.camera.top = 2.4;
key.shadow.camera.bottom = -2.4;
key.shadow.bias = -0.0008;
key.shadow.radius = 3;
scene.add(key);

const fill = new THREE.DirectionalLight(0x9eb6d4, 0.62);
fill.position.set(-2.8, 2.2, 1.4);
scene.add(fill);

const rim = new THREE.DirectionalLight(0xe8f0ff, 1.05);
rim.position.set(-1.2, 2.8, -3.2);
scene.add(rim);

const mannequin = new Mannequin();
scene.add(mannequin.root);

const props = {
  dbL: makeDumbbell(),
  dbR: makeDumbbell(),
  kb: makeKettlebell(),
  bench: makeBench(),
  incline: makeBench({ incline: 0.42 }),
  box: makeBox(),
  mat: makeMat(),
  wall: makeWall(),
};
for (const p of Object.values(props)) {
  p.visible = false;
  scene.add(p);
}

let current = EXERCISES[0];

function hideProps() {
  for (const p of Object.values(props)) p.visible = false;
}

function frameCamera(spec) {
  const fillH = spec.fill ?? 0.74;
  const azimuth = ((spec.azimuth ?? 32) * Math.PI) / 180;
  const elevation = ((spec.elevation ?? 8) * Math.PI) / 180;
  const box = mannequin.bounds();
  // Frame the athlete. Benches, boxes, walls, and mats stay in shot without
  // pulling the camera back and shrinking the figure.
  for (const name of ['dbL', 'dbR', 'kb']) {
    const p = props[name];
    if (!p.visible) continue;
    p.updateWorldMatrix(true, true);
    p.traverse((obj) => {
      if (!obj.isMesh || !obj.visible) return;
      const geo = obj.geometry;
      if (!geo.boundingBox) geo.computeBoundingBox();
      box.union(geo.boundingBox.clone().applyMatrix4(obj.matrixWorld));
    });
  }
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);
  const target = spec.lookAt
    ? new THREE.Vector3(spec.lookAt.x, spec.lookAt.y, spec.lookAt.z)
    : center;
  const height = Math.max(size.y, 0.62);
  const width = Math.max(size.x, size.z, 0.55);
  const distH = (height / fillH) / (2 * Math.tan((camera.fov * Math.PI) / 360));
  const distW = (width / 0.78) / (2 * Math.tan((camera.fov * Math.PI) / 360) * camera.aspect);
  const d = Math.max(distH, distW) + (spec.distanceBias ?? 0);
  camera.position.set(
    target.x + Math.sin(azimuth) * Math.cos(elevation) * d,
    target.y + Math.sin(elevation) * d + (spec.camLift ?? 0.02),
    target.z + Math.cos(azimuth) * Math.cos(elevation) * d,
  );
  camera.lookAt(target.x, target.y + (spec.lookLift ?? 0.0), target.z);
  camera.updateProjectionMatrix();
  window.__camDebug = {
    fillH, d, distH, distW, height, width,
    size: { x: size.x, y: size.y, z: size.z },
    center: { x: center.x, y: center.y, z: center.z },
    cam: { x: camera.position.x, y: camera.position.y, z: camera.position.z },
  };
}

function applyProps(pose) {
  hideProps();
  const show = pose.props || {};
  if (show.dbL) {
    props.dbL.visible = true;
    props.dbL.position.set(show.dbL.x, show.dbL.y, show.dbL.z);
    props.dbL.rotation.set(show.dbL.rx || 0, show.dbL.ry || 0, show.dbL.rz || 0);
  }
  if (show.dbR) {
    props.dbR.visible = true;
    props.dbR.position.set(show.dbR.x, show.dbR.y, show.dbR.z);
    props.dbR.rotation.set(show.dbR.rx || 0, show.dbR.ry || 0, show.dbR.rz || 0);
  }
  if (show.kb) {
    props.kb.visible = true;
    props.kb.position.set(show.kb.x, show.kb.y, show.kb.z);
    props.kb.rotation.set(show.kb.rx || 0, show.kb.ry || 0, show.kb.rz || 0);
  }
  if (show.bench) {
    props.bench.visible = true;
    props.bench.position.set(show.bench.x || 0, show.bench.y || 0, show.bench.z || 0);
    props.bench.rotation.set(0, show.bench.ry || 0, 0);
  }
  if (show.incline) {
    props.incline.visible = true;
    props.incline.position.set(show.incline.x || 0, show.incline.y || 0.08, show.incline.z || 0);
    props.incline.rotation.y = show.incline.ry || 0;
  }
  if (show.box) {
    props.box.visible = true;
    props.box.position.set(show.box.x || 0, 0, show.box.z || 0);
    props.box.rotation.y = show.box.ry || 0;
  }
  if (show.mat) {
    props.mat.visible = true;
    props.mat.position.set(show.mat.x || 0, 0, show.mat.z || 0);
    props.mat.rotation.y = show.mat.ry || 0;
  }
  if (show.wall) {
    props.wall.visible = true;
    props.wall.position.set(show.wall.x, 0, show.wall.z || 0);
    props.wall.rotation.y = show.wall.ry || 0;
  }
}

function snapHeldProps(pose, joints) {
  const show = pose.props || {};
  const gripL = (pose.grip?.L ?? 0) > 0.45;
  const gripR = (pose.grip?.R ?? 0) > 0.45;
  if (show.dbL && joints.LHand) {
    const both = gripL && gripR && !show.dbR && joints.RHand;
    const hand = both
      ? {
          x: (joints.LHand.x + joints.RHand.x) / 2,
          y: (joints.LHand.y + joints.RHand.y) / 2,
          z: (joints.LHand.z + joints.RHand.z) / 2,
        }
      : joints.LHand;
    props.dbL.position.set(hand.x, hand.y, hand.z);
  }
  if (show.dbR && joints.RHand) {
    props.dbR.position.set(joints.RHand.x, joints.RHand.y, joints.RHand.z);
  }
  if (show.kb && !show.kb.rest) {
    let hand = joints.LHand;
    if (gripL && gripR && joints.LHand && joints.RHand) {
      hand = {
        x: (joints.LHand.x + joints.RHand.x) / 2,
        y: (joints.LHand.y + joints.RHand.y) / 2,
        z: (joints.LHand.z + joints.RHand.z) / 2,
      };
    } else if (gripR && joints.RHand) {
      hand = joints.RHand;
    }
    if (hand) {
      const overhead = (show.kb.rx || 0) > 1.5;
      props.kb.position.set(hand.x, hand.y + (overhead ? 0.11 : -0.11), hand.z);
    }
  }
}

function renderFrame(slug, t) {
  current = exerciseBySlug(slug) || current;
  const pose = current.pose(t);
  mannequin.setMuscles(current.muscles, pose.glow ?? 0.5);
  const joints = mannequin.apply(pose);
  applyProps(pose);
  snapHeldProps(pose, joints);
  frameCamera(current.camera || {});
  renderer.render(scene, camera);
}

window.studio = {
  width: W,
  height: H,
  slugs: EXERCISES.map((e) => e.slug),
  keys: Object.fromEntries(EXERCISES.map((e) => [e.slug, e.keys])),
  setExercise(slug) {
    current = exerciseBySlug(slug);
  },
  render(slug, t) {
    renderFrame(slug, t);
  },
  capture() {
    return renderer.domElement.toDataURL('image/png');
  },
  debug(slug, t) {
    renderFrame(slug, t);
    const boxes = {};
    for (const [name, p] of Object.entries(props)) {
      if (!p.visible) continue;
      const box = new THREE.Box3().setFromObject(p);
      boxes[name] = { min: box.min.toArray(), max: box.max.toArray() };
    }
    return { joints: mannequin.joints, cam: window.__camDebug, boxes };
  },
};

renderFrame(EXERCISES[0].slug, 0);
window.studioReady = true;
