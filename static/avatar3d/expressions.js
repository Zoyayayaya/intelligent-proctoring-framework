/**
 * Expression targets and the small controller that blends between them.
 *
 * One parameter set drives every state. Each parameter has its own damping
 * rate, so eyebrows, lids, mouth and posture arrive at slightly different
 * times. New requests simply replace the targets; the current values are
 * never reset, which makes interruptions and rapid changes seamless.
 */

export const EXPRESSIONS = Object.freeze({
  neutral: Object.freeze({
    browRaise: 0.003,
    browInner: 0.004,
    browAngle: 0.02,
    browSqueeze: 0.002,
    eyeOpen: 0.96,
    mouthCurve: 0.62,
    mouthOpen: 0.035,
    cheek: 0.42,
    headPitch: 0.0,
    headYaw: 0.0,
    headRoll: 0.0,
    lean: 0.0,
    shoulder: 0.0,
  }),
  concerned: Object.freeze({
    browRaise: 0.015,
    browInner: 0.02,
    browAngle: 0.055,
    browSqueeze: 0.005,
    eyeOpen: 1.0,
    mouthCurve: -0.14,
    mouthOpen: 0.055,
    cheek: 0.52,
    headPitch: 0.045,
    headYaw: -0.016,
    headRoll: 0.012,
    lean: 0.022,
    shoulder: 0.006,
  }),
  angry: Object.freeze({
    browRaise: -0.012,
    browInner: -0.014,
    browAngle: 0.24,
    browSqueeze: 0.016,
    eyeOpen: 0.86,
    mouthCurve: -0.9,
    mouthOpen: 0.03,
    cheek: 0.18,
    headPitch: 0.038,
    headYaw: 0.009,
    headRoll: 0.016,
    lean: 0.016,
    shoulder: -0.002,
  }),
});

export const EXPRESSION_NAMES = Object.freeze(Object.keys(EXPRESSIONS));

// Units are 1/seconds for exponential damping. Different rates are the
// "overlapping action" of the face and body.
const RATES = Object.freeze({
  browRaise: 8.5,
  browInner: 7.0,
  browAngle: 7.5,
  browSqueeze: 6.5,
  eyeOpen: 6.0,
  mouthCurve: 5.0,
  mouthOpen: 5.5,
  cheek: 4.0,
  headPitch: 4.0,
  headYaw: 3.4,
  headRoll: 3.8,
  lean: 3.2,
  shoulder: 3.5,
});

const LID_OPEN = 0.0;
const LID_CLOSED = 1.31;

function damp(current, target, lambda, dt) {
  return target + (current - target) * Math.exp(-lambda * dt);
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

export class ExpressionController {
  constructor(rig, initial = 'neutral') {
    this.rig = rig;
    this.currentName = initial;
    this.target = EXPRESSIONS[initial];
    this.params = { ...this.target };

    // Cache base transforms once so idle/expression never drift.
    this.browBases = rig.brows.map((brow) => ({
      x: brow.baseX,
      y: brow.baseY,
    }));
    this.armBaseY = rig.arms.map((arm) => arm.baseY);
    this.armBaseZ = rig.arms.map((arm) => arm.baseZ);
    this.chestBaseY = rig.chest.position.y;
    this.headBaseY = rig.headPivot.position.y;

    this.applyStatic();
  }

  setExpression(name) {
    if (name === this.currentName) return false;
    this.currentName = name;
    this.target = EXPRESSIONS[name];
    return true;
  }

  update(dt) {
    if (dt <= 0) return;
    const params = this.params;
    const target = this.target;
    for (const key in params) {
      params[key] = damp(params[key], target[key], RATES[key], dt);
    }
    this.applyStatic();
  }

  /** Brow shape, mouth morphs, cheek volume and torso lean. */
  applyStatic() {
    const { rig, params } = this;

    rig.headMesh.morphTargetInfluences[0] = clamp(params.cheek, 0, 1);

    for (let i = 0; i < rig.brows.length; i++) {
      const brow = rig.brows[i];
      const base = this.browBases[i];
      brow.group.position.x = base.x - brow.side * params.browSqueeze;
      brow.group.position.y = base.y + params.browRaise;
      brow.group.rotation.z = brow.side * (params.browAngle - params.browInner);
    }

    const smile = clamp(params.mouthCurve, 0, 1);
    const frown = clamp(-params.mouthCurve, 0, 1);
    const open = clamp(params.mouthOpen, 0, 1);
    rig.mouth.upperLip.morphTargetInfluences[0] = smile;
    rig.mouth.upperLip.morphTargetInfluences[1] = frown;
    rig.mouth.upperLip.morphTargetInfluences[2] = open;
    rig.mouth.lowerLip.morphTargetInfluences[0] = smile;
    rig.mouth.lowerLip.morphTargetInfluences[1] = frown;
    rig.mouth.lowerLip.morphTargetInfluences[2] = open;
    rig.mouth.mouthLine.morphTargetInfluences[0] = smile;
    rig.mouth.mouthLine.morphTargetInfluences[1] = frown;
    rig.mouth.mouthLine.morphTargetInfluences[2] = open;
    rig.mouth.innerMouth.morphTargetInfluences[0] = open;

    rig.chest.rotation.x = params.lean;
  }

  /** Called by the idle controller after expression updates. */
  get eyeOpen() {
    return this.params.eyeOpen;
  }

  get lidOpenAngle() {
    return LID_OPEN;
  }

  get lidClosedAngle() {
    return LID_CLOSED;
  }
}
