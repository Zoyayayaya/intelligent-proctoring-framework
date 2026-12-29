"""Build the presentation deck from verified project information.

Every number used here comes from evaluation/results, verification/results or
the code. Speaker notes name the source so the claim can be traced during
questions. No accuracy figure is invented; detector accuracy is presented as
"not measured" with the reason.

Run:
  python deliverables/build_deck.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables"
FIG = ROOT / "docs" / "report" / "figures"
ASSETS = ROOT / "docs" / "report" / "assets"
EVAL = ROOT / "evaluation" / "results" / "figures"

NAVY = RGBColor(0x0F, 0x1B, 0x33)
INK = RGBColor(0x1D, 0x24, 0x33)
MUTED = RGBColor(0x5B, 0x66, 0x77)
ACCENT = RGBColor(0xC2, 0x41, 0x3A)
TEAL = RGBColor(0x1F, 0x6F, 0x6B)
LIGHT = RGBColor(0xF4, 0xF5, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

W, H = Inches(13.333), Inches(7.5)


def add_text(slide, left, top, width, height, text, size=18, bold=False,
             color=INK, align=PP_ALIGN.LEFT, font="Calibri", anchor=MSO_ANCHOR.TOP,
             spacing=1.0):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.alignment = align
        para.line_spacing = spacing
        run = para.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
    return box


def add_bullets(slide, left, top, width, height, items, size=17, color=INK):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    for i, item in enumerate(items):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.space_after = Pt(10)
        level = 1 if item.startswith("  ") else 0
        text = item.strip()
        run = para.add_run()
        run.text = ("•  " if level == 0 else "–  ") + text
        run.font.size = Pt(size if level == 0 else size - 2)
        run.font.color.rgb = color if level == 0 else MUTED
        run.font.name = "Calibri"
        para.level = level
    return box


def slide_base(prs, title, kicker=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = WHITE
    bg.line.fill.background()

    bar = slide.shapes.add_shape(1, 0, 0, Inches(0.16), H)
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()

    if kicker:
        add_text(slide, Inches(0.6), Inches(0.34), Inches(10), Inches(0.35),
                 kicker.upper(), size=11, bold=True, color=ACCENT)
    add_text(slide, Inches(0.6), Inches(0.62), Inches(11.8), Inches(0.9),
             title, size=30, bold=True, color=NAVY)
    line = slide.shapes.add_shape(1, Inches(0.62), Inches(1.5), Inches(1.3),
                                  Inches(0.035))
    line.fill.solid()
    line.fill.fore_color.rgb = NAVY
    line.line.fill.background()
    return slide


def page_number(slide, n):
    add_text(slide, Inches(12.2), Inches(7.02), Inches(0.8), Inches(0.3),
             str(n), size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def picture(slide, path, left, top, height=None, width=None):
    if not path.exists():
        return None
    if height:
        return slide.shapes.add_picture(str(path), left, top, height=height)
    return slide.shapes.add_picture(str(path), left, top, width=width)


def caption(slide, left, top, width, text):
    add_text(slide, left, top, width, Inches(0.32), text, size=10, color=MUTED)


def build():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    n = 1

    # 1. Title -------------------------------------------------------------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    add_text(s, Inches(0.9), Inches(1.9), Inches(11.4), Inches(0.4),
             "B.TECH PROJECT  ·  COMPUTER SCIENCE AND ENGINEERING",
             size=13, bold=True, color=RGBColor(0xE8, 0xB4, 0xA8))
    add_text(s, Inches(0.9), Inches(2.45), Inches(11.4), Inches(1.6),
             "An Intelligent Proctoring Detection Framework with Adaptive Avatar Feedback",
             size=38, bold=True, color=WHITE)
    add_text(s, Inches(0.9), Inches(4.25), Inches(11.0), Inches(0.9),
             "Multimodal behavioural monitoring, transparent risk scoring and a "
             "non-accusatory virtual invigilator on commodity CPU hardware",
             size=17, color=RGBColor(0xC9, 0xD2, 0xE0))
    add_text(s, Inches(0.9), Inches(5.75), Inches(11), Inches(0.4),
             "Presented by  [Student Name]   ·   Roll No. [Registration Number]   ·   Supervisor [Supervisor Name]",
             size=14, color=WHITE)
    add_text(s, Inches(0.9), Inches(6.35), Inches(11), Inches(0.4),
             "December 2026", size=12, color=RGBColor(0x9A, 0xA7, 0xBD))
    notes(s, "Replace the three bracketed fields with the student's name, roll number and "
             "supervisor before presenting. The rest of the deck uses only verified project data.")
    n += 1

    # 2. Problem -----------------------------------------------------------
    s = slide_base(prs, "Online examinations removed the room, not the integrity problem",
                   "The problem")
    add_bullets(s, Inches(0.75), Inches(1.95), Inches(6.6), Inches(4.6), [
        "Remote exams rely on a webcam, a browser and trust.",
        "A human proctor can watch a handful of candidates; the economics do not scale.",
        "Commercial tools give a score but rarely explain it, and a false alarm can fail a student.",
        "Signals are noisy: looking away may be thinking, a phone may be a calculator, a second face may be a family member.",
        "The engineering task is to separate an unusual observation from a verdict.",
    ], size=17)
    box = s.shapes.add_shape(1, Inches(7.6), Inches(2.0), Inches(4.9), Inches(3.3))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT
    box.line.fill.background()
    add_text(s, Inches(7.95), Inches(2.3), Inches(4.2), Inches(0.4),
             "Project aim", size=13, bold=True, color=ACCENT)
    add_text(s, Inches(7.95), Inches(2.65), Inches(4.2), Inches(2.4),
             "A working, inspectable proctoring framework that combines five "
             "behavioural signals, aggregates them over time, and explains every "
             "point of risk through a visible avatar — on a normal laptop CPU.",
             size=15, color=INK)
    notes(s, "Frame the problem as detection under uncertainty, not as 'catching cheaters'.")
    page_number(s, n); n += 1

    # 3. Gap / objectives --------------------------------------------------
    s = slide_base(prs, "Research gap and objectives", "Positioning")
    add_bullets(s, Inches(0.75), Inches(1.9), Inches(6.2), Inches(4.8), [
        "Components are mature: face recognition, iris gaze, head pose, object detection.",
        "End-to-end systems rarely expose how signals are aggregated.",
        "Feedback is usually a dashboard readout for the invigilator, not a real-time cue to the candidate.",
        "Deployment cost is seldom reported, yet CPU-only operation decides usability.",
        "Gap: an open, inspectable integration with immediate candidate feedback and stated evidential limits.",
    ], size=17)
    add_text(s, Inches(7.4), Inches(1.95), Inches(5.2), Inches(0.4),
             "Objectives", size=14, bold=True, color=NAVY)
    add_bullets(s, Inches(7.4), Inches(2.35), Inches(5.2), Inches(4.3), [
        "Integrate five detectors in one process.",
        "Score behaviour with time, not single frames.",
        "Explain the score through avatar states.",
        "Hold ~15 analysed fps on CPU.",
        "Report only what was measured.",
    ], size=15)
    notes(s, "The contribution is integration, transparency and feedback design — not a new detector.")
    page_number(s, n); n += 1

    # 4. Architecture ------------------------------------------------------
    s = slide_base(prs, "One process, one camera, seven cooperating threads", "Architecture")
    pic = picture(s, FIG / "fig-4-1-architecture.png", Inches(0.55), Inches(1.85),
                  width=Inches(6.5))
    add_bullets(s, Inches(7.75), Inches(1.85), Inches(4.9), Inches(4.9), [
        "Capture thread keeps only the newest frame.",
        "One shared FaceMesh pass feeds gaze and head pose.",
        "Face verification and YOLO run on time-based cadences.",
        "MJPEG is encoded once and shared by all clients.",
        "MongoDB stores enrolments; the dashboard polls JSON.",
    ], size=15)
    caption(s, Inches(0.6), Inches(6.55), Inches(6.6),
            "Figure: layered architecture as implemented (docs/report/figures/fig-4-1-architecture.png).")
    notes(s, "Seven threads: capture, analysis, face verification, object detection, "
             "MJPEG publisher, audio, and the Flask request threads.")
    page_number(s, n); n += 1

    # 5. Detection modules -------------------------------------------------
    s = slide_base(prs, "Five signals, one analysis cycle", "Detection")
    rows = [
        ("Face verification", "dlib HOG + 128-D ResNet descriptor", "identity"),
        ("Eye gaze", "MediaPipe FaceMesh iris landmarks", "attention"),
        ("Head pose", "FaceMesh + solvePnP (yaw/pitch/roll)", "attention"),
        ("Phone detection", "YOLOv4-tiny via OpenCV DNN", "objects"),
        ("Speech", "Vosk recognition, transcript only", "not scored"),
    ]
    y = 1.95
    for name, tech, role in rows:
        band = s.shapes.add_shape(1, Inches(0.7), Inches(y), Inches(11.9), Inches(0.78))
        band.fill.solid()
        band.fill.fore_color.rgb = LIGHT
        band.line.fill.background()
        add_text(s, Inches(0.95), Inches(y + 0.15), Inches(3.1), Inches(0.4), name,
                 size=16, bold=True, color=NAVY)
        add_text(s, Inches(4.2), Inches(y + 0.17), Inches(5.6), Inches(0.4), tech,
                 size=15, color=INK)
        add_text(s, Inches(10.0), Inches(y + 0.17), Inches(2.4), Inches(0.4), role,
                 size=13, color=ACCENT if role != "not scored" else MUTED,
                 align=PP_ALIGN.RIGHT)
        y += 0.92
    add_text(s, Inches(0.7), Inches(6.6), Inches(11.9), Inches(0.35),
             "Speech is transcribed and displayed but deliberately not scored: a transcript "
             "cannot separate a legitimate question from a prompt.", size=12, color=MUTED)
    notes(s, "A 6th signal, tab switching, comes from the browser and feeds the context group.")
    page_number(s, n); n += 1

    # 6. Gaze redesign -----------------------------------------------------
    s = slide_base(prs, "Gaze: the neutral zone was smaller than landmark noise", "Detection · gaze")
    add_bullets(s, Inches(0.75), Inches(1.85), Inches(6.4), Inches(4.9), [
        "Iris offset is normalised by the eye opening; 1 px of movement is 0.083 units horizontally and 0.176 vertically.",
        "Old floors (0.08 / 0.10) sat at 1.0 px and 0.6 px, so jitter crossed them constantly.",
        "Synthetic neutral hold: 1,104 false direction labels in 7,500 frames (14.7 %).",
        "New floors: 3.6 px horizontal, 2.6 px vertical, plus 4-frame confirmation.",
        "Confidence now starts at 50 % at the boundary instead of jumping to 100 %.",
    ], size=15)
    box = s.shapes.add_shape(1, Inches(7.4), Inches(1.9), Inches(5.2), Inches(4.5))
    box.fill.solid(); box.fill.fore_color.rgb = NAVY; box.line.fill.background()
    add_text(s, Inches(7.75), Inches(2.1), Inches(4.5), Inches(0.35),
             "Synthetic classifier validation", size=12, bold=True,
             color=RGBColor(0xE8, 0xB4, 0xA8))
    stats = [("0 / 7,500", "false direction labels after the fix"),
             ("0.46 s", "to detect an 8 px look-away at 13 fps"),
             ("55 % → 100 %", "confidence range for a real deviation")]
    y = 2.6
    for big, small in stats:
        add_text(s, Inches(7.75), Inches(y), Inches(4.5), Inches(0.6), big,
                 size=30, bold=True, color=WHITE)
        add_text(s, Inches(7.75), Inches(y + 0.62), Inches(4.5), Inches(0.5), small,
                 size=12, color=RGBColor(0xC9, 0xD2, 0xE0))
        y += 1.25
    add_text(s, Inches(1.0), Inches(6.85), Inches(11.5), Inches(0.3),
             "Controlled landmarks, real classifier code. Not a human-subject accuracy figure.",
             size=11, color=MUTED)
    notes(s, "Source: verification/results/gaze_synthetic. Ground truth is the synthetic "
             "offset we applied; face detection is excluded. This is the honest limit.")
    page_number(s, n); n += 1

    # 7. Phone -------------------------------------------------------------
    s = slide_base(prs, "Phone detection: responsive on CPU, honest about accuracy", "Detection · phone")
    add_bullets(s, Inches(0.75), Inches(1.9), Inches(6.5), Inches(4.6), [
        "YOLOv4-tiny at 416 × 416, confidence ≥ 0.45, only the cell-phone class is kept.",
        "Inference: 97–99 ms mean, 111 ms p95 on this Ryzen 7 7735U.",
        "Runs on a 1 s cadence in its own worker, so the video feed does not freeze.",
        "A sustained detection ramps the object group and, at 5 s, its full 45 points.",
        "Two of three available phone stills were detected at 0.57 confidence.",
    ], size=15)
    box = s.shapes.add_shape(1, Inches(7.5), Inches(2.0), Inches(5.0), Inches(2.2))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.fill.background()
    add_text(s, Inches(7.8), Inches(2.2), Inches(4.4), Inches(0.4),
             "Not claimed", size=13, bold=True, color=ACCENT)
    add_text(s, Inches(7.8), Inches(2.6), Inches(4.4), Inches(1.4),
             "No bounding-box annotations and no negatives exist, so precision, recall, "
             "F1 and mAP are deliberately not reported.",
             size=14, color=INK)
    caption(s, Inches(0.75), Inches(6.55), Inches(11.5),
            "Source: verification/results/object_detector_check.json (3 stills, 30 timed runs).")
    notes(s, "The third still did not contain a clearly framed phone; state that openly if asked.")
    page_number(s, n); n += 1

    # 8. Scoring -----------------------------------------------------------
    s = slide_base(prs, "Scoring: continuous evidence with decay, caps and smoothing", "Risk")
    rows = [
        ("Identity", "lost identity 35 · multiple faces 30 · face absent 15", "cap 45"),
        ("Attention", "gaze away 15 · head away 10", "cap 25"),
        ("Objects", "phone 45", "cap 45"),
        ("Context", "tab switch 10 / 20 / 30", "cap 30"),
    ]
    y = 1.9
    for group, items, cap in rows:
        band = s.shapes.add_shape(1, Inches(0.7), Inches(y), Inches(11.9), Inches(0.85))
        band.fill.solid(); band.fill.fore_color.rgb = LIGHT; band.line.fill.background()
        add_text(s, Inches(0.95), Inches(y + 0.18), Inches(2.0), Inches(0.4), group,
                 size=16, bold=True, color=NAVY)
        add_text(s, Inches(3.0), Inches(y + 0.2), Inches(7.4), Inches(0.4), items,
                 size=14, color=INK)
        add_text(s, Inches(10.6), Inches(y + 0.2), Inches(1.8), Inches(0.4), cap,
                 size=13, bold=True, color=ACCENT, align=PP_ALIGN.RIGHT)
        y += 0.98
    add_text(s, Inches(0.75), Inches(6.0), Inches(11.6), Inches(0.9),
             "Each behaviour is one episode with a minimum duration, a half-life and a hold time; "
             "groups are capped, summed to 0–100 and smoothed with α = 0.5. Identity is a gate: "
             "no score is shown until verification completes.",
             size=13, color=INK)
    notes(s, "Evaluation: 11/11 deterministic scoring checks pass (evaluation/results/"
             "scoring_checks.json). The weights are design decisions, not calibrated "
             "psychometrics.")
    page_number(s, n); n += 1

    # 9. Avatar ------------------------------------------------------------
    s = slide_base(prs, "The avatar: the distinctive contribution", "Feedback")
    add_bullets(s, Inches(0.75), Inches(1.9), Inches(6.0), Inches(4.8), [
        "Four server states: neutral, alert, warning, critical — entered at 20 / 50 / 80.",
        "Exit thresholds are lower (17 / 47 / 77) and downgrades must persist, so the face does not flicker.",
        "Messages are prioritised: phone, combined posture, gaze, head, tab, multiple faces, absence, identity.",
        "10 s cooldown per message and 8 s minimum display; a return to neutral takes 10 s.",
        "It never says cheating: it guides behaviour and leaves the verdict to a human.",
    ], size=15)
    pic = picture(s, FIG / "fig-6-8-avatar-expressions.png", Inches(7.05), Inches(1.95),
                  width=Inches(5.4))
    caption(s, Inches(7.05), Inches(5.0), Inches(5.4),
            "Neutral, concerned and alert expressions rendered by the Three.js avatar.")
    add_text(s, Inches(0.75), Inches(6.55), Inches(6.0), Inches(0.6),
             "Renderer: 29.9 fps, 34 draw calls, 40,304 triangles; disposing it changes page rAF by 0.18 fps.",
             size=12, color=MUTED)
    notes(s, "State→expression mapping: neutral→neutral, alert→concerned, warning→concerned, "
             "critical→angry. Message priority is a strict list, not a weighted vote.")
    page_number(s, n); n += 1

    # 10. Workflow ---------------------------------------------------------
    s = slide_base(prs, "Candidate workflow end to end", "Workflow")
    steps = [("1", "Register", "Photo + 128-D encoding stored in MongoDB"),
             ("2", "Start session", "Camera, microphone and trackers initialise"),
             ("3", "Identity check", "Repeated matches or a 20 s gate"),
             ("4", "Monitor", "Gaze, head, phone, audio, tab focus"),
             ("5", "Feedback", "Score and avatar update every second"),
             ("6", "End session", "Hardware released, report available")]
    y = 1.95
    for num, name, desc in steps:
        circ = s.shapes.add_shape(9, Inches(0.8), Inches(y), Inches(0.55), Inches(0.55))
        circ.fill.solid(); circ.fill.fore_color.rgb = NAVY; circ.line.fill.background()
        add_text(s, Inches(0.8), Inches(y + 0.08), Inches(0.55), Inches(0.4), num,
                 size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_text(s, Inches(1.55), Inches(y + 0.02), Inches(3.0), Inches(0.4), name,
                 size=16, bold=True, color=NAVY)
        add_text(s, Inches(4.5), Inches(y + 0.04), Inches(7.6), Inches(0.4), desc,
                 size=14, color=MUTED)
        y += 0.78
    add_text(s, Inches(0.8), Inches(6.75), Inches(11.8), Inches(0.35),
             "Integration audit on 2026-12-09: 33/33 checks, no tracebacks, session report generated as a valid PDF.",
             size=12, color=TEAL)
    notes(s, "Source: verification/integration/integration_audit.md")
    page_number(s, n); n += 1

    # 10b. Dashboard screenshot -------------------------------------------
    s = slide_base(prs, "The dashboard as delivered", "Workflow · interface")
    pic = picture(s, ASSETS / "dashboard.png", Inches(0.65), Inches(1.8),
                  height=Inches(4.55))
    add_bullets(s, Inches(6.05), Inches(1.95), Inches(6.6), Inches(4.6), [
        "3D invigilator with state label and message.",
        "Score card shows the band and the active evidence.",
        "Five detection tabs share one polling loop.",
        "Camera feed suppressed here for publication.",
        "End Session releases the camera and microphone.",
    ], size=15)
    if pic is not None:
        caption(s, Inches(0.65), Inches(6.5), Inches(5.4),
                "Live session: identity check in progress, 67 % gaze confidence, score withheld behind the identity gate.")
    notes(s, "This capture is from a working-camera session on 2026-12-08. The video "
             "area is masked deliberately; nothing else is edited.")
    page_number(s, n); n += 1
    notes(s, "Source: verification/integration/integration_audit.md")
    page_number(s, n); n += 1

    # 11. Results ----------------------------------------------------------
    s = slide_base(prs, "What was measured, and what was not", "Evaluation")
    add_text(s, Inches(0.75), Inches(1.8), Inches(5.8), Inches(0.35),
             "Measured on this machine", size=13, bold=True, color=TEAL)
    add_bullets(s, Inches(0.75), Inches(2.15), Inches(5.8), Inches(4.4), [
        "Capture 30.0 fps; analysis 12.7–12.9 fps",
        "CPU 34 % idle / 43 % active (one core)",
        "Resident memory 460–572 MB",
        "YOLO 125 ms per run at 1 s cadence",
        "Face check ~519 ms",
        "Avatar 29.9 fps; feedback 2.2 s end to end",
        "Scoring 11/11 and avatar 13/13 checks",
    ], size=14)
    add_text(s, Inches(7.0), Inches(1.8), Inches(5.6), Inches(0.35),
             "Not measured — and why", size=13, bold=True, color=ACCENT)
    add_bullets(s, Inches(7.0), Inches(2.15), Inches(5.6), Inches(4.4), [
        "Detector accuracy/F1/AUC: no labelled corpus",
        "Phone precision/recall/mAP: no boxes or negatives",
        "Face FAR/FRR: no genuine–impostor pairs",
        "Event false alarms: no cheating ground truth",
        "Deterrence: needs a controlled user study",
    ], size=14, color=INK)
    add_text(s, Inches(0.75), Inches(6.6), Inches(11.8), Inches(0.35),
             "Reporting an unmeasured number would be fabrication; the report lists the "
             "exact input each metric needs.", size=12, color=MUTED)
    pic = picture(s, EVAL / "system_performance.png", Inches(7.3), Inches(4.25),
                  width=Inches(4.2))
    if pic is not None:
        caption(s, Inches(7.3), Inches(6.35), Inches(4.6),
                "Runtime trace from the active-session measurement.")
    notes(s, "The avatar feedback latency is a single sample (2,206.5 ms), not a distribution; "
             "say so if asked for p95.")
    page_number(s, n); n += 1

    # 12. Limitations ------------------------------------------------------
    s = slide_base(prs, "Limitations a reviewer should hear from you first", "Discussion")
    add_bullets(s, Inches(0.75), Inches(1.9), Inches(6.1), Inches(4.8), [
        "Single-machine prototype; no multi-candidate deployment.",
        "CPU-only inference forces a 1 s object cadence and ~13 analysed fps.",
        "Gaze is heuristic: no angular calibration, no labelled human evaluation.",
        "Face similarity is uncalibrated; 0.5 is a design threshold.",
        "No liveness/anti-spoofing: a photo or replay is out of scope.",
        "Fairness across skin tones, eyewear and disabilities is untested.",
    ], size=15)
    box = s.shapes.add_shape(1, Inches(7.0), Inches(1.95), Inches(5.5), Inches(3.9))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.fill.background()
    add_text(s, Inches(7.35), Inches(2.2), Inches(4.8), Inches(0.4),
             "Design stance", size=13, bold=True, color=ACCENT)
    add_text(s, Inches(7.35), Inches(2.6), Inches(4.8), Inches(3.0),
             "The system produces evidence, not a verdict. A human reviewer remains "
             "the decision-maker, and the report says so in the abstract, the scoring "
             "chapter and the conclusion.",
             size=15, color=INK)
    notes(s, "Owning limitations early is stronger than being caught by a examiner.")
    page_number(s, n); n += 1

    # 13. Demo -------------------------------------------------------------
    s = slide_base(prs, "Live demonstration plan", "Demo")
    add_bullets(s, Inches(0.75), Inches(1.9), Inches(6.2), Inches(4.8), [
        "Launch: Start Proctoring.bat, or python app.py, then http://127.0.0.1:5001",
        "Register or select the existing student profile.",
        "Show identity verification completing in about 6 seconds.",
        "Look away and show gaze, score and avatar reacting.",
        "Hold a phone in frame; the object group ramps within a few seconds.",
        "Switch tabs to show the context penalty; end session to release hardware.",
    ], size=15)
    add_text(s, Inches(7.2), Inches(1.95), Inches(5.3), Inches(0.35),
             "If something fails", size=13, bold=True, color=NAVY)
    add_bullets(s, Inches(7.2), Inches(2.35), Inches(5.3), Inches(3.8), [
        "No camera: the dashboard shows 'Monitoring paused', never an accusation.",
        "Verification slow: keep the face centred and well lit; it needs two consistent matches.",
        "Phone missed: increase IPF_OBJECT_INTERVAL sensitivity by lowering it to 0.5 s.",
        "Fallback: the recorded results and integration audit prove the pipeline.",
    ], size=14)
    notes(s, "Rehearse the phone placement: the detector needs the phone clearly visible, not "
             "occluded by a hand.")
    page_number(s, n); n += 1

    # 14. Conclusion -------------------------------------------------------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
    add_text(s, Inches(0.9), Inches(1.4), Inches(11.5), Inches(0.4),
             "CONCLUSION", size=13, bold=True, color=RGBColor(0xE8, 0xB4, 0xA8))
    add_text(s, Inches(0.9), Inches(1.9), Inches(11.5), Inches(1.6),
             "A transparent, working proctoring framework — with its limits stated",
             size=32, bold=True, color=WHITE)
    add_bullets(s, Inches(0.9), Inches(3.4), Inches(10.8), Inches(2.4), [
        "Five detectors plus tab focus aggregate into one inspectable 0–100 score.",
        "The avatar turns that score into immediate, non-accusatory guidance.",
        "Performance is measured and reproducible; claims that need labels are left open.",
        "Next: labelled corpus, liveness detection, calibrated similarity and a deterrence study.",
    ], size=16, color=WHITE)
    add_text(s, Inches(0.9), Inches(6.55), Inches(11.5), Inches(0.4),
             "Questions", size=16, bold=True, color=RGBColor(0xE8, 0xB4, 0xA8))
    notes(s, "Close by naming one thing you would do next with more time: a labelled corpus.")
    n += 1

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "AI-Proctoring-Presentation.pptx"
    prs.save(path)
    print("wrote", path, path.stat().st_size, "bytes,", len(prs.slides.__iter__.__self__._sldIdLst), "slides")
    return path


if __name__ == "__main__":
    build()
