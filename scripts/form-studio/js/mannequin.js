import * as THREE from 'three';
import { add, mul, norm, sub } from './math.js';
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
const HIGHLIGHT_TEAL = new THREE.Color(0x3ecf8e);
const HIGHLIGHT_CORAL = new THREE.Color(0xff8f78);
const MUSCLE_PARTS = {
  glutes: ['Lhip', 'Rhip', 'trunk'],
  hamstrings: ['Lthigh', 'Rthigh'],
  quads: ['Lthigh', 'Rthigh', 'Lknee', 'Rknee'],
  calves: ['Lshin', 'Rshin'],
  lats: ['trunk'],
  back: ['trunk'],
  shoulders: ['Ldelt', 'Rdelt', 'Lshoulder', 'Rshoulder'],
  'rear-delts': ['Ldelt', 'Rdelt'],
  triceps: ['Lupper', 'Rupper'],
  core: ['trunk'],
  obliques: ['trunk'],
  chest: ['trunk'],
  hips: ['Lhip', 'Rhip'],
};
const MUSCLE_TINT = {
  glutes: HIGHLIGHT_TEAL,
  hamstrings: HIGHLIGHT_TEAL,
  quads: HIGHLIGHT_CORAL,
  calves: HIGHLIGHT_CORAL,
  lats: HIGHLIGHT_TEAL,
  back: HIGHLIGHT_TEAL,
  shoulders: HIGHLIGHT_CORAL,
  'rear-delts': HIGHLIGHT_CORAL,
  triceps: HIGHLIGHT_CORAL,
  core: HIGHLIGHT_TEAL,
  obliques: HIGHLIGHT_TEAL,
  chest: HIGHLIGHT_CORAL,
  hips: HIGHLIGHT_TEAL,
};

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

export class Mannequin {
  constructor() {
    this.root = new THREE.Group();
    this.skin = physical(SKIN);
    this.skinDeep = physical(SKIN_DEEP);
    this.shoeMat = matte(SHOE, { roughness: 0.62 });
    this.soleMat = matte(SOLE, { roughness: 0.7 });
    this.skinParts = [];
    this.partMeshes = {};

    this.trunk = this.skinMesh(mesh(this.buildTrunk(), this.skin), 'trunk');
    this.neck = this.skinMesh(mesh(new THREE.CapsuleGeometry(0.046, 0.08, 6, 16), this.skin), 'neck');
    this.head = this.buildHead();
    this.root.add(this.trunk, this.neck, this.head);

    this.sides = {};
    for (const side of ['L', 'R']) {
      const sign = side === 'L' ? -1 : 1;
      const thigh = this.skinMesh(mesh(limbGeometry(BODY.thigh, [
        { t: 0, rx: 0.078, rz: 0.082 },
        { t: 0.18, rx: 0.086, rz: 0.09 },
        { t: 0.45, rx: 0.08, rz: 0.078 },
        { t: 0.78, rx: 0.062, rz: 0.06 },
        { t: 1, rx: 0.052, rz: 0.05 },
      ]), this.skin), `${side}thigh`);
      thigh.userData.restLength = BODY.thigh;
      const shin = this.skinMesh(mesh(limbGeometry(BODY.shin, [
        { t: 0, rx: 0.05, rz: 0.05 },
        { t: 0.22, rx: 0.058, rz: 0.062, z: -0.006 },
        { t: 0.55, rx: 0.046, rz: 0.044 },
        { t: 1, rx: 0.034, rz: 0.034 },
      ]), this.skin), `${side}shin`);
      shin.userData.restLength = BODY.shin;
      const upper = this.skinMesh(mesh(limbGeometry(BODY.upperArm, [
        { t: 0, rx: 0.05, rz: 0.052 },
        { t: 0.22, rx: 0.052, rz: 0.05 },
        { t: 0.7, rx: 0.04, rz: 0.04 },
        { t: 1, rx: 0.034, rz: 0.034 },
      ]), this.skin), `${side}upper`);
      upper.userData.restLength = BODY.upperArm;
      const fore = this.skinMesh(mesh(limbGeometry(BODY.forearm, [
        { t: 0, rx: 0.036, rz: 0.034 },
        { t: 0.28, rx: 0.038, rz: 0.034 },
        { t: 1, rx: 0.026, rz: 0.024 },
      ]), this.skin), `${side}fore`);
      fore.userData.restLength = BODY.forearm;

      const shoulder = this.skinMesh(sphere(0.068, this.skin, 1.18, 0.98, 1.08), `${side}shoulder`);
      const elbow = this.skinMesh(sphere(0.040, this.skin), `${side}elbow`);
      const hip = this.skinMesh(sphere(0.078, this.skin, 1.08, 0.95, 1.05), `${side}hip`);
      const knee = this.skinMesh(sphere(0.054, this.skin, 1.05, 0.95, 1.08), `${side}knee`);
      const ankle = this.skinMesh(sphere(0.036, this.skin), `${side}ankle`);
      const hand = makeHand(this.skin, side);
      this.ownSkin(hand);
      const shoe = makeShoe(this.shoeMat, this.soleMat);
      const delt = this.skinMesh(sphere(0.064, this.skin, 1.22, 0.88, 1.08), `${side}delt`);

      this.root.add(thigh, shin, upper, fore, shoulder, elbow, hip, knee, ankle, hand, shoe, delt);
      this.sides[side] = {
        sign, thigh, shin, upper, fore, shoulder, elbow, hip, knee, ankle, hand, shoe, delt,
      };
    }

    this.joints = {};
    this.glow = 0;
    this.active = [];
  }

  skinMesh(obj, name) {
    const material = this.skin.clone();
    material.userData.baseColor = this.skin.color.clone();
    obj.material = material;
    this.skinParts.push(material);
    if (name) this.partMeshes[name] = obj;
    return obj;
  }

  ownSkin(node) {
    node.traverse((child) => {
      if (!child.isMesh || child.material !== this.skin) return;
      const material = this.skin.clone();
      material.userData.baseColor = this.skin.color.clone();
      child.material = material;
      this.skinParts.push(material);
    });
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
    const earL = sphere(0.020, this.skin, 0.42, 1, 0.7);
    earL.position.set(-0.094, 0.0, 0);
    const earR = sphere(0.020, this.skin, 0.42, 1, 0.7);
    earR.position.set(0.094, 0.0, 0);
    g.add(skull, jaw, earL, earR);
    this.ownSkin(g);
    return g;
  }

  setMuscles(names, glow) {
    this.active = names;
    this.glow = glow;
    for (const material of this.skinParts) {
      material.color.copy(material.userData.baseColor);
      material.emissive.setRGB(0, 0, 0);
      material.emissiveIntensity = 0;
    }
    const amount = 0.16 + glow * 0.18;
    for (const name of names) {
      const parts = MUSCLE_PARTS[name];
      const tint = MUSCLE_TINT[name];
      if (!parts || !tint) continue;
      for (const part of parts) {
        const obj = this.partMeshes[part];
        if (!obj) continue;
        const material = obj.material;
        material.color.copy(material.userData.baseColor).lerp(tint, amount);
        material.emissive.copy(tint);
        material.emissiveIntensity = 0.08 + glow * 0.16;
      }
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

    const shift = pose.headShift || { x: 0, y: 0, z: 0 };
    const headPos = add(add(neckBase, mul(spineUp, 0.15)), shift);
    this.neck.position.x += (shift.x || 0) * 0.45;
    this.neck.position.y += (shift.y || 0) * 0.45;
    this.neck.position.z += (shift.z || 0) * 0.45;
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

    this.joints = joints;
    return joints;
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
