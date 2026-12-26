import * as THREE from 'three';

function std(color, extras = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.12, ...extras });
}

function addShadow(obj) {
  obj.traverse((ch) => {
    if (ch.isMesh) {
      ch.castShadow = true;
      ch.receiveShadow = true;
    }
  });
  return obj;
}

export function makeDumbbell() {
  const g = new THREE.Group();
  const steel = std(0xb7c0c9, { metalness: 0.72, roughness: 0.28 });
  const iron = std(0x3a414c, { metalness: 0.45, roughness: 0.42 });
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.16, 16), steel);
  handle.rotation.z = Math.PI / 2;
  g.add(handle);
  for (const x of [-0.105, 0.105]) {
    const head = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.048, 0.055, 6), iron);
    head.rotation.z = Math.PI / 2;
    head.position.x = x;
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.018, 12), steel);
    collar.rotation.z = Math.PI / 2;
    collar.position.x = x * 0.72;
    g.add(head, collar);
  }
  g.userData.grip = 0.0;
  return addShadow(g);
}

export function makeKettlebell() {
  const g = new THREE.Group();
  const iron = std(0x6a5c50, { metalness: 0.28, roughness: 0.46 });
  const stripe = std(0xe0944a, { metalness: 0.18, roughness: 0.4 });
  const body = new THREE.Mesh(new THREE.SphereGeometry(0.09, 24, 18), iron);
  body.scale.set(1, 0.92, 1);
  body.position.y = 0.0;
  const band = new THREE.Mesh(new THREE.TorusGeometry(0.078, 0.008, 8, 24), stripe);
  band.rotation.x = Math.PI / 2;
  band.position.y = 0.01;
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.055, 0.013, 10, 20, Math.PI), iron);
  handle.position.y = 0.085;
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.06, 0.02, 16), iron);
  base.position.y = -0.078;
  g.add(body, band, handle, base);
  return addShadow(g);
}

export function makeBench({ incline = 0 } = {}) {
  const g = new THREE.Group();
  const pad = std(0x2a3340, { roughness: 0.7, metalness: 0.05 });
  const frame = std(0x6a7380, { metalness: 0.55, roughness: 0.35 });
  const top = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.07, 1.12), pad);
  top.position.y = 0.46;
  const edge = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.02, 1.14), std(0x1c232c, { roughness: 0.75 }));
  edge.position.y = 0.415;
  g.add(top, edge);
  const legGeo = new THREE.BoxGeometry(0.04, 0.42, 0.04);
  for (const [x, z] of [[-0.13, -0.46], [0.13, -0.46], [-0.13, 0.46], [0.13, 0.46]]) {
    const leg = new THREE.Mesh(legGeo, frame);
    leg.position.set(x, 0.21, z);
    g.add(leg);
  }
  const rail = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.03, 0.03), frame);
  rail.position.set(0, 0.08, 0);
  g.add(rail);
  if (incline) {
    g.rotation.x = -incline;
    g.position.y = 0.08;
  }
  g.userData.padY = 0.495;
  return addShadow(g);
}

export function makeBox() {
  const g = new THREE.Group();
  const wood = std(0x3a332c, { roughness: 0.72, metalness: 0.04 });
  const top = std(0x4a433a, { roughness: 0.65 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.42, 0.52), wood);
  body.position.y = 0.21;
  const lid = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.03, 0.54), top);
  lid.position.y = 0.435;
  g.add(body, lid);
  g.userData.top = 0.45;
  return addShadow(g);
}

export function makeMat() {
  const g = new THREE.Group();
  const mat = new THREE.Mesh(
    new THREE.BoxGeometry(0.86, 0.025, 2.15),
    std(0x1a222c, { roughness: 0.85, metalness: 0.02 }),
  );
  mat.position.y = 0.012;
  mat.receiveShadow = true;
  g.add(mat);
  return g;
}

export function makeWall() {
  const g = new THREE.Group();
  const paint = std(0x3a4554, { roughness: 0.88, metalness: 0.02 });
  const trim = std(0x556274, { roughness: 0.7 });
  const slab = new THREE.Mesh(new THREE.BoxGeometry(0.10, 2.15, 1.55), paint);
  slab.position.y = 1.075;
  const base = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.07, 1.58), trim);
  base.position.y = 0.035;
  g.add(slab, base);
  g.userData.faceX = 0.06;
  return addShadow(g);
}

export function makeFloor() {
  const geo = new THREE.CircleGeometry(6, 64);
  const mat = new THREE.MeshStandardMaterial({
    color: 0x171d26,
    roughness: 0.92,
    metalness: 0.04,
  });
  const floor = new THREE.Mesh(geo, mat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  return floor;
}

export function makeBackdrop() {
  const canvas = document.createElement('canvas');
  canvas.width = 16;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  const grd = ctx.createLinearGradient(0, 0, 0, 256);
  grd.addColorStop(0, '#161b22');
  grd.addColorStop(0.55, '#11161d');
  grd.addColorStop(1, '#0d1117');
  ctx.fillStyle = grd;
  ctx.fillRect(0, 0, 16, 256);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(8, 24, 16), mat);
  return dome;
}
