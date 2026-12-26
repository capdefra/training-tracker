import * as THREE from 'three';
import { add, mix, mul, norm, sub } from './math.js';
import { solveTwoBone } from './ik.js';

export const BODY = {
  height: 1.78,
  thigh: 0.42,
  shin: 0.40,
  upperArm: 0.30,
  forearm: 0.265,
  shoulderW: 0.195,
  hipW: 0.105,
  ankleH: 0.078,
  pelvisY: 0.92,
};

const SKIN = 0xc5ced6;
const SKIN_DEEP = 0xa8b3be;
const SHOE = 0x2c3440;
const SOLE = 0x6a7582;
const HAIR = 0x5a6470;

function matte(color, extras = {}) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness: 0.52,
    metalness: 0.06,
    ...extras,
  });
}

function physical(color) {
  return new THREE.MeshPhysicalMaterial({
    color,
    roughness: 0.46,
    metalness: 0.04,
    clearcoat: 0.18,
    clearcoatRoughness: 0.42,
    sheen: 0.22,
    sheenColor: new THREE.Color(0xc5ced8),
    sheenRoughness: 0.55,
  });
}

function loft(rings, segs = 28) {
  const positions = [];
  const uvs = [];
  const indices = [];
  for (let i = 0; i < rings.length; i++) {
    const r = rings[i];
    for (let j = 0; j <= segs; j++) {
      const a = (j / segs) * Math.PI * 2;
      const cx = Math.cos(a);
      const cz = Math.sin(a);
      const x = (r.x || 0) + cx * r.rx;
      const y = r.y;
      const z = (r.z || 0) + cz * r.rz;
      positions.push(x, y, z);
      uvs.push(j / segs, i / (rings.length - 1));
    }
  }
  const stride = segs + 1;
  for (let i = 0; i < rings.length - 1; i++) {
    for (let j = 0; j < segs; j++) {
      const a = i * stride + j;
      const b = a + stride;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function limbGeometry(length, profile, segs = 22) {
  const rings = profile.map((p) => ({
    y: p.t * length,
    rx: p.rx,
    rz: p.rz ?? p.rx,
    x: p.x || 0,
    z: p.z || 0,
  }));
  return loft(rings, segs);
}

function mesh(geo, material, cast = true) {
  const m = new THREE.Mesh(geo, material);
  m.castShadow = cast;
  m.receiveShadow = true;
  return m;
}

function sphere(r, material, sx = 1, sy = 1, sz = 1) {
  const m = mesh(new THREE.SphereGeometry(r, 22, 16), material);
  m.scale.set(sx, sy, sz);
  return m;
}

const Y_AXIS = new THREE.Vector3(0, 1, 0);
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _d = new THREE.Vector3();

function placeAlong(obj, from, to) {
  _a.set(from.x, from.y, from.z);
  _b.set(to.x, to.y, to.z);
  _d.copy(_b).sub(_a);
  const length = _d.length() || 1e-4;
  obj.position.copy(_a);
  obj.quaternion.setFromUnitVectors(Y_AXIS, _d.multiplyScalar(1 / length));
  obj.scale.set(1, length / (obj.userData.restLength || length), 1);
}

function makeHand(material, side) {
  const g = new THREE.Group();
  const palm = mesh(new THREE.SphereGeometry(0.038, 16, 12), material);
  palm.scale.set(0.95, 0.72, 1.15);
  g.add(palm);
  const sign = side === 'L' ? -1 : 1;
  for (let i = 0; i < 4; i++) {
    const f = mesh(new THREE.CapsuleGeometry(0.009, 0.038, 4, 8), material);
    f.position.set(sign * (-0.018 + i * 0.013), -0.012, 0.034);
    f.rotation.x = 0.55;
    g.add(f);
  }
  const thumb = mesh(new THREE.CapsuleGeometry(0.01, 0.028, 4, 8), material);
  thumb.position.set(sign * -0.032, -0.004, 0.01);
  thumb.rotation.set(0.4, 0, sign * 0.9);
  g.add(thumb);
  g.userData.grip = (amount) => {
    const curl = 0.55 + amount * 0.7;
    g.children.forEach((ch, idx) => {
      if (idx >= 1 && idx <= 4) ch.rotation.x = curl;
    });
  };
  return g;
}

function makeShoe(material, soleMat) {
  const g = new THREE.Group();
  const upper = mesh(new THREE.SphereGeometry(0.055, 18, 14), material);
  upper.scale.set(0.78, 0.52, 1.55);
  upper.position.set(0, 0.028, 0.03);
  const toe = mesh(new THREE.SphereGeometry(0.038, 14, 10), material);
  toe.scale.set(0.95, 0.7, 1.05);
  toe.position.set(0, 0.022, 0.105);
  const heel = mesh(new THREE.SphereGeometry(0.036, 14, 10), material);
  heel.scale.set(0.9, 0.75, 0.8);
  heel.position.set(0, 0.026, -0.045);
  const sole = mesh(new THREE.SphereGeometry(0.05, 16, 10), soleMat);
  sole.scale.set(0.82, 0.18, 1.7);
  sole.position.set(0, 0.006, 0.03);
  g.add(upper, toe, heel, sole);
  return g;
}

function muscleMat(color) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness: 0.4,
    metalness: 0.04,
    emissive: color,
    emissiveIntensity: 0.18,
    transparent: true,
    opacity: 0.0,
    depthWrite: false,
  });
}

export class Mannequin {
  constructor() {
    this.root = new THREE.Group();
    this.skin = physical(SKIN);
    this.skinDeep = physical(SKIN_DEEP);
    this.shoeMat = matte(SHOE, { roughness: 0.62 });
    this.soleMat = matte(SOLE, { roughness: 0.7 });
    this.hairMat = matte(HAIR, { roughness: 0.7 });

    this.trunk = mesh(this.buildTrunk(), this.skin);
    this.neck = mesh(new THREE.CapsuleGeometry(0.046, 0.08, 6, 16), this.skin);
    this.head = this.buildHead();
    this.root.add(this.trunk, this.neck, this.head);

    this.sides = {};
    for (const side of ['L', 'R']) {
      const sign = side === 'L' ? -1 : 1;
      const thigh = mesh(limbGeometry(BODY.thigh, [
        { t: 0, rx: 0.078, rz: 0.082 },
        { t: 0.18, rx: 0.086, rz: 0.09 },
        { t: 0.45, rx: 0.08, rz: 0.078 },
        { t: 0.78, rx: 0.062, rz: 0.06 },
        { t: 1, rx: 0.052, rz: 0.05 },
      ]), this.skin);
      thigh.userData.restLength = BODY.thigh;
      const shin = mesh(limbGeometry(BODY.shin, [
        { t: 0, rx: 0.05, rz: 0.05 },
        { t: 0.22, rx: 0.058, rz: 0.062, z: -0.006 },
        { t: 0.55, rx: 0.046, rz: 0.044 },
        { t: 1, rx: 0.034, rz: 0.034 },
      ]), this.skin);
      shin.userData.restLength = BODY.shin;
      const upper = mesh(limbGeometry(BODY.upperArm, [
        { t: 0, rx: 0.05, rz: 0.052 },
        { t: 0.22, rx: 0.052, rz: 0.05 },
        { t: 0.7, rx: 0.04, rz: 0.04 },
        { t: 1, rx: 0.034, rz: 0.034 },
      ]), this.skin);
      upper.userData.restLength = BODY.upperArm;
      const fore = mesh(limbGeometry(BODY.forearm, [
        { t: 0, rx: 0.036, rz: 0.034 },
        { t: 0.28, rx: 0.038, rz: 0.034 },
        { t: 1, rx: 0.026, rz: 0.024 },
      ]), this.skin);
      fore.userData.restLength = BODY.forearm;

      const shoulder = sphere(0.068, this.skin, 1.18, 0.98, 1.08);
      const elbow = sphere(0.040, this.skin);
      const hip = sphere(0.078, this.skin, 1.08, 0.95, 1.05);
      const knee = sphere(0.054, this.skin, 1.05, 0.95, 1.08);
      const ankle = sphere(0.036, this.skin);
      const hand = makeHand(this.skin, side);
      const shoe = makeShoe(this.shoeMat, this.soleMat);
      const delt = sphere(0.064, this.skin, 1.22, 0.88, 1.08);

      this.root.add(thigh, shin, upper, fore, shoulder, elbow, hip, knee, ankle, hand, shoe, delt);
      this.sides[side] = {
        sign, thigh, shin, upper, fore, shoulder, elbow, hip, knee, ankle, hand, shoe, delt,
      };
    }

    this.muscles = this.buildMuscles();
    this.joints = {};
    this.glow = 0;
    this.active = [];
  }

  buildTrunk() {
    return loft([
      { y: -0.12, rx: 0.118, rz: 0.108, z: -0.012 },
      { y: -0.07, rx: 0.152, rz: 0.132, z: -0.028 },
      { y: -0.02, rx: 0.158, rz: 0.128, z: -0.016 },
      { y: 0.04, rx: 0.150, rz: 0.112, z: 0.000 },
      { y: 0.12, rx: 0.132, rz: 0.100, z: 0.010 },
      { y: 0.20, rx: 0.128, rz: 0.098, z: 0.014 },
      { y: 0.28, rx: 0.146, rz: 0.110, z: 0.022 },
      { y: 0.36, rx: 0.168, rz: 0.120, z: 0.030 },
      { y: 0.43, rx: 0.186, rz: 0.112, z: 0.018 },
      { y: 0.48, rx: 0.198, rz: 0.100, z: 0.006 },
      { y: 0.52, rx: 0.118, rz: 0.078, z: 0.000 },
    ], 36);
  }

  buildHead() {
    const g = new THREE.Group();
    const skull = sphere(0.102, this.skin, 0.94, 1.14, 1.02);
    skull.position.y = 0.018;
    const jaw = sphere(0.068, this.skin, 0.96, 0.72, 0.92);
    jaw.position.set(0, -0.052, 0.018);
    const nose = sphere(0.016, this.skin, 0.7, 1.05, 1.15);
    nose.position.set(0, -0.008, 0.098);
    const hair = sphere(0.100, this.hairMat, 0.96, 0.55, 1.00);
    hair.position.set(0, 0.062, -0.012);
    const earL = sphere(0.020, this.skin, 0.42, 1, 0.7);
    earL.position.set(-0.094, 0.0, 0);
    const earR = sphere(0.020, this.skin, 0.42, 1, 0.7);
    earR.position.set(0.094, 0.0, 0);
    g.add(skull, jaw, nose, hair, earL, earR);
    return g;
  }

  buildMuscles() {
    const groups = {};
    const addGroup = (name, color, builders) => {
      const g = new THREE.Group();
      const material = muscleMat(color);
      for (const meshPart of builders(material)) g.add(meshPart);
      g.userData.material = material;
      g.visible = false;
      this.root.add(g);
      groups[name] = g;
    };

    const teal = 0x3ecf8e;
    const coral = 0xff8f78;

    addGroup('glutes', teal, (m) => {
      const a = sphere(0.07, m, 1.15, 0.85, 0.7);
      const b = sphere(0.07, m, 1.15, 0.85, 0.7);
      a.position.set(-0.07, 0, 0);
      b.position.set(0.07, 0, 0);
      return [a, b];
    });
    addGroup('hamstrings', teal, (m) => [
      mesh(new THREE.CapsuleGeometry(0.038, 0.22, 4, 10), m),
      mesh(new THREE.CapsuleGeometry(0.038, 0.22, 4, 10), m),
    ]);
    addGroup('quads', coral, (m) => [
      mesh(new THREE.CapsuleGeometry(0.042, 0.24, 4, 10), m),
      mesh(new THREE.CapsuleGeometry(0.042, 0.24, 4, 10), m),
    ]);
    addGroup('calves', coral, (m) => [
      mesh(new THREE.CapsuleGeometry(0.032, 0.16, 4, 10), m),
      mesh(new THREE.CapsuleGeometry(0.032, 0.16, 4, 10), m),
    ]);
    addGroup('lats', teal, (m) => {
      const a = sphere(0.08, m, 0.7, 1.3, 0.45);
      const b = sphere(0.08, m, 0.7, 1.3, 0.45);
      a.position.set(-0.1, 0, 0);
      b.position.set(0.1, 0, 0);
      return [a, b];
    });
    addGroup('back', teal, (m) => {
      const a = sphere(0.09, m, 1.4, 0.7, 0.4);
      return [a];
    });
    addGroup('shoulders', coral, (m) => {
      const a = sphere(0.055, m, 1.15, 0.8, 1.05);
      const b = sphere(0.055, m, 1.15, 0.8, 1.05);
      return [a, b];
    });
    addGroup('rear-delts', coral, (m) => {
      const a = sphere(0.045, m, 1.0, 0.75, 0.8);
      const b = sphere(0.045, m, 1.0, 0.75, 0.8);
      return [a, b];
    });
    addGroup('triceps', coral, (m) => [
      mesh(new THREE.CapsuleGeometry(0.028, 0.16, 4, 10), m),
      mesh(new THREE.CapsuleGeometry(0.028, 0.16, 4, 10), m),
    ]);
    addGroup('core', teal, (m) => [sphere(0.08, m, 1.15, 1.2, 0.45)]);
    addGroup('obliques', teal, (m) => {
      const a = sphere(0.05, m, 0.55, 1.2, 0.7);
      const b = sphere(0.05, m, 0.55, 1.2, 0.7);
      a.position.set(-0.12, 0, 0);
      b.position.set(0.12, 0, 0);
      return [a, b];
    });
    addGroup('chest', coral, (m) => [sphere(0.07, m, 1.5, 0.7, 0.45)]);
    addGroup('hips', teal, (m) => [sphere(0.06, m, 1.3, 0.7, 0.8)]);
    return groups;
  }

  setMuscles(names, glow) {
    this.active = names;
    this.glow = glow;
    for (const [name, group] of Object.entries(this.muscles)) {
      const on = names.includes(name);
      const mat = group.userData.material;
      mat.opacity = on ? 0.38 + glow * 0.42 : 0;
      mat.emissiveIntensity = on ? 0.28 + glow * 0.7 : 0;
      group.visible = on;
    }
  }

  /**
   * Pose the figure from a world-space keyframe.
   * pose.feet / pose.hands are targets; IK fills knees and elbows.
   */
  apply(pose) {
    const pelvis = pose.pelvis;
    const yaw = pose.yaw || 0;
    const pitch = pose.pitch || 0;
    const roll = pose.roll || 0;
    const chestPitch = pose.chestPitch ?? pitch * 0.35;
    const chestYaw = pose.chestYaw ?? 0;
    const headPitch = pose.headPitch ?? 0;
    const headYaw = pose.headYaw ?? 0;

    const cy = Math.cos(yaw);
    const sy = Math.sin(yaw);
    const rotY = (p) => ({ x: p.x * cy + p.z * sy, y: p.y, z: -p.x * sy + p.z * cy });

    const trunkPitch = pitch + chestPitch * 0.35;
    // Compose yaw, pitch, then local roll so a face-down or side-lying torso
    // does not hit Euler gimbal lock and tear the joints off the mesh.
    const orient = new THREE.Quaternion()
      .setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw + chestYaw)
      .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), trunkPitch))
      .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), roll));
    const upV = new THREE.Vector3(0, 1, 0).applyQuaternion(orient);
    const rightV = new THREE.Vector3(1, 0, 0).applyQuaternion(orient);
    const spineUp = { x: upV.x, y: upV.y, z: upV.z };
    const trunkRight = { x: rightV.x, y: rightV.y, z: rightV.z };
    this.trunk.position.set(pelvis.x, pelvis.y, pelvis.z);
    this.trunk.quaternion.copy(orient);

    const chest = add(pelvis, mul(spineUp, 0.28));
    const neckBase = add(pelvis, mul(spineUp, 0.52));
    const neckPos = add(neckBase, mul(spineUp, 0.02));
    this.neck.position.set(neckPos.x, neckPos.y, neckPos.z);
    this.neck.quaternion.copy(orient);

    const headPos = add(neckBase, mul(spineUp, 0.15));
    const headQ = orient.clone().multiply(
      new THREE.Quaternion().setFromEuler(new THREE.Euler(headPitch, headYaw, 0, 'XYZ')),
    );
    this.head.position.set(headPos.x, headPos.y, headPos.z);
    this.head.quaternion.copy(headQ);

    const joints = { pelvis, chest, head: headPos };

    for (const side of ['L', 'R']) {
      const s = this.sides[side];
      const hip = add(pelvis, add(mul(spineUp, -0.03), mul(trunkRight, s.sign * BODY.hipW)));
      const shoulder = add(pelvis, add(mul(spineUp, 0.47), mul(trunkRight, s.sign * BODY.shoulderW)));

      const foot = pose.feet[side];
      const ankle = { x: foot.x, y: foot.y + BODY.ankleH, z: foot.z };
      const kneePole = pose.kneePole?.[side] || add(hip, rotY({ x: s.sign * 0.05, y: -0.1, z: 0.45 }));
      const leg = solveTwoBone(hip, ankle, kneePole, BODY.thigh, BODY.shin);

      const handT = pose.hands[side];
      const elbowPole = pose.elbowPole?.[side] || add(shoulder, rotY({ x: s.sign * 0.35, y: -0.1, z: -0.25 }));
      const arm = solveTwoBone(shoulder, handT, elbowPole, BODY.upperArm, BODY.forearm);

      placeAlong(s.thigh, hip, leg.mid);
      placeAlong(s.shin, leg.mid, leg.end);
      placeAlong(s.upper, shoulder, arm.mid);
      placeAlong(s.fore, arm.mid, arm.end);

      s.hip.position.set(hip.x, hip.y, hip.z);
      s.knee.position.set(leg.mid.x, leg.mid.y, leg.mid.z);
      s.ankle.position.set(leg.end.x, leg.end.y, leg.end.z);
      s.shoulder.position.set(shoulder.x, shoulder.y, shoulder.z);
      s.delt.position.set(shoulder.x, shoulder.y + 0.01, shoulder.z);
      s.elbow.position.set(arm.mid.x, arm.mid.y, arm.mid.z);

      // Keep the shoe on the solved ankle so a clamped leg cannot leave the
      // shoe behind on the floor or the bench.
      s.shoe.position.set(leg.end.x, leg.end.y - BODY.ankleH, leg.end.z);
      s.shoe.rotation.set(foot.pitch || 0, foot.yaw ?? yaw, foot.roll || 0);

      s.hand.position.set(arm.end.x, arm.end.y, arm.end.z);
      const armDir = norm(sub(arm.end, arm.mid));
      s.hand.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), new THREE.Vector3(armDir.x, armDir.y, armDir.z));
      s.hand.userData.grip(pose.grip?.[side] ?? 0.15);

      joints[`${side}Hip`] = hip;
      joints[`${side}Knee`] = leg.mid;
      joints[`${side}Ankle`] = leg.end;
      joints[`${side}Shoulder`] = shoulder;
      joints[`${side}Elbow`] = arm.mid;
      joints[`${side}Hand`] = arm.end;
      joints[`${side}Foot`] = foot;
    }

    this.placeMuscles(joints);
    this.joints = joints;
    return joints;
  }

  placeMuscles(j) {
    const g = this.muscles;
    const put = (obj, p) => obj.position.set(p.x, p.y, p.z);
    if (g.glutes.visible) {
      g.glutes.position.copy(this.trunk.position);
      g.glutes.quaternion.copy(this.trunk.quaternion);
      g.glutes.children[0].position.set(-0.07, -0.04, -0.10);
      g.glutes.children[1].position.set(0.07, -0.04, -0.10);
    }
    if (g.hamstrings.visible) {
      placeAlong(g.hamstrings.children[0], mix(j.LHip, j.LKnee, 0.15), mix(j.LHip, j.LKnee, 0.85));
      placeAlong(g.hamstrings.children[1], mix(j.RHip, j.RKnee, 0.15), mix(j.RHip, j.RKnee, 0.85));
      g.hamstrings.children[0].translateZ(-0.03);
      g.hamstrings.children[1].translateZ(-0.03);
    }
    if (g.quads.visible) {
      placeAlong(g.quads.children[0], mix(j.LHip, j.LKnee, 0.12), mix(j.LHip, j.LKnee, 0.88));
      placeAlong(g.quads.children[1], mix(j.RHip, j.RKnee, 0.12), mix(j.RHip, j.RKnee, 0.88));
    }
    if (g.calves.visible) {
      placeAlong(g.calves.children[0], mix(j.LKnee, j.LAnkle, 0.15), mix(j.LKnee, j.LAnkle, 0.7));
      placeAlong(g.calves.children[1], mix(j.RKnee, j.RAnkle, 0.15), mix(j.RKnee, j.RAnkle, 0.7));
    }
    if (g.lats.visible) {
      g.lats.position.copy(this.trunk.position);
      g.lats.quaternion.copy(this.trunk.quaternion);
      g.lats.children[0].position.set(-0.11, 0.34, -0.09);
      g.lats.children[1].position.set(0.11, 0.34, -0.09);
    }
    if (g.back.visible) {
      g.back.position.copy(this.trunk.position);
      g.back.quaternion.copy(this.trunk.quaternion);
      g.back.children[0].position.set(0, 0.38, -0.10);
    }
    if (g.shoulders.visible) {
      put(g.shoulders.children[0], j.LShoulder);
      put(g.shoulders.children[1], j.RShoulder);
    }
    if (g['rear-delts'].visible) {
      put(g['rear-delts'].children[0], add(j.LShoulder, { x: 0, y: 0, z: -0.03 }));
      put(g['rear-delts'].children[1], add(j.RShoulder, { x: 0, y: 0, z: -0.03 }));
    }
    if (g.triceps.visible) {
      placeAlong(g.triceps.children[0], mix(j.LShoulder, j.LElbow, 0.2), mix(j.LShoulder, j.LElbow, 0.85));
      placeAlong(g.triceps.children[1], mix(j.RShoulder, j.RElbow, 0.2), mix(j.RShoulder, j.RElbow, 0.85));
    }
    if (g.core.visible) {
      g.core.position.copy(this.trunk.position);
      g.core.quaternion.copy(this.trunk.quaternion);
      g.core.children[0].position.set(0, 0.22, 0.10);
    }
    if (g.obliques.visible) {
      g.obliques.position.copy(this.trunk.position);
      g.obliques.quaternion.copy(this.trunk.quaternion);
      g.obliques.children[0].position.set(-0.12, 0.22, 0.02);
      g.obliques.children[1].position.set(0.12, 0.22, 0.02);
    }
    if (g.chest.visible) {
      g.chest.position.copy(this.trunk.position);
      g.chest.quaternion.copy(this.trunk.quaternion);
      g.chest.children[0].position.set(0, 0.38, 0.11);
    }
    if (g.hips.visible) {
      g.hips.position.copy(this.trunk.position);
      g.hips.quaternion.copy(this.trunk.quaternion);
    }
  }

  bounds() {
    const box = new THREE.Box3();
    this.root.updateWorldMatrix(true, true);
    this.root.traverse((obj) => {
      if (!obj.isMesh || !obj.visible) return;
      let p = obj.parent;
      while (p) {
        if (!p.visible) return;
        p = p.parent;
      }
      const geo = obj.geometry;
      if (!geo.boundingBox) geo.computeBoundingBox();
      const b = geo.boundingBox.clone().applyMatrix4(obj.matrixWorld);
      box.union(b);
    });
    return box;
  }
}
