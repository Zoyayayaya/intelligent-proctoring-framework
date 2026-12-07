/**
 * Dashboard adapter for the 3D invigilator.
 *
 * The Python avatar controller owns the four presentation states
 * (neutral / alert / warning / critical) and writes them to
 * `#avatar-card[data-state]`, which `static/script.js` already updates from
 * `/status`. This module only translates those states into the three 3D
 * expressions. It does not touch scoring, messages or polling.
 *
 * If WebGL is unavailable, the existing SVG remains visible as a fallback.
 */

import { createAvatar } from './index.js';

const EXPRESSION_BY_STATE = Object.freeze({
  neutral: 'neutral',
  alert: 'concerned',
  warning: 'angry',
  critical: 'angry',
});

const card = document.getElementById('avatar-card');
const stage = document.getElementById('dashboard-avatar-3d');
const fallback = document.getElementById('avatar-image');

function expressionForCard() {
  const state = card?.dataset.state || 'neutral';
  return EXPRESSION_BY_STATE[state] || 'neutral';
}

function init() {
  if (!card || !stage) return;

  let avatar;
  try {
    avatar = createAvatar({
      container: stage,
      initialExpression: expressionForCard(),
      fps: 30,
      transparent: true,
    });
  } catch (error) {
    console.error('[dashboard-avatar] 3D avatar unavailable; keeping SVG fallback.', error);
    return;
  }

  if (fallback) fallback.hidden = true;

  const sync = () => {
    if (!card) return;
    avatar.setExpression(expressionForCard());
    const label = document.getElementById('avatar-state')?.textContent;
    if (label) stage.setAttribute('aria-label', `Virtual invigilator, ${label}`);
  };

  sync();

  const observer = new MutationObserver(sync);
  observer.observe(card, {
    attributes: true,
    attributeFilter: ['data-state', 'data-tone'],
  });

  // Release the WebGL context when the dashboard navigates away (End Session
  // redirects to registration) or the page is closed.
  window.addEventListener('pagehide', () => {
    observer.disconnect();
    avatar.dispose();
  }, { once: true });

  // Diagnostic handle for integration checks; not part of the component API.
  window.__dashboardAvatar = avatar;
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init, { once: true });
} else {
  init();
}
