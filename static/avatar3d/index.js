/**
 * Public entry point for the 3D invigilator avatar.
 *
 *   import { createAvatar } from '/static/avatar3d/index.js';
 *   const avatar = createAvatar({ container, initialExpression: 'neutral' });
 *   avatar.setExpression('concerned');
 *   avatar.dispose();
 *
 * The component is framework- and backend-independent. Three.js is vendored
 * locally next to this file, so there is no build step and no CDN dependency.
 */

import { createCharacter } from './character.js';
import { EXPRESSIONS, EXPRESSION_NAMES, ExpressionController } from './expressions.js';
import { IdleController } from './idle.js';
import { createStage } from './stage.js';

function validateExpression(value) {
  if (typeof value !== 'string' || !Object.hasOwn(EXPRESSIONS, value)) {
    throw new RangeError(
      `Unsupported expression "${String(value)}". Expected one of: ${EXPRESSION_NAMES.join(', ')}.`,
    );
  }
}

export function createAvatar(options = {}) {
  const container = options.container;
  if (!container || typeof container.appendChild !== 'function') {
    throw new TypeError('createAvatar requires a container element.');
  }

  const initialExpression = options.initialExpression ?? 'neutral';
  validateExpression(initialExpression);

  const requestedFps = Number(options.fps ?? 30);
  const fps = Number.isFinite(requestedFps)
    ? Math.min(60, Math.max(1, requestedFps))
    : 30;
  const transparent = options.transparent !== false;

  const stage = createStage(container, { transparent });
  const { rig, materials } = createCharacter();
  stage.scene.add(rig.root);
  stage.stats.materials = materials.length;

  const expression = new ExpressionController(rig, initialExpression);
  const idle = new IdleController(rig);

  let disposed = false;
  let rafId = 0;
  let lastFrame = 0;
  let hidden = typeof document !== 'undefined' && document.hidden;
  let intersecting = true;

  const frameInterval = 1000 / fps;

  const resizeObserver = typeof ResizeObserver !== 'undefined'
    ? new ResizeObserver(() => stage.resize())
    : null;
  if (resizeObserver) resizeObserver.observe(container);

  const intersectionObserver = typeof IntersectionObserver !== 'undefined'
    ? new IntersectionObserver((entries) => {
      const entry = entries[entries.length - 1];
      intersecting = entry ? entry.isIntersecting : true;
    }, { threshold: 0.01 })
    : null;
  if (intersectionObserver) intersectionObserver.observe(container);

  function onVisibilityChange() {
    hidden = document.hidden;
    lastFrame = 0;
  }
  document.addEventListener('visibilitychange', onVisibilityChange);

  function frame(now) {
    if (disposed) return;
    rafId = requestAnimationFrame(frame);

    if (lastFrame === 0) {
      lastFrame = now;
      return;
    }

    const elapsed = now - lastFrame;
    if (elapsed < frameInterval) return;
    lastFrame = now - (elapsed % frameInterval);

    if (hidden || !intersecting) return;

    // Clamp long pauses (tab wake-up, debugger) so the animation never jumps.
    const dt = Math.min(0.05, elapsed / 1000);
    expression.update(dt);
    idle.update(dt, expression);
    stage.render(now);
  }

  // Warm, settled first frame.
  idle.update(0.016, expression);
  stage.render(performance.now());
  rafId = requestAnimationFrame(frame);

  function assertActive() {
    if (disposed) throw new Error('This avatar instance has been disposed.');
  }

  return Object.freeze({
    setExpression(name) {
      assertActive();
      validateExpression(name);
      return expression.setExpression(name);
    },

    getExpression() {
      return disposed ? null : expression.currentName;
    },

    getStats() {
      return {
        expression: disposed ? null : expression.currentName,
        fps: Math.round(stage.stats.fps * 10) / 10,
        targetFps: fps,
        frames: stage.stats.frames,
        drawCalls: stage.stats.drawCalls,
        triangles: stage.stats.triangles,
        materials: stage.stats.materials,
        geometries: stage.stats.geometries,
        disposed,
      };
    },

    dispose() {
      if (disposed) return;
      disposed = true;
      cancelAnimationFrame(rafId);
      rafId = 0;
      if (resizeObserver) resizeObserver.disconnect();
      if (intersectionObserver) intersectionObserver.disconnect();
      document.removeEventListener('visibilitychange', onVisibilityChange);
      stage.dispose();
    },
  });
}

export { EXPRESSION_NAMES };
