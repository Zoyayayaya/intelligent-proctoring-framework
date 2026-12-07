/**
 * Idle life: breathing, blinking, small head sway, eye saccades and shoulder
 * follow-through. The controller only adds offsets on top of the expression
 * values, so expression transitions are never restarted or overridden.
 */

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function smoothstep(x) {
  const t = clamp(x, 0, 1);
  return t * t * (3 - 2 * t);
}

function damp(current, target, lambda, dt) {
  return target + (current - target) * Math.exp(-lambda * dt);
}

const BLINK_DURATION = 0.2;

export class IdleController {
  constructor(rig) {
    this.rig = rig;
    this.time = 0;
    this.blinkTime = -1;
    this.blink = 0;
    this.nextBlink = 1.6 + Math.random() * 2.4;

    this.saccadeYaw = 0;
    this.saccadePitch = 0;
    this.saccadeYawTarget = 0;
    this.saccadePitchTarget = 0;
    this.nextSaccade = 0.6 + Math.random() * 1.4;
  }

  update(dt, expression) {
    if (dt <= 0) return;
    this.time += dt;
    this.updateBlink(dt);
    this.updateSaccades(dt);

    const t = this.time;
    const breath = Math.sin(t * 1.0);
    const breathSmall = Math.sin(t * 1.0 - 0.55);

    const headPitch = 0.010 * Math.sin(t * 0.37 + 0.4) + 0.004 * Math.sin(t * 0.91 + 2.1);
    const headYaw = 0.016 * Math.sin(t * 0.29) + 0.006 * Math.sin(t * 0.67 + 1.7);
    const headRoll = 0.008 * Math.sin(t * 0.23 + 2.4);

    const params = expression.params;
    const head = this.rig.headPivot;
    head.rotation.x = params.headPitch + headPitch;
    head.rotation.y = params.headYaw + headYaw;
    head.rotation.z = params.headRoll + headRoll;
    head.position.y = this.rig.base.headY + 0.0012 * breath;

    const openness = clamp(params.eyeOpen * (1 - this.blink), 0, 1);
    const lidAngle = expression.lidClosedAngle
      + (expression.lidOpenAngle - expression.lidClosedAngle) * openness;

    for (const eye of this.rig.eyes) {
      eye.lid.rotation.x = lidAngle;
      eye.look.rotation.y = this.saccadeYaw;
      eye.look.rotation.x = this.saccadePitch;
    }

    const chest = this.rig.chest;
    chest.scale.set(
      1 + 0.0035 * breath,
      1 + 0.005 * breath,
      1 + 0.0035 * breath,
    );
    chest.position.y = this.rig.base.chestY + 0.0025 * breath;

    for (let i = 0; i < this.rig.arms.length; i++) {
      const arm = this.rig.arms[i];
      arm.group.position.y = arm.baseY + params.shoulder + 0.0012 * breathSmall;
      arm.group.rotation.z = arm.baseZ + arm.side * 0.0035 * breathSmall;
    }
  }

  updateBlink(dt) {
    if (this.blinkTime >= 0) {
      this.blinkTime += dt;
      const phase = this.blinkTime / BLINK_DURATION;
      if (phase < 0.34) {
        this.blink = smoothstep(phase / 0.34);
      } else if (phase < 0.48) {
        this.blink = 1;
      } else if (phase < 1) {
        this.blink = 1 - smoothstep((phase - 0.48) / 0.52);
      } else {
        this.blink = 0;
        this.blinkTime = -1;
        const doubleBlink = Math.random() < 0.13;
        this.nextBlink = this.time + (doubleBlink ? 0.23 : 2.4 + Math.random() * 3.4);
      }
      return;
    }

    if (this.time >= this.nextBlink) {
      this.blinkTime = 0;
      this.blink = 0;
    }
  }

  updateSaccades(dt) {
    if (this.time >= this.nextSaccade) {
      const settle = Math.random() < 0.28;
      this.saccadeYawTarget = settle ? 0 : (Math.random() * 2 - 1) * 0.07;
      this.saccadePitchTarget = settle ? 0 : (Math.random() * 2 - 1) * 0.035;
      this.nextSaccade = this.time + 1.3 + Math.random() * 2.3;
    }
    this.saccadeYaw = damp(this.saccadeYaw, this.saccadeYawTarget, 11, dt);
    this.saccadePitch = damp(this.saccadePitch, this.saccadePitchTarget, 11, dt);
  }
}
