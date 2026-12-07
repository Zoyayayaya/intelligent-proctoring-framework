import { createAvatar } from './index.js';

const COPY = {
  neutral: {
    name: 'Neutral',
    copy: 'Relaxed brows, open eyes and a slight smile. Upright, relaxed posture.',
  },
  concerned: {
    name: 'Concerned',
    copy: 'Inner brows raised, eyes a little wider. A small forward lean shows attention.',
  },
  angry: {
    name: 'Angry / upset',
    copy: 'Brows lowered inward, eyes narrowed, firm frown. Posture stays professional.',
  },
};

const container = document.getElementById('avatar-container');
const status = document.getElementById('status');
const nameEl = document.getElementById('expression-name');
const copyEl = document.getElementById('expression-copy');
const cycleButton = document.getElementById('cycle');
const buttons = Array.from(document.querySelectorAll('[data-expression]'));
const fpsEl = document.getElementById('stat-fps');
const trianglesEl = document.getElementById('stat-triangles');
const callsEl = document.getElementById('stat-calls');

const requestedState = new URLSearchParams(window.location.search).get('state');
const initialState = ['neutral', 'concerned', 'angry'].includes(requestedState)
  ? requestedState
  : 'neutral';

let avatar = createAvatar({
  container,
  initialExpression: initialState,
  fps: 30,
  transparent: true,
});
let lastExpression = initialState;

let cycleTimer = 0;
let cycleIndex = 0;
const cycleOrder = ['neutral', 'concerned', 'angry'];

function renderState(name) {
  const entry = COPY[name];
  status.dataset.state = name;
  container.dataset.state = name;
  nameEl.textContent = entry.name;
  copyEl.textContent = entry.copy;
  for (const button of buttons) {
    button.setAttribute('aria-pressed', String(button.dataset.expression === name));
  }
}

function setExpression(name) {
  avatar.setExpression(name);
  lastExpression = name;
  renderState(name);
}

function stopCycle() {
  if (!cycleTimer) return;
  window.clearInterval(cycleTimer);
  cycleTimer = 0;
  cycleButton.setAttribute('aria-pressed', 'false');
  cycleButton.textContent = 'Cycle all states';
}

function startCycle() {
  if (cycleTimer) return;
  cycleIndex = cycleOrder.indexOf(avatar.getExpression() ?? 'neutral');
  cycleTimer = window.setInterval(() => {
    cycleIndex = (cycleIndex + 1) % cycleOrder.length;
    setExpression(cycleOrder[cycleIndex]);
  }, 1700);
  cycleButton.setAttribute('aria-pressed', 'true');
  cycleButton.textContent = 'Stop cycling';
}

for (const button of buttons) {
  button.addEventListener('click', () => {
    stopCycle();
    setExpression(button.dataset.expression);
  });
}

cycleButton.addEventListener('click', () => {
  if (cycleTimer) stopCycle();
  else startCycle();
});

window.addEventListener('keydown', (event) => {
  const map = { 1: 'neutral', 2: 'concerned', 3: 'angry' };
  const name = map[event.key];
  if (!name) return;
  stopCycle();
  setExpression(name);
});

window.setInterval(() => {
  const stats = avatar.getStats();
  fpsEl.textContent = stats.fps ? `${stats.fps.toFixed(1)} / ${stats.targetFps} fps` : '—';
  trianglesEl.textContent = stats.triangles.toLocaleString();
  callsEl.textContent = String(stats.drawCalls);
}, 600);

renderState(initialState);

// Demo-only hook for automated visual checks. The reusable component itself
// does not depend on this global.
window.__avatarDemo = {
  get avatar() {
    return avatar;
  },
  container,
  createAvatar,
  recreate() {
    if (avatar.getStats().disposed) {
      avatar = createAvatar({
        container,
        initialExpression: lastExpression,
        fps: 30,
        transparent: true,
      });
      renderState(lastExpression);
    }
    return avatar;
  },
};
