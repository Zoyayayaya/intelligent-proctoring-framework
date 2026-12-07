/**
 * Rendering and camera controller. One renderer, one camera, one animation
 * loop (owned by index.js). No shadows, no post-processing, no orbit controls.
 */

import * as THREE from './vendor/three.module.js';

const FIT = Object.freeze({
  width: 1.38,
  height: 1.9,
  centerY: 1.28,
  cameraY: 1.47,
  margin: 1.1,
});

export function createStage(container, options = {}) {
  const transparent = options.transparent !== false;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      alpha: transparent,
      antialias: true,
      powerPreference: 'default',
    });
  } catch (error) {
    throw new Error('WebGL is not available in this browser.', { cause: error });
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setClearColor(0x000000, transparent ? 0 : 1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.06;
  renderer.shadowMap.enabled = false;

  const canvas = renderer.domElement;
  canvas.style.width = '100%';
  canvas.style.height = '100%';
  canvas.style.display = 'block';

  const previousPosition = container.style.position;
  if (getComputedStyle(container).position === 'static') {
    container.style.position = 'relative';
  }
  container.appendChild(canvas);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(26, 1, 0.1, 30);

  const hemisphere = new THREE.HemisphereLight(0xdfe9f5, 0x4a3b34, 1.05);
  scene.add(hemisphere);

  const key = new THREE.DirectionalLight(0xfff1e0, 1.95);
  key.position.set(-2.4, 3.6, 3.4);
  scene.add(key);

  const fill = new THREE.DirectionalLight(0xbfd8ff, 0.9);
  fill.position.set(2.7, 2.1, 2.3);
  scene.add(fill);

  const rim = new THREE.DirectionalLight(0xffd7b0, 1.05);
  rim.position.set(0.6, 2.8, -3.2);
  scene.add(rim);

  // A low-intensity bounce softens the under-chin and under-nose shadows.
  const bounce = new THREE.DirectionalLight(0xffd9c4, 0.3);
  bounce.position.set(0, -2.2, 3.2);
  scene.add(bounce);

  const stats = {
    fps: 0,
    frames: 0,
    drawCalls: 0,
    triangles: 0,
    materials: 0,
    geometries: 0,
  };
  let frames = 0;
  let fpsWindowStart = 0;
  let disposed = false;

  function resize() {
    if (disposed) return;
    const width = container.clientWidth;
    const height = container.clientHeight;
    if (width === 0 || height === 0) return;

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(width, height, false);

    const aspect = width / height;
    camera.aspect = aspect;
    camera.updateProjectionMatrix();

    const vFov = THREE.MathUtils.degToRad(camera.fov);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
    const distanceV = (FIT.height / 2) / Math.tan(vFov / 2);
    const distanceH = (FIT.width / 2) / Math.tan(hFov / 2);
    const distance = Math.max(distanceV, distanceH) * FIT.margin;

    camera.position.set(0, FIT.cameraY, distance);
    camera.lookAt(0, FIT.centerY, 0);
  }

  function render(now) {
    if (disposed) return;
    renderer.render(scene, camera);

    const info = renderer.info;
    stats.frames += 1;
    stats.drawCalls = info.render.calls;
    stats.triangles = info.render.triangles;
    stats.geometries = info.memory.geometries;

    frames += 1;
    if (fpsWindowStart === 0) {
      fpsWindowStart = now;
    } else if (now - fpsWindowStart >= 500) {
      stats.fps = (frames * 1000) / (now - fpsWindowStart);
      frames = 0;
      fpsWindowStart = now;
    }
  }

  function dispose() {
    if (disposed) return;
    disposed = true;

    const geometries = new Set();
    const materials = new Set();
    scene.traverse((object) => {
      if (object.geometry) geometries.add(object.geometry);
      if (Array.isArray(object.material)) {
        for (const material of object.material) materials.add(material);
      } else if (object.material) {
        materials.add(object.material);
      }
    });
    for (const geometry of geometries) geometry.dispose();
    for (const material of materials) material.dispose();

    scene.clear();
    renderer.dispose();
    renderer.forceContextLoss();
    if (canvas.parentNode) canvas.parentNode.removeChild(canvas);
    container.style.position = previousPosition;
  }

  resize();

  return {
    scene,
    camera,
    canvas,
    stats,
    resize,
    render,
    dispose,
  };
}
