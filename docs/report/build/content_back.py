"""References and appendices."""

from model import appendix, section, p, bullet, table, note

ABBREVIATIONS = [
    ("ASR", "Automatic speech recognition"),
    ("AUC", "Area under the receiver operating characteristic curve"),
    ("CER", "Character error rate"),
    ("COCO", "Common Objects in Context dataset"),
    ("CPU", "Central processing unit"),
    ("EMA", "Exponential moving average"),
    ("FAR", "False acceptance rate"),
    ("FPS", "Frames per second"),
    ("FRR", "False rejection rate"),
    ("HOG", "Histogram of oriented gradients"),
    ("IoU", "Intersection over union"),
    ("MAD", "Median absolute deviation"),
    ("mAP", "Mean average precision"),
    ("MJPEG", "Motion JPEG"),
    ("NMS", "Non-maximum suppression"),
    ("ROC", "Receiver operating characteristic"),
    ("RSS", "Resident set size"),
    ("VAD", "Voice activity detection"),
    ("WER", "Word error rate"),
    ("YOLO", "You Only Look Once object detector"),
]

REFERENCES = [
    "Atoum, Y., Chen, L., Liu, A. X., Hsu, S. D. H., & Liu, X. (2017). Automated "
    "online exam proctoring. IEEE Transactions on Multimedia, 19(7), 1609-1624. "
    "https://doi.org/10.1109/TMM.2017.2656064",
    "Nigam, A., Pasricha, R., Singh, T., & Churi, P. (2021). A systematic review "
    "on AI-based proctoring systems: Past, present and future. Education and "
    "Information Technologies, 26(5), 6421-6445. "
    "https://doi.org/10.1007/s10639-021-10597-x",
    "Naveen, A. K. (2025). AutoOEP: A multi-modal framework for online exam "
    "proctoring (arXiv:2509.10887; withdrawn preprint). arXiv. "
    "https://doi.org/10.48550/arXiv.2509.10887",
    "Kartynnik, Y., Ablavatski, A., Grishchenko, I., & Grundmann, M. (2019). "
    "Real-time facial surface geometry from monocular video on mobile GPUs "
    "(arXiv:1907.06724). In CVPR Workshop on Computer Vision for Augmented and "
    "Virtual Reality.",
    "Bochkovskiy, A., Wang, C.-Y., & Liao, H.-Y. M. (2020). YOLOv4: Optimal "
    "speed and accuracy of object detection (arXiv:2004.10934). arXiv. "
    "https://doi.org/10.48550/arXiv.2004.10934",
    "Redmon, J., & Farhadi, A. (2018). YOLOv3: An incremental improvement "
    "(arXiv:1804.02767). arXiv. https://doi.org/10.48550/arXiv.1804.02767",
    "Soukupova, T., & Cech, J. (2016). Real-time eye blink detection using facial "
    "landmarks. In 21st Computer Vision Winter Workshop (CVWW 2016), 1-8.",
    "King, D. E. (2009). Dlib-ml: A machine learning toolkit. Journal of Machine "
    "Learning Research, 10, 1755-1758.",
    "Schroff, F., Kalenichenko, D., & Philbin, J. (2015). FaceNet: A unified "
    "embedding for face recognition and clustering. In Proceedings of the IEEE "
    "Conference on Computer Vision and Pattern Recognition (CVPR), 815-823. "
    "https://doi.org/10.1109/CVPR.2015.7298682",
    "He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for "
    "image recognition. In Proceedings of the IEEE Conference on Computer Vision "
    "and Pattern Recognition (CVPR), 770-778. "
    "https://doi.org/10.1109/CVPR.2016.90",
    "Zhang, X., Sugano, Y., Fritz, M., & Bulling, A. (2017). It's written all "
    "over your face: Full-face appearance-based gaze estimation. In Proceedings "
    "of the IEEE Conference on Computer Vision and Pattern Recognition Workshops "
    "(CVPRW).",
    "Murphy-Chutorian, E., & Trivedi, M. M. (2009). Head pose estimation in "
    "computer vision: A survey. IEEE Transactions on Pattern Analysis and "
    "Machine Intelligence, 31(4), 607-626. "
    "https://doi.org/10.1109/TPAMI.2008.106",
    "Picard, R. W. (1997). Affective Computing. MIT Press.",
    "Cassell, J. (2000). Embodied conversational interface agents. "
    "Communications of the ACM, 43(4), 70-78. "
    "https://doi.org/10.1145/332051.332075",
    "Google AI Edge. (n.d.). MediaPipe Face Mesh. Retrieved December 2026, from "
    "https://github.com/google-ai-edge/mediapipe/wiki/MediaPipe-Face-Mesh",
    "OpenCV. (n.d.). Deep Neural Networks (dnn module). Retrieved December 2026, "
    "from https://docs.opencv.org/4.x/d6/d0f/group__dnn.html",
    "Uberi. (n.d.). SpeechRecognition: Library for performing speech recognition. "
    "Retrieved December 2026, from https://pypi.org/project/SpeechRecognition/",
    "Three.js. (n.d.). Three.js documentation. Retrieved December 2026, from "
    "https://threejs.org/docs/",
    "MongoDB. (n.d.). MongoDB documentation. Retrieved December 2026, from "
    "https://www.mongodb.com/docs/",
    "Pallets Projects. (n.d.). Flask documentation. Retrieved December 2026, from "
    "https://flask.palletsprojects.com/",
]


def emit_references():
    from model import DOC
    DOC.append(("references_intro", None))
    for i, ref in enumerate(REFERENCES, 1):
        DOC.append(("reference", i, ref))


# --------------------------------------------------------------------------
# Appendix A
# --------------------------------------------------------------------------

appendix("A", "Configuration Reference")
section("A.1", "Environment Variables")
p("All settings are read from environment variables with the `IPF_` prefix and "
  "fall back to the defaults below. Values are read once at import time.")
table("Table A.1: Configuration variables",
      ["Variable", "Default", "Meaning"],
      [
          ["`FLASK_SECRET_KEY`", "dev-only-change-me", "Flask session secret"],
          ["`MONGODB_URI`", "mongodb://localhost:27017/", "Database connection"],
          ["`IPF_CAMERA_INDEX`", "0", "OpenCV capture index"],
          ["`IPF_FRAME_WIDTH` / `HEIGHT`", "640 / 480", "Capture resolution"],
          ["`IPF_ANALYSIS_FPS`", "15.0", "Analysis cadence; 0 = uncapped"],
          ["`IPF_GAZE_LOG_DEBOUNCE`", "0.5", "Seconds before a gaze change is logged"],
          ["`IPF_OBJECT_DETECTION_ACTIVE`", "True", "Enable the object worker"],
          ["`IPF_OBJECT_INTERVAL`", "1.0", "Seconds between YOLO runs"],
          ["`IPF_OBJECT_INPUT_SIZE`", "416", "Network input size"],
          ["`IPF_OBJECT_CONFIDENCE`", "0.45", "Detection threshold"],
          ["`IPF_OBJECT_MOTION_GATE`", "False", "Skip YOLO on a static scene"],
          ["`IPF_FACE_DETECT_UPSAMPLE`", "0", "HOG upsampling"],
          ["`IPF_FACE_LIVE_SAMPLES`", "1", "Encodings per live check"],
          ["`IPF_FACE_VERIFY_INTERVAL`", "1.5", "Seconds between checks"],
          ["`IPF_FACE_MONITORING_ENABLED`", "False", "Post-enrolment re-verification"],
          ["`IPF_FACE_MONITOR_INTERVAL`", "5.0", "Monitoring cadence"],
          ["`IPF_STREAM_FPS`", "15.0", "MJPEG publish rate"],
          ["`IPF_JPEG_QUALITY`", "80", "JPEG quality"],
          ["`IPF_LOG_LEVEL`", "INFO", "Logging level"],
          ["`IPF_AUDIO_AUTOSTART`", "True", "Start audio with the session"],
      ],
      ["l", "l", "l"])

section("A.2", "Model and Data Files")
p("The repository expects `yolov4-tiny.cfg`, `yolov4-tiny.weights` and "
  "`coco_names.txt` beside the detector module. Missing files are downloaded by "
  "`scripts/download_models.py` or by the detector's own fallback. Face "
  "photographs are written to `passport_photos/`; object detections and "
  "transcripts are exported on demand as CSV and JSON.")

# --------------------------------------------------------------------------
# Appendix B
# --------------------------------------------------------------------------

appendix("B", "API and Data Schema")
section("B.1", "Status Payload")
p("`/status` returns one JSON object combining the detector state, the risk "
  "snapshot and the avatar snapshot. The principal keys are listed in "
  "Table B.1. The response is designed for polling and contains no binary data.")
table("Table B.1: Principal `/status` fields",
      ["Key", "Type", "Content"],
      [
          ["`gaze_status`", "string", "Human-readable gaze label and confidence"],
          ["`gaze_confidence`", "number", "Parsed confidence, 0-100"],
          ["`head_status`", "string", "Human-readable head label"],
          ["`risk.score`", "integer", "Smoothed score, 0-100"],
          ["`risk.raw_score`", "integer", "Unsmoothed score"],
          ["`risk.category`", "string", "Normal, Low, Moderate, High, Critical"],
          ["`risk.contributions`", "array", "Event, group, points, active, confidence, duration"],
          ["`risk.group_scores`", "object", "Capped contribution per group"],
          ["`risk.pending_identity`", "boolean", "Score withheld"],
          ["`risk.tab_switch_count`", "integer", "Observed tab switches"],
          ["`avatar.state`", "string", "neutral, alert, warning, critical"],
          ["`avatar.message`", "string", "Current bubble text"],
          ["`avatar.tone`", "string", "Presentation tone"],
          ["`verification`", "object", "Verification flags and confidence"],
          ["`audio`", "object", "Speech metrics"],
          ["`object_detection`", "object", "Object metrics and recent detections"],
      ],
      ["l", "l", "l"])

section("B.2", "Stored Records")
p("MongoDB stores one document per student in the `users` collection. The "
  "document contains `name`, `email`, `phone`, `photo_path`, `face_encoding` "
  "(binary 128-dimensional float array) and timestamps. Verification attempts "
  "are appended to a separate log collection with the user identifier, match "
  "result, similarity and verification type. No raw video is stored.")

# --------------------------------------------------------------------------
# Appendix C
# --------------------------------------------------------------------------

appendix("C", "Evaluation Annotation Protocol")
section("C.1", "Manifests")
p("The evaluation harness reads label manifests that contain paths and labels "
  "only; media stays outside version control. The schemas are summarised below "
  "and defined in full in `evaluation/annotations/README.md`.")
table("Table C.1: Required manifests",
      ["Manifest", "Columns", "Rules"],
      [
          ["`gaze_head.csv`", "modality, frame_path, label, participant, session, split, phase",
           "Participant-disjoint train/validation/test; 60 gaze / 90 head calibration frames"],
          ["`face_pairs.csv`", "image_a, image_b, label, identity_a, identity_b, split, quality",
           "Identity-disjoint; validation for threshold, test for reporting"],
          ["`phone_boxes.csv`", "image, class, x1, y1, x2, y2, split",
           "Background rows for negatives; near-duplicates must not cross splits"],
          ["`audio.csv`", "audio, transcript, split", "Speaker-disjoint; text required for WER"],
      ],
      ["l", "l", "l"])

section("C.2", "Splits and Leakage")
p("Splits are by participant or identity, never by frame. The gaze and head set "
  "uses 60/20/20 train/validation/test with no participant in two splits. The "
  "face set is identity-disjoint, and the evaluation script refuses to run if an "
  "identity appears in more than one split. The phone set splits by image or "
  "session and excludes near-duplicate frames across splits. The audio set "
  "splits by speaker.")

section("C.3", "Metrics by Component")
p("Metrics are selected to match the task. Gaze and head are categorical, so "
  "accuracy, macro precision, recall, F1 and a confusion matrix are appropriate; "
  "head angle additionally requires reference angles for MAE and RMSE. Face "
  "verification is a pairwise decision, so FAR, FRR, EER and ROC-AUC are "
  "computed over identity-disjoint genuine and impostor pairs. Object detection "
  "uses precision, recall, F1 and mAP@0.5 with bounding-box annotations. Audio "
  "uses word and character error rates against human transcripts. Scoring and "
  "avatar behaviour are deterministic and are validated by conformance rather "
  "than accuracy.")
table("Table C.2: Metrics and validity conditions",
      ["Component", "Primary metrics", "Condition"],
      [
          ["Gaze", "Accuracy, macro P/R/F1, confusion matrix", "Categorical labels"],
          ["Head", "Accuracy, macro F1, confusion matrix", "Categorical labels"],
          ["Head angle", "MAE, RMSE per axis", "Reference angles required"],
          ["Face", "FAR, FRR, EER, ROC-AUC", "Genuine/impostor pairs"],
          ["Phone", "Precision, recall, F1, mAP@0.5", "Bounding boxes and negatives"],
          ["Audio", "WER, CER", "Transcripts"],
          ["Scoring", "Conformance to expected points", "Deterministic sequences"],
          ["Avatar", "State and message accuracy", "Deterministic scenarios"],
      ],
      ["l", "l", "l"])

section("C.4", "Commands")
p("The harness under `evaluation/scripts/` runs each evaluation and writes JSON "
  "and CSV to `evaluation/results/`. Commands are:")
bullet("`python evaluation/scripts/simulate_scoring.py`")
bullet("`python evaluation/scripts/simulate_avatar.py`")
bullet("`python evaluation/scripts/eval_gaze_head.py --annotations gaze_head.csv`")
bullet("`python evaluation/scripts/eval_face.py --pairs face_pairs.csv`")
bullet("`python evaluation/scripts/eval_object.py --annotations phone_boxes.csv`")
bullet("`python evaluation/scripts/eval_audio.py --manifest audio.csv`")
bullet("`python evaluation/scripts/eval_system.py --seconds 60 --pid 12345`")

# --------------------------------------------------------------------------
# Appendix D
# --------------------------------------------------------------------------

appendix("D", "Detector-Level Metrics Not Measured")
section("D.1", "Scope and Rationale")
p("This appendix records the detector-level metrics that were not measured, so "
  "that their absence is explicit. A single-participant labelled set was "
  "collected and its preliminary results appear in Section 8.6; those results "
  "do not satisfy the participant-disjoint protocol below and are not repeated "
  "as validated values. The only independent session was recorded with target "
  "dots too close to the centre to separate a gaze direction from noise, so "
  "cross-session transfer is also unmeasured. No accuracy, error rate, ranking "
  "or word-error figure is estimated from unlabelled logs. Where only "
  "descriptive observations exist, they are labelled as such and are not "
  "presented as performance.")

section("D.2", "Unmeasured Metrics")
table("Table D.1: Metrics and missing inputs",
      ["Metric", "Component", "Status", "Required input"],
      [
          ["Accuracy, macro F1, confusion matrix", "Eye gaze", "Preliminary, n = 1; thresholds set from the same session", "Participant-disjoint frames (5 classes)"],
          ["Accuracy, macro F1, confusion matrix", "Head pose", "Preliminary, n = 1", "Participant-disjoint frames (5 classes)"],
          ["Angular MAE and RMSE", "Head pose", "Not run", "Gimbal or marker reference angles"],
          ["FAR, FRR, EER, ROC-AUC", "Face verification", "Not run", "Identity-disjoint genuine and impostor pairs"],
          ["Precision, recall, F1", "Object detection", "Preliminary, n = 1", "Participant-disjoint images"],
          ["mAP@0.5", "Object detection", "Not run", "Bounding boxes and negative frames"],
          ["WER, CER", "Speech recognition", "Deferred", "Audio recordings with transcripts"],
          ["VAD precision and recall", "Audio", "Not run", "Segment-level voice-activity labels"],
          ["Three-class audio accuracy", "Audio", "Not applicable", "No classifier exists"],
          ["Event false alarms versus cheating", "Scoring", "Not run", "Independent cheating ground truth"],
          ["Deterrence effect", "Avatar", "Not run", "Controlled user study"],
      ],
      ["l", "l", "l", "l"])

section("D.3", "Descriptive Observations Only")
p("The phone log contains thirteen positive detections and no negatives or "
  "bounding boxes. Confidence has a mean of 0.8569, a median of 0.9097, a "
  "minimum of 0.5684 and a maximum of 0.9734. With no true negatives, precision, "
  "recall, F1 and mAP cannot be computed from this file. The labelled set in "
  "Section 8.6 supersedes it for image-level precision and recall; this log "
  "remains descriptive only.")
p("A separate check confirmed that the detection path is functional: a stock "
  "photograph of a phone was detected as a cell phone with a confidence of 0.603 "
  "at the 0.45 threshold. This is a single qualitative check, not a recall "
  "measurement.")
p("The gaze log records unlabelled label changes, many at a heuristic confidence "
  "of 100 percent. There is no independent frame-level label, so accuracy, "
  "precision, recall, F1 and ROC-AUC cannot be computed.")

section("D.4", "Data Required to Complete the Evaluation")
p("When the participant-disjoint manifests described in Appendix C exist, the "
  "scripts compute the remaining metrics in Table D.1 and write them to the "
  "results directory. Until then, those metrics remain unmeasured, and any value "
  "quoted for them would be fabricated.")
