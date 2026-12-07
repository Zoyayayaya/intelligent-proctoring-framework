# Benchmarks

Reproducible, camera-free benchmarks for the analysis pipeline. They use the
same modules and `IPF_*` configuration as the running app.

## Setup

Run from the repository root with the project virtual environment:

```powershell
$env:PYTHONPATH = (Get-Location).Path
.\venv\Scripts\python.exe benchmarks\bench_components.py --face passport_photos\your_photo.jpg
```

`--face` must be an image containing a detectable face. `bench_pipeline.py`
also accepts `--clip frames.npy`, a NumPy array of BGR frames shaped
`(N, H, W, 3)`; without it, frames are synthesised from `--face` with
brightness/blur variation.

> The pipeline benchmark registers a temporary user in MongoDB to measure
> verification. It copies the image to a temporary directory first, so your
> source image is never deleted.

## Component benchmark

```powershell
.\venv\Scripts\python.exe benchmarks\bench_components.py --face passport_photos\your_photo.jpg
```

Measures initialisation time/RSS, shared FaceMesh, eye/head analysis, YOLO,
HOG detection at upsample 0 and 1, dlib encoding, preprocessing, JPEG encoding
and a full single-sample encoding.

## Pipeline benchmark

```powershell
# Monitoring and verification, 15 s each, synthetic face frames
.\venv\Scripts\python.exe benchmarks\bench_pipeline.py --face passport_photos\your_photo.jpg

# Same, but analyse a recorded clip and use the photo only as the probe
.\venv\Scripts\python.exe benchmarks\bench_pipeline.py --clip frames.npy --face passport_photos\your_photo.jpg --seconds 25

# Machine-readable output
.\venv\Scripts\python.exe benchmarks\bench_pipeline.py --face passport_photos\your_photo.jpg --json
```

The reported CPU is `time.process_time()` for the whole process divided by wall
time, i.e. percent of one logical core. RSS is read through
`K32GetProcessMemoryInfo` on Windows and `/proc/self/status` on Linux; no extra
dependency is required.

## Tuning experiments

Configuration is read from the environment, so you can compare settings without
editing code:

```powershell
$env:IPF_ANALYSIS_FPS = "0"          # run as fast as the models allow
$env:IPF_OBJECT_INTERVAL = "2.0"     # YOLO every 2 s instead of 1 s
$env:IPF_FACE_VERIFY_INTERVAL = "2.0"
$env:IPF_STREAM_FPS = "10"
.\venv\Scripts\python.exe benchmarks\bench_pipeline.py --face passport_photos\your_photo.jpg
```

Measured on the development machine (Ryzen 7 7735U, CPU only, 640x480) with a
120-frame clip and a close-up probe:

| Scenario | Analysis/s | CPU (% of one core) | RSS |
|---|---:|---:|---:|
| Monitoring, no face in view | 15.0 | 24% | 587 MB |
| Verification, no face in view | 15.0 | 58% | 614 MB |
| Monitoring, face present | 15.0 | 25% | 576 MB |
| Verification, face present | 14.7 | 60% | 604 MB |

Verification checks averaged 488-620 ms. The analysis rate is capped by
`IPF_ANALYSIS_FPS`; set it to `0` to measure the unconstrained model throughput.
