"""Back matter: reference list and a short reproducibility appendix."""

from model import appendix, section, p, table, note, references

from refs import emit_references

references()
emit_references()

appendix("A", "Reproducibility")

section("A.1", "Running the Application")
p("The application runs from a single virtual environment. The camera and "
  "microphone must be attached to the machine, and MongoDB must be reachable "
  "before a session can be registered.")
table("Table A.1: Commands for a local run",
      ["Step", "Command"],
      [
          ["Create environment", "`python -m venv venv`"],
          ["Install packages", "`venv\\Scripts\\pip install -r requirements.txt`"],
          ["Configure", "`copy .env.example .env`"],
          ["Run", "`venv\\Scripts\\python app.py`"],
      ],
      ["l", "l"])
p("The server listens on `http://127.0.0.1:5001`. On this Windows host, `localhost` "
  "resolves to the IPv6 address first and adds about two seconds to each request, "
  "so the IPv4 address is used in scripts and demonstrations. Ending a session "
  "releases the camera and microphone without stopping the server.")

section("A.2", "Reproducing the Evaluation")
p("The deterministic layers and the runtime measurements are regenerated with the "
  "commands below. The scoring and avatar harnesses need no camera; the gaze "
  "synthetic harness drives the real tracker with synthetic landmarks; the "
  "performance harness reads the running server's metrics endpoint. Detector "
  "results are reproduced with the evaluators in `evaluation/scripts/`, pointed at "
  "the manifests in `evaluation/shared/`.")
table("Table A.2: Commands for the evaluation",
      ["Layer", "Command"],
      [
          ["Unit tests", "`venv\\Scripts\\python -m unittest discover -s tests -p \"test_*.py\"`"],
          ["Gaze synthetic", "`venv\\Scripts\\python verification\\eval_gaze_synthetic.py`"],
          ["Scoring", "`venv\\Scripts\\python evaluation\\scripts\\simulate_scoring.py`"],
          ["Avatar", "`venv\\Scripts\\python evaluation\\scripts\\simulate_avatar.py`"],
      ],
      ["l", "l"])

section("A.3", "Sealed Test Splits")
p("The two sealed test manifests were evaluated once with the shipped classifier "
  "and must not be edited; their SHA-256 fingerprints are recorded so that a "
  "changed manifest invalidates the corresponding result.")
table("Table A.3: Fingerprints of the sealed test manifests",
      ["Manifest", "Rows", "SHA-256 (first 16 characters)"],
      [
          ["`gaze_head_s1_nodown_test.csv`", "1,303", "F313B4C0B7EEE924"],
          ["`gaze_head_s2_test.csv`", "1,616", "AF563D973635EBDF"],
      ],
      ["l", "r", "l"])
note("The s1 manifest is the four-class derivative of the original five-class "
     "split, with the invalid looking-down class removed. The frame files are "
     "already mirrored as the application feeds them, so evaluators must not apply "
     "a second flip.")
