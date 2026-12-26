import { add, clamp, copy, dist, dot, len, mul, norm, sub } from './math.js';

/**
 * Two-bone IK. `pole` is a world point the mid-joint prefers to face
 * (knee forward, elbow back). Returns { mid, end }.
 */
export function solveTwoBone(root, target, pole, len1, len2) {
  const toTarget = sub(target, root);
  let d = len(toTarget);
  const maxD = len1 + len2 - 0.004;
  const minD = Math.abs(len1 - len2) + 0.004;
  let end = copy(target);
  if (d < 1e-6) {
    end = add(root, { x: 0, y: -minD, z: 0 });
    d = minD;
  } else if (d > maxD) {
    end = add(root, mul(norm(toTarget), maxD));
    d = maxD;
  } else if (d < minD) {
    end = add(root, mul(norm(toTarget), minD));
    d = minD;
  }

  const dir = norm(sub(end, root));
  const poleDir = sub(pole, root);
  let bend = sub(poleDir, mul(dir, dot(poleDir, dir)));
  if (len(bend) < 1e-5) {
    const fallback = Math.abs(dir.y) < 0.9 ? { x: 0, y: 1, z: 0 } : { x: 1, y: 0, z: 0 };
    bend = sub(fallback, mul(dir, dot(fallback, dir)));
  }
  bend = norm(bend);

  const cosA = clamp((len1 * len1 + d * d - len2 * len2) / (2 * len1 * d), -1, 1);
  const sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
  const mid = add(root, add(mul(dir, cosA * len1), mul(bend, sinA * len1)));
  return { mid, end };
}

/** Place the mid joint on the root-to-target line so the limb reads locked straight. */
export function solveStraight(root, target, len1, len2) {
  const toTarget = sub(target, root);
  let d = len(toTarget);
  const maxD = len1 + len2;
  let end = copy(target);
  if (d < 1e-6) {
    end = add(root, { x: 0, y: -maxD, z: 0 });
    d = maxD;
  } else if (d > maxD) {
    end = add(root, mul(norm(toTarget), maxD));
    d = maxD;
  }
  const dir = norm(sub(end, root));
  const mid = add(root, mul(dir, Math.min(len1, d)));
  return { mid, end };
}

export function reachClamp(root, target, maxReach) {
  const d = dist(root, target);
  if (d <= maxReach) return copy(target);
  return add(root, mul(norm(sub(target, root)), maxReach));
}

export function yawToward(from, to) {
  return Math.atan2(to.x - from.x, to.z - from.z);
}
