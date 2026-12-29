"""Chapters 6-7: scoring, avatar feedback and the user interface."""

from pathlib import Path

from model import chapter, section, subsection, p, bullet, eq, table, figure, note

BASE = Path(__file__).resolve().parents[1]
FIG = BASE / "figures"
ASSETS = BASE / "assets"


# --------------------------------------------------------------------------
# Chapter 6
# --------------------------------------------------------------------------

chapter(6, "Cheating-Risk Scoring and Avatar Feedback Mechanism")

section("6.1", "Rationale for Event-Based Scoring")
p("A per-frame score is unstable. A single misclassified frame would add points, "
  "a blink would remove them, and the displayed number would oscillate faster "
  "than a human can interpret. The scoring layer therefore consumes events, not "
  "frames. An event is a named behaviour that is present or absent at a given "
  "time; the engine maintains one episode per behaviour, weights it by duration, "
  "decays it over time, caps the contribution of each evidence group and smooths "
  "the total. The result is a 0-100 index with a per-signal explanation.")
p("The design is explicitly not a probability. The weights and caps are product "
  "decisions chosen to make the score interpretable and to keep one weak signal "
  "from dominating. They have not been fitted to labelled cheating data, and the "
  "report does not treat them as estimated parameters.")

section("6.2", "Event Model and Episode Lifecycle")
p("Every event belongs to one of four groups: identity, attention, objects or "
  "context. An episode records the event kind, its group, weight, half-life, "
  "start time, last-seen time, duration thresholds, hold time, current points "
  "and whether it is active. Continuous events move through four states "
  "(Figure 6.1): idle, active while the signal is present, inactive during the "
  "hold period after the signal disappears, and decaying until the points fall "
  "below the retention threshold. If the signal returns before the episode "
  "expires, the same episode resumes rather than starting a second one.")
figure(FIG / "fig-6-1-lifecycle.png",
       "Figure 6.1: Lifecycle of a continuous event episode")

section("6.3", "Continuous-Event Accumulation and Duration Weighting")
p("A continuous episode earns points gradually. Let Δt be the time since the "
  "episode started, w the event weight, c the event confidence and t_min and "
  "t_full the duration thresholds. The points at time t are")
eq("p(t) = w · f(Δt) · c", "6.1")
eq("f(Δt) = clip((Δt − t_min) / (t_full − t_min), 0, 1)", "6.2")
p("A brief event therefore contributes nothing, and a sustained event reaches "
  "full weight after t_full. The thresholds differ by event: gaze and head reach "
  "full weight at ten seconds, a phone at five seconds, and a missing face at "
  "fifteen seconds (Figure 6.2). This is the mechanism that separates a glance "
  "from a sustained deviation without a separate classifier.")
figure(FIG / "fig-6-3-duration.png",
       "Figure 6.2: Duration weighting for continuous events")

section("6.4", "Pulse Events and Repeated-Event Penalties")
p("Some events are instantaneous and should not accumulate. A tab switch and an "
  "identity failure create a pulse: the episode starts inactive with its full "
  "points and then decays. Tab switches are applied once each, in the order 10, "
  "20 and 30 points, and the third switch also terminates the browser session. "
  "Identity failure requires two consecutive failed verification statuses and at "
  "least 120 seconds since the previous identity pulse, which prevents a burst "
  "of failed frames from producing repeated penalties.")

section("6.5", "Temporal Decay")
p("Every episode decays independently with a half-life. For an episode with "
  "half-life T½ and points p₀ at time t₀,")
eq("p(t) = p₀ · 2^(−(t − t₀)/T½)", "6.3")
p("Decay is applied before each update, so an episode that is still present is "
  "re-weighted by its current duration rather than simply added to. Half-lives "
  "range from thirty seconds for attention events to three hundred seconds for "
  "tab switches (Figure 6.3). A decaying episode still contributes to the group "
  "sum after it becomes inactive; this is why the score falls gradually rather "
  "than dropping to zero when a behaviour stops.")
figure(FIG / "fig-6-2-decay.png",
       "Figure 6.3: Decay of episode points by half-life")

section("6.6", "Group Caps and Raw-Score Normalisation")
p("Episodes are summed within their group and the group sum is capped. With "
  "group g, cap C_g and episode points p_i,")
eq("G_g = min(C_g, Σ_{i∈g} p_i)", "6.4")
eq("R = min(100, Σ_g G_g),  g ∈ {identity, attention, objects, context}", "6.5")
p("The caps are identity 45, attention 25, objects 45 and context 30 "
  "(Figure 6.4). They encode a policy: identity problems are serious, attention "
  "problems are weak evidence and are capped low, a phone is nearly as serious "
  "as an identity problem, and tab switches are context rather than proof. The "
  "raw score R is capped at 100 before smoothing.")
figure(FIG / "fig-6-4-group-caps.png",
       "Figure 6.4: Maximum contribution of each evidence group")

section("6.7", "EMA Smoothing and Risk Categories")
p("The displayed score is an exponential moving average of the raw score:")
eq("S_t = α R_t + (1 − α) S_{t−1},  α = 0.5,  S₀ = R₀", "6.6")
p("At the one-second update cadence, α = 0.5 gives a visible response within a "
  "few seconds without transmitting single-tick spikes (Figure 6.5). The raw "
  "score and the smoothed score are both exposed, which lets an invigilator see "
  "whether a high value is a new event or a decaying one. Categories are "
  "assigned from the smoothed score: Normal below 20, Low 20-39, Moderate 40-59, "
  "High 60-79 and Critical 80-100.")
figure(FIG / "fig-6-5-ema.png",
       "Figure 6.5: Raw score and smoothed score after a step change")

section("6.8", "Identity Gate and Pending / Failed States")
p("No behavioural score is reported until identity verification succeeds. While "
  "verification is in progress the risk card shows a pending state and the "
  "avatar shows a monitoring message. If twenty seconds elapse without a "
  "successful match, the session is marked identity-failed and the interface "
  "states that human review is required; the behavioural score remains "
  "withheld. This is a safety decision: without a verified identity, a gaze or "
  "phone event cannot be attributed to the registered candidate.")

section("6.9", "Worked Scoring Example")
p("The following example is illustrative, not measured. Verification has "
  "completed. At t = 10 s, gaze has been away since t = 0, the head has been "
  "away since t = 0, and a phone appeared at t = 8 s. The duration factors are "
  "1.0 for gaze, 1.0 for head and 0.25 for the phone.")
table("Table 6.1: Worked example at t = 10 s",
      ["Event", "Weight", "Duration factor", "Points", "Group"],
      [
          ["Gaze away", "15", "1.00", "15.00", "attention"],
          ["Head away", "10", "1.00", "10.00", "attention"],
          ["Phone", "45", "0.25", "11.25", "objects"],
      ],
      ["l", "r", "r", "r", "l"])
p("The attention group is capped at 25, so it contributes min(25, 25) = 25. The "
  "object group contributes 11.25. Identity and context are zero. The raw score "
  "is 36.25, displayed as 36 and classified as Low. If the previous smoothed "
  "score was 10, the new smoothed score is 0.5 × 36.25 + 0.5 × 10 = 23.1. After "
  "the gaze event ends, its points halve every thirty seconds while the phone "
  "continues to contribute until it is removed from the frame and its half-life "
  "expires.")

section("6.10", "Avatar State Machine")
p("The avatar controller is a deterministic state machine over four states. It "
  "reads the smoothed score, the identity flags and the active contributions, "
  "and writes a state, a label, a message and a tone. Entry is immediate: a "
  "score of 20 enters alert, 50 enters warning and 80 enters critical. Exit is "
  "delayed: the state must remain below the exit threshold for three seconds, or "
  "for ten seconds when returning to neutral. The asymmetric thresholds "
  "(20/17, 50/47, 80/77) plus the persistence rule prevent flicker when the "
  "score sits on a boundary.")
figure(FIG / "fig-6-6-avatar-state.png",
       "Figure 6.6: Avatar state machine with entry and exit thresholds")
table("Table 6.2: Avatar states",
      ["State", "Entry", "Exit", "Label", "Expression"],
      [
          ["neutral", "< 20", "—", "All good", "neutral"],
          ["alert", "≥ 20", "< 17", "Please stay focused", "concerned"],
          ["warning", "≥ 50", "< 47", "Please follow the guidelines", "angry"],
          ["critical", "≥ 80", "< 77", "Please correct your behaviour", "angry"],
      ],
      ["l", "l", "l", "l", "l"])

section("6.11", "Message Selection and Priority")
p("Messages are selected from the active contributions, not from the state "
  "alone. A phone outranks every other condition. Two or more attention "
  "indicators produce a combined posture message. Gaze, head, tab, multiple "
  "faces, face absence and identity failure follow in that order. If no "
  "contribution is active, the warning and critical states still provide a "
  "generic message; neutral has no bubble.")
table("Table 6.3: Message priority",
      ["Priority", "Condition", "Message"],
      [
          ["100", "Phone", "Please put your phone away."],
          ["90", "Two or more of gaze, head, tab", "Please maintain an appropriate examination posture and keep your attention on the screen."],
          ["80", "Gaze, warning or critical", "Please return your attention to the examination."],
          ["80", "Gaze, otherwise", "Please look towards your screen."],
          ["70", "Head", "Please keep your attention on the examination."],
          ["60", "Tab switch", "Please remain on the examination tab."],
          ["50", "Multiple faces", "Please make sure only the registered student is visible."],
          ["40", "Face absent", "Please keep your face clearly visible to the camera."],
          ["35", "Identity failure", "Please keep your face clearly visible so identity verification can continue."],
          ["10", "Critical fallback", "Repeated unusual activity has been noticed. Please follow the examination guidelines."],
          ["10", "Warning fallback", "Please continue to follow the examination guidelines."],
          ["0", "Neutral", "No message"],
      ],
      ["r", "l", "l"])

section("6.12", "Hysteresis, Cooldowns and Recovery")
p("Three timing rules govern the bubble. A message stays visible for at least "
  "eight seconds so that it can be read. A message that is not higher priority "
  "cannot replace the current message within a ten-second cooldown. A return to "
  "neutral requires ten seconds below the exit threshold. The state and the "
  "message are tracked separately: an episode may still be decaying and "
  "contributing to the score while it is no longer active enough to justify a "
  "message, which is why the bubble can clear before the score returns to zero.")

section("6.13", "Three-Dimensional Expression Mapping")
p("The browser renders the avatar with Three.js. Four server states map to three "
  "expressions: neutral to `neutral`, alert to `concerned`, and both warning and "
  "critical to `angry`. Warning and critical remain distinguishable through the "
  "label, the message and the card tone even though the face is the same. Each "
  "expression is a set of target parameters (brow raise, brow angle, eyelid "
  "openness, mouth curve, mouth opening, cheek volume, head pitch, yaw, roll, "
  "lean and shoulder) blended with exponential damping, so a change of state is "
  "animated rather than instantaneous.")
figure(FIG / "fig-6-8-avatar-expressions.png",
       "Figure 6.7: The three rendered expressions: neutral, concerned and angry")
table("Table 6.4: Server state to expression mapping",
      ["Server state", "Expression", "Card tone", "Distinguishing text"],
      [
          ["neutral", "neutral", "neutral", "All good"],
          ["alert", "concerned", "alert", "Please stay focused"],
          ["warning", "angry", "warning", "Please follow the guidelines"],
          ["critical", "angry", "critical", "Please correct your behaviour"],
      ],
      ["l", "l", "l", "l"])

section("6.14", "Complete Avatar Response Inventory")
p("Table 6.5 is the complete inventory of states and responses in the current "
  "implementation. Every row is reachable from the code; no state is aspirational.")
table("Table 6.5: Complete avatar response inventory",
      ["ID", "Condition", "Trigger", "Expression", "Label", "Message", "Score impact", "Priority"],
      [
          ["A1", "Neutral", "score < 20, no active event", "neutral", "All good", "—", "none", "0"],
          ["A2", "Alert", "score ≥ 20", "concerned", "Please stay focused", "event message or none", "none", "event"],
          ["A3", "Warning", "score ≥ 50", "angry", "Please follow the guidelines", "guideline fallback", "none", "10"],
          ["A4", "Critical", "score ≥ 80", "angry", "Please correct your behaviour", "repeated-activity fallback", "none", "10"],
          ["A5", "Camera unavailable", "camera closed", "neutral", "Monitoring paused", "Monitoring paused — camera unavailable.", "none", "100"],
          ["A6", "Identity pending", "verification in progress", "neutral", "Identity check", "Identity verification is in progress.", "none", "100"],
          ["A7", "Identity failed", "20 s without match", "neutral", "Identity check", "Please keep your face clearly visible so identity verification can complete.", "none", "100"],
          ["A8", "Phone", "active phone episode", "angry", "state label", "Please put your phone away.", "45", "100"],
          ["A9", "Multiple attention", "≥ 2 of gaze, head, tab", "angry", "state label", "Please maintain an appropriate examination posture and keep your attention on the screen.", "capped", "90"],
          ["A10", "Gaze (alert)", "active gaze, alert", "concerned", "Please stay focused", "Please look towards your screen.", "15", "80"],
          ["A11", "Gaze (warning+)", "active gaze, warning or critical", "angry", "state label", "Please return your attention to the examination.", "15", "80"],
          ["A12", "Head", "active head episode", "angry", "state label", "Please keep your attention on the examination.", "10", "70"],
          ["A13", "Tab switch", "active tab pulse", "angry", "state label", "Please remain on the examination tab.", "10/20/30", "60"],
          ["A14", "Multiple faces", "face count > 1", "angry", "state label", "Please make sure only the registered student is visible.", "30", "50"],
          ["A15", "Face absent", "no face for 5 s", "angry", "state label", "Please keep your face clearly visible to the camera.", "15", "40"],
          ["A16", "Identity failure", "two failed checks, 120 s gap", "angry", "state label", "Please keep your face clearly visible so identity verification can continue.", "35 pulse", "35"],
      ],
      ["l", "l", "l", "l", "l", "l", "r", "r"], size=7.4)

section("6.15", "Why the Avatar Is Presentation-Only")
p("The avatar has no write access to the score. It reads the risk snapshot and "
  "produces presentation fields; it cannot add, remove or modify points. This "
  "separation is deliberate. A feedback component that could change the score "
  "would create a loop in which the candidate's reaction to the avatar alters "
  "the evidence used to judge them. It also keeps the evaluation tractable: the "
  "scoring rules can be tested without a browser, and the avatar rules can be "
  "tested without a detector.")
p("The deterrence rationale is a hypothesis. A visible, calm agent may make the "
  "candidate aware that behaviour is observed and may encourage a return to the "
  "screen. The present study does not measure whether it does. Claims about "
  "deterrence are therefore confined to future work (Section 9.6).")

section("6.16", "Summary")
p("The scoring mechanism converts noisy detections into duration-weighted, "
  "decaying, capped and smoothed evidence with a visible explanation. The avatar "
  "converts that evidence into a restrained, prioritised response. Both layers "
  "are deterministic and separately testable, which is what makes the evaluation "
  "in Chapter 8 meaningful even without labelled detector data.")


# --------------------------------------------------------------------------
# Chapter 7
# --------------------------------------------------------------------------

chapter(7, "User Interface and System Workflow")

section("7.1", "Registration and Student Selection")
p("Registration is a single form: student identifier, name, email, phone number "
  "and a passport-style photograph. The photograph is checked for quality and a "
  "single face; the encoding is stored in MongoDB and the image is written to "
  "the `passport_photos` directory. Existing students are listed below the form, "
  "and selecting one starts a session (Figure 7.1).")
figure(FIG / "fig-7-1-registration.png",
       "Figure 7.1: Registration and session workflow")

section("7.2", "Face-Verification Workflow")
p("Selecting a student opens the camera and starts the verification window. The "
  "dashboard shows the verification status, the current similarity, the number "
  "of checks and the time remaining. A successful match marks the session "
  "verified and releases the behavioural score; a timeout or repeated mismatch "
  "marks it failed and instructs the candidate to keep the face visible. The "
  "risk card shows an identity-check state rather than a numeric score until the "
  "gate opens.")

section("7.3", "Live Monitoring Dashboard")
p("The dashboard is a three-column layout under a header (Figure 7.2). The left "
  "column carries the video feed and the recalibration control. The centre "
  "column carries the virtual invigilator and the risk card. The right column "
  "carries the five detection tabs. A status strip above the feed summarises the "
  "session, the identity state and the tab-lock timer, and the End Session "
  "control is always visible.")
figure(ASSETS / "dashboard-cropped.png",
       "Figure 7.2: Live dashboard with the camera feed suppressed for publication",
       width=5.1)
p("The screenshot was captured from the running application with the video "
  "element replaced by a neutral placeholder, so no participant image appears in "
  "this report. The layout, controls and live values are otherwise unmodified.")

section("7.4", "Detection Tab Navigation and Results Panel")
table("Table 7.1: Detection tabs and displayed data",
      ["Tab", "Primary values", "Secondary values"],
      [
          ["Eye Tracking", "Gaze direction and confidence", "Blink rate, on-screen percentage, reading sessions"],
          ["Head Tracking", "Head direction and confidence", "Movement count, straight-time percentage, intensity, history"],
          ["Face Verification", "Verification state and confidence", "Checks, time remaining, last check"],
          ["Audio Monitoring", "Speech activity and last transcript", "Word and sentence counts, noise level, headphone state"],
          ["Object Detection", "Recent phone detections", "Total detections, time since last detection"],
      ],
      ["l", "l", "l"])

section("7.5", "Risk and Avatar Presentation")
p("The risk card shows the smoothed score, the category, a progress bar, the "
  "active contributions with their points and durations, and a compact meta line "
  "with tab count and peak score. The avatar card shows the state label, the "
  "current message and the rendered character. The two cards are adjacent so "
  "that the candidate and the invigilator can see why the agent is speaking.")

section("7.6", "Session Controls, Tab Guard and Termination")
p("Three tab switches are permitted evidence of leaving the examination. The "
  "first two produce a modal warning with a countdown; the third terminates the "
  "session, stops polling and releases the hardware. Each switch is also sent to "
  "the scoring engine as a pulse worth 10, 20 and 30 points respectively. The "
  "guard is a browser-level control, not a lockdown: it records and warns, but "
  "it cannot prevent a determined candidate from using another device.")

section("7.7", "Recording and PDF Reporting")
p("The dashboard can export a PDF report for a selected duration. The report "
  "contains session metadata, verification summary, gaze and head metrics, audio "
  "metrics and object detections, drawn on a simple canvas. The duration control "
  "is currently not applied to the underlying data; the report always summarises "
  "the current session. This is recorded as a known limitation rather than "
  "presented as a filtering feature.")

section("7.8", "Empty, Pending and Error States")
p("The interface degrades to explicit states rather than stale values. With no "
  "camera it shows a muted monitoring state and pauses the avatar; during "
  "verification it withholds the score and shows an identity check; a failed "
  "verification asks for human review; a missing face is shown on the gaze and "
  "head tabs; disabled object detection shows an inactive tab; and an "
  "unavailable microphone shows audio as inactive. Each state has a stated "
  "recovery action.")
table("Table 7.2: Interface states",
      ["State", "Display", "Recovery"],
      [
          ["No camera", "Monitoring paused; muted avatar", "Reconnect camera and start a session"],
          ["Identity pending", "Identity check; score withheld", "Keep face visible; wait for verification"],
          ["Identity failed", "Human review required; score withheld", "Restart session or review manually"],
          ["No face", "No-face status on gaze and head tabs", "Return to frame"],
          ["Object detection off", "Tab shows inactive", "Toggle detection on"],
          ["Audio unavailable", "Audio inactive", "Check microphone and permissions"],
      ],
      ["l", "l", "l"])

section("7.9", "Responsiveness and Accessibility")
p("The layout uses a fluid three-column grid that collapses to a single column "
  "on narrow screens. Status is never conveyed by colour alone: every state has "
  "a text label. The avatar carries an `aria-label` derived from the state label, "
  "and the message bubble is plain text. The video is a decorative monitoring "
  "element rather than the only source of information. Keyboard operation is "
  "limited to standard form controls and the tab-guard dialog; a full keyboard "
  "audit has not been performed.")

section("7.10", "Summary")
p("The interface exposes the evidence, the score and the feedback in one screen "
  "and degrades to explicit pending and error states rather than silently "
  "showing stale values. The next chapter evaluates the deterministic layers and "
  "the runtime behaviour, and states precisely what remains unmeasured.")
