import { BODY } from './mannequin.js';
import { breath, cycle, lerp, mix, repAmount, v3 } from './math.js';

const STAND_Y = BODY.pelvisY;
const REACH = BODY.upperArm + BODY.forearm - 0.015;

function feet(lx, lz, rx, rz, ly = 0, ry = 0, extraL = {}, extraR = {}) {
  return {
    L: { x: lx, y: ly, z: lz, yaw: extraL.yaw, pitch: extraL.pitch, roll: extraL.roll },
    R: { x: rx, y: ry, z: rz, yaw: extraR.yaw, pitch: extraR.pitch, roll: extraR.roll },
  };
}

function handsAt(lx, ly, lz, rx, ry, rz) {
  return { L: v3(lx, ly, lz), R: v3(rx, ry, rz) };
}

function hangHands(pelvis, yaw = 0, drop = 0.10) {
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const side = (s) => ({
    x: pelvis.x + s * 0.20 * cy + 0.02 * sy,
    y: pelvis.y - drop,
    z: pelvis.z - s * 0.20 * sy + 0.03 * cy,
  });
  return { L: side(-1), R: side(1) };
}

function dbPair(hands, extra = {}) {
  return {
    dbL: { x: hands.L.x, y: hands.L.y, z: hands.L.z, ...extra },
    dbR: { x: hands.R.x, y: hands.R.y, z: hands.R.z, ...extra },
  };
}

function pose(extras = {}) {
  const pelvis = extras.pelvis || v3(0, STAND_Y, 0);
  const yaw = extras.yaw ?? 0.2;
  return {
    pelvis,
    yaw,
    pitch: extras.pitch ?? 0.04,
    roll: extras.roll ?? 0,
    chestPitch: extras.chestPitch ?? 0.02,
    chestYaw: extras.chestYaw ?? 0,
    headPitch: extras.headPitch ?? -0.02,
    headYaw: extras.headYaw ?? 0,
    feet: extras.feet || feet(-0.12, 0.04, 0.12, -0.02),
    hands: extras.hands || hangHands(pelvis, yaw),
    grip: extras.grip || { L: 0.18, R: 0.18 },
    kneePole: extras.kneePole,
    straightKnee: extras.straightKnee,
    elbowPole: extras.elbowPole,
    props: extras.props || {},
    glow: extras.glow ?? 0.45,
  };
}

function frontPoles() {
  return {
    L: v3(-0.16, 0.42, 0.5),
    R: v3(0.16, 0.42, 0.5),
  };
}

export const EXERCISES = [];
function addEx(spec) {
  EXERCISES.push(spec);
}

addEx({
  slug: 'kettlebell-swing',
  muscles: ['glutes', 'hamstrings', 'hips'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 62, elevation: 6, fill: 0.74 },
  pose(t) {
    const hinge = cycle(t);
    const lock = 1 - hinge;
    const pitch = lerp(0.04, 1.02, hinge);
    const pelvis = v3(0, lerp(STAND_Y, 0.76, hinge), lerp(0.02, -0.14, hinge));
    const yaw = 0.10;
    const shoulderY = pelvis.y + 0.47 * Math.cos(pitch);
    const shoulderZ = pelvis.z + 0.47 * Math.sin(pitch);
    const handsY = lerp(shoulderY + 0.04, 0.48, hinge);
    const handsZ = lerp(shoulderZ + REACH * 0.98, 0.02, hinge);
    const hands = handsAt(-0.035, handsY, handsZ, 0.035, handsY, handsZ);
    return pose({
      pelvis, yaw, pitch, chestPitch: 0.02,
      feet: feet(-0.16, 0.04, 0.16, -0.02),
      hands, grip: { L: 0.95, R: 0.95 },
      kneePole: frontPoles(),
      elbowPole: { L: v3(-0.16, handsY - 0.08, handsZ - 0.28), R: v3(0.16, handsY - 0.08, handsZ - 0.28) },
      props: { kb: { x: 0, y: handsY - 0.11, z: handsZ, rx: lerp(0.0, 0.35, hinge) } },
      glow: 0.28 + 0.72 * lock,
    });
  },
});

addEx({
  slug: 'single-leg-romanian-deadlift',
  muscles: ['hamstrings', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 68, elevation: 6, fill: 0.74 },
  pose(t) {
    const d = repAmount(t, 0.42, 0.10, 0.30);
    const pitch = lerp(0.06, 1.18, d);
    const pelvis = v3(0.04, lerp(STAND_Y, 0.82, d), lerp(0.0, -0.04, d));
    const yaw = 0.08;
    const stance = { x: 0.08, y: 0, z: 0.04 };
    const free = {
      x: 0.00,
      y: lerp(0.0, 0.80, d),
      z: lerp(-0.08, -0.78, d),
      pitch: lerp(0, 0.85, d),
    };
    const handY = lerp(0.78, 0.36, d);
    const hands = handsAt(-0.02, handY, 0.16, 0.12, handY + 0.02, 0.10);
    return pose({
      pelvis, yaw, pitch,
      feet: { L: free, R: stance },
      hands, grip: { L: 0.9, R: 0.9 },
      kneePole: { L: v3(0.00, lerp(0.48, 0.84, d), lerp(-0.18, -0.42, d)), R: v3(0.14, 0.42, 0.44) },
      props: { dbL: { x: hands.L.x, y: hands.L.y, z: hands.L.z }, dbR: { x: hands.R.x, y: hands.R.y, z: hands.R.z } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'wall-sit',
  muscles: ['quads'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 74, elevation: 4, fill: 0.76 },
  pose(t) {
    const b = breath(t);
    // Wall slab is 0.10 thick; after ry=π/2 the athlete-facing face sits at wallZ+0.05.
    // A slight backward lean puts the head, shoulder blades, and glutes on one plane
    // so the wall can sit just behind that plane with no intersection.
    const pelvisZ = -0.18;
    // Rearmost contact after the lean is the head/glute plane near z=-0.337.
    // Slab face sits just behind that plane: wallZ + 0.05 = -0.339.
    const wallZ = -0.389;
    const pelvis = v3(0, 0.50 + b * 0.003, pelvisZ);
    const yaw = 0.04;
    const ft = feet(-0.13, pelvis.z + 0.42, 0.13, pelvis.z + 0.42);
    const hands = handsAt(-0.10, 0.54, pelvis.z + 0.30, 0.10, 0.54, pelvis.z + 0.30);
    return pose({
      pelvis, yaw, pitch: -0.08, chestPitch: 0.0, headPitch: 0.04,
      feet: ft, hands,
      kneePole: { L: v3(-0.13, 0.50, pelvis.z + 0.72), R: v3(0.13, 0.50, pelvis.z + 0.72) },
      props: { wall: { x: 0, z: wallZ, ry: Math.PI / 2 } },
      glow: 0.52 + 0.28 * b,
    });
  },
});

addEx({
  slug: 'one-arm-dumbbell-row',
  muscles: ['lats', 'back'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 48, elevation: 12, fill: 0.74 },
  pose(t) {
    const d = repAmount(t);
    const pelvis = v3(0.04, 0.76, -0.08);
    const yaw = 0.06;
    const pitch = 1.28;
    const bench = { x: 0.0, y: 0, z: 0.02, ry: 0 };
    const support = v3(-0.04, 0.52, 0.28);
    const hang = v3(0.22, 0.28, 0.10);
    const row = v3(0.18, 0.78, -0.02);
    const pull = mix(hang, row, d);
    return pose({
      pelvis, yaw, pitch, chestPitch: 0.0,
      feet: {
        L: { x: -0.06, y: 0.50, z: -0.22 },
        R: { x: 0.22, y: 0, z: -0.36 },
      },
      hands: { L: support, R: pull },
      grip: { L: 0.2, R: 0.95 },
      kneePole: { L: v3(-0.06, 0.58, 0.10), R: v3(0.26, 0.34, -0.08) },
      elbowPole: { L: v3(-0.18, 0.64, 0.16), R: v3(0.38, 0.62, -0.18) },
      props: { bench, dbR: { x: pull.x, y: pull.y, z: pull.z } },
      glow: 0.25 + 0.75 * d,
    });
  },
});

addEx({
  slug: 'lateral-lunge',
  muscles: ['quads', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 22, elevation: 7, fill: 0.74 },
  pose(t) {
    const d = repAmount(t);
    // Trailing left leg stays long and nearly straight; the right hip sits back
    // into a deep bend with the lunging foot flat on the floor.
    const pelvis = v3(lerp(0, 0.28, d), lerp(STAND_Y, 0.60, d), lerp(0.02, -0.02, d));
    const yaw = 0.04;
    // Trailing foot slides out as the hips drop so the locked leg stays planted.
    const trailX = lerp(-0.14, -0.50, d);
    const leadX = lerp(0.14, 0.54, d);
    const ft = feet(trailX, 0.0, leadX, 0.06);
    const hands = handsAt(pelvis.x - 0.12, pelvis.y + 0.06, 0.12, pelvis.x + 0.10, pelvis.y + 0.06, 0.12);
    return pose({
      pelvis, yaw, pitch: 0.10 + 0.08 * d, roll: 0.12 * d,
      feet: ft, hands,
      straightKnee: { L: true, R: false },
      kneePole: {
        L: v3(trailX, 0.40, 0.20),
        R: v3(leadX + 0.04, lerp(0.42, 0.22, d), 0.52),
      },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'bulgarian-split-squat',
  muscles: ['quads', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 58, elevation: 7, fill: 0.74 },
  pose(t) {
    const d = repAmount(t);
    const pelvis = v3(0.02, lerp(0.86, 0.64, d), lerp(0.12, 0.06, d));
    const yaw = 0.18;
    const hands = hangHands(pelvis, yaw, 0.10);
    return pose({
      pelvis, yaw, pitch: 0.10,
      feet: {
        // Rear foot rests laces-down on the bench, toe pointing back and down.
        L: { x: -0.04, y: 0.56, z: -0.40, pitch: 1.45, yaw: Math.PI },
        R: { x: 0.10, y: 0, z: 0.34 },
      },
      hands, grip: { L: 0.85, R: 0.85 },
      kneePole: { L: v3(-0.08, lerp(0.46, 0.22, d), -0.18), R: v3(0.14, 0.36, 0.62) },
      props: { bench: { x: -0.02, y: 0, z: -0.52, ry: 0 }, ...dbPair(hands) },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'step-up',
  muscles: ['quads', 'glutes'],
  keys: [0.08, 0.39, 0.62, 0.92],
  camera: { azimuth: 50, elevation: 8, fill: 0.74 },
  pose(t) {
    const boxTop = 0.45;
    let pelvisY = STAND_Y;
    let pelvisZ = -0.18;
    let lead = { x: 0.10, y: 0, z: 0.02 };
    let trail = { x: -0.10, y: 0, z: -0.16 };
    if (t < 0.18) {
      // stand
    } else if (t < 0.40) {
      const u = (t - 0.18) / 0.22;
      lead = { x: 0.10, y: lerp(0, boxTop, u), z: lerp(0.02, 0.22, u) };
    } else if (t < 0.58) {
      const u = (t - 0.40) / 0.18;
      pelvisY = lerp(STAND_Y, STAND_Y + boxTop, u);
      pelvisZ = lerp(-0.18, 0.18, u);
      lead = { x: 0.10, y: boxTop, z: 0.22 };
      trail = { x: -0.10, y: lerp(0, boxTop, u), z: lerp(-0.16, 0.10, u) };
    } else if (t < 0.72) {
      pelvisY = STAND_Y + boxTop;
      pelvisZ = 0.18;
      lead = { x: 0.10, y: boxTop, z: 0.22 };
      trail = { x: -0.10, y: boxTop, z: 0.10 };
    } else if (t < 0.88) {
      const u = (t - 0.72) / 0.16;
      pelvisY = lerp(STAND_Y + boxTop, STAND_Y, u);
      pelvisZ = lerp(0.18, -0.18, u);
      lead = { x: 0.10, y: boxTop, z: 0.22 };
      trail = { x: -0.10, y: lerp(boxTop, 0, u), z: lerp(0.10, -0.16, u) };
    } else {
      const u = (t - 0.88) / 0.12;
      lead = { x: 0.10, y: lerp(boxTop, 0, u), z: lerp(0.22, 0.02, u) };
    }
    const pelvis = v3(0, pelvisY, pelvisZ);
    const hands = hangHands(pelvis, 0.16, 0.10);
    return pose({
      pelvis, yaw: 0.16, pitch: 0.06,
      feet: { L: trail, R: lead },
      hands, grip: { L: 0.85, R: 0.85 },
      kneePole: frontPoles(),
      props: { box: { x: 0, z: 0.28 }, ...dbPair(hands) },
      glow: 0.35 + 0.5 * (pelvisY > STAND_Y + 0.1 ? 1 : 0.4),
    });
  },
});

addEx({
  slug: 'dumbbell-romanian-deadlift',
  muscles: ['hamstrings', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 64, elevation: 6, fill: 0.74 },
  pose(t) {
    const d = repAmount(t, 0.44, 0.10, 0.30);
    const pitch = lerp(0.06, 1.08, d);
    const pelvis = v3(0, lerp(STAND_Y, 0.80, d), lerp(0, -0.08, d));
    const yaw = 0.1;
    const handY = lerp(0.78, 0.36, d);
    const hands = handsAt(-0.12, handY, 0.16, 0.12, handY, 0.16);
    return pose({
      pelvis, yaw, pitch,
      feet: feet(-0.13, 0.03, 0.13, -0.02),
      hands, grip: { L: 0.9, R: 0.9 },
      kneePole: frontPoles(),
      props: dbPair(hands),
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'side-plank',
  muscles: ['core', 'obliques'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 38, elevation: 9, fill: 0.74 },
  pose(t) {
    const b = breath(t);
    const lift = 0.012 * b;
    // yaw 90, roll 90: spine along +Z, left side down, chest toward +X.
    const pelvis = v3(0.0, 0.30 + lift, 0.02);
    return pose({
      pelvis, yaw: Math.PI / 2, pitch: 0.0, roll: Math.PI / 2, chestPitch: 0.0,
      feet: {
        L: { x: 0.00, y: 0.20, z: -0.76, yaw: Math.PI / 2, roll: Math.PI / 2 },
        R: { x: 0.02, y: 0.30, z: -0.74, yaw: Math.PI / 2, roll: Math.PI / 2 },
      },
      hands: {
        L: v3(0.24, 0.045, 0.58),
        R: v3(0.08, 0.96 + lift, 0.16),
      },
      kneePole: { L: v3(-0.22, 0.22, -0.38), R: v3(0.24, 0.34, -0.36) },
      elbowPole: { L: v3(0.20, 0.05, 0.46), R: v3(0.10, 0.70, 0.16) },
      props: { mat: { x: 0, z: 0 } },
      glow: 0.48 + 0.32 * b,
    });
  },
});

addEx({
  slug: 'chest-supported-row',
  muscles: ['lats', 'back', 'rear-delts'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 58, elevation: 8, fill: 0.74 },
  pose(t) {
    const d = repAmount(t, 0.34, 0.12, 0.36);
    // Incline pad normal after rotation.x = -0.42. Shift the athlete out along
    // that normal so the chest rests on the pad instead of intersecting it.
    const nY = Math.cos(-0.42);
    const nZ = Math.sin(-0.42);
    const lift = 0.255;
    const pelvis = v3(0, 0.40 + nY * lift, -0.22 + nZ * lift);
    const hangL = v3(-0.16, 0.26, 0.22);
    const hangR = v3(0.16, 0.26, 0.22);
    const rowL = v3(-0.18, pelvis.y + 0.16, pelvis.z + 0.28);
    const rowR = v3(0.18, pelvis.y + 0.16, pelvis.z + 0.28);
    const hands = { L: mix(hangL, rowL, d), R: mix(hangR, rowR, d) };
    return pose({
      pelvis, yaw: 0.0, pitch: 1.15, chestPitch: 0.0, headPitch: 0.12,
      feet: feet(-0.12, -0.96, 0.12, -0.98),
      hands, grip: { L: 0.92, R: 0.92 },
      kneePole: { L: v3(-0.14, 0.30, -0.56), R: v3(0.14, 0.30, -0.56) },
      elbowPole: { L: v3(-0.38, pelvis.y + 0.02, 0.18), R: v3(0.38, pelvis.y + 0.02, 0.18) },
      props: { incline: { x: 0, z: 0.02, ry: 0 }, ...dbPair(hands) },
      glow: 0.25 + 0.75 * d,
    });
  },
});

addEx({
  slug: 'standing-calf-raise',
  muscles: ['calves'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 78, elevation: 3, fill: 0.91 },
  pose(t) {
    const d = repAmount(t, 0.34, 0.16, 0.30);
    const rise = 0.09 * d;
    const pelvis = v3(0, STAND_Y + rise, 0);
    return pose({
      pelvis, yaw: 0.22, pitch: 0.03,
      feet: feet(-0.10, 0.045 * d, 0.10, 0.045 * d, 0.045 * d, 0.045 * d, { pitch: 0.95 * d }, { pitch: 0.95 * d }),
      hands: hangHands(pelvis, 0.22),
      kneePole: frontPoles(),
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'half-kneeling-one-arm-overhead-press',
  muscles: ['shoulders', 'triceps'],
  keys: [0.02, 0.18, 0.38, 0.70],
  camera: { azimuth: 40, elevation: 6, fill: 0.72 },
  pose(t) {
    const d = repAmount(t, 0.34, 0.08, 0.38);
    const pelvis = v3(0, 0.58, 0);
    const rack = v3(0.16, 0.78, 0.10);
    const lock = v3(0.10, 1.52, 0.00);
    const press = mix(rack, lock, d);
    return pose({
      pelvis, yaw: 0.2, pitch: 0.04,
      feet: {
        L: { x: -0.10, y: 0, z: -0.28 },
        R: { x: 0.12, y: 0, z: 0.22 },
      },
      hands: { L: v3(-0.18, 0.52, 0.06), R: press },
      grip: { L: 0.15, R: 0.9 },
      kneePole: { L: v3(-0.12, 0.12, -0.05), R: v3(0.14, 0.32, 0.5) },
      props: { dbR: { x: press.x, y: press.y, z: press.z } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'rear-delt-raise',
  muscles: ['rear-delts', 'shoulders'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 70, elevation: 8, fill: 0.74 },
  pose(t) {
    const d = repAmount(t);
    const pitch = 0.72;
    const pelvis = v3(0, 0.82, -0.04);
    const hang = 0.55;
    const hands = handsAt(
      lerp(-0.10, -0.42, d), lerp(hang, 1.05, d), lerp(0.16, -0.08, d),
      lerp(0.10, 0.42, d), lerp(hang, 1.05, d), lerp(0.16, -0.08, d),
    );
    return pose({
      pelvis, yaw: 0.1, pitch,
      feet: feet(-0.12, 0.04, 0.12, -0.02),
      hands, grip: { L: 0.88, R: 0.88 },
      kneePole: frontPoles(),
      props: dbPair(hands),
      glow: 0.25 + 0.75 * d,
    });
  },
});

addEx({
  slug: 'overhead-triceps-extension',
  muscles: ['triceps'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 70, elevation: 7, fill: 0.86 },
  pose(t) {
    const d = repAmount(t, 0.42, 0.08, 0.32);
    const pelvis = v3(0, STAND_Y, 0);
    const up = v3(0.0, STAND_Y + 0.46 + REACH * 0.9, 0.02);
    const down = v3(0.0, STAND_Y + 0.58, -0.22);
    const hold = mix(up, down, d);
    return pose({
      pelvis, yaw: 0.28, pitch: 0.04,
      feet: feet(-0.12, 0.03, 0.12, -0.02),
      hands: { L: v3(hold.x - 0.04, hold.y, hold.z), R: v3(hold.x + 0.04, hold.y, hold.z) },
      grip: { L: 0.9, R: 0.9 },
      elbowPole: { L: v3(-0.12, 1.45, -0.05), R: v3(0.12, 1.45, -0.05) },
      kneePole: frontPoles(),
      props: { dbL: { x: hold.x, y: hold.y, z: hold.z, ry: Math.PI / 2 } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'dead-bug',
  muscles: ['core'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 74, elevation: 12, fill: 0.74 },
  pose(t) {
    const d = repAmount(t, 0.40, 0.08, 0.36);
    const pelvis = v3(0, 0.15, 0.02);
    return pose({
      pelvis, yaw: 0.04, pitch: -1.57, chestPitch: 0.0,
      feet: {
        L: { x: -0.10, y: lerp(0.48, 0.08, d), z: lerp(0.18, 0.78, d) },
        R: { x: 0.10, y: 0.48, z: 0.18 },
      },
      hands: {
        L: v3(-0.12, 0.50, -0.18),
        R: v3(0.12, lerp(0.50, 0.16, d), lerp(-0.18, -0.70, d)),
      },
      kneePole: { L: v3(-0.12, 0.55, 0.22), R: v3(0.12, 0.55, 0.22) },
      elbowPole: { L: v3(-0.22, 0.42, -0.08), R: v3(0.22, 0.42, -0.08) },
      props: { mat: { x: 0, z: 0 } },
      glow: 0.35 + 0.65 * d,
    });
  },
});

addEx({
  slug: 'reverse-lunge',
  muscles: ['quads', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 58, elevation: 7, fill: 0.74 },
  pose(t) {
    const d = repAmount(t);
    const pelvis = v3(0, lerp(STAND_Y, 0.68, d), lerp(0.04, 0.0, d));
    const hands = hangHands(pelvis, 0.16, 0.10);
    return pose({
      pelvis, yaw: 0.16, pitch: 0.06,
      feet: {
        L: { x: -0.08, y: 0, z: lerp(-0.04, -0.42, d) },
        R: { x: 0.10, y: 0, z: 0.22 },
      },
      hands, grip: { L: 0.88, R: 0.88 },
      kneePole: { L: v3(-0.1, 0.28, -0.2), R: v3(0.12, 0.38, 0.5) },
      props: dbPair(hands),
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'single-leg-hip-thrust',
  muscles: ['glutes', 'hamstrings'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 58, elevation: 10, fill: 0.74 },
  pose(t) {
    const d = repAmount(t, 0.36, 0.12, 0.34);
    // Upper back stays on the pad (shoulder height ≈ pad top + trunk depth).
    const pelvisY = lerp(0.30, 0.605, d);
    const pitch = lerp(-0.88, -1.57, d);
    // Keep the hips close enough that both arms can reach the crease
    // while the upper back stays on the pad.
    const pelvis = v3(0, pelvisY, lerp(0.26, 0.34, d));
    // Bell rests in the hip crease. Handle height is where both hands grip.
    const kb = v3(0.0, lerp(0.378, 0.652, d), lerp(0.45, 0.50, d));
    const handleY = kb.y + 0.108;
    return pose({
      pelvis, yaw: 0.0, pitch, chestPitch: 0, headPitch: lerp(0.42, 0.06, d),
      feet: {
        L: { x: -0.08, y: lerp(0.22, 0.52, d), z: lerp(0.98, 1.16, d), pitch: lerp(0.15, -0.05, d) },
        R: { x: 0.12, y: 0, z: 0.80 },
      },
      hands: { L: v3(-0.062, handleY, kb.z), R: v3(0.062, handleY, kb.z) },
      grip: { L: 0.92, R: 0.92 },
      kneePole: { L: v3(-0.08, lerp(0.28, 0.54, d), lerp(0.70, 0.84, d)), R: v3(0.14, 0.58, 0.94) },
      elbowPole: { L: v3(-0.30, lerp(0.40, 0.58, d), lerp(0.16, 0.22, d)), R: v3(0.30, lerp(0.40, 0.58, d), lerp(0.16, 0.22, d)) },
      props: { bench: { x: 0, y: 0, z: -0.42 }, kb: { x: kb.x, y: kb.y, z: kb.z, rest: true } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'push-up',
  muscles: ['chest', 'triceps', 'core'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 50, elevation: 10, fill: 0.72 },
  pose(t) {
    const d = repAmount(t, 0.42, 0.08, 0.32);
    const pelvis = v3(0, lerp(0.40, 0.30, d), -0.18);
    return pose({
      pelvis, yaw: 0.02, pitch: lerp(1.28, 1.36, d), chestPitch: 0,
      feet: feet(-0.09, -0.96, 0.09, -0.96, 0, 0, { pitch: 0.95 }, { pitch: 0.95 }),
      hands: handsAt(-0.20, 0.045, 0.42, 0.20, 0.045, 0.42),
      kneePole: { L: v3(-0.10, 0.22, -0.55), R: v3(0.10, 0.22, -0.55) },
      elbowPole: { L: v3(-0.48, 0.22, 0.28), R: v3(0.48, 0.22, 0.28) },
      props: { mat: { x: 0, z: 0 } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

function walkPose(t, extras = {}) {
  const stride = Math.sin(t * Math.PI * 2);
  const bob = 0.012 * Math.abs(stride);
  const pelvis = v3(0, STAND_Y - bob, 0);
  const yaw = extras.yaw ?? 0.18;
  return pose({
    pelvis, yaw, pitch: 0.04,
    feet: {
      L: { x: -0.10, y: Math.max(0, 0.05 * stride), z: 0.08 * stride },
      R: { x: 0.10, y: Math.max(0, -0.05 * stride), z: -0.08 * stride },
    },
    hands: extras.hands || hangHands(pelvis, yaw, 0.10),
    grip: extras.grip,
    kneePole: frontPoles(),
    props: extras.props,
    glow: extras.glow ?? 0.5,
  });
}

addEx({
  slug: 'suitcase-carry',
  muscles: ['core', 'obliques'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 46, elevation: 6, fill: 0.76 },
  pose(t) {
    const p = walkPose(t, { glow: 0.55 + 0.2 * breath(t) });
    p.hands.L = v3(-0.34, p.pelvis.y - 0.12, 0.08);
    p.grip = { L: 0.9, R: 0.15 };
    p.props = { kb: { x: p.hands.L.x, y: p.hands.L.y - 0.10, z: p.hands.L.z } };
    return p;
  },
});

addEx({
  slug: 'farmer-carry',
  muscles: ['core', 'shoulders'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 44, elevation: 6, fill: 0.76 },
  pose(t) {
    const p = walkPose(t, { glow: 0.48 });
    const cy = Math.cos(p.yaw);
    const sy = Math.sin(p.yaw);
    const side = (s) => ({
      x: p.pelvis.x + s * 0.34 * cy,
      y: p.pelvis.y - 0.12,
      z: p.pelvis.z - s * 0.30 * sy + 0.04,
    });
    p.hands = { L: side(-1), R: side(1) };
    p.grip = { L: 0.9, R: 0.9 };
    p.props = dbPair(p.hands, { ry: Math.PI / 2 });
    return p;
  },
});

addEx({
  slug: 'incline-push-up',
  muscles: ['chest', 'triceps', 'core'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 52, elevation: 10, fill: 0.72 },
  pose(t) {
    const d = repAmount(t, 0.42, 0.08, 0.32);
    const pelvis = v3(0, lerp(0.62, 0.52, d), -0.34);
    return pose({
      pelvis, yaw: 0.02, pitch: lerp(0.92, 1.02, d), chestPitch: 0,
      feet: feet(-0.10, -1.02, 0.10, -1.02, 0, 0, { pitch: 0.85 }, { pitch: 0.85 }),
      hands: handsAt(-0.18, 0.47, 0.38, 0.18, 0.47, 0.38),
      kneePole: { L: v3(-0.12, 0.42, -0.68), R: v3(0.12, 0.42, -0.68) },
      elbowPole: { L: v3(-0.46, 0.58, 0.22), R: v3(0.46, 0.58, 0.22) },
      props: { box: { x: 0, z: 0.46 } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'one-arm-kettlebell-row',
  muscles: ['lats', 'back'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 48, elevation: 12, fill: 0.74 },
  pose(t) {
    const base = EXERCISES.find((e) => e.slug === 'one-arm-dumbbell-row').pose(t);
    const pull = base.hands.R;
    base.props = { bench: base.props.bench, kb: { x: pull.x, y: pull.y - 0.08, z: pull.z } };
    return base;
  },
});

addEx({
  slug: 'overhead-kettlebell-hold',
  muscles: ['shoulders', 'core'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 36, elevation: 6, fill: 0.70 },
  pose(t) {
    const b = breath(t);
    const pelvis = v3(0, STAND_Y, 0);
    const lock = v3(0.12, STAND_Y + 0.46 + REACH * 0.92, 0.02);
    return pose({
      pelvis, yaw: 0.22, pitch: 0.02, chestPitch: 0.01 * b,
      feet: feet(-0.12, 0.03, 0.12, -0.02),
      hands: { L: v3(-0.20, pelvis.y - 0.10, 0.04), R: lock },
      grip: { L: 0.15, R: 0.92 },
      kneePole: frontPoles(),
      props: { kb: { x: lock.x, y: lock.y + 0.10, z: lock.z, rx: Math.PI } },
      glow: 0.48 + 0.28 * b,
    });
  },
});

addEx({
  slug: 'single-leg-balance-reach',
  muscles: ['hips', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 68, elevation: 6, fill: 0.74 },
  pose(t) {
    const d = repAmount(t, 0.40, 0.12, 0.32);
    const pelvis = v3(0.02, STAND_Y - 0.02, 0);
    return pose({
      pelvis, yaw: 0.12, pitch: 0.06,
      feet: {
        L: { x: -0.08, y: 0, z: 0.02 },
        R: { x: lerp(0.12, 0.08, d), y: lerp(0, 0.28, d), z: lerp(-0.02, 0.58, d) },
      },
      hands: handsAt(-0.16, pelvis.y - 0.02, 0.04, 0.16, pelvis.y - 0.02, 0.04),
      kneePole: { L: v3(-0.1, 0.42, 0.4), R: v3(0.14, 0.4, 0.45) },
      glow: 0.4 + 0.5 * d,
    });
  },
});

addEx({
  slug: 'skater-side-step',
  muscles: ['glutes', 'quads'],
  keys: [0.25, 0.5, 0.75, 0.0],
  camera: { azimuth: 16, elevation: 8, fill: 0.74 },
  pose(t) {
    const phase = Math.sin(t * Math.PI * 2);
    const u = Math.abs(phase);
    const dir = phase >= 0 ? 1 : -1;
    const pelvis = v3(0.32 * phase, lerp(STAND_Y, 0.68, u), lerp(0.0, -0.02, u));
    const stanceX = dir * 0.38;
    const trail = {
      x: dir * 0.16,
      y: 0.06 * u,
      z: lerp(-0.04, -0.28, u),
      pitch: 0.35 * u,
    };
    const hang = hangHands(pelvis, 0.10 * dir, 0.08);
    const across = dir > 0
      ? { L: v3(pelvis.x + 0.20, pelvis.y + 0.12, 0.16), R: v3(pelvis.x + 0.22, pelvis.y - 0.02, 0.06) }
      : { L: v3(pelvis.x - 0.22, pelvis.y - 0.02, 0.06), R: v3(pelvis.x - 0.20, pelvis.y + 0.12, 0.16) };
    return pose({
      pelvis, yaw: 0.10 * dir, pitch: 0.12,
      feet: {
        L: dir > 0 ? trail : { x: stanceX, y: 0, z: 0.04 },
        R: dir > 0 ? { x: stanceX, y: 0, z: 0.04 } : trail,
      },
      hands: {
        L: mix(hang.L, across.L, u),
        R: mix(hang.R, across.R, u),
      },
      kneePole: {
        L: dir > 0 ? v3(trail.x, 0.42, trail.z + 0.12) : v3(stanceX, 0.32, 0.42),
        R: dir < 0 ? v3(trail.x, 0.42, trail.z + 0.12) : v3(stanceX, 0.32, 0.42),
      },
      elbowPole: {
        L: v3(pelvis.x - 0.28, pelvis.y + 0.12, 0.18),
        R: v3(pelvis.x + 0.28, pelvis.y + 0.12, 0.18),
      },
      glow: 0.4 + 0.5 * u,
    });
  },
});

addEx({
  slug: 'standing-lateral-hip-lift',
  muscles: ['hips', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 20, elevation: 6, fill: 0.76 },
  pose(t) {
    const d = repAmount(t, 0.36, 0.12, 0.34);
    const pelvis = v3(0, STAND_Y, 0);
    return pose({
      pelvis, yaw: 0.08, pitch: 0.03,
      feet: {
        L: { x: -0.08, y: 0, z: 0.02 },
        R: { x: lerp(0.10, 0.42, d), y: lerp(0, 0.28, d), z: 0.0 },
      },
      hands: handsAt(-0.16, pelvis.y - 0.02, 0.04, 0.16, pelvis.y - 0.02, 0.04),
      kneePole: frontPoles(),
      props: { wall: { x: -0.42, z: 0 } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'standing-woodchop',
  muscles: ['core', 'obliques', 'shoulders'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 32, elevation: 8, fill: 0.74 },
  pose(t) {
    const high = cycle(t);
    const low = 1 - high;
    const twist = lerp(-0.22, 0.24, low);
    const pelvis = v3(0, STAND_Y - 0.05 * low, 0.02);
    // Both hands stay in front of the torso and within reach of both shoulders
    // so the far arm never folds behind the chest on the low-to-side finish.
    const handsHigh = handsAt(0.08, 1.34, 0.36, 0.16, 1.32, 0.36);
    const handsLow = handsAt(-0.08, 0.92, 0.38, 0.00, 0.90, 0.38);
    const hands = {
      L: mix(handsHigh.L, handsLow.L, low),
      R: mix(handsHigh.R, handsLow.R, low),
    };
    const midZ = (hands.L.z + hands.R.z) / 2;
    return pose({
      pelvis, yaw: 0.06, pitch: 0.06 + 0.08 * low, chestYaw: twist, headYaw: twist * 0.4,
      feet: {
        L: { x: -0.16, y: 0, z: 0.06, yaw: 0.1 },
        R: { x: 0.16, y: 0, z: -0.02, yaw: 0.12 + low * 0.45 },
      },
      hands, grip: { L: 0.95, R: 0.95 },
      kneePole: frontPoles(),
      elbowPole: {
        L: v3(-0.22, lerp(1.18, 0.98, low), midZ + 0.10),
        R: v3(0.16, lerp(1.18, 0.98, low), midZ + 0.12),
      },
      props: { dbL: { x: (hands.L.x + hands.R.x) / 2, y: (hands.L.y + hands.R.y) / 2, z: (hands.L.z + hands.R.z) / 2, rz: 0.85 } },
      glow: 0.35 + 0.55 * low,
    });
  },
});

addEx({
  slug: 'step-down',
  muscles: ['quads', 'glutes'],
  keys: [0.02, 0.20, 0.45, 0.78],
  camera: { azimuth: 54, elevation: 8, fill: 0.74 },
  pose(t) {
    const d = repAmount(t, 0.48, 0.08, 0.28);
    const boxTop = 0.45;
    const pelvis = v3(0.02, lerp(STAND_Y + boxTop, 0.98, d), lerp(0.14, 0.20, d));
    return pose({
      pelvis, yaw: 0.14, pitch: 0.08,
      feet: {
        L: { x: -0.08, y: boxTop, z: 0.14 },
        R: { x: 0.12, y: lerp(boxTop, 0.0, d), z: lerp(0.18, 0.42, d) },
      },
      hands: hangHands(pelvis, 0.14, 0.10),
      kneePole: { L: v3(-0.1, boxTop + 0.32, 0.42), R: v3(0.16, 0.42, 0.52) },
      props: { box: { x: 0, z: 0.10 } },
      glow: 0.3 + 0.7 * d,
    });
  },
});

addEx({
  slug: 'suitcase-hold',
  muscles: ['core', 'obliques'],
  keys: [0.0, 0.25, 0.5, 0.75],
  camera: { azimuth: 46, elevation: 6, fill: 0.76 },
  pose(t) {
    const b = breath(t);
    const pelvis = v3(0, STAND_Y, 0);
    const hands = hangHands(pelvis, 0.18, 0.10);
    hands.L = v3(-0.32, pelvis.y - 0.12, 0.06);
    return pose({
      pelvis, yaw: 0.18, pitch: 0.03, chestPitch: 0.01 * b,
      feet: feet(-0.12, 0.03, 0.12, -0.02),
      hands, grip: { L: 0.9, R: 0.15 },
      kneePole: frontPoles(),
      props: { kb: { x: hands.L.x, y: hands.L.y - 0.10, z: hands.L.z } },
      glow: 0.5 + 0.28 * b,
    });
  },
});

export function exerciseBySlug(slug) {
  return EXERCISES.find((e) => e.slug === slug);
}
