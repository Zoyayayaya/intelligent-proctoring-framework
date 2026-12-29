# CHAPTER 8

## Testing, Results and Performance Evaluation

_This chapter evaluates the implementation on two axes: the deterministic rule layers, which can be tested without labelled data, and the runtime behaviour of the assembled application. Detector-level accuracy is not estimated here; Appendix D lists each unmeasured metric together with the input it requires._


### 8.1  Evaluation Objectives and Research Questions

The evaluation is organised around five questions, mapped to their evidence in Table 8.1. RQ1 to RQ4 are answered in this chapter from executed measurements. RQ5 is not answered, because no labelled dataset was collected, and it is carried forward to Appendix D.

Keeping these questions separate matters. A correct implementation of a scoring rule is not evidence that the rule detects cheating, and a stable frame rate is not evidence of detection accuracy. Each result below is therefore stated with the scope in which it is valid.


**Table 8.1: Research questions and the evidence used to answer them**

| Question | Subject | Evidence | Status |
|:---|:---|:---|:---|
| RQ1 | Do the scoring rules produce the documented contributions, caps and decay? | Deterministic event sequences (8.4) | Answered |
| RQ2 | Does the avatar select the documented state, expression and message? | Boundary and message scenarios (8.5) | Answered |
| RQ3 | What feedback latency does the dashboard add end to end? | Browser event-to-DOM sample (8.5) | Answered, single sample |
| RQ4 | What throughput, CPU and memory does the system consume? | Two 60 s runtime runs (8.6) | Answered, one machine |
| RQ5 | What is the detector-level accuracy of gaze, head, face, object and audio? | Labelled data (Appendix D) | Not measured |


### 8.2  Experimental Setup and Reproducibility

All measurements were collected on a single machine with no discrete GPU, using the integrated webcam at 640 by 480 pixels. The analysis loop targets 15 frames per second. Table 8.2 records the environment; the same values are stored with the raw results so that a run can be repeated.


**Table 8.2: Experimental environment**

| Item | Value |
|:---|:---|
| Processor | AMD Ryzen 7 7735U, 8 cores / 16 logical processors |
| Memory | 15.3 GB |
| Operating system | Windows 11 Pro, build 10.0.26100 |
| Python | 3.10.11 |
| OpenCV | 4.11.0 |
| MediaPipe | 0.10.9 |
| NumPy | 1.26.4 |
| Matplotlib | 3.10.9 |
| psutil | 7.2.2 |
| Camera | 640 x 480, analysis target 15 fps |
| Repository commit | 62f6e71 |

The deterministic scripts depend only on the Python and library versions listed above, so their output can be regenerated on any machine with the same environment. The runtime measurements depend on background load, camera behaviour and whether a student session is active; they characterise this machine and are not generalised to other hardware.


### 8.3  Unit, Regression and Integration Testing

Three automated layers exist, summarised in Table 8.3. The unit suite covers the pure logic that does not require a camera: the avatar controller, the eye-gaze helpers and the head-metric helpers. Two deterministic harnesses drive the scoring engine and the avatar controller with synthetic input. A syntax check compiles the evaluation scripts and the application modules.


**Table 8.3: Automated test layers and results**

| Layer | Scope | Result |
|:---|:---|---:|
| Unit tests | Avatar controller, eye-gaze helpers, head metrics | 31 / 31 pass |
| Scoring validation | Eleven deterministic event sequences | 11 / 11 pass |
| Avatar validation | Thirteen state and message scenarios | 13 / 13 pass |
| Syntax check | Eight evaluation scripts and application modules | pass |

The unit suite executes in under one second. It does not exercise the detectors, the database or the browser, so a passing suite is a regression guard rather than a performance claim.


### 8.4  Event-Processing and Scoring Validation

The scoring engine was driven by a deterministic sequence of timestamped detector events with no camera involved. After each step the engine emitted its raw score, exponential moving average and category, and the trace was written to a CSV file. Table 8.4 compares the observed values with the values derived from the documented rules.


**Table 8.4: Scoring rule conformance (11 checks)**

| Check | Expected | Observed | Result |
|:---|:---|:---|:---|
| Neutral session stays at zero | 0 | 0 | pass |
| Brief gaze has no duration factor | 0 | 0.0 | pass |
| Sustained gaze reaches weight | 15 | 15.0 | pass |
| Attention group cap | 25 | 25.0 | pass |
| Phone reaches weight | 45 | 45.0 | pass |
| Mixed attention and phone | raw > 50 | 18.8 + 33.2 = 52 | pass |
| Three tab switches | context <= 30, count 3 | 30.0, 3 | pass |
| Score decays after gaze ends | later lower | 14 to 9 | pass |
| Identity gate withholds score | pending = 1, identity_ok = 0 | 1, 0 | pass |
| Identity-failure pulse exists | at least one pulse | 10 decaying samples | pass |
| Categories in defined bands | valid bands | Normal / Low / Moderate | pass |


![Figure 8.1: Raw and smoothed score trace for the controlled event sequence](../../../evaluation/results/figures/scoring_progression.png)

*Figure 8.1: Raw and smoothed score trace for the controlled event sequence*

All eleven checks matched the specification; Figure 8.1 plots the corresponding trace. The engine applies the durations, weights, group caps and decay that its rules define, and the identity gate withholds a score until verification completes.

These checks confirm internal consistency only. They do not establish that the weights correspond to real cheating behaviour, and the score remains a heuristic index rather than a probability.


### 8.5  Avatar Feedback Validation and Latency

The avatar controller was driven by synthetic risk snapshots at each band boundary and at each message condition. Table 8.5 lists the thirteen scenarios and the observed output.


**Table 8.5: Avatar state and message conformance (13 checks)**

| Scenario | Observed | Result |
|:---|:---|:---|
| Score 19 | neutral | pass |
| Score 20 | alert | pass |
| Score 49 | alert | pass |
| Score 50 | warning | pass |
| Score 79 | warning | pass |
| Score 80 | critical | pass |
| Score 100 | critical | pass |
| Phone present | “Please put your phone away.” | pass |
| Multiple attention indicators | combined posture message | pass |
| Duplicate message inside cooldown | revision unchanged | pass |
| Warning downgrade persistence | warning, warning, warning, alert, alert | pass |
| Camera off | muted monitoring, no accusation | pass |
| Identity pending | muted identity-check message | pass |

State selection followed the documented thresholds exactly: 19 remains neutral, 20 becomes alert, 50 becomes warning and 80 becomes critical. Message priority placed the phone instruction above attention messages, duplicate messages respected the cooldown, and the camera-off and identity-pending states suppressed accusatory language. Figure 8.2 shows the resulting state and expression timeline.


![Figure 8.2: Avatar state and expression timeline across the risk bands](../../../evaluation/results/figures/avatar_state_timeline.png)

*Figure 8.2: Avatar state and expression timeline across the risk bands*

The Three.js renderer was measured in the running dashboard. It sustains 29.9 frames per second against a 30 frame target, with 34 draw calls and 40,304 triangles in a 184 by 133 canvas; Table 8.6 records the renderer and latency values.


**Table 8.6: Avatar rendering and feedback latency**

| Metric | Value |
|:---|---:|
| Renderer frame rate | 29.9 fps |
| Target frame rate | 30 fps |
| Draw calls | 34 |
| Triangles | 40,304 |
| Materials / geometries | 15 / 26 |
| Canvas size | 184 x 133 px |
| Page rAF with avatar | 59.96 fps |
| Page rAF after disposal | 60.14 fps |
| Event to state change | 2206.5 ms (one sample) |

One end-to-end latency sample was taken by posting three tab-switch events and observing the avatar card state attribute. The first state change occurred 2206.5 ms after the first request. The interval includes the one-second server-side risk update and the browser polling period, so it measures feedback latency rather than render time. A single sample is not a distribution; repeated trials are required before a percentile can be quoted.


### 8.6  System Performance and Ablation

Two 60-second runs were recorded through the performance endpoint. The first ran idle monitoring with no selected student; the second ran an active student session with object detection enabled. Table 8.7 summarises both runs, Table 8.8 reports per-stage latency, and Figure 8.3 shows the frame rate over the active run.


**Table 8.7: Runtime performance over 60 s**

| Metric | Idle monitoring | Active session |
|:---|---:|---:|
| Samples | 20 | 20 |
| Capture FPS, mean | 30.02 | 29.46 |
| Analysis FPS, mean | 12.92 | 12.68 |
| CPU, mean (% of one core) | 34.22 | 42.81 |
| Resident memory, mean | 460.20 MB | 571.54 MB |
| Dropped frames over run | 997 | 998 |
| Object inference runs | 0 | 57 |
| Verification runs | 0 | 0 |


**Table 8.8: Per-stage latency in the active run**

| Stage | Mean EMA (ms) |
|:---|---:|
| Shared FaceMesh | 10.00 |
| Eye analysis | 0.904 |
| Head analysis | 0.468 |
| Object inference | 125.63 |
| Face verification | 518.56 |


![Figure 8.3: Capture and analysis frame rate during the active session](../../../evaluation/results/figures/system_performance.png)

*Figure 8.3: Capture and analysis frame rate during the active session*

The analysis loop is capped at 15 frames per second but achieved 12.7 to 12.9 frames per second, because MediaPipe and the gated heavy models consume part of the tick budget. Dropped frames are the difference between captured and analysed frames; the capture thread deliberately keeps only the newest frame. CPU is process CPU expressed as a percentage of one core, not machine-wide CPU. Verification runs were zero during the sampled window because verification had completed before the first sample, although the verification EMA still recorded 518.56 ms.

The avatar ablation compared the page requestAnimationFrame rate with the renderer active and after its disposal. The two three-second samples were 59.96 and 60.14 frames per second, a difference of 0.18 frames per second. Within this short test the avatar imposed no measurable page-level cost. The remaining ablations in the plan, namely shared versus separate FaceMesh graphs, analysis cadence, object cadence and the motion gate, were not executed and are not reported.


### 8.7  Threats to Validity

The following limits apply to every value in this chapter and are stated here rather than in the results themselves.

- **Hardware and sample size.** All runs used one machine, one camera and 60-second windows. No confidence interval is reported because the runs were not repeated.
- **Missing labels.** No detector accuracy can be computed without annotated frames, face pairs, bounding boxes or transcripts. Appendix D records each gap.
- **Heuristic confidence.** Gaze and head percentages and object scores are model or rule confidence values, not calibrated probabilities.
- **Self-referential scoring validation.** The scoring rules were tested against their own specification, not against observed cheating.
- **Unmeasured deterrence.** No user study was run, so no claim is made about whether the avatar changes behaviour.
- **Short latency sample.** The 2206.5 ms figure is a single observation dominated by polling intervals.
- **Effective frame coverage.** Analysis ran below the 15 frame cap, so analysed coverage is lower than the capture rate suggests.

### 8.8  Summary

The chapter establishes four things. The scoring rules behave as specified across eleven controlled sequences. The avatar selects the documented state and message across thirteen scenarios. The assembled application captures near 30 frames per second and analyses near 13 on the test machine, at 34 to 43 percent of one core, with a resident set between 460 and 572 MB. A single feedback sample measured 2206.5 ms end to end.

It does not establish detector accuracy or behavioural deterrence. Appendix D lists every metric that remains unmeasured and the data required to produce it, so that the absence of those results is explicit rather than implied.


---


# APPENDIX D

## Detector-Level Metrics Not Measured in This Study


### D.1  Scope and Rationale

This appendix records the detector-level metrics that were not measured, so that their absence is explicit. No accuracy, error rate, ranking or word-error figure is estimated from unlabelled logs. Where only descriptive observations exist, they are labelled as such and are not presented as performance.

The reason for each gap is the same: the metric requires annotated data that the repository does not contain. Table D.1 lists each metric, the component it belongs to, its status and the input needed to compute it.


### D.2  Unmeasured Metrics


**Table D.1: Detector-level metrics and their missing inputs**

| Metric | Component | Status | Required input |
|:---|:---|:---|:---|
| Accuracy, macro F1, confusion matrix | Eye gaze | Not run | Frame-level gaze labels |
| Accuracy, macro F1, confusion matrix | Head pose | Not run | Frame-level head labels |
| Angular MAE and RMSE | Head pose | Not run | Gimbal or marker reference angles |
| FAR, FRR, EER, ROC-AUC | Face verification | Not run | Identity-disjoint genuine and impostor pairs |
| Precision, recall, F1, mAP@0.5 | Object detection | Not run | Bounding boxes plus negative frames |
| WER, CER | Speech recognition | Not run | Audio recordings with human transcripts |
| VAD precision and recall | Audio | Not run | Segment-level voice-activity labels |
| Three-class audio accuracy | Audio | Not applicable | No classifier exists |
| Event false alarms versus cheating | Scoring | Not run | Independent cheating ground truth |
| Deterrence effect | Avatar | Not run | Controlled user study |


### D.3  Descriptive Observations Only

Two existing logs contain detector output without annotations. They describe what the system emitted; they cannot support an accuracy statement.

The phone log contains thirteen positive detections and no negatives and no bounding boxes. Their confidence values have a mean of 0.8569, a median of 0.9097, a minimum of 0.5684 and a maximum of 0.9734. With no true negatives, precision, recall, F1 and mAP cannot be computed from this file.

A separate check confirmed that the detection path itself is functional: a stock photograph of a phone was detected as a cell phone with a confidence of 0.603 at the configured 0.45 threshold. This is a single qualitative check, not a recall measurement.

The gaze log records unlabelled label changes, many at a heuristic confidence of 100 percent. There is no independent frame-level label, so accuracy, precision, recall, F1 and ROC-AUC cannot be computed from it.


### D.4  Data Required to Complete the Evaluation

The evaluation harness under evaluation/scripts expects the manifests described in evaluation/annotations/README.md. In summary: a participant-disjoint gaze and head set with five classes per task, five seconds per class and a 60/20/20 split; an identity-disjoint face set of roughly thirty identities with enrolment images and live clips; a phone set of about three hundred positive and two hundred negative frames with bounding boxes; and an audio set of around fifteen speakers with segment labels and transcripts.

When those manifests exist, the corresponding scripts compute the metrics in Table D.1 and write them to the results directory. Until then, the metrics remain unmeasured, and any value quoted for them would be fabricated.
