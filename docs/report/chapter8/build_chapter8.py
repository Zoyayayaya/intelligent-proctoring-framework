"""Build Chapter 8 (Results) as a Word document and a Markdown mirror.

Every numeric value is taken from evaluation/results/ (see the source notes in
Appendix D). Unmeasured detector metrics are deliberately excluded from the
chapter and listed in Appendix D instead.

Run:  python docs/report/chapter8/build_chapter8.py
"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = Path(__file__).resolve().parent
FIG = REPO / "evaluation" / "results" / "figures"

BODY_FONT = "Times New Roman"
INK = RGBColor(0x1B, 0x1F, 0x24)
HEAD_INK = RGBColor(0x17, 0x32, 0x4D)
MUTED = RGBColor(0x5A, 0x6B, 0x7B)


# --------------------------------------------------------------------------
# Content
# --------------------------------------------------------------------------

CONTENT = [
    ("chapter_label", "CHAPTER 8"),
    ("chapter_title", "Testing, Results and Performance Evaluation"),

    ("lead", "This chapter evaluates the implementation on two axes: the "
             "deterministic rule layers, which can be tested without labelled "
             "data, and the runtime behaviour of the assembled application. "
             "Detector-level accuracy is not estimated here; Appendix D lists "
             "each unmeasured metric together with the input it requires."),

    ("h2", "8.1  Evaluation Objectives and Research Questions"),
    ("p", "The evaluation is organised around five questions, mapped to their "
          "evidence in Table 8.1. RQ1 to RQ4 are answered in this chapter from "
          "executed measurements. RQ5 is not answered, because no labelled "
          "dataset was collected, and it is carried forward to Appendix D."),
    ("p", "Keeping these questions separate matters. A correct implementation "
          "of a scoring rule is not evidence that the rule detects cheating, "
          "and a stable frame rate is not evidence of detection accuracy. Each "
          "result below is therefore stated with the scope in which it is "
          "valid."),
    ("table", "Table 8.1: Research questions and the evidence used to answer them",
     ["Question", "Subject", "Evidence", "Status"],
     [
         ["RQ1", "Do the scoring rules produce the documented contributions, caps and decay?",
          "Deterministic event sequences (8.4)", "Answered"],
         ["RQ2", "Does the avatar select the documented state, expression and message?",
          "Boundary and message scenarios (8.5)", "Answered"],
         ["RQ3", "What feedback latency does the dashboard add end to end?",
          "Browser event-to-DOM sample (8.5)", "Answered, single sample"],
         ["RQ4", "What throughput, CPU and memory does the system consume?",
          "Two 60 s runtime runs (8.6)", "Answered, one machine"],
         ["RQ5", "What is the detector-level accuracy of gaze, head, face, object and audio?",
          "Labelled data (Appendix D)", "Not measured"],
     ],
     ["l", "l", "l", "l"]),

    ("h2", "8.2  Experimental Setup and Reproducibility"),
    ("p", "All measurements were collected on a single machine with no discrete "
          "GPU, using the integrated webcam at 640 by 480 pixels. The analysis "
          "loop targets 15 frames per second. Table 8.2 records the "
          "environment; the same values are stored with the raw results so that "
          "a run can be repeated."),
    ("table", "Table 8.2: Experimental environment",
     ["Item", "Value"],
     [
         ["Processor", "AMD Ryzen 7 7735U, 8 cores / 16 logical processors"],
         ["Memory", "15.3 GB"],
         ["Operating system", "Windows 11 Pro, build 10.0.26100"],
         ["Python", "3.10.11"],
         ["OpenCV", "4.11.0"],
         ["MediaPipe", "0.10.9"],
         ["NumPy", "1.26.4"],
         ["Matplotlib", "3.10.9"],
         ["psutil", "7.2.2"],
         ["Camera", "640 x 480, analysis target 15 fps"],
         ["Repository commit", "62f6e71"],
     ],
     ["l", "l"]),
    ("p", "The deterministic scripts depend only on the Python and library "
          "versions listed above, so their output can be regenerated on any "
          "machine with the same environment. The runtime measurements depend "
          "on background load, camera behaviour and whether a student session "
          "is active; they characterise this machine and are not generalised to "
          "other hardware."),

    ("h2", "8.3  Unit, Regression and Integration Testing"),
    ("p", "Three automated layers exist, summarised in Table 8.3. The unit "
          "suite covers the pure logic that does not require a camera: the "
          "avatar controller, the eye-gaze helpers and the head-metric helpers. "
          "Two deterministic harnesses drive the scoring engine and the avatar "
          "controller with synthetic input. A syntax check compiles the "
          "evaluation scripts and the application modules."),
    ("table", "Table 8.3: Automated test layers and results",
     ["Layer", "Scope", "Result"],
     [
         ["Unit tests", "Avatar controller, eye-gaze helpers, head metrics", "31 / 31 pass"],
         ["Scoring validation", "Eleven deterministic event sequences", "11 / 11 pass"],
         ["Avatar validation", "Thirteen state and message scenarios", "13 / 13 pass"],
         ["Syntax check", "Eight evaluation scripts and application modules", "pass"],
     ],
     ["l", "l", "r"]),
    ("p", "The unit suite executes in under one second. It does not exercise the "
          "detectors, the database or the browser, so a passing suite is a "
          "regression guard rather than a performance claim."),

    ("h2", "8.4  Event-Processing and Scoring Validation"),
    ("p", "The scoring engine was driven by a deterministic sequence of "
          "timestamped detector events with no camera involved. After each step "
          "the engine emitted its raw score, exponential moving average and "
          "category, and the trace was written to a CSV file. Table 8.4 "
          "compares the observed values with the values derived from the "
          "documented rules."),
    ("table", "Table 8.4: Scoring rule conformance (11 checks)",
     ["Check", "Expected", "Observed", "Result"],
     [
         ["Neutral session stays at zero", "0", "0", "pass"],
         ["Brief gaze has no duration factor", "0", "0.0", "pass"],
         ["Sustained gaze reaches weight", "15", "15.0", "pass"],
         ["Attention group cap", "25", "25.0", "pass"],
         ["Phone reaches weight", "45", "45.0", "pass"],
         ["Mixed attention and phone", "raw > 50", "18.8 + 33.2 = 52", "pass"],
         ["Three tab switches", "context <= 30, count 3", "30.0, 3", "pass"],
         ["Score decays after gaze ends", "later lower", "14 to 9", "pass"],
         ["Identity gate withholds score", "pending = 1, identity_ok = 0", "1, 0", "pass"],
         ["Identity-failure pulse exists", "at least one pulse", "10 decaying samples", "pass"],
         ["Categories in defined bands", "valid bands", "Normal / Low / Moderate", "pass"],
     ],
     ["l", "l", "l", "l"]),
    ("figure", FIG / "scoring_progression.png",
     "Figure 8.1: Raw and smoothed score trace for the controlled event sequence"),
    ("p", "All eleven checks matched the specification; Figure 8.1 plots the "
          "corresponding trace. The engine applies the durations, weights, group "
          "caps and decay that its rules define, and the identity gate withholds "
          "a score until verification completes."),
    ("p", "These checks confirm internal consistency only. They do not establish "
          "that the weights correspond to real cheating behaviour, and the "
          "score remains a heuristic index rather than a probability."),

    ("h2", "8.5  Avatar Feedback Validation and Latency"),
    ("p", "The avatar controller was driven by synthetic risk snapshots at each "
          "band boundary and at each message condition. Table 8.5 lists the "
          "thirteen scenarios and the observed output."),
    ("table", "Table 8.5: Avatar state and message conformance (13 checks)",
     ["Scenario", "Observed", "Result"],
     [
         ["Score 19", "neutral", "pass"],
         ["Score 20", "alert", "pass"],
         ["Score 49", "alert", "pass"],
         ["Score 50", "warning", "pass"],
         ["Score 79", "warning", "pass"],
         ["Score 80", "critical", "pass"],
         ["Score 100", "critical", "pass"],
         ["Phone present", "\u201cPlease put your phone away.\u201d", "pass"],
         ["Multiple attention indicators", "combined posture message", "pass"],
         ["Duplicate message inside cooldown", "revision unchanged", "pass"],
         ["Warning downgrade persistence", "warning, warning, warning, alert, alert", "pass"],
         ["Camera off", "muted monitoring, no accusation", "pass"],
         ["Identity pending", "muted identity-check message", "pass"],
     ],
     ["l", "l", "l"]),
    ("p", "State selection followed the documented thresholds exactly: 19 "
          "remains neutral, 20 becomes alert, 50 becomes warning and 80 becomes "
          "critical. Message priority placed the phone instruction above "
          "attention messages, duplicate messages respected the cooldown, and "
          "the camera-off and identity-pending states suppressed accusatory "
          "language. Figure 8.2 shows the resulting state and expression "
          "timeline."),
    ("figure", FIG / "avatar_state_timeline.png",
     "Figure 8.2: Avatar state and expression timeline across the risk bands"),
    ("p", "The Three.js renderer was measured in the running dashboard. It "
          "sustains 29.9 frames per second against a 30 frame target, with 34 "
          "draw calls and 40,304 triangles in a 184 by 133 canvas; Table 8.6 "
          "records the renderer and latency values."),
    ("table", "Table 8.6: Avatar rendering and feedback latency",
     ["Metric", "Value"],
     [
         ["Renderer frame rate", "29.9 fps"],
         ["Target frame rate", "30 fps"],
         ["Draw calls", "34"],
         ["Triangles", "40,304"],
         ["Materials / geometries", "15 / 26"],
         ["Canvas size", "184 x 133 px"],
         ["Page rAF with avatar", "59.96 fps"],
         ["Page rAF after disposal", "60.14 fps"],
         ["Event to state change", "2206.5 ms (one sample)"],
     ],
     ["l", "r"]),
    ("p", "One end-to-end latency sample was taken by posting three tab-switch "
          "events and observing the avatar card state attribute. The first state "
          "change occurred 2206.5 ms after the first request. The interval "
          "includes the one-second server-side risk update and the browser "
          "polling period, so it measures feedback latency rather than render "
          "time. A single sample is not a distribution; repeated trials are "
          "required before a percentile can be quoted."),

    ("h2", "8.6  System Performance and Ablation"),
    ("p", "Two 60-second runs were recorded through the performance endpoint. "
          "The first ran idle monitoring with no selected student; the second "
          "ran an active student session with object detection enabled. Table "
          "8.7 summarises both runs, Table 8.8 reports per-stage latency, and "
          "Figure 8.3 shows the frame rate over the active run."),
    ("table", "Table 8.7: Runtime performance over 60 s",
     ["Metric", "Idle monitoring", "Active session"],
     [
         ["Samples", "20", "20"],
         ["Capture FPS, mean", "30.02", "29.46"],
         ["Analysis FPS, mean", "12.92", "12.68"],
         ["CPU, mean (% of one core)", "34.22", "42.81"],
         ["Resident memory, mean", "460.20 MB", "571.54 MB"],
         ["Dropped frames over run", "997", "998"],
         ["Object inference runs", "0", "57"],
         ["Verification runs", "0", "0"],
     ],
     ["l", "r", "r"]),
    ("table", "Table 8.8: Per-stage latency in the active run",
     ["Stage", "Mean EMA (ms)"],
     [
         ["Shared FaceMesh", "10.00"],
         ["Eye analysis", "0.904"],
         ["Head analysis", "0.468"],
         ["Object inference", "125.63"],
         ["Face verification", "518.56"],
     ],
     ["l", "r"]),
    ("figure", FIG / "system_performance.png",
     "Figure 8.3: Capture and analysis frame rate during the active session"),
    ("p", "The analysis loop is capped at 15 frames per second but achieved 12.7 "
          "to 12.9 frames per second, because MediaPipe and the gated heavy "
          "models consume part of the tick budget. Dropped frames are the "
          "difference between captured and analysed frames; the capture thread "
          "deliberately keeps only the newest frame. CPU is process CPU "
          "expressed as a percentage of one core, not machine-wide CPU. "
          "Verification runs were zero during the sampled window because "
          "verification had completed before the first sample, although the "
          "verification EMA still recorded 518.56 ms."),
    ("p", "The avatar ablation compared the page requestAnimationFrame rate with "
          "the renderer active and after its disposal. The two three-second "
          "samples were 59.96 and 60.14 frames per second, a difference of 0.18 "
          "frames per second. Within this short test the avatar imposed no "
          "measurable page-level cost. The remaining ablations in the plan, "
          "namely shared versus separate FaceMesh graphs, analysis cadence, "
          "object cadence and the motion gate, were not executed and are not "
          "reported."),

    ("h2", "8.7  Threats to Validity"),
    ("p", "The following limits apply to every value in this chapter and are "
          "stated here rather than in the results themselves."),
    ("bullet", "Hardware and sample size. All runs used one machine, one camera "
               "and 60-second windows. No confidence interval is reported because "
               "the runs were not repeated."),
    ("bullet", "Missing labels. No detector accuracy can be computed without "
               "annotated frames, face pairs, bounding boxes or transcripts. "
               "Appendix D records each gap."),
    ("bullet", "Heuristic confidence. Gaze and head percentages and object "
               "scores are model or rule confidence values, not calibrated "
               "probabilities."),
    ("bullet", "Self-referential scoring validation. The scoring rules were "
               "tested against their own specification, not against observed "
               "cheating."),
    ("bullet", "Unmeasured deterrence. No user study was run, so no claim is "
               "made about whether the avatar changes behaviour."),
    ("bullet", "Short latency sample. The 2206.5 ms figure is a single "
               "observation dominated by polling intervals."),
    ("bullet", "Effective frame coverage. Analysis ran below the 15 frame cap, "
               "so analysed coverage is lower than the capture rate suggests."),

    ("h2", "8.8  Summary"),
    ("p", "The chapter establishes four things. The scoring rules behave as "
          "specified across eleven controlled sequences. The avatar selects the "
          "documented state and message across thirteen scenarios. The assembled "
          "application captures near 30 frames per second and analyses near 13 "
          "on the test machine, at 34 to 43 percent of one core, with a resident "
          "set between 460 and 572 MB. A single feedback sample measured 2206.5 "
          "ms end to end."),
    ("p", "It does not establish detector accuracy or behavioural deterrence. "
          "Appendix D lists every metric that remains unmeasured and the data "
          "required to produce it, so that the absence of those results is "
          "explicit rather than implied."),

    ("pagebreak", None),

    ("chapter_label", "APPENDIX D"),
    ("chapter_title", "Detector-Level Metrics Not Measured in This Study"),

    ("h2", "D.1  Scope and Rationale"),
    ("p", "This appendix records the detector-level metrics that were not "
          "measured, so that their absence is explicit. No accuracy, error rate, "
          "ranking or word-error figure is estimated from unlabelled logs. Where "
          "only descriptive observations exist, they are labelled as such and "
          "are not presented as performance."),
    ("p", "The reason for each gap is the same: the metric requires annotated "
          "data that the repository does not contain. Table D.1 lists each "
          "metric, the component it belongs to, its status and the input needed "
          "to compute it."),

    ("h2", "D.2  Unmeasured Metrics"),
    ("table", "Table D.1: Detector-level metrics and their missing inputs",
     ["Metric", "Component", "Status", "Required input"],
     [
         ["Accuracy, macro F1, confusion matrix", "Eye gaze", "Not run", "Frame-level gaze labels"],
         ["Accuracy, macro F1, confusion matrix", "Head pose", "Not run", "Frame-level head labels"],
         ["Angular MAE and RMSE", "Head pose", "Not run", "Gimbal or marker reference angles"],
         ["FAR, FRR, EER, ROC-AUC", "Face verification", "Not run", "Identity-disjoint genuine and impostor pairs"],
         ["Precision, recall, F1, mAP@0.5", "Object detection", "Not run", "Bounding boxes plus negative frames"],
         ["WER, CER", "Speech recognition", "Not run", "Audio recordings with human transcripts"],
         ["VAD precision and recall", "Audio", "Not run", "Segment-level voice-activity labels"],
         ["Three-class audio accuracy", "Audio", "Not applicable", "No classifier exists"],
         ["Event false alarms versus cheating", "Scoring", "Not run", "Independent cheating ground truth"],
         ["Deterrence effect", "Avatar", "Not run", "Controlled user study"],
     ],
     ["l", "l", "l", "l"]),

    ("h2", "D.3  Descriptive Observations Only"),
    ("p", "Two existing logs contain detector output without annotations. They "
          "describe what the system emitted; they cannot support an accuracy "
          "statement."),
    ("p", "The phone log contains thirteen positive detections and no negatives "
          "and no bounding boxes. Their confidence values have a mean of 0.8569, "
          "a median of 0.9097, a minimum of 0.5684 and a maximum of 0.9734. With "
          "no true negatives, precision, recall, F1 and mAP cannot be computed "
          "from this file."),
    ("p", "A separate check confirmed that the detection path itself is "
          "functional: a stock photograph of a phone was detected as a cell "
          "phone with a confidence of 0.603 at the configured 0.45 threshold. "
          "This is a single qualitative check, not a recall measurement."),
    ("p", "The gaze log records unlabelled label changes, many at a heuristic "
          "confidence of 100 percent. There is no independent frame-level label, "
          "so accuracy, precision, recall, F1 and ROC-AUC cannot be computed "
          "from it."),

    ("h2", "D.4  Data Required to Complete the Evaluation"),
    ("p", "The evaluation harness under evaluation/scripts expects the manifests "
          "described in evaluation/annotations/README.md. In summary: a "
          "participant-disjoint gaze and head set with five classes per task, "
          "five seconds per class and a 60/20/20 split; an identity-disjoint "
          "face set of roughly thirty identities with enrolment images and live "
          "clips; a phone set of about three hundred positive and two hundred "
          "negative frames with bounding boxes; and an audio set of around "
          "fifteen speakers with segment labels and transcripts."),
    ("p", "When those manifests exist, the corresponding scripts compute the "
          "metrics in Table D.1 and write them to the results directory. Until "
          "then, the metrics remain unmeasured, and any value quoted for them "
          "would be fabricated."),
]


# --------------------------------------------------------------------------
# Word helpers
# --------------------------------------------------------------------------

def set_run(run, size=12, bold=False, italic=False, color=INK, font=BODY_FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font)


def table_borders(table, color="C9D3DD", sz=4):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if edge in ("left", "right", "insideV"):
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    # Keep the OOXML child order valid: tblBorders sits before shd and tblLayout.
    tbl_pr.insert_element_before(
        borders,
        "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook",
        "w:tblCaption", "w:tblDescription",
    )


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def cell_text(cell, text, bold=False, align="l", size=10):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    p.alignment = {"l": WD_ALIGN_PARAGRAPH.LEFT,
                   "r": WD_ALIGN_PARAGRAPH.RIGHT,
                   "c": WD_ALIGN_PARAGRAPH.CENTER}[align]
    run = p.add_run(text)
    set_run(run, size=size, bold=bold)


def add_field(paragraph, instr):
    """Insert a PAGE/NUMPAGES field with a valid begin/separate/end structure."""
    begin = paragraph.add_run()
    el = OxmlElement("w:fldChar")
    el.set(qn("w:fldCharType"), "begin")
    begin._r.append(el)

    instr_run = paragraph.add_run()
    text = OxmlElement("w:instrText")
    text.set(qn("xml:space"), "preserve")
    text.text = instr
    instr_run._r.append(text)

    separate = paragraph.add_run()
    el = OxmlElement("w:fldChar")
    el.set(qn("w:fldCharType"), "separate")
    separate._r.append(el)

    paragraph.add_run("1")

    end = paragraph.add_run()
    el = OxmlElement("w:fldChar")
    el.set(qn("w:fldCharType"), "end")
    end._r.append(el)


def setup_document():
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.header_distance = Cm(1.2)
    section.footer_distance = Cm(1.0)

    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Header
    header = section.header
    hp = header.paragraphs[0]
    hp.paragraph_format.tab_stops.clear_all()
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(15.92), WD_TAB_ALIGNMENT.RIGHT)
    left = hp.add_run("INTELLIGENT PROCTORING DETECTION FRAMEWORK")
    set_run(left, size=8.5, color=MUTED)
    hp.add_run("\t")
    right = hp.add_run("Chapter 8  \u00b7  Results")
    set_run(right, size=8.5, color=MUTED)

    # Footer
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(fp, "PAGE")
    for run in fp.runs:
        set_run(run, size=10, color=INK)

    return doc


def render_docx():
    doc = setup_document()
    prev = None

    for kind, *payload in CONTENT:
        if kind == "chapter_label":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            set_run(p.add_run(payload[0]), size=18, bold=True, color=HEAD_INK)

        elif kind == "chapter_title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(14)
            p.paragraph_format.keep_with_next = True
            set_run(p.add_run(payload[0]), size=18, bold=True, color=HEAD_INK)

        elif kind == "lead":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Cm(0)
            set_run(p.add_run(payload[0]), size=12, italic=False, color=INK)

        elif kind == "h2":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.keep_with_next = True
            set_run(p.add_run(payload[0]), size=16, bold=True, color=HEAD_INK)

        elif kind == "p":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if prev in ("h2", "chapter_title", "lead", "table", "figure", None):
                p.paragraph_format.first_line_indent = Cm(0)
            else:
                p.paragraph_format.first_line_indent = Cm(1.27)
            set_run(p.add_run(payload[0]), size=12)

        elif kind == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(6)
            text = payload[0]
            if ". " in text:
                head, rest = text.split(". ", 1)
                set_run(p.add_run(head + "."), size=12, bold=True)
                set_run(p.add_run(" " + rest), size=12)
            else:
                set_run(p.add_run(text), size=12)

        elif kind == "table":
            caption, headers, rows, aligns = payload
            cp = doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_before = Pt(8)
            cp.paragraph_format.space_after = Pt(4)
            cp.paragraph_format.first_line_indent = Cm(0)
            cp.paragraph_format.keep_with_next = True
            set_run(cp.add_run(caption), size=10, italic=True, color=INK)

            table = doc.add_table(rows=1, cols=len(headers))
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = True
            table_borders(table)
            for i, head in enumerate(headers):
                cell_text(table.rows[0].cells[i], head, bold=True,
                          align=aligns[i])
                shade(table.rows[0].cells[i], "E8EEF3")
            for row in rows:
                cells = table.add_row().cells
                for i, value in enumerate(row):
                    cell_text(cells[i], value, align=aligns[i])
            # small breathing space after table
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(0)
            sp.paragraph_format.line_spacing = Pt(4)

        elif kind == "figure":
            path, caption = payload
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.keep_with_next = True
            run = p.add_run()
            run.add_picture(str(path), width=Inches(6.0))

            cp = doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_after = Pt(8)
            cp.paragraph_format.first_line_indent = Cm(0)
            set_run(cp.add_run(caption), size=10, italic=True, color=INK)

        elif kind == "pagebreak":
            doc.add_page_break()

        prev = kind

    out = OUT_DIR / "chapter8-results.docx"
    doc.save(out)
    return out


# --------------------------------------------------------------------------
# Markdown mirror
# --------------------------------------------------------------------------

def render_markdown():
    lines = []
    for kind, *payload in CONTENT:
        if kind == "chapter_label":
            lines += ["", f"# {payload[0]}", ""]
        elif kind == "chapter_title":
            lines += [f"## {payload[0]}", ""]
        elif kind == "lead":
            lines += [f"_{payload[0]}_", ""]
        elif kind == "h2":
            lines += ["", f"### {payload[0]}", ""]
        elif kind == "p":
            lines += [payload[0], ""]
        elif kind == "bullet":
            text = payload[0]
            if ". " in text:
                head, rest = text.split(". ", 1)
                lines += [f"- **{head}.** {rest}"]
            else:
                lines += [f"- {text}"]
        elif kind == "table":
            caption, headers, rows, aligns = payload
            lines += ["", f"**{caption}**", ""]
            lines.append("| " + " | ".join(headers) + " |")
            lines.append("|" + "|".join(
                {"l": ":---", "r": "---:", "c": ":---:"}[a] for a in aligns) + "|")
            for row in rows:
                lines.append("| " + " | ".join(row) + " |")
            lines += [""]
        elif kind == "figure":
            path, caption = payload
            import os
            rel = os.path.relpath(path, OUT_DIR).replace("\\", "/")
            lines += ["", f"![{caption}]({rel})", "", f"*{caption}*", ""]
        elif kind == "pagebreak":
            lines += ["", "---", ""]
    out = OUT_DIR / "chapter8-results.md"
    out.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    docx_path = render_docx()
    md_path = render_markdown()
    print(f"wrote {docx_path}")
    print(f"wrote {md_path}")
