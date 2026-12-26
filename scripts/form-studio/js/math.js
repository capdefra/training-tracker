export const TAU = Math.PI * 2;

export function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function saturate(t) {
  return clamp(t, 0, 1);
}

export function smoother(t) {
  t = saturate(t);
  return t * t * t * (t * (t * 6 - 15) + 10);
}

export function sineInOut(t) {
  return 0.5 - 0.5 * Math.cos(Math.PI * saturate(t));
}

/** Controlled eccentric, brief pause, crisp concentric, pause at the top. */
export function repAmount(t, ecc = 0.38, pauseB = 0.10, con = 0.32) {
  const u = ((t % 1) + 1) % 1;
  if (u < ecc) return smoother(u / ecc);
  if (u < ecc + pauseB) return 1;
  if (u < ecc + pauseB + con) return 1 - smoother((u - ecc - pauseB) / con);
  return 0;
}

export function cycle(t) {
  return 0.5 + 0.5 * Math.cos(t * TAU);
}

export function breath(t) {
  return 0.5 + 0.5 * Math.sin(t * TAU);
}

export function v3(x = 0, y = 0, z = 0) {
  return { x, y, z };
}

export function copy(a) {
  return { x: a.x, y: a.y, z: a.z };
}

export function add(a, b) {
  return { x: a.x + b.x, y: a.y + b.y, z: a.z + b.z };
}

export function sub(a, b) {
  return { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z };
}

export function mul(a, s) {
  return { x: a.x * s, y: a.y * s, z: a.z * s };
}

export function mix(a, b, t) {
  return { x: lerp(a.x, b.x, t), y: lerp(a.y, b.y, t), z: lerp(a.z, b.z, t) };
}

export function dot(a, b) {
  return a.x * b.x + a.y * b.y + a.z * b.z;
}

export function cross(a, b) {
  return {
    x: a.y * b.z - a.z * b.y,
    y: a.z * b.x - a.x * b.z,
    z: a.x * b.y - a.y * b.x,
  };
}

export function len(a) {
  return Math.hypot(a.x, a.y, a.z);
}

export function norm(a) {
  const l = len(a) || 1;
  return { x: a.x / l, y: a.y / l, z: a.z / l };
}

export function dist(a, b) {
  return len(sub(a, b));
}
