"""Build the Intelligent Proctoring Avatar defence deck (15 main + 3 appendix)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\hp\.agents\skills\presentation-art-director\scripts")

from pptx.enum.shapes import MSO_SHAPE  # noqa: E402

from deckkit import Deck, PANEL, HAIR, MUTED, W, H, ML, MR  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
A = BASE / "assets"
OUT = BASE / "out"

WHITE = "FFFFFF"
INK = "1A1D21"
MUTED_C = "5B6672"
HAIR_C = "D8DEE4"
PANEL_C = "F1F4F7"
PALE = "C9DAE8"
LIGHTBLUE = "9FC3DC"


def build():
    deck = Deck(theme="navy")
    deck.warm = "C46A3A"
    deck.tint = "EAF2F8"
    deck.deep = "17324D"
    deck.accent = "2F6690"
    DEEP, ACC, TINT = deck.deep, deck.accent, deck.tint

    def notes(slide, text):
        deck.notes(slide, text)

    def crest(slide, x, y, size=0.86):
        deck.rect(slide, x, y, size, size, fill=WHITE, line=None)
        deck.image(slide, A / "jmi-crest.png", x + size * 0.1, y + size * 0.07,
                   w=size * 0.8)

    def arrow(slide, x, y, w=0.24, h=0.18, color=ACC):
        deck.rect(slide, x, y - h / 2, w, h, fill=color, line=None,
                  shape=MSO_SHAPE.RIGHT_ARROW)

    # ================================================================== 01
    s = deck.slide()
    deck.image(s, A / "gen-cover.png", 0, 0, w=W, h=H)
    crest(s, 0.62, 0.55)
    deck.text(s, 1.65, 0.78, 6.5, 0.4, "JAMIA MILLIA ISLAMIA", size=12.5,
              color=PALE, bold=True, caps=True, spacing=80)
    deck.text(s, 1.65, 1.11, 6.5, 0.35, "Department of Computational Mathematics",
              size=10.5, color=LIGHTBLUE)
    deck.kicker(s, "Minor Project Presentation", x=0.75, y=1.92,
                color=LIGHTBLUE, size=11.5)
    deck.text(s, 0.75, 2.32, 7.1, 1.9, "Intelligent\nProctoring Avatar",
              size=52, color=WHITE, font=deck.head, bold=True, line=1.03)
    deck.text(s, 0.75, 4.32, 6.6, 0.8,
              "A multimodal system for behavioural risk assessment\nand avatar-based feedback",
              size=16, color=PALE, line=1.25)
    deck.rect(s, 0.75, 5.36, 1.5, 0.05, fill=ACC, line=None)
    deck.text(s, 0.75, 5.62, 6.2, 0.35, "Adiba Ansari", size=16, color=WHITE,
              bold=True)
    deck.text(s, 0.75, 5.99, 6.6, 0.3,
              "M.Tech (Computational Mathematics)  ·  Roll No. 25MCT002",
              size=11.5, color=PALE)
    deck.text(s, 0.75, 6.44, 7.0, 0.3,
              "Under the supervision of Dr. Shahzad Alam", size=12,
              color=LIGHTBLUE, italic=True)
    deck.text(s, 0.75, 6.95, 7.0, 0.28, "December 2026", size=10.5,
              color=MUTED_C)
    notes(s, "Good morning. I'm Adiba Ansari, and this is Intelligent Proctoring "
             "Avatar — a proctoring prototype whose central design idea is that "
             "monitoring should be inspectable and its feedback should be calm, "
             "timely and never accusatory. Over the next twelve minutes I'll "
             "show the problem, the system, and exactly what the evidence does "
             "and does not support.")

    # ================================================================== 02
    s = deck.slide()
    deck.kicker(s, "The problem")
    deck.title(s, "A webcam sees behaviour, not intent", y=0.98, size=30)
    deck.text(s, ML, 1.92, 7.4, 0.3, "Signals a webcam can observe", size=10.5,
              color=MUTED_C, bold=True, caps=True, spacing=60)
    chips = [
        ("Gaze", "A glance to think looks the same as a glance away."),
        ("Head pose", "A tilt toward notes, or toward a second screen."),
        ("Phone", "A phone-shaped object is not always a phone."),
        ("Extra faces", "A sibling in the room, or a face on a poster."),
        ("Speech", "A question to the invigilator, or a conversation."),
        ("Tab switch", "A system dialog, or a search in another tab."),
    ]
    cw, ch, gx, gy = 2.42, 1.58, 0.14, 0.18
    for i, (title, note) in enumerate(chips):
        r, c = divmod(i, 3)
        x = ML + c * (cw + gx)
        y = 2.32 + r * (ch + gy)
        deck.rect(s, x, y, cw, ch, fill=PANEL_C, line=None)
        deck.rect(s, x, y, 0.05, ch, fill=HAIR_C, line=None)
        deck.text(s, x + 0.2, y + 0.18, cw - 0.35, 0.3, title, size=15,
                  bold=True, color=INK)
        deck.text(s, x + 0.2, y + 0.62, cw - 0.32, 0.85, note, size=12,
                  color=MUTED_C, line=1.28)
    qx, qw = 8.55, 4.18
    deck.rect(s, qx, 2.32, qw, 3.34, fill=TINT, line=None)
    deck.rect(s, qx, 2.32, 0.06, 3.34, fill=ACC, line=None)
    deck.text(s, qx + 0.32, 2.66, qw - 0.6, 1.0,
              "None of these signals\nis proof of misconduct.",
              size=21, color=DEEP, font=deck.head, bold=True, line=1.15)
    deck.text(s, qx + 0.32, 3.98, qw - 0.62, 1.45,
              "A false accusation can fail a student. A missed one can devalue a "
              "qualification. The system must show its reasoning and leave the "
              "verdict to a human.", size=12.5, color=MUTED_C, line=1.3)
    deck.footer(s, "Chapter 1 — Problem definition", page=True, total=15)
    notes(s, "Every signal a webcam can collect is ambiguous on its own. A "
             "glance, a tilt, a phone-shaped object — none of them is proof. "
             "The design consequence is the line on the right: the system has "
             "to show its reasoning, and the judgement of misconduct stays "
             "with a person.")

    # ================================================================== 03
    s = deck.slide()
    deck.kicker(s, "The gap")
    deck.title(s, "Monitoring that only watches leaves the candidate guessing",
               y=0.95, size=28)
    # left: typical loop
    lx, ly, lw, lh = ML, 2.15, 5.85, 3.55
    deck.rect(s, lx, ly, lw, lh, fill=PANEL_C, line=None)
    deck.text(s, lx + 0.3, ly + 0.22, lw - 0.6, 0.3, "Typical monitoring loop",
              size=10.5, color=MUTED_C, bold=True, caps=True, spacing=50)
    steps_l = ["Detectors", "Score", "Invigilator reviews"]
    for i, name in enumerate(steps_l):
        ny = ly + 0.72 + i * 0.82
        deck.rect(s, lx + 0.45, ny, lw - 0.9, 0.56, fill=WHITE, line=HAIR_C)
        deck.text(s, lx + 0.45, ny, lw - 0.9, 0.56, name, size=14,
                  color=MUTED_C, align="c", anchor="m")
        if i < 2:
            arrow(s, lx + lw / 2 - 0.12, ny + 0.7, color="B9C4CE")
    deck.text(s, lx + 0.45, ly + lh - 0.42, lw - 0.9, 0.28,
              "The candidate sees none of it.", size=12, color=MUTED_C,
              italic=True)
    # right: this project
    rx = 6.88
    deck.rect(s, rx, ly, lw, lh, fill=TINT, line=None)
    deck.rect(s, rx, ly, 0.06, lh, fill=ACC, line=None)
    deck.text(s, rx + 0.3, ly + 0.22, lw - 0.6, 0.3, "This project",
              size=10.5, color=ACC, bold=True, caps=True, spacing=50)
    steps_r = ["Detectors", "Explicit event score", "Candidate-facing avatar",
               "Candidate can correct"]
    for i, name in enumerate(steps_r):
        ny = ly + 0.68 + i * 0.66
        last = i == len(steps_r) - 1
        deck.rect(s, rx + 0.45, ny, lw - 0.9, 0.5,
                  fill=DEEP if last else WHITE, line=None if last else HAIR_C)
        deck.text(s, rx + 0.45, ny, lw - 0.9, 0.5, name, size=13.5,
                  color=WHITE if last else INK, bold=last, align="c", anchor="m")
        if i < len(steps_r) - 1:
            arrow(s, rx + lw / 2 - 0.12, ny + 0.58)
    deck.rect(s, ML, 6.02, 12.13, 0.012, fill=HAIR_C, line=None)
    deck.text(s, ML, 6.18, 12.13, 0.5,
              "The gap is not detection. It is feedback: timely, restrained, and "
              "explained by a rule anyone can inspect.",
              size=16.5, color=DEEP, font=deck.head, bold=True)
    deck.footer(s, "Chapter 2 §2.7 — Research gap", page=True, total=15)
    notes(s, "Existing monitoring mostly closes the loop between detection and "
             "an invigilator. That leaves two gaps: the candidate never gets a "
             "chance to correct a small deviation, and the rule connecting a "
             "score to behaviour is hidden. The project closes both — a "
             "transparent score and a restrained agent that speaks to the "
             "candidate. That is the gap the next section answers.")

    # ================================================================== 04
    s = deck.slide()
    deck.image(s, A / "gen-divider-system.png", 0, 0, w=W, h=H)
    deck.text(s, ML, 2.25, 2.0, 1.0, "01", size=58, color=ACC,
              font=deck.head, bold=True)
    deck.text(s, ML, 3.25, 7.2, 0.9, "Inside the system", size=42, color=WHITE,
              font=deck.head, bold=True)
    deck.rect(s, ML, 4.45, 1.4, 0.05, fill=ACC, line=None)
    deck.text(s, ML, 4.72, 6.9, 0.8,
              "Five signals, one explicit snapshot, and one restrained\nfeedback layer.",
              size=16, color=PALE, line=1.35)
    deck.footer(s, dark=True, page=True, total=15)
    notes(s, "So how does it work? This section walks through one session: "
             "from registration and verification, through the scoring engine, "
             "to the avatar that speaks to the candidate.")

    # ================================================================== 05
    s = deck.slide()
    deck.kicker(s, "How a session runs")
    deck.title(s, "One session, five signals, one explicit snapshot", y=0.95,
               size=28)
    nodes = [
        ("Register", "photo + details"),
        ("Verify", "3 samples · 2 matches"),
        ("Calibrate", "gaze + head pose"),
        ("Monitor", "one FaceMesh pass"),
        ("Snapshot", "every 1 s"),
        ("Score", "events → risk index"),
        ("Avatar", "state + message"),
    ]
    nw, nh, gap = 1.56, 1.12, 0.18
    for i, (head, sub) in enumerate(nodes):
        x = ML + i * (nw + gap)
        key = i == 4
        deck.rect(s, x, 2.05, nw, nh, fill=DEEP if key else PANEL_C,
                  line=None if key else HAIR_C)
        deck.text(s, x + 0.12, 2.24, nw - 0.24, 0.35, head, size=13.5,
                  bold=True, color=WHITE if key else INK, align="c")
        deck.text(s, x + 0.1, 2.66, nw - 0.2, 0.42, sub, size=9.5,
                  color=PALE if key else MUTED_C, align="c", line=1.2)
        if i < len(nodes) - 1:
            arrow(s, x + nw + 0.015, 2.6, w=0.15, h=0.14, color="9FB3C4")
    # snapshot panel
    py, ph = 3.72, 1.62
    deck.rect(s, ML, py, 12.13, ph, fill=TINT, line=None)
    deck.rect(s, ML, py, 0.06, ph, fill=ACC, line=None)
    deck.text(s, ML + 0.32, py + 0.2, 11.5, 0.32,
              "The snapshot is the only interface between detection and scoring",
              size=15, bold=True, color=DEEP)
    fields = ["verification_status", "face_count", "gaze_away", "head_away",
              "phone_visible", "audio"]
    fw, fg = 1.82, 0.11
    for i, f in enumerate(fields):
        fx = ML + 0.32 + i * (fw + fg)
        deck.rect(s, fx, py + 0.78, fw, 0.5, fill=WHITE, line=HAIR_C)
        deck.text(s, fx, py + 0.78, fw, 0.5, f, size=10.5, color=DEEP,
                  align="c", anchor="m", font="Consolas")
    deck.text(s, ML, 5.66, 12.13, 0.6,
              "Because every detector reaches the score through the same snapshot, "
              "every point on the index can be traced back to a named observation.",
              size=14, color=MUTED_C)
    deck.footer(s, "app.py · Chapter 3 §3.1–3.4", page=True, total=15)
    notes(s, "A session has a simple rhythm. After registration the identity is "
             "verified with three samples and two consecutive matches, both "
             "trackers calibrate, and monitoring begins. The key engineering "
             "choice is the one-second snapshot: gaze, head, phone, faces and "
             "audio all reach the scoring engine through this single explicit "
             "record. That is what makes a score explainable.")

    # ================================================================== 06
    s = deck.slide()
    deck.kicker(s, "Scoring")
    deck.title(s, "Behaviour becomes evidence through events, not frames", y=0.95,
               size=28)
    stages = [
        ("Event episode", "one per behaviour"),
        ("Duration weight", "glance ≠ sustained"),
        ("Decay + caps", "half-life · group limits"),
        ("EMA", "smooth, 1 Hz"),
        ("Category", "normal → critical"),
    ]
    sw, sh, sgap = 2.1, 0.86, 0.35
    for i, (head, sub) in enumerate(stages):
        x = ML + i * (sw + sgap)
        hi = i == 2
        deck.rect(s, x, 1.88, sw, sh, fill=DEEP if hi else PANEL_C,
                  line=None if hi else HAIR_C)
        deck.text(s, x + 0.12, 2.02, sw - 0.24, 0.3, head, size=12.5,
                  bold=True, color=WHITE if hi else INK, align="c")
        deck.text(s, x + 0.12, 2.34, sw - 0.24, 0.3, sub, size=9.5,
                  color=PALE if hi else MUTED_C, align="c")
        if i < len(stages) - 1:
            arrow(s, x + sw + 0.06, 2.31, w=0.22, h=0.16)
    # left: worked example
    lx = ML
    deck.text(s, lx, 3.18, 5.6, 0.3, "Worked example — at 10 seconds", size=10.5,
              color=ACC, bold=True, caps=True, spacing=50)
    rows = [
        ("Gaze away", "15 × 1.00", "15.0", "attention"),
        ("Head away", "10 × 1.00", "10.0", "attention"),
        ("Phone", "45 × 0.25", "11.25", "objects"),
    ]
    y = 3.56
    for i, (name, calc, pts, group) in enumerate(rows):
        deck.text(s, lx, y, 2.0, 0.32, name, size=13, color=INK, bold=True)
        deck.text(s, lx + 1.85, y, 1.7, 0.32, calc, size=12.5, color=MUTED_C)
        deck.text(s, lx + 3.5, y, 0.8, 0.32, pts, size=13, color=INK,
                  align="r")
        deck.text(s, lx + 4.45, y, 1.1, 0.32, group, size=10.5, color=MUTED_C)
        deck.rect(s, lx, y + 0.42, 5.6, 0.01, fill=HAIR_C, line=None)
        y += 0.56
    deck.rect(s, lx, 5.42, 5.6, 0.78, fill=TINT, line=None)
    deck.rect(s, lx, 5.42, 0.05, 0.78, fill=ACC, line=None)
    deck.text(s, lx + 0.22, 5.42, 5.3, 0.78,
              "Attention capped at 25 + phone 11.25 → raw 36.25\n→ EMA 23.1 → Low",
              size=12.5, color=DEEP, bold=True, anchor="m", line=1.28)
    deck.text(s, lx, 6.32, 5.6, 0.35,
              "Weights and caps are design decisions, not fitted parameters.",
              size=11, color=MUTED_C, italic=True)
    # right: chart
    deck.image(s, A / "chart-score.png", 6.55, 3.12, w=6.18)
    deck.footer(s, "scoring.py · Chapter 4 §4.2–4.4", page=True, total=15)
    notes(s, "The engine consumes events, not frames. A short glance earns "
             "nothing; a sustained event reaches full weight, then decays with "
             "a half-life. Each group is capped — attention at 25, objects at "
             "45 — so one weak signal cannot dominate. The chart shows a mixed "
             "sequence: sustained gaze and head hit the attention cap, a phone "
             "adds its share, and the smoothed line follows without spikes. "
             "These weights are policy choices, not fitted parameters.")

    # ================================================================== 07
    s = deck.slide()
    deck.kicker(s, "Avatar feedback")
    deck.title(s, "Four states, three expressions, one calm channel", y=0.95,
               size=28)
    states = [
        ("neutral", "score < 20", "—", PANEL_C, INK),
        ("alert", "enter ≥ 20", "exit < 17 after 3 s", TINT, DEEP),
        ("warning", "enter ≥ 50", "exit < 47 after 3 s", "DCE9F3", DEEP),
        ("critical", "enter ≥ 80", "exit < 77 after 3 s", DEEP, WHITE),
    ]
    sy, shh = 1.95, 0.62
    for i, (name, enter, exit_, fill, col) in enumerate(states):
        y = sy + i * (shh + 0.2)
        deck.text(s, ML, y, 1.5, shh, enter, size=11, color=MUTED_C,
                  anchor="m")
        deck.rect(s, ML + 1.55, y, 2.35, shh, fill=fill, line=None)
        deck.text(s, ML + 1.55, y, 2.35, shh, name, size=15, bold=True,
                  color=col, align="c", anchor="m", font=deck.head)
        deck.text(s, ML + 4.12, y, 2.2, shh, exit_, size=10.5, color=MUTED_C,
                  anchor="m")
    deck.text(s, ML, 5.6, 5.6, 0.7,
              "Entry is immediate. Downgrade requires 3 s of persistence — "
              "10 s to return to neutral.", size=12.5, color=MUTED_C, line=1.3)
    # renders
    renders = [("avatar-neutral.png", "Neutral", "neutral state"),
               ("avatar-concerned.png", "Concerned", "alert state"),
               ("avatar-angry.png", "Angry", "warning + critical")]
    rw = 1.72
    for i, (img, label, sub) in enumerate(renders):
        x = 6.95 + i * (rw + 0.33)
        deck.image(s, A / img, x, 2.02, w=rw, h=rw)
        deck.text(s, x, 3.86, rw, 0.3, label, size=13, bold=True, color=DEEP,
                  align="c")
        deck.text(s, x - 0.1, 4.16, rw + 0.2, 0.3, sub, size=10, color=MUTED_C,
                  align="c")
    deck.rect(s, 6.95, 4.78, 5.76, 0.012, fill=HAIR_C, line=None)
    deck.text(s, 6.95, 4.98, 5.76, 0.7,
              "\u201cThe face shows concern, not accusation.\u201d",
              size=17, color=DEEP, font=deck.head, italic=True)
    deck.text(s, 6.95, 5.66, 5.76, 0.8,
              "Warning and critical share the angry face; the label, message and "
              "card tone keep them distinct.", size=11.5, color=MUTED_C, line=1.3)
    deck.footer(s, "avatar.py · Chapter 4 §4.5–4.7", page=True, total=15)
    notes(s, "The avatar is a deterministic four-state machine. Entry is "
             "immediate at 20, 50 and 80; exit is deliberately slower, with a "
             "three-second persistence rule and ten seconds to return to calm. "
             "Four states map to three rendered expressions: neutral, "
             "concerned and angry. Warning and critical share the angry face, "
             "but their labels and messages differ. The important point is "
             "that the face is concerned, not accusatory.")

    # ================================================================== 08
    s = deck.slide()
    deck.kicker(s, "In the product")
    deck.title(s, "The dashboard shows the evidence and the agent in one view",
               y=0.95, size=28)
    img_x, img_y, img_w = 6.12, 1.82, 6.6
    img_h = img_w / 1.342
    deck.rect(s, img_x - 0.04, img_y - 0.04, img_w + 0.08, img_h + 0.08,
              fill=PANEL_C, line=HAIR_C)
    deck.image(s, A / "dashboard.png", img_x, img_y, w=img_w, h=img_h)
    items = [
        ("Session banner", "Identity state, verification countdown, tab-lock "
         "timer and End Session."),
        ("Risk card", "Smoothed score, category and active contributions with "
         "points and durations."),
        ("Virtual invigilator", "State label, current message and the rendered "
         "character in the same frame."),
        ("Detection tabs", "Gaze, head, face, audio and phone evidence behind "
         "the score."),
    ]
    for i, (head, body) in enumerate(items):
        y = 1.92 + i * 1.2
        deck.rect(s, ML, y, 0.36, 0.36, fill=ACC, line=None,
                  shape=MSO_SHAPE.OVAL)
        deck.text(s, ML, y, 0.36, 0.36, str(i + 1), size=13, color=WHITE,
                  bold=True, align="c", anchor="m")
        deck.text(s, ML + 0.52, y - 0.04, 4.7, 0.32, head, size=14, bold=True,
                  color=DEEP)
        deck.text(s, ML + 0.52, y + 0.3, 4.75, 0.7, body, size=11.5,
                  color=MUTED_C, line=1.28)
    # markers over the screenshot
    marks = [
        (1, img_x + 0.14, img_y + 0.09),
        (3, img_x + img_w * 0.57, img_y + img_h * 0.36),
        (2, img_x + img_w * 0.57, img_y + img_h * 0.69),
        (4, img_x + img_w * 0.79, img_y + img_h * 0.25),
    ]
    for num, mx, my in marks:
        deck.rect(s, mx, my, 0.34, 0.34, fill=WHITE, line=DEEP,
                  shape=MSO_SHAPE.OVAL)
        deck.text(s, mx, my, 0.34, 0.34, str(num), size=12, color=DEEP,
                  bold=True, align="c", anchor="m")
    deck.footer(s, "Screenshot from the running application; camera feed "
                   "suppressed for publication", page=True, total=15)
    notes(s, "This is the application as the candidate and invigilator see it. "
             "The banner carries identity and session state. The centre column "
             "holds the avatar and the risk card, so the reason for a message "
             "sits right next to the message. The right panel exposes the raw "
             "evidence tab by tab. No camera image is shown here because the "
             "feed is suppressed for publication.")

    # ================================================================== 09
    s = deck.slide()
    deck.kicker(s, "Feedback rules")
    deck.title(s, "Message priority keeps feedback specific and restrained",
               y=0.95, size=27)
    deck.text(s, ML, 1.86, 4.0, 0.3, "Priority", size=10.5, color=ACC,
              bold=True, caps=True, spacing=50)
    pr = [("Phone", "100"), ("Two or more attention", "90"), ("Gaze", "80"),
          ("Head", "70"), ("Tab switch", "60"), ("Multiple faces", "50"),
          ("Face absent", "40"), ("Identity failure", "35")]
    y = 2.18
    for i, (name, val) in enumerate(pr):
        deck.text(s, ML, y, 3.4, 0.3, name, size=12.5, color=INK)
        deck.text(s, ML + 3.45, y, 0.6, 0.3, val, size=12.5, color=ACC,
                  bold=True, align="r")
        deck.rect(s, ML, y + 0.35, 4.05, 0.01, fill=HAIR_C, line=None)
        y += 0.43
    deck.text(s, ML, 5.72, 4.1, 0.7,
              "Min display 8 s  ·  cooldown 10 s\nDowngrade persistence 3 s",
              size=11, color=MUTED_C, line=1.35)
    # storyboard
    rows = [
        ("avatar-neutral.png", "Normal", "neutral",
         "All good — no message bubble."),
        ("avatar-concerned.png", "Sustained attention", "alert",
         "Please maintain an appropriate examination posture and keep your "
         "attention on the screen."),
        ("avatar-angry.png", "Phone detected", "alert",
         "Please put your phone away."),
        ("avatar-neutral.png", "Recovery", "neutral",
         "All good, after decay falls below 17."),
    ]
    sx, sw = 5.0, 7.73
    ry, rh, rg = 1.88, 1.08, 0.1
    for i, (img, name, state, msg) in enumerate(rows):
        y = ry + i * (rh + rg)
        deck.rect(s, sx, y, sw, rh, fill=PANEL_C if i % 2 == 0 else "FAFBFC",
                  line=HAIR_C)
        deck.image(s, A / img, sx + 0.12, y + 0.1, w=0.88, h=0.88)
        deck.text(s, sx + 1.15, y + 0.13, 3.0, 0.26, name, size=12.5,
                  bold=True, color=DEEP)
        deck.text(s, sx + 4.15, y + 0.10, 1.5, 0.24, state, size=9.5,
                  color=MUTED_C, align="r", caps=True, spacing=20)
        deck.text(s, sx + 1.15, y + 0.43, sw - 1.35, 0.58, msg, size=12,
                  color=INK, italic=True, line=1.25)
    deck.footer(s, "avatar.py · Chapter 4 §4.6–4.8", page=True, total=15)
    notes(s, "When there is something to say, the message is chosen from the "
             "evidence, not from the state alone. Phone outranks everything; "
             "two attention signals are combined into one instruction. A "
             "message stays visible for at least eight seconds and cannot be "
             "replaced within ten seconds unless it is more important. The "
             "storyboard shows the implemented messages with the actual "
             "renders.")

    # ================================================================== 10
    s = deck.slide()
    deck.image(s, A / "gen-divider-evidence.png", 0, 0, w=W, h=H)
    deck.text(s, ML, 2.25, 2.0, 1.0, "02", size=58, color=ACC,
              font=deck.head, bold=True)
    deck.text(s, ML, 3.25, 7.2, 0.9, "Evidence", size=42, color=WHITE,
              font=deck.head, bold=True)
    deck.rect(s, ML, 4.45, 1.4, 0.05, fill=ACC, line=None)
    deck.text(s, ML, 4.72, 6.9, 0.8,
              "What the rules and the runtime actually do —\nand what they do not show.",
              size=16, color=PALE, line=1.35)
    deck.footer(s, dark=True, page=True, total=15)
    notes(s, "Now to the evidence. I'll separate two questions: do the rules "
             "behave as specified, and does the system perform well enough to "
             "be usable? Detector accuracy is kept for the appendix and the "
             "questions.")

    # ================================================================== 11
    s = deck.slide()
    deck.kicker(s, "Proof · Rules")
    deck.title(s, "The deterministic layers behave exactly as specified", y=0.95,
               size=28)
    deck.metrics(s, [
        ("69 / 69", "Unit tests", "camera-free regression suite"),
        ("11 / 11", "Scoring checks", "caps, decay, identity gate, bands"),
        ("13 / 13", "Avatar scenarios", "states, priority, cooldown, downgrade"),
        ("0", "False gaze labels", "in 7,500 neutral synthetic frames"),
    ], x=ML, y=1.95, w=12.13, per_row=4, gap=0.15, value_size=36,
        label_size=12, height=1.55)
    cols = [
        ("Scoring", "A neutral session stays at zero; sustained gaze reaches "
         "15 and the attention group caps at 25; the identity gate withholds "
         "the score while verification is pending."),
        ("Avatar", "Boundaries 19/20, 49/50 and 79/80 behave exactly; the "
         "phone message outranks attention; duplicate messages respect the "
         "cooldown; camera-off and identity-pending stay muted."),
        ("Synthetic gaze", "Twenty-five runs of 300 jittered neutral frames "
         "produced no direction label; deliberate offsets are detected "
         "cleanly at 6 px and above."),
    ]
    for i, (head, body) in enumerate(cols):
        x = ML + i * 4.12
        deck.rect(s, x, 3.92, 3.88, 0.012, fill=HAIR_C, line=None)
        deck.text(s, x, 4.1, 3.8, 0.3, head, size=14, bold=True, color=DEEP)
        deck.text(s, x, 4.44, 3.75, 1.45, body, size=12, color=MUTED_C, line=1.32)
    deck.rect(s, ML, 6.0, 12.13, 0.62, fill=TINT, line=None)
    deck.rect(s, ML, 6.0, 0.05, 0.62, fill=ACC, line=None)
    deck.text(s, ML + 0.22, 6.0, 11.7, 0.62,
              "These checks confirm the rules match their specification. They "
              "are not accuracy evidence: the score remains a heuristic index.",
              size=12, color=DEEP, anchor="m")
    deck.footer(s, "verification/ · evaluation/ — Chapter 5 §5.3–5.4",
                page=True, total=15)
    notes(s, "First question: do the rules do what the report says? The "
             "camera-free unit suite passes 69 of 69; eleven scoring sequences "
             "match their specification; thirteen avatar scenarios match the "
             "states and messages; and a synthetic neutral hold of 7,500 "
             "frames produced no false direction. These test the software "
             "against its own rules — they are not accuracy evidence, and the "
             "report is explicit about that.")

    # ================================================================== 12
    s = deck.slide()
    deck.kicker(s, "Proof · Runtime")
    deck.title(s, "It holds a usable frame rate on ordinary hardware", y=0.95,
               size=28)
    deck.image(s, A / "chart-fps.png", ML, 1.98, w=6.1)
    deck.text(s, ML, 5.32, 5.9, 0.35,
              "60-second active session on the reference laptop, CPU only.",
              size=11, color=MUTED_C, italic=True)
    vals = [
        ("34–43%", "CPU", "share of one core"),
        ("460–572 MB", "Resident memory", "idle to active"),
        ("2.2 s", "Feedback latency", "one sample"),
        ("57", "Object runs", "in 60 seconds"),
    ]
    gx, gy, cw, ch = 6.85, 1.98, 2.84, 1.32
    for i, (val, label, sub) in enumerate(vals):
        r, c = divmod(i, 2)
        x = gx + c * (cw + 0.17)
        y = gy + r * (ch + 0.16)
        deck.rect(s, x, y, cw, ch, fill=PANEL_C, line=None)
        deck.text(s, x + 0.2, y + 0.14, cw - 0.4, 0.48, val, size=24,
                  color=DEEP, font=deck.head, bold=True)
        deck.text(s, x + 0.2, y + 0.63, cw - 0.4, 0.26, label, size=11.5,
                  bold=True, color=INK)
        deck.text(s, x + 0.2, y + 0.88, cw - 0.4, 0.24, sub, size=9.5,
                  color=MUTED_C, italic=True)
    deck.rect(s, gx, 5.02, 5.88, 0.66, fill=TINT, line=None)
    deck.rect(s, gx, 5.02, 0.05, 0.66, fill=ACC, line=None)
    deck.text(s, gx + 0.2, 5.02, 5.55, 0.66,
              "Latency includes the 1 s server tick and a 1.5 s browser poll — "
              "one observation, not a distribution.", size=11.5, color=DEEP,
              anchor="m")
    deck.text(s, gx, 5.86, 5.88, 0.6,
              "One machine, one camera, 60-second windows: these figures "
              "characterise this laptop only.", size=11, color=MUTED_C,
              italic=True)
    deck.footer(s, "Chapter 5 §5.7 · Tables 5.6, Figure 5.3", page=True, total=15)
    notes(s, "Second question: is it usable? On this laptop the capture thread "
             "holds about thirty frames per second while the analysis loop "
             "sustains 12.7, and the avatar renders at 29.9. CPU stays under "
             "half of one core and memory under 600 MB. The single feedback "
             "sample showed a state change in about 2.2 seconds, including the "
             "one-second server tick and a 1.5-second poll. These are "
             "single-machine measurements, not a universal claim.")

    # ================================================================== 13
    s = deck.slide()
    deck.kicker(s, "Limits")
    deck.title(s, "What the evidence does not show", y=0.95, size=28)
    deck.text(s, ML, 1.78, 12.0, 0.4,
              "Working software, preliminary evidence — and the report says so.",
              size=15, color=MUTED_C, italic=True)
    blocks = [
        ("Preliminary detectors",
         "One participant, one camera. Gaze reaches 74.1% and head 19.9% on "
         "single-session data; the thresholds were set from the same session."),
        ("Cross-session transfer",
         "The second session's target dots moved the iris less than the noise "
         "floor, so it cannot test transfer either way."),
        ("Head-pose classifier",
         "Yaw is emitted as roll and pitch is largely missed: every intended "
         "turn has zero recall and only straight is recovered."),
        ("Not yet measured",
         "No liveness detection. Face error rates, box-level phone mAP, audio "
         "WER, event false alarms and deterrence are unmeasured."),
    ]
    for i, (head, body) in enumerate(blocks):
        r, c = divmod(i, 2)
        x = ML + c * 6.12
        y = 2.34 + r * 1.82
        deck.rect(s, x, y, 0.05, 1.12, fill=ACC if i == 0 else HAIR_C,
                  line=None)
        deck.text(s, x + 0.24, y - 0.04, 5.5, 0.32, head, size=14, bold=True,
                  color=DEEP)
        deck.text(s, x + 0.24, y + 0.34, 5.5, 1.15, body, size=12,
                  color=MUTED_C, line=1.32)
    deck.rect(s, ML, 6.06, 12.13, 0.012, fill=HAIR_C, line=None)
    deck.text(s, ML, 6.2, 12.13, 0.5,
              "The score is a heuristic index, not a probability of misconduct.",
              size=17, color=DEEP, font=deck.head, bold=True)
    deck.footer(s, "Chapter 5 §5.8 · Chapter 6 · Appendix A1", page=True,
                total=15)
    notes(s, "I want to be precise about the limits. The detector numbers come "
             "from one participant and one session, and the gaze thresholds "
             "were set from that same session. The second session cannot test "
             "transfer because its target geometry moved the eye less than the "
             "noise. Head pose still fails. Liveness, face error rates, "
             "box-level phone mAP, speech error rates and deterrence are not "
             "measured. Most importantly, the score is a heuristic index, not "
             "a probability of misconduct.")

    # ================================================================== 14
    s = deck.slide()
    deck.kicker(s, "Contribution")
    deck.title(s, "An inspectable, restrained feedback loop", y=0.95, size=30)
    cols = [
        ("01", "Transparent aggregation",
         "Every point traces to a named episode, its duration, its group cap "
         "and its decay state. A high score can be read, not just believed."),
        ("02", "Presentation-only avatar",
         "The avatar cannot change the score. Four states, three expressions "
         "and directive messages — it guides, it never accuses."),
        ("03", "Reproducible evaluation",
         "Camera-free tests, sealed splits and a written record of what the "
         "system does and does not establish."),
    ]
    for i, (num, head, body) in enumerate(cols):
        x = ML + i * 4.12
        deck.text(s, x, 1.95, 1.2, 0.6, num, size=30, color=ACC,
                  font=deck.head, bold=True)
        deck.text(s, x, 2.55, 3.75, 0.65, head, size=18, color=DEEP,
                  font=deck.head, bold=True, line=1.1)
        deck.rect(s, x, 3.35, 0.7, 0.045, fill=ACC, line=None)
        deck.text(s, x, 3.55, 3.6, 1.3, body, size=12.5, color=MUTED_C, line=1.32)
    deck.rect(s, ML, 5.32, 12.13, 1.18, fill=TINT, line=None)
    deck.rect(s, ML, 5.32, 0.06, 1.18, fill=ACC, line=None)
    deck.text(s, ML + 0.32, 5.32, 11.6, 1.18,
              "Why it matters — the candidate gets a chance to correct before a "
              "small deviation becomes a pattern, and the invigilator gets "
              "evidence they can audit.",
              size=14.5, color=DEEP, anchor="m", line=1.3)
    deck.footer(s, "Chapter 7 — Contributions", page=True, total=15)
    notes(s, "So what is new here? Not a new detector — three things together. "
             "First, an aggregation rule anyone can inspect: every point traces "
             "to an episode, a duration and a cap. Second, an avatar that is "
             "presentation-only and deliberately restrained, so feedback never "
             "feeds back into evidence. Third, an evaluation harness that can "
             "be rerun and that states its limits. Together they give the "
             "candidate a fair chance to correct, and the invigilator evidence "
             "worth auditing.")

    # ================================================================== 15
    s = deck.slide()
    deck.image(s, A / "gen-cover.png", 0, 0, w=W, h=H)
    crest(s, 0.62, 0.55)
    deck.kicker(s, "Thank you", x=0.75, y=1.9, color=LIGHTBLUE, size=11.5)
    deck.text(s, 0.75, 2.28, 7.0, 1.1, "Questions", size=56, color=WHITE,
              font=deck.head, bold=True)
    deck.rect(s, 0.75, 3.6, 1.5, 0.05, fill=ACC, line=None)
    deck.text(s, 0.75, 3.92, 7.0, 0.4, "Adiba Ansari", size=17, color=WHITE,
              bold=True)
    deck.text(s, 0.75, 4.34, 7.2, 0.3,
              "M.Tech (Computational Mathematics)  ·  Roll No. 25MCT002",
              size=12, color=PALE)
    deck.text(s, 0.75, 4.82, 7.2, 0.3,
              "Supervisor: Dr. Shahzad Alam", size=12, color=LIGHTBLUE)
    deck.text(s, 0.75, 5.18, 7.2, 0.6,
              "Department of Computational Mathematics\nJamia Millia Islamia, New Delhi",
              size=11.5, color=PALE, line=1.35)
    deck.text(s, 0.75, 6.55, 6.0, 0.3,
              "Intelligent Proctoring Avatar  ·  December 2026", size=10.5,
              color=MUTED_C)
    notes(s, "Thank you — I'm happy to take questions. If it helps, the "
             "appendix behind this slide has the detector tables, the full "
             "scoring parameters and the reproducibility details.")

    # ================================================================== A1
    s = deck.slide()
    deck.kicker(s, "Appendix A1 · Detectors")
    deck.title(s, "Detector accuracy is preliminary — one participant, one session",
               y=0.92, size=25)
    deck.table(s, ML, 1.82, 6.3, [
        ["Modality", "Set", "n", "Accuracy", "Macro F1"],
        ["Gaze (4 classes)", "s1", "406", "74.1%", "62.2%"],
        ["Head (5 classes)", "s1", "513", "19.9%", "5.3%"],
        ["Gaze (5 classes)", "s2", "615", "19.5%", "5.6%"],
        ["Head (5 classes)", "s2", "615", "20.0%", "5.8%"],
    ], col_widths=[1.5, 0.5, 0.5, 0.85, 0.8], size=11, row_h=0.36,
        align=["l", "l", "r", "r", "r"])
    deck.text(s, 7.15, 1.82, 5.6, 0.3, "Phone presence — sealed test",
              size=10.5, color=ACC, bold=True, caps=True, spacing=40)
    deck.table(s, 7.15, 2.14, 5.55, [
        ["Placement", "Detected", "Share"],
        ["Chest, held up", "11 / 12", "92%"],
        ["Ear", "8 / 12", "67%"],
        ["Desk, flat", "1 / 12", "8%"],
        ["Overall", "20 / 36", "56%"],
    ], col_widths=[2.2, 1.1, 0.8], size=11, row_h=0.36,
        align=["l", "r", "r"])
    deck.text(s, 7.15, 4.02, 5.55, 0.3,
              "P 1.000 · R 0.556 · F1 0.714 · image AP 0.556 (70 images, 36 positive)",
              size=10.5, color=MUTED_C)

    deck.text(s, ML, 4.35, 6.2, 0.3, "Reading the numbers", size=10.5,
              color=ACC, bold=True, caps=True, spacing=40)
    bullets = [
        "looking_down is excluded: all 100 frames had closed eyes. Coverage is 406 / 506 frames, or 80.2%.",
        "Gaze 95% CI 69.7–78.2; 33 blink predictions are scored as misses, not as correct.",
        "s2 moved the iris less than the noise floor and was inspected before and after the classifier port, so it is not a virgin holdout.",
    ]
    yy = 4.72
    for b in bullets:
        deck.text(s, ML, yy, 6.15, 0.6, "•  " + b, size=11.5,
                  color=MUTED_C, line=1.28)
        yy += 0.62

    deck.rect(s, 7.15, 4.52, 5.55, 1.85, fill=TINT, line=None)
    deck.rect(s, 7.15, 4.52, 0.05, 1.85, fill=ACC, line=None)
    deck.text(s, 7.42, 4.68, 5.1, 0.3, "What the numbers say", size=10.5,
              color=ACC, bold=True, caps=True, spacing=40)
    deck.text(s, 7.42, 5.02, 5.08, 1.25,
              "Horizontal gaze works within the calibrated session. Head pose "
              "does not. Phone recall depends almost entirely on placement.",
              size=12.5, color=DEEP, line=1.32)
    deck.footer(s, page=False)
    deck.text(s, W - MR - 1.2, 6.98, 1.2, 0.26, "A1", size=9.5, color=MUTED_C,
              align="r")
    notes(s, "If asked: the detector table is deliberately preliminary. Gaze "
             "reaches 74.1 percent over four classes on 406 frames; head pose "
             "is at chance for turns; the second session is unusable for "
             "transfer because of its target geometry; and phone recall "
             "depends almost entirely on whether the phone is held up or flat.")

    # ================================================================== A2
    s = deck.slide()
    deck.kicker(s, "Appendix A2 · Where the errors fall")
    deck.title(s, "The errors are structured, not random", y=0.92, size=27)
    deck.image(s, A / "chart-confusion.png", 1.77, 1.78, w=9.8)
    deck.text(s, ML, 6.4, 12.1, 0.45,
              "Gaze predicts all four classes but abstains on 33 blink frames. "
              "Head recovers only straight: yaw is read as roll and pitch is missed.",
              size=11.5, color=MUTED_C, align="c")
    deck.footer(s, page=False)
    deck.text(s, W - MR - 1.2, 6.98, 1.2, 0.26, "A2", size=9.5, color=MUTED_C,
              align="r")
    notes(s, "If an examiner asks to see the errors: gaze is strong on left, "
             "right and up, and the centre class collects early returns and "
             "blinks. Head pose is the clear failure — every turn is emitted "
             "as a tilt code, and pitch is missed.")

    # ================================================================== A2
    s = deck.slide()
    deck.kicker(s, "Appendix A3 · Parameters")
    deck.title(s, "Scoring parameters are design decisions, stated openly",
               y=0.95, size=27)
    deck.table(s, ML, 1.85, 7.7, [
        ["Event", "Weight", "Group (cap)", "Full weight", "Half-life"],
        ["Gaze away", "15", "attention (25)", "10 s", "30 s"],
        ["Head away", "10", "attention (25)", "10 s", "30 s"],
        ["Phone", "45", "objects (45)", "5 s", "45 s"],
        ["Face absent", "15", "identity (45)", "15 s", "60 s"],
        ["Multiple faces", "30", "identity (45)", "pulse", "120 s"],
        ["Identity failure", "35", "identity (45)", "pulse", "120 s"],
        ["Tab switch", "10 / 20 / 30", "context (30)", "pulse", "300 s"],
    ], col_widths=[1.6, 1.0, 1.35, 1.0, 0.8], size=11, row_h=0.36,
        align=["l", "r", "l", "l", "l"])
    deck.text(s, ML, 5.0, 7.7, 0.65,
              "Weights and caps are policy choices that keep one weak signal "
              "from dominating. They are not fitted to labelled misconduct.",
              size=11.5, color=MUTED_C, italic=True, line=1.3)
    bx = 8.65
    deck.rect(s, bx, 1.85, 4.08, 2.05, fill=PANEL_C, line=None)
    deck.text(s, bx + 0.22, 2.0, 3.6, 0.28, "Smoothing & bands", size=10.5,
              color=ACC, bold=True, caps=True, spacing=40)
    deck.text(s, bx + 0.22, 2.34, 3.65, 1.5,
              "EMA  α = 0.5 at 1 Hz\nNormal < 20 · Low 20–39\nModerate 40–59 · "
              "High 60–79\nCritical 80–100", size=11.5, color=INK, line=1.4)
    deck.rect(s, bx, 4.05, 4.08, 2.25, fill=TINT, line=None)
    deck.text(s, bx + 0.22, 4.2, 3.6, 0.28, "Avatar timing", size=10.5,
              color=ACC, bold=True, caps=True, spacing=40)
    deck.text(s, bx + 0.22, 4.54, 3.65, 1.7,
              "Enter  20 / 50 / 80\nExit  17 / 47 / 77\nDowngrade persistence  3 s\n"
              "Neutral recovery  10 s\nMessage cooldown  10 s\nMin display  8 s",
              size=11.5, color=INK, line=1.38)
    deck.footer(s, page=False)
    deck.text(s, W - MR - 1.2, 6.98, 1.2, 0.26, "A3", size=9.5, color=MUTED_C,
              align="r")
    notes(s, "If asked how the score is formed: these are the event weights, "
             "caps, duration thresholds and half-lives. The table is the whole "
             "model; nothing is learned. The group cap is applied after the "
             "sum, then the total is smoothed with an EMA of 0.5 and mapped to "
             "the five bands.")

    # ================================================================== A3
    s = deck.slide()
    deck.kicker(s, "Appendix A4 · Reproducibility")
    deck.title(s, "Results come from rerunnable scripts and sealed splits",
               y=0.95, size=27)
    deck.rect(s, ML, 1.82, 6.05, 2.5, fill=PANEL_C, line=None)
    deck.text(s, ML + 0.22, 1.96, 5.6, 0.28, "Commands", size=10.5, color=ACC,
              bold=True, caps=True, spacing=40)
    cmds = ("python -m unittest discover -s tests -p \"test_*.py\"\n"
            "python verification/eval_gaze_synthetic.py\n"
            "python evaluation/scripts/simulate_scoring.py\n"
            "python evaluation/scripts/simulate_avatar.py")
    deck.text(s, ML + 0.22, 2.32, 5.6, 1.85, cmds, size=11, color=DEEP,
              font="Consolas", line=1.42)
    deck.text(s, ML, 4.55, 6.0, 0.28, "Sealed test manifests", size=10.5,
              color=ACC, bold=True, caps=True, spacing=40)
    deck.text(s, ML, 4.9, 6.0, 1.2,
              "gaze_head_s1_nodown_test.csv · 1,303 rows\nSHA-256  F313B4C0B7EEE924…\n\n"
              "gaze_head_s2_test.csv · 1,616 rows\nSHA-256  AF563D973635EBDF…",
              size=11, color=INK, line=1.35)
    deck.text(s, 7.0, 1.82, 5.75, 0.28, "Selected references", size=10.5,
              color=ACC, bold=True, caps=True, spacing=40)
    refs = [
        "Atoum, Y. et al. (2017). Automated online exam proctoring. IEEE TMM 19(7).",
        "Kartynnik, Y. et al. (2019). Real-time facial surface geometry from monocular video. CVPRW.",
        "Soukupova, T. & Cech, J. (2016). Real-time eye blink detection using facial landmarks. CVWW.",
        "Murphy-Chutorian, E. & Trivedi, M. M. (2009). Head pose estimation in computer vision. IEEE TPAMI 31(4).",
        "Bochkovskiy, A. et al. (2020). YOLOv4: optimal speed and accuracy. arXiv:2004.10934.",
        "Picard, R. W. (1997). Affective Computing. MIT Press.",
        "Cassell, J. (2000). Embodied conversational interface agents. CACM 43(4).",
        "Schroff, F. et al. (2015). FaceNet: a unified embedding for face recognition. CVPR.",
    ]
    yy = 2.2
    for r in refs:
        deck.text(s, 7.0, yy, 5.75, 0.42, r, size=9.8, color=MUTED_C, line=1.22)
        yy += 0.5
    deck.text(s, ML, 6.42, 12.0, 0.3,
              "Repository: Zoyayayaya/intelligent-proctoring-framework  ·  full reference list in the technical report",
              size=9.5, color=MUTED_C)
    deck.footer(s, page=False)
    deck.text(s, W - MR - 1.2, 6.98, 1.2, 0.26, "A4", size=9.5, color=MUTED_C,
              align="r")
    notes(s, "And finally, everything here is rerunnable: the unit suite, the "
             "synthetic gaze check, the scoring and avatar simulations, and the "
             "two sealed manifests with their fingerprints. The full reference "
             "list is in the report.")

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "Intelligent-Proctoring-Avatar-Presentation.pptx"
    deck.save(path)
    print("saved", path, "slides:", deck._n)


if __name__ == "__main__":
    build()
