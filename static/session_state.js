/* Frontend session state machine.
 *
 * The proctoring screen used to be a pile of independent booleans, polling
 * timers and optimistic DOM writes.  Every new backend condition produced a
 * combination nobody had considered: polls kept running after End Session,
 * buttons stayed enabled while a request was in flight, the same HTML was
 * updated by two different intervals, and tab-switch termination replaced the
 * page without releasing the camera.
 *
 * This module makes the screen an explicit, finite state machine:
 *
 *     boot ─┬─> verifying ─┐
 *           ├─> verified  ─┼─> ending  (terminal; page navigates away)
 *           └─> unverified ┘
 *     any live state ─────> terminated (terminal; hardware released)
 *
 * The phase is *derived* from the latest /status payload (that is the
 * "implicit" part): the server is the source of truth, the DOM is a function
 * of the phase plus the last status snapshot.  Polling is owned by one
 * controller and stops as soon as the machine reaches a terminal phase.
 *
 * The module has no DOM dependencies so its transitions can be exercised
 * directly from the browser console or a test harness.
 */
(function (global) {
    'use strict';

    const PHASES = Object.freeze({
        BOOT: 'boot',
        VERIFYING: 'verifying',
        VERIFIED: 'verified',
        UNVERIFIED: 'unverified',
        ENDING: 'ending',
        TERMINATED: 'terminated'
    });

    const LIVE_PHASES = [
        PHASES.BOOT,
        PHASES.VERIFYING,
        PHASES.VERIFIED,
        PHASES.UNVERIFIED
    ];

    const TRANSITIONS = Object.freeze({
        [PHASES.BOOT]: new Set([PHASES.VERIFYING, PHASES.VERIFIED, PHASES.UNVERIFIED, PHASES.ENDING, PHASES.TERMINATED]),
        [PHASES.VERIFYING]: new Set([PHASES.VERIFYING, PHASES.VERIFIED, PHASES.UNVERIFIED, PHASES.ENDING, PHASES.TERMINATED]),
        [PHASES.VERIFIED]: new Set([PHASES.VERIFYING, PHASES.VERIFIED, PHASES.UNVERIFIED, PHASES.ENDING, PHASES.TERMINATED]),
        [PHASES.UNVERIFIED]: new Set([PHASES.VERIFYING, PHASES.VERIFIED, PHASES.UNVERIFIED, PHASES.ENDING, PHASES.TERMINATED]),
        [PHASES.ENDING]: new Set(),
        [PHASES.TERMINATED]: new Set()
    });

    /** Derive the only valid session phase from a /status payload. */
    function derivePhase(status) {
        const verification = (status && status.verification) || {};
        if (verification.verification_mode && !verification.verification_complete) {
            return PHASES.VERIFYING;
        }
        if (verification.is_verified) {
            return PHASES.VERIFIED;
        }
        return PHASES.UNVERIFIED;
    }

    class SessionStateMachine {
        constructor() {
            this.phase = PHASES.BOOT;
            this.status = null;
            this.reason = 'init';
            this._listeners = new Set();
        }

        isFinal() {
            return this.phase === PHASES.ENDING || this.phase === PHASES.TERMINATED;
        }

        isLive() {
            return !this.isFinal();
        }

        canTransition(nextPhase) {
            const allowed = TRANSITIONS[this.phase];
            return Boolean(allowed && allowed.has(nextPhase));
        }

        transition(nextPhase, reason) {
            if (!this.canTransition(nextPhase)) {
                return false;
            }
            const changed = this.phase !== nextPhase;
            this.phase = nextPhase;
            this.reason = reason || this.reason;
            if (changed) {
                this._emit();
            }
            return true;
        }

        /**
         * Reconcile with the latest backend snapshot.
         * Always emits: audio/object flags can change without the phase
         * changing, and the controls must follow.
         */
        applyStatus(status) {
            if (this.isFinal()) {
                return false;
            }
            this.status = status || null;
            const nextPhase = derivePhase(status);
            const changed = nextPhase !== this.phase;
            this.phase = nextPhase;
            this.reason = 'status';
            this._emit();
            return changed;
        }

        beginEnding() {
            return this.transition(PHASES.ENDING, 'end-session');
        }

        terminate() {
            return this.transition(PHASES.TERMINATED, 'tab-limit');
        }

        subscribe(listener) {
            this._listeners.add(listener);
            listener(this);
            return () => this._listeners.delete(listener);
        }

        _emit() {
            this._listeners.forEach((listener) => {
                try {
                    listener(this);
                } catch (error) {
                    console.error('Session state listener failed:', error);
                }
            });
        }
    }

    /**
     * One timer per task, chained with setTimeout so a slow request can never
     * pile up.  stop() invalidates every in-flight chain via a generation
     * token; start() is idempotent.
     */
    class PollController {
        constructor(tasks, isEnabled) {
            this.tasks = tasks;
            this.isEnabled = isEnabled || (() => true);
            this._timers = new Map();
            this._generation = 0;
            this._started = false;
        }

        start() {
            if (this._started) {
                return;
            }
            this._started = true;
            this._generation += 1;
            this.tasks.forEach((task) => {
                this._schedule(task, task.immediate ? 0 : task.intervalMs);
            });
        }

        stop() {
            this._started = false;
            this._generation += 1;
            this._timers.forEach((timer) => clearTimeout(timer));
            this._timers.clear();
        }

        _schedule(task, delay) {
            if (!this._started) {
                return;
            }
            const generation = this._generation;
            const timer = setTimeout(() => {
                this._timers.delete(task.name);
                if (!this._started || generation !== this._generation || !this.isEnabled()) {
                    return;
                }
                Promise.resolve()
                    .then(() => task.run())
                    .catch((error) => console.error(`Polling task "${task.name}" failed:`, error))
                    .finally(() => {
                        if (this._started && generation === this._generation && this.isEnabled()) {
                            this._schedule(task, task.intervalMs);
                        }
                    });
            }, delay);
            this._timers.set(task.name, timer);
        }
    }

    global.ProctorSession = Object.freeze({
        PHASES,
        LIVE_PHASES,
        derivePhase,
        SessionStateMachine,
        PollController
    });
})(window);
