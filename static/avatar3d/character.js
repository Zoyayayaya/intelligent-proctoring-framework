/**
 * Procedural upper-body character for the virtual invigilator.
 *
 * All geometry is built once at construction time and shared where possible.
 * Facial animation is driven by transforms (brows, lids, eyes) and a small
 * number of morph targets (cheeks, lips), never by rebuilding geometry.
 */

import * as THREE from './vendor/three.module.js';

const HEAD_CENTER = new THREE.Vector3(0, 1.72, 0);
const HEAD_RADIUS = new THREE.Vector3(0.375, 0.45, 0.42);
const NECK_PIVOT_Y = 1.22;

const SKIN = 0xe8b79c;
const SKIN_SHADOW = 0xd9a288;
const HAIR = 0x241a17;
const EYE_WHITE = 0xf6f2ec;
const IRIS = 0x5b3a2a;
const PUPIL = 0x1a0f0c;
const LIP = 0xb56f64;
const MOUTH_INNER = 0x402023;
const SHIRT = 0x336d8e;
const SHIRT_DARK = 0x24546e;
const BADGE = 0xe9eef4;
const BADGE_LINE = 0x8fa3b5;

function smoothstep(edge0, edge1, x) {
  const t = Math.min(1, Math.max(0, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

function bell(x, width) {
  const t = x / width;
  return Math.exp(-t * t);
}

function faceZ(x, y, inset = 0) {
  const nx = x / HEAD_RADIUS.x;
  const ny = (y - HEAD_CENTER.y) / HEAD_RADIUS.y;
  const q = Math.max(0.02, 1 - nx * nx - ny * ny);
  return HEAD_RADIUS.z * Math.sqrt(q) + inset;
}

/**
 * Build a tapered, slightly flattened tube around a curve.
 * Returns the geometry and the normalized position along the curve for every
 * vertex, which lets us author morph targets (lips) without extra bookkeeping.
 */
function taperedTube(points, radiusStart, radiusEnd, options = {}) {
  const tubular = options.tubular ?? 24;
  const radial = options.radial ?? 7;
  const flatten = options.flatten ?? 1;
  const taperPower = options.taperPower ?? 0.65;
  const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal');
  const frames = curve.computeFrenetFrames(tubular, false);

  const positions = [];
  const indices = [];
  const tValues = [];
  const normal = new THREE.Vector3();
  const point = new THREE.Vector3();

  for (let i = 0; i <= tubular; i++) {
    const t = i / tubular;
    curve.getPointAt(t, point);
    const profile = Math.pow(Math.sin(Math.PI * t), taperPower);
    const radius = THREE.MathUtils.lerp(radiusStart, radiusEnd, t) * (0.55 + 0.45 * profile);
    const n = frames.normals[i];
    const b = frames.binormals[i];

    for (let j = 0; j <= radial; j++) {
      const angle = (j / radial) * Math.PI * 2;
      normal.copy(n).multiplyScalar(Math.cos(angle));
      normal.addScaledVector(b, Math.sin(angle));
      positions.push(
        point.x + normal.x * radius,
        point.y + normal.y * radius,
        point.z + normal.z * radius * flatten,
      );
      tValues.push(t);
    }
  }

  for (let i = 0; i < tubular; i++) {
    for (let j = 0; j < radial; j++) {
      const a = i * (radial + 1) + j;
      const b = a + radial + 1;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  geometry.userData.tValues = tValues;
  return geometry;
}

function addMorphTarget(geometry, deltaForVertex) {
  const base = geometry.getAttribute('position');
  const values = new Float32Array(base.count * 3);
  const vertex = new THREE.Vector3();
  const delta = new THREE.Vector3();
  for (let i = 0; i < base.count; i++) {
    vertex.fromBufferAttribute(base, i);
    delta.set(0, 0, 0);
    deltaForVertex(i, geometry.userData.tValues[i], vertex, delta);
    values[i * 3] = vertex.x + delta.x;
    values[i * 3 + 1] = vertex.y + delta.y;
    values[i * 3 + 2] = vertex.z + delta.z;
  }
  const target = new THREE.BufferAttribute(values, 3);
  target.name = `morph_${geometry.morphAttributes.position?.length ?? 0}`;
  return target;
}

function createHairCapGeometry() {
  const widthSegments = 72;
  const heightSegments = 28;
  const positions = [];
  const indices = [];
  const scaleX = HEAD_RADIUS.x * 1.038;
  const scaleY = HEAD_RADIUS.y * 1.038;
  const scaleZ = HEAD_RADIUS.z * 1.038;

  for (let iy = 0; iy <= heightSegments; iy++) {
    const v = iy / heightSegments;
    for (let ix = 0; ix <= widthSegments; ix++) {
      const u = ix / widthSegments;
      const lon = (u - 0.5) * Math.PI * 2;
      // Hairline: high at the front, lower at the temples, lowest at the back,
      // with a soft side-swept dip over the right brow.
      const bottom = 1.02
        + 0.14 * Math.sin(lon) * Math.sin(lon)
        + 0.48 * Math.max(0, -Math.cos(lon))
        + 0.035 * Math.sin(lon)
        + 0.03 * Math.exp(-Math.pow((lon - 0.5) / 0.42, 2));
      const theta = v * bottom;
      positions.push(
        Math.sin(theta) * Math.sin(lon) * scaleX,
        Math.cos(theta) * scaleY,
        Math.sin(theta) * Math.cos(lon) * scaleZ,
      );
    }
  }

  for (let iy = 0; iy < heightSegments; iy++) {
    for (let ix = 0; ix < widthSegments; ix++) {
      const a = iy * (widthSegments + 1) + ix;
      const b = a + widthSegments + 1;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

/**
 * Deformed UV sphere for the head. The deformation is intentionally subtle:
 * jaw taper, chin, cheeks, brow ridge, eye sockets and a nose bump.
 */
function createHeadGeometry() {
  const widthSegments = 112;
  const heightSegments = 80;
  const positions = [];
  const indices = [];
  const cheekMorph = [];

  for (let iy = 0; iy <= heightSegments; iy++) {
    const v = iy / heightSegments;
    const lat = Math.PI * 0.5 - v * Math.PI;
    const cosLat = Math.cos(lat);
    const y = Math.sin(lat);

    for (let ix = 0; ix <= widthSegments; ix++) {
      const u = ix / widthSegments;
      const lon = (u - 0.5) * Math.PI * 2;
      let x = Math.sin(lon) * cosLat;
      let z = Math.cos(lon) * cosLat;
      let ny = y;

      const front = smoothstep(-0.15, 0.55, z);
      const jaw = smoothstep(0.12, -0.92, ny);

      x *= 1 - 0.43 * jaw;
      z *= 1 - 0.08 * jaw;

      // Chin projects forward, jawline recedes.
      const chin = bell(x / 0.26, 1) * bell((ny + 0.8) / 0.18, 1) * front;
      z += 0.06 * chin;

      // Cheekbones: volume plus a touch of width.
      const cheekL = bell((x + 0.56) / 0.27, 1) * bell((ny + 0.16) / 0.23, 1) * front;
      const cheekR = bell((x - 0.56) / 0.27, 1) * bell((ny + 0.16) / 0.23, 1) * front;
      const cheek = Math.max(cheekL, cheekR);
      z += 0.024 * cheek;
      x += Math.sign(x) * 0.012 * cheek;

      // Eye sockets: a shallow, soft recess.
      const socketL = bell((x + 0.4) / 0.2, 1) * bell((ny - 0.06) / 0.12, 1) * front;
      const socketR = bell((x - 0.4) / 0.2, 1) * bell((ny - 0.06) / 0.12, 1) * front;
      z -= 0.032 * Math.max(socketL, socketR);

      // Brow ridge.
      z += 0.014 * bell(x / 0.38, 1) * bell((ny - 0.19) / 0.07, 1) * front;

      // Nose: a short, soft bridge ending in a rounded button tip.
      const noseBridge = bell(x / 0.05, 1) * smoothstep(0.06, -0.05, ny) * smoothstep(-0.4, -0.13, ny);
      const noseTip = bell(x / 0.1, 1) * bell((ny + 0.145) / 0.105, 1);
      z += (0.028 * noseBridge + 0.05 * noseTip) * front;

      // Soft nostril wings widen the base so the nose reads as a nose rather
      // than a central ridge.
      const wing = bell((Math.abs(x) - 0.072) / 0.038, 1) * bell((ny + 0.18) / 0.05, 1) * front;
      x += Math.sign(x) * 0.017 * wing;
      z += 0.008 * wing;

      // Soft mouth plane so the lips can sit naturally.
      z -= 0.008 * bell(x / 0.24, 1) * bell((ny + 0.44) / 0.09, 1) * front;

      // Slightly flatten the forehead and round the back of the skull.
      z *= 1 - 0.018 * smoothstep(0.35, 0.8, ny) * front;
      if (z < 0) z *= 1.025;

      // Flatten the crown a fraction.
      ny -= 0.025 * smoothstep(0.85, 1, ny);

      const px = x * HEAD_RADIUS.x;
      const py = ny * HEAD_RADIUS.y;
      const pz = z * HEAD_RADIUS.z;
      positions.push(px, py, pz);

      // Morph target: cheek raise/tension.
      const cheekWeight = cheek * front;
      cheekMorph.push(
        px + Math.sign(x) * 0.012 * cheekWeight,
        py + 0.006 * cheekWeight,
        pz + 0.011 * cheekWeight,
      );
    }
  }

  for (let iy = 0; iy < heightSegments; iy++) {
    for (let ix = 0; ix < widthSegments; ix++) {
      const a = iy * (widthSegments + 1) + ix;
      const b = a + widthSegments + 1;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  geometry.morphAttributes.position = [
    new THREE.Float32BufferAttribute(cheekMorph, 3),
  ];
  return geometry;
}

function createHeadBackGeometry() {
  const widthSegments = 48;
  const heightSegments = 36;
  const positions = [];
  const indices = [];

  for (let iy = 0; iy <= heightSegments; iy++) {
    const v = iy / heightSegments;
    const lat = Math.PI * 0.5 - v * Math.PI * 0.46;
    const cosLat = Math.cos(lat);
    const y = Math.sin(lat);

    for (let ix = 0; ix <= widthSegments; ix++) {
      const u = ix / widthSegments;
      const lon = Math.PI * 0.5 + u * Math.PI;
      const scale = 1.026;
      const x = Math.sin(lon) * cosLat * HEAD_RADIUS.x * scale;
      const py = y * HEAD_RADIUS.y * scale;
      const z = Math.cos(lon) * cosLat * HEAD_RADIUS.z * scale;
      positions.push(x, py, z);
    }
  }

  for (let iy = 0; iy < heightSegments; iy++) {
    for (let ix = 0; ix < widthSegments; ix++) {
      const a = iy * (widthSegments + 1) + ix;
      const b = a + widthSegments + 1;
      indices.push(a, a + 1, b, b, a + 1, b + 1);
    }
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

function createSphereCap(radius, angle, widthSegments = 28, heightSegments = 8) {
  const positions = [];
  const indices = [];
  for (let iy = 0; iy <= heightSegments; iy++) {
    const theta = (iy / heightSegments) * angle;
    for (let ix = 0; ix <= widthSegments; ix++) {
      const phi = (ix / widthSegments) * Math.PI * 2;
      positions.push(
        radius * Math.sin(theta) * Math.cos(phi),
        radius * Math.sin(theta) * Math.sin(phi),
        radius * Math.cos(theta),
      );
    }
  }
  for (let iy = 0; iy < heightSegments; iy++) {
    for (let ix = 0; ix < widthSegments; ix++) {
      const a = iy * (widthSegments + 1) + ix;
      const b = a + widthSegments + 1;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

/**
 * Curved eyelid patch. A grid of sphere-surface points whose lower rim is an
 * arc (higher at the centre), giving an almond opening instead of a straight
 * hemisphere edge. Rotating the whole patch around X closes the eye.
 */
function createEyelidGeometry(radius, lower = false) {
  const acrossSegments = 24;
  const downSegments = 7;
  const maxAngle = 1.12;
  const positions = [];
  const indices = [];

  for (let iv = 0; iv <= downSegments; iv++) {
    const v = iv / downSegments;
    for (let iu = 0; iu <= acrossSegments; iu++) {
      const u = (iu / acrossSegments) * 2 - 1;
      const a = u * maxAngle;
      const rim = lower
        ? Math.PI - (1.02 + 0.16 * u * u)
        : 1.12 + 0.34 * u * u;
      const p = lower ? Math.PI - (Math.PI - rim) * (1 - v) : rim * v;

      positions.push(
        radius * Math.sin(p) * Math.sin(a),
        radius * Math.cos(p),
        radius * Math.sin(p) * Math.cos(a),
      );
    }
  }

  for (let iv = 0; iv < downSegments; iv++) {
    for (let iu = 0; iu < acrossSegments; iu++) {
      const a = iv * (acrossSegments + 1) + iu;
      const b = a + acrossSegments + 1;
      if (lower) {
        indices.push(a, a + 1, b, b, a + 1, b + 1);
      } else {
        indices.push(a, b, a + 1, b, b + 1, a + 1);
      }
    }
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

function createLidRimCurve(radius, lower = false) {
  const points = [];
  const maxAngle = 1.12;
  const segments = 16;
  for (let i = 0; i <= segments; i++) {
    const u = (i / segments) * 2 - 1;
    const a = u * maxAngle;
    const rim = lower
      ? Math.PI - (1.02 + 0.16 * u * u)
      : 1.12 + 0.34 * u * u;
    points.push(new THREE.Vector3(
      radius * Math.sin(rim) * Math.sin(a),
      radius * Math.cos(rim),
      radius * Math.sin(rim) * Math.cos(a),
    ));
  }
  return points;
}

function createTorsoGeometry() {
  const profile = [
    [0.335, 0.24],
    [0.39, 0.30],
    [0.412, 0.42],
    [0.408, 0.56],
    [0.402, 0.69],
    [0.424, 0.82],
    [0.458, 0.94],
    [0.486, 1.03],
    [0.474, 1.09],
    [0.416, 1.145],
    [0.318, 1.185],
    [0.225, 1.215],
    [0.19, 1.23],
  ].map(([r, y]) => new THREE.Vector2(r, y));
  const geometry = new THREE.LatheGeometry(profile, 64);
  geometry.scale(1, 1, 0.64);
  geometry.computeVertexNormals();
  return geometry;
}

function createMouthGeometry(y, width, zCenter, upper) {
  const points = [];
  const segments = 6;
  for (let i = 0; i <= segments; i++) {
    const t = i / segments;
    const x = (t * 2 - 1) * width;
    const corner = Math.pow(Math.abs(x / width), 2);
    const yOffset = upper
      ? 0.005 + 0.006 * corner
      : -0.011 - 0.008 * (1 - corner);
    const z = zCenter - 0.036 * corner;
    points.push(new THREE.Vector3(x, y + yOffset, z));
  }
  return taperedTube(points, upper ? 0.0165 : 0.019, 0.0065, {
    tubular: 28,
    radial: 8,
    flatten: 0.7,
    taperPower: 0.5,
  });
}

function createMouthLineGeometry(y, width, zCenter) {
  const points = [];
  const segments = 8;
  for (let i = 0; i <= segments; i++) {
    const t = i / segments;
    const x = (t * 2 - 1) * width;
    const corner = Math.pow(Math.abs(x / width), 2);
    points.push(new THREE.Vector3(
      x,
      y - 0.004 - 0.002 * (1 - corner),
      zCenter + 0.004 - 0.036 * corner,
    ));
  }
  return taperedTube(points, 0.0042, 0.0024, {
    tubular: 28,
    radial: 5,
    flatten: 0.55,
    taperPower: 0.5,
  });
}

function createMouthInnerGeometry(y, width, zCenter) {
  const across = 16;
  const positions = [];
  const indices = [];
  for (let iu = 0; iu <= across; iu++) {
    const t = iu / across;
    const x = (t * 2 - 1) * width;
    const corner = Math.pow(Math.abs(x / width), 2);
    const yTop = y + 0.004;
    const yBottom = y - 0.004;
    const z = zCenter - 0.04 * corner;
    positions.push(x, yTop, z, x, yBottom, z);
  }
  for (let iu = 0; iu < across; iu++) {
    const a = iu * 2;
    indices.push(a, a + 2, a + 1, a + 1, a + 2, a + 3);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

function addLipMorphs(geometry, upper) {
  // Morph targets: smile, frown, open.
  const smile = addMorphTarget(geometry, (i, t, vertex, delta) => {
    const corner = Math.pow(t * 2 - 1, 2);
    delta.y += (upper ? 0.042 : 0.036) * corner;
    delta.z += 0.002 * corner;
  });
  const frown = addMorphTarget(geometry, (i, t, vertex, delta) => {
    const corner = Math.pow(t * 2 - 1, 2);
    delta.y -= (upper ? 0.028 : 0.034) * corner;
    delta.z -= 0.003 * corner;
  });
  const open = addMorphTarget(geometry, (i, t, vertex, delta) => {
    const center = 1 - Math.pow(t * 2 - 1, 2);
    if (upper) {
      delta.y += 0.012 * center;
    } else {
      delta.y -= 0.058 * center;
      delta.z -= 0.006 * center;
    }
  });
  geometry.morphAttributes.position = [smile, frown, open];
}

function addInnerMouthMorphs(geometry, y) {
  const base = geometry.getAttribute('position');
  const target = new Float32Array(base.count * 3);
  for (let i = 0; i < base.count; i++) {
    const row = i % 2;
    target[i * 3] = base.getX(i);
    target[i * 3 + 1] = base.getY(i) + (row === 0 ? 0.012 : -0.058);
    target[i * 3 + 2] = base.getZ(i) - 0.006;
  }
  geometry.morphAttributes.position = [new THREE.Float32BufferAttribute(target, 3)];
}

export function createCharacter() {
  const root = new THREE.Group();
  const materials = [];
  const geometries = [];

  const skinMaterial = new THREE.MeshStandardMaterial({
    color: SKIN,
    roughness: 0.62,
    metalness: 0,
  });
  const skinShadowMaterial = new THREE.MeshStandardMaterial({
    color: SKIN_SHADOW,
    roughness: 0.72,
    metalness: 0,
  });
  const hairMaterial = new THREE.MeshStandardMaterial({
    color: HAIR,
    roughness: 0.76,
    metalness: 0.0,
  });
  const eyebrowMaterial = new THREE.MeshStandardMaterial({
    color: 0x4a3329,
    roughness: 0.8,
    metalness: 0,
  });
  const eyeWhiteMaterial = new THREE.MeshStandardMaterial({
    color: EYE_WHITE,
    roughness: 0.28,
    metalness: 0,
  });
  const irisMaterial = new THREE.MeshStandardMaterial({
    color: IRIS,
    roughness: 0.34,
    metalness: 0,
  });
  const pupilMaterial = new THREE.MeshStandardMaterial({
    color: PUPIL,
    roughness: 0.4,
    metalness: 0,
  });
  const highlightMaterial = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const lashMaterial = new THREE.MeshStandardMaterial({
    color: 0x2a1c18,
    roughness: 0.6,
    metalness: 0,
  });
  const lipMaterial = new THREE.MeshStandardMaterial({
    color: LIP,
    roughness: 0.62,
    metalness: 0,
  });
  const innerMouthMaterial = new THREE.MeshStandardMaterial({
    color: MOUTH_INNER,
    roughness: 0.8,
    metalness: 0,
  });
  const shirtMaterial = new THREE.MeshStandardMaterial({
    color: SHIRT,
    roughness: 0.9,
    metalness: 0,
  });
  const shirtDarkMaterial = new THREE.MeshStandardMaterial({
    color: SHIRT_DARK,
    roughness: 0.9,
    metalness: 0,
  });
  const badgeMaterial = new THREE.MeshStandardMaterial({
    color: BADGE,
    roughness: 0.6,
    metalness: 0,
  });
  const badgeLineMaterial = new THREE.MeshStandardMaterial({
    color: BADGE_LINE,
    roughness: 0.7,
    metalness: 0,
  });
  materials.push(
    skinMaterial, skinShadowMaterial, hairMaterial, eyebrowMaterial,
    eyeWhiteMaterial, irisMaterial, pupilMaterial, highlightMaterial,
    lashMaterial, lipMaterial, innerMouthMaterial, shirtMaterial,
    shirtDarkMaterial, badgeMaterial, badgeLineMaterial,
  );

  // ---- head -------------------------------------------------------------
  const headPivot = new THREE.Group();
  headPivot.position.set(0, NECK_PIVOT_Y, 0);
  root.add(headPivot);

  const headGeometry = createHeadGeometry();
  const headMesh = new THREE.Mesh(headGeometry, skinMaterial);
  headMesh.position.copy(HEAD_CENTER);
  headMesh.morphTargetInfluences = [0.35];
  headPivot.add(headMesh);
  geometries.push(headGeometry);

  // Ears.
  const earGeometry = new THREE.SphereGeometry(1, 24, 18);
  geometries.push(earGeometry);
  for (const side of [-1, 1]) {
    const ear = new THREE.Mesh(earGeometry, skinMaterial);
    ear.position.set(side * 0.362, 1.733, -0.032);
    ear.scale.set(0.048, 0.098, 0.062);
    ear.rotation.z = side * -0.13;
    headPivot.add(ear);
  }

  // Hair: top cap, back mass, swept fringe and short sideburns.
  const hairCapGeometry = createHairCapGeometry();
  geometries.push(hairCapGeometry);
  const hairCap = new THREE.Mesh(hairCapGeometry, hairMaterial);
  hairCap.position.copy(HEAD_CENTER);
  headPivot.add(hairCap);

  const hairBackGeometry = createHeadBackGeometry();
  geometries.push(hairBackGeometry);
  const hairBack = new THREE.Mesh(hairBackGeometry, hairMaterial);
  hairBack.position.copy(HEAD_CENTER);
  headPivot.add(hairBack);

  for (const side of [-1, 1]) {
    const sideburn = taperedTube([
      new THREE.Vector3(side * 0.352, 1.9, 0.045),
      new THREE.Vector3(side * 0.362, 1.84, 0.02),
      new THREE.Vector3(side * 0.356, 1.79, -0.01),
    ], 0.026, 0.01, { tubular: 10, radial: 6, flatten: 0.55, taperPower: 0.6 });
    geometries.push(sideburn);
    headPivot.add(new THREE.Mesh(sideburn, hairMaterial));
  }

  // ---- eyes -------------------------------------------------------------
  const eyes = [];
  const eyeRadius = 0.095;
  const eyeY = 1.748;
  const eyeX = 0.152;
  const eyeZ = 0.298;
  const eyeWhiteGeometry = new THREE.SphereGeometry(eyeRadius, 32, 24);
  const irisGeometry = createSphereCap(eyeRadius * 1.006, 0.44, 28, 8);
  const pupilGeometry = createSphereCap(eyeRadius * 1.012, 0.22, 24, 6);
  const highlightGeometry = new THREE.SphereGeometry(0.0115, 12, 8);
  const lidGeometry = createEyelidGeometry(eyeRadius * 1.055, false);
  const lowerLidGeometry = createEyelidGeometry(eyeRadius * 1.045, true);
  const lashGeometry = new THREE.TubeGeometry(
    new THREE.CatmullRomCurve3(createLidRimCurve(eyeRadius * 1.062, false)),
    28, 0.0034, 5, false,
  );
  geometries.push(
    eyeWhiteGeometry, irisGeometry, pupilGeometry, highlightGeometry,
    lidGeometry, lowerLidGeometry, lashGeometry,
  );

  for (const side of [-1, 1]) {
    const socket = new THREE.Group();
    socket.position.set(side * eyeX, eyeY, eyeZ);
    headPivot.add(socket);

    const look = new THREE.Group();
    socket.add(look);

    const white = new THREE.Mesh(eyeWhiteGeometry, eyeWhiteMaterial);
    look.add(white);
    const iris = new THREE.Mesh(irisGeometry, irisMaterial);
    look.add(iris);
    const pupil = new THREE.Mesh(pupilGeometry, pupilMaterial);
    look.add(pupil);
    const highlight = new THREE.Mesh(highlightGeometry, highlightMaterial);
    highlight.position.set(-0.026, 0.028, eyeRadius * 0.9);
    look.add(highlight);

    const lid = new THREE.Group();
    lid.rotation.x = 0.035;
    socket.add(lid);
    lid.add(new THREE.Mesh(lidGeometry, skinMaterial));
    lid.add(new THREE.Mesh(lashGeometry, lashMaterial));

    const lowerLid = new THREE.Mesh(lowerLidGeometry, skinShadowMaterial);
    socket.add(lowerLid);

    eyes.push({ socket, look, lid, side });
  }

  // ---- eyebrows ---------------------------------------------------------
  const brows = [];
  for (const side of [-1, 1]) {
    const pivot = new THREE.Vector3(side * 0.16, 1.862, faceZ(0.16, 1.862));
    const points = [];
    for (let i = 0; i <= 6; i++) {
      const t = i / 6;
      const x = THREE.MathUtils.lerp(-0.1, 0.1, t) * side;
      const arch = Math.sin(Math.PI * t);
      const y = 0.003 + 0.012 * arch - 0.004 * t;
      const z = faceZ(pivot.x + x, pivot.y + y) - pivot.z + 0.05;
      points.push(new THREE.Vector3(x, y, z));
    }
    const geometry = taperedTube(points, 0.019, 0.0085, {
      tubular: 24, radial: 10, flatten: 0.9, taperPower: 0.8,
    });
    geometries.push(geometry);
    const group = new THREE.Group();
    group.position.copy(pivot);
    const mesh = new THREE.Mesh(geometry, eyebrowMaterial);
    group.add(mesh);
    headPivot.add(group);
    brows.push({ group, side, baseX: pivot.x, baseY: pivot.y });
  }

  // ---- mouth ------------------------------------------------------------
  const mouthY = 1.502;
  const mouthWidth = 0.122;
  const mouthZ = faceZ(0, mouthY);
  const upperLipGeometry = createMouthGeometry(mouthY, mouthWidth, mouthZ, true);
  const lowerLipGeometry = createMouthGeometry(mouthY, mouthWidth, mouthZ, false);
  const mouthLineGeometry = createMouthLineGeometry(mouthY, mouthWidth, mouthZ);
  const innerMouthGeometry = createMouthInnerGeometry(mouthY, mouthWidth, mouthZ - 0.006);
  addLipMorphs(upperLipGeometry, true);
  addLipMorphs(lowerLipGeometry, false);
  addLipMorphs(mouthLineGeometry, true);
  addInnerMouthMorphs(innerMouthGeometry, mouthY);
  geometries.push(
    upperLipGeometry, lowerLipGeometry, mouthLineGeometry, innerMouthGeometry,
  );

  const upperLip = new THREE.Mesh(upperLipGeometry, lipMaterial);
  const lowerLip = new THREE.Mesh(lowerLipGeometry, lipMaterial);
  const mouthLine = new THREE.Mesh(mouthLineGeometry, innerMouthMaterial);
  const innerMouth = new THREE.Mesh(innerMouthGeometry, innerMouthMaterial);
  upperLip.morphTargetInfluences = [0, 0, 0];
  lowerLip.morphTargetInfluences = [0, 0, 0];
  mouthLine.morphTargetInfluences = [0, 0, 0];
  innerMouth.morphTargetInfluences = [0];
  headPivot.add(upperLip, lowerLip, mouthLine, innerMouth);

  // ---- neck and body ----------------------------------------------------
  const neckGeometry = new THREE.CylinderGeometry(0.158, 0.178, 0.38, 32);
  geometries.push(neckGeometry);
  const neck = new THREE.Mesh(neckGeometry, skinMaterial);
  neck.position.set(0, 1.19, -0.012);
  root.add(neck);

  const chest = new THREE.Group();
  chest.position.y = 0.39;
  root.add(chest);

  const torsoGeometry = createTorsoGeometry();
  geometries.push(torsoGeometry);
  const torso = new THREE.Mesh(torsoGeometry, shirtMaterial);
  torso.position.y = -0.42;
  chest.add(torso);

  const collarGeometry = new THREE.TorusGeometry(0.195, 0.034, 12, 48);
  collarGeometry.scale(1, 0.82, 1);
  geometries.push(collarGeometry);
  const collar = new THREE.Mesh(collarGeometry, shirtDarkMaterial);
  collar.position.set(0, 0.79, -0.005);
  collar.rotation.x = Math.PI * 0.5;
  collar.scale.y = 0.75;
  chest.add(collar);

  const badgeGeometry = new THREE.BoxGeometry(0.102, 0.14, 0.012);
  const badgeLineGeometry = new THREE.BoxGeometry(0.068, 0.022, 0.005);
  geometries.push(badgeGeometry, badgeLineGeometry);
  const badge = new THREE.Mesh(badgeGeometry, badgeMaterial);
  badge.position.set(0.205, 0.59, 0.276);
  badge.rotation.y = -0.26;
  chest.add(badge);
  const badgeLine = new THREE.Mesh(badgeLineGeometry, badgeLineMaterial);
  badgeLine.position.set(0.205, 0.632, 0.286);
  badgeLine.rotation.y = -0.26;
  chest.add(badgeLine);

  const arms = [];
  for (const side of [-1, 1]) {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.432, 0.675, 0);
    shoulder.rotation.z = side * 0.08;
    chest.add(shoulder);

    // One capsule per sleeve; the rounded top is buried in the torso, so the
    // shoulder reads as a continuous shirt rather than a separate ball.
    const armGeometry = new THREE.CapsuleGeometry(0.128, 0.52, 8, 20);
    geometries.push(armGeometry);
    const arm = new THREE.Mesh(armGeometry, shirtMaterial);
    arm.position.y = -0.295;
    shoulder.add(arm);

    arms.push({ group: shoulder, side, baseY: shoulder.position.y, baseZ: side * 0.08 });
  }

  // Collar lapels are part of the collar ring above; the chest stays clean.

  // ---- rig --------------------------------------------------------------
  const rig = {
    root,
    chest,
    headPivot,
    headMesh,
    eyes,
    brows,
    mouth: { upperLip, lowerLip, mouthLine, innerMouth },
    arms,
    base: {
      chestY: chest.position.y,
      headX: headPivot.rotation.x,
      headY: headPivot.rotation.y,
      headZ: headPivot.rotation.z,
    },
  };

  return { rig, materials, geometries };
}
