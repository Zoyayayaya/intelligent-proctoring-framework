"""Chapter 4: risk scoring and the avatar feedback mechanism."""

from pathlib import Path

from model import chapter, section, subsection, p, bullet, eq, table, figure, note

BASE = Path(__file__).resolve().parents[1]
FIG = BASE / "figures"

chapter(4, "Risk Scoring and Avatar-Based Feedback")

section("4.1", "Event-Based Scoring")
p("A per-frame score is unstable. One misclassified frame would add points, a blink "
  "would remove them, and the displayed number would oscillate faster than a human "
  "can interpret. The scoring layer therefore consumes events, not frames. An "
  "event is a named behaviour that is present or absent at a given time; the "
  "engine keeps one episode per behaviour, weights it by duration, decays it over "
  "time, caps the contribution of each evidence group and smooths the total. The "
  "result is a 0-100 index with a per-signal explanation.")
p("The design is explicitly not a probability. The weights and caps are product "
  "decisions chosen to make the score interpretable and to stop one weak signal "
  "dominating. They have not been fitted to labelled cheating data, and the report "
  "does not treat them as estimated parameters. Figure 4.1 shows the complete "
  "pipeline from detector output to the displayed category.")
figure(FIG / "fig-v2-scoring.png",
       "Figure 4.1: From detector output to a smoothed risk category", width=5.6)

section("4.2", "Event Model and Episode Lifecycle")
p("Every event belongs to one of four groups: identity, attention, objects or "
  "context. An episode records the event kind, group, weight, half-life, start "
  "time, last-seen time, duration thresholds, hold time, current points and "
  "whether it is active. Continuous events move through four states (Figure 4.2): "
  "idle, active while the signal is present, inactive during the hold period after "
  "the signal disappears, and decaying until the points fall below the retention "
  "threshold. If the signal returns before the episode expires, the same episode "
  "resumes rather than starting a second one.")
figure(FIG / "fig-6-1-lifecycle.png",
       "Figure 4.2: Lifecycle of a continuous event episode", width=4.8)

section("4.3", "Accumulation, Decay, Caps and Smoothing")
p("A continuous episode earns points gradually. Let Δt be the time since the "
  "episode started, w the event weight, c the event confidence, and the two "
  "thresholds at which an event starts and reaches full weight. The points at "
  "time t are")
eq("p(t) = w · f(Δt) · c,      f(Δt) = clip((Δt − t_{min})/(t_{full} − t_{min}), 0, 1)", "4.1")
p("A brief event therefore contributes nothing, and a sustained event reaches full "
  "weight at the second threshold. The thresholds differ by event: gaze and head reach full "
  "weight at ten seconds, a phone at five seconds, and a missing face at fifteen. "
  "This is the mechanism that separates a glance from a sustained deviation "
  "without a separate classifier. Some events are instantaneous and should not "
  "accumulate: a tab switch and an identity failure create a pulse, which starts "
  "inactive with its full points and then decays. Tab switches are applied once "
  "each, in the order 10, 20 and 30 points, and the third also terminates the "
  "browser session. An identity pulse requires two consecutive failures and a "
  "120 s gap from the previous pulse, which stops a burst of failed frames from "
  "producing repeated penalties.")
p("Every episode decays independently with a half-life. Before each update, an "
  "episode's points are reduced according to")
eq("p(t) = p₀ · 2^{−(t − t₀)/T½}", "4.2")
p("so an episode that is still present is re-weighted by its current duration "
  "rather than simply added to. Half-lives range from 30 s for attention events to "
  "300 s for tab switches. A decaying episode still contributes after it becomes "
  "inactive, which is why the score falls gradually rather than dropping to zero "
  "when a behaviour stops.")
p("Episodes are summed within their group and the group sum is capped. With the "
  "cap for group g and the points of each episode,")
eq("G_{g} = min(C_{g}, Σ p_{i}),      R = min(100, Σ G_{g})", "4.3")
p("The caps are identity 45, attention 25, objects 45 and context 30. They encode "
  "a policy: identity problems are serious, attention problems are weak evidence "
  "and are capped low, a phone is nearly as serious as an identity problem, and "
  "tab switches are context rather than proof. The displayed score is an "
  "exponential moving average of the raw score:")
eq("S_{t} = α R_{t} + (1 − α) S_{t−1},  α = 0.5", "4.4")
p("At the one-second update cadence, α = 0.5 gives a visible response within a few "
  "seconds without transmitting single-tick spikes. Both the raw and smoothed "
  "scores are exposed, so an invigilator can see whether a high value is a new "
  "event or a decaying one. Categories are assigned from the smoothed score: "
  "Normal below 20, Low 20-39, Moderate 40-59, High 60-79 and Critical 80-100.")

section("4.4", "Worked Scoring Example")
p("The following example is illustrative rather than measured. Verification has "
  "completed. At t = 10 s, gaze has been away since t = 0, the head has been away "
  "since t = 0, and a phone appeared at t = 8 s. Table 4.1 works through the "
  "arithmetic.")
table("Table 4.1: Worked example at t = 10 s",
      ["Event", "Weight", "Duration factor", "Points", "Group"],
      [
          ["Gaze away", "15", "1.00", "15.00", "attention"],
          ["Head away", "10", "1.00", "10.00", "attention"],
          ["Phone", "45", "0.25", "11.25", "objects"],
      ],
      ["l", "r", "r", "r", "l"])
p("The attention group is capped at 25, so it contributes min(25, 25) = 25. The "
  "object group contributes 11.25 and context is zero. The raw score is 36.25, "
  "displayed as 36 and classified as Low. If the previous smoothed score was 10, "
  "the new smoothed score is 0.5 × 36.25 + 0.5 × 10 = 23.1. After the gaze event "
  "ends its points halve every 30 s, while the phone continues to contribute until "
  "it leaves the frame and its half-life expires. The same arithmetic shows why a "
  "lone gaze event does not trigger an avatar message: 15 points stay below the "
  "20-point alert boundary, which is why attention feedback is designed around the "
  "combined gaze-and-head condition.")

section("4.5", "Avatar State Machine")
p("The avatar controller is a deterministic state machine over four states. It "
  "reads the smoothed score, the identity flags and the active contributions, and "
  "writes a state, a label, a message and a tone. Entry is immediate: a score of "
  "20 enters alert, 50 warning and 80 critical. Exit is delayed: the score must "
  "remain below the exit threshold for three seconds, or for ten seconds when "
  "returning to neutral. The asymmetric thresholds (20/17, 50/47, 80/77) plus the "
  "persistence rule prevent flicker when the score sits on a boundary (Figure 4.3, "
  "Table 4.2).")
figure(FIG / "fig-6-6-avatar-state.png",
       "Figure 4.3: Avatar state machine with entry and exit thresholds", width=5.2)
table("Table 4.2: Avatar states and expressions",
      ["State", "Entry", "Exit", "Label", "Expression"],
      [
          ["neutral", "< 20", "—", "All good", "neutral"],
          ["alert", "≥ 20", "< 17", "Please stay focused", "concerned"],
          ["warning", "≥ 50", "< 47", "Please follow the guidelines", "angry"],
          ["critical", "≥ 80", "< 77", "Please correct your behaviour", "angry"],
      ],
      ["l", "r", "r", "l", "l"])

section("4.6", "Message Priority, Hysteresis and Cooldowns")
p("Messages are selected from the active contributions, not from the state alone. "
  "A phone outranks every other condition; two or more attention indicators "
  "produce a combined posture message; gaze, head, tab, multiple faces, face "
  "absence and identity failure follow in that order. If no contribution is "
  "active, the warning and critical states still provide a generic message, while "
  "neutral has no bubble. Three timing rules govern the bubble: it stays visible "
  "for at least eight seconds so that it can be read; a lower-priority message "
  "cannot replace the current one within a ten-second cooldown; and a return to "
  "neutral requires ten seconds below the exit threshold. State and message are "
  "tracked separately, which is why the bubble can clear while a decaying episode "
  "still contributes to the score. Table 4.3 lists the principal messages.")
table("Table 4.3: Message selection for the principal conditions",
      ["Condition", "Message"],
      [
          ["Phone", "Please put your phone away."],
          ["Two or more attention indicators", "Please maintain an appropriate examination posture and keep your attention on the screen."],
          ["Gaze, warning or critical", "Please return your attention to the examination."],
          ["Gaze, otherwise", "Please look towards your screen."],
          ["Head", "Please keep your attention on the examination."],
          ["Tab switch", "Please remain on the examination tab."],
          ["Multiple faces", "Please make sure only the registered student is visible."],
          ["Face absent", "Please keep your face clearly visible to the camera."],
          ["Identity failure", "Please keep your face clearly visible so identity verification can continue."],
          ["Warning / critical fallback", "Please continue to follow the examination guidelines."],
      ],
      ["l", "l"], size=7.8)

section("4.7", "Expression Mapping")
p("The browser renders the avatar with Three.js. Four server states map to three "
  "expressions: neutral to neutral, alert to concerned, and both warning and "
  "critical to angry. Warning and critical remain distinguishable through the "
  "label, the message and the card tone even though the face is the same. Each "
  "expression is a set of target parameters for brow raise, brow angle, eyelid "
  "openness, mouth curve, mouth opening, cheek volume, head pitch, yaw, roll, lean "
  "and shoulders, blended with exponential damping so a change of state is "
  "animated rather than instantaneous.")

section("4.8", "Response Storyboard")
p("Figure 4.5 connects one trigger to one response for four representative "
  "scenarios, using the implemented messages, state thresholds and score "
  "contributions, and the rendered character from the application. The first row "
  "is the normal case: no active event, no bubble. The second reaches the "
  "attention cap through the combined gaze-and-head condition. The third shows "
  "the phone instruction, which outranks every other message. The fourth shows "
  "recovery after decay. None of these is a measured cheating episode; they "
  "demonstrate the mapping, not an accuracy claim.")
figure(FIG / "fig-v2-storyboard.png",
       "Figure 4.5: Implemented trigger-to-response storyboard", width=5.2)
p("The avatar has no write access to the score. It reads the risk snapshot and "
  "produces presentation fields; it cannot add, remove or modify points. This "
  "separation is deliberate: a feedback component that could change the score "
  "would create a loop in which the candidate's reaction to the avatar alters the "
  "evidence used to judge them. The deterrence rationale remains a hypothesis; "
  "this study does not measure whether the avatar changes behaviour, and the "
  "report does not claim that it does.")
