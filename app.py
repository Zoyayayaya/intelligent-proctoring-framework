from flask import Flask, Response, render_template, jsonify, request, redirect, url_for, flash
import threading
import atexit
import cv2
import time
import logging
import os
from werkzeug.utils import secure_filename
from flask import send_file
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO
import numpy as np
from eye_tracker import EyeTracker
from head_detector import HeadDetector
from faceverifier import FaceVerifier
from audio_detector import AudioDetector
from object_detector import ObjectDetector
from frame_capture import LatestFrameCapture
from config import config
from scoring import ScoringEngine
from avatar import AvatarController
from pymongo import MongoClient
from datetime import datetime
from bson.objectid import ObjectId
import re

# Configure logging. INFO by default: the previous DEBUG configuration wrote
# metrics and per-frame chatter to both the file and the console continuously.
log_level = getattr(logging, config.LOG_LEVEL, logging.INFO)
logging.basicConfig(
    level=log_level,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("eye_tracker")

# Single capture thread shared by every consumer. It keeps only the newest
# frame, so slow inference drops stale frames instead of building a backlog.
frame_source = LatestFrameCapture(
    index=config.CAMERA_INDEX,
    width=config.FRAME_WIDTH,
    height=config.FRAME_HEIGHT,
    buffersize=config.CAMERA_BUFFERSIZE,
    logger=logger,
)

# Initialize core components
try:
    audio_detector = AudioDetector()
except Exception as e:  # audio hardware / PortAudio may be unavailable
    audio_detector = None
    logger.error("Audio detector could not be initialized: %s", e)

eye_tracker = None
head_detector = None
face_verifier = None

app = Flask(__name__)
object_detector = None
app.secret_key = config.SECRET_KEY

# Configure upload folder for passport photos
UPLOAD_FOLDER = 'passport_photos'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Max 16MB upload
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}

# MongoDB configuration
MONGODB_URI = config.MONGODB_URI
DB_NAME = "face_verification"

# Initialize MongoDB client
try:
    mongo_client = MongoClient(MONGODB_URI)
    db = mongo_client[DB_NAME]
    logger.info("MongoDB connection established successfully")
except Exception as e:
    logger.error(f"MongoDB connection error: {str(e)}")
    raise

# Initialize components after the camera is available
if frame_source.start():
    eye_tracker = EyeTracker(process_every_n_frames=config.EYE_PROCESS_EVERY_N_FRAMES)
    # Share one FaceMesh graph: the analysis loop runs it once per tick and
    # passes the landmarks to both the eye and head detectors.
    head_detector = HeadDetector(face_mesh=eye_tracker.face_mesh)
    face_verifier = FaceVerifier(
        db_uri=MONGODB_URI,
        db_name=DB_NAME,
        photos_dir=UPLOAD_FOLDER,
        detection_upsample=config.FACE_DETECT_UPSAMPLE,
        detection_scale=config.FACE_DETECT_SCALE,
        live_encoding_samples=config.FACE_LIVE_SAMPLES,
        registration_encoding_samples=config.FACE_REGISTRATION_SAMPLES,
    )
    object_detector = ObjectDetector(
        video_source=None,
        confidence_threshold=config.OBJECT_CONFIDENCE,
        input_size=config.OBJECT_INPUT_SIZE,
        draw_annotations=config.OBJECT_DRAW_ANNOTATIONS,
    )
    # Cadence is controlled by the analysis loop in seconds.
    object_detector.process_every_n_frames = 1
    atexit.register(frame_source.stop)
else:
    logger.error("Camera not available, components could not be initialized")

def _default_session_state():
    """Initial/reset state for one proctoring session."""
    return {
        'user_id': None,
        'verification_status': None,
        'verification_confidence': 0.0,
        'session_id': None,
        'is_verified': False,
        'last_verification_time': None,
        'verification_checks': 0,
        'verification_mode': False,
        'verification_start_time': None,
        'verification_timeout': 20,
        'verification_complete': False,
        'max_confidence': 0.0,
        'audio_monitoring_active': False,
        'headphones_detected': False,
        'headphones_with_mic': False,
        'audio_words_detected': 0,
        'audio_sentences_detected': 0,
        'object_detection_active': config.OBJECT_DETECTION_ACTIVE,
        'objects_detected': 0,
        'last_object_detection': None,
        'most_recent_object': None,
        'risk': None,
        'avatar': None,
        'face_count': 1,
    }


# Global session state
current_session = _default_session_state()
session_active = threading.Event()
if frame_source.is_opened:
    session_active.set()
_audio_wakeup = threading.Event()

# Current frame storage (published by the analysis thread, read by MJPEG
# generators). ``frame_version`` lets streams skip re-encoding duplicates.
current_frame = None
frame_version = 0
frame_lock = threading.Lock()
stream_encode_lock = threading.Lock()
_stream_cache = {'version': -1, 'jpeg': None}

# Lightweight runtime metrics (read by /perf_metrics).
perf = {
    'capture_fps': 0.0,
    'analysis_fps': 0.0,
    'processed_frames': 0,
    'dropped_frames': 0,
    'last_frame_latency_ms': 0.0,
    'stage_ema_ms': {'face_mesh': 0.0, 'eye': 0.0, 'head': 0.0, 'object': 0.0, 'verify': 0.0},
    'object_runs': 0,
    'verification_runs': 0,
}
perf_lock = threading.Lock()

_services_lock = threading.Lock()
_services_started = False
_end_session_lock = threading.Lock()
scoring_lock = threading.Lock()
scoring_engine = ScoringEngine()
avatar_controller = AvatarController()


def reset_session_state():
    """Reset all per-student state while keeping the same dict object."""
    current_session.update(_default_session_state())
    # If audio is already running (first launch), keep the UI in sync instead
    # of briefly showing "inactive" until the next metrics poll.
    current_session['audio_monitoring_active'] = bool(
        audio_detector is not None and getattr(audio_detector, 'is_recording', False)
    )


def reset_detection_state():
    """Clear tracker/history state so a new session starts from zero."""
    if eye_tracker is not None:
        eye_tracker.start_calibration()
    if head_detector is not None:
        head_detector.start_calibration()
    if face_verifier is not None:
        face_verifier.reset_verification_session(None)
    if object_detector is not None:
        object_detector.reset_session()
    if audio_detector is not None:
        audio_detector.reset_session()


def start_proctoring_session(reset_tracking=False):
    """Open hardware and make sure the capture/analysis threads are running."""
    was_active = session_active.is_set() and frame_source.is_opened

    if not frame_source.start():
        session_active.clear()
        logger.error("Unable to start the camera for a proctoring session")
        return False

    # Start the consumer threads before enabling analysis. They wait on
    # session_active, so this is safe on both first launch and re-registration.
    start_background_services()

    if reset_tracking or not was_active:
        reset_detection_state()

    session_active.set()
    _audio_wakeup.set()
    logger.info("Proctoring session started (camera active)")
    return True


def end_proctoring_session():
    """Stop analysis, release camera/microphone, and reset the active session."""
    global current_frame, frame_version

    # Serialise concurrent end requests (e.g. double-click, tab termination)
    # so audio/camera hardware is never torn down twice.
    with _end_session_lock:
        session_active.clear()
        _audio_wakeup.set()  # wake the auto-audio loop so it observes the stop

        if audio_detector is not None:
            try:
                audio_detector.stop_audio_monitoring()
                audio_detector.reset_session()
            except Exception as e:
                logger.error("Error stopping audio monitoring: %s", e)

        if eye_tracker is not None:
            try:
                eye_tracker.stop_video_capture()
            except Exception as e:
                logger.error("Error releasing eye-tracker camera: %s", e)

        frame_source.stop()

        with frame_lock:
            current_frame = None
            frame_version += 1
        with stream_encode_lock:
            _stream_cache['version'] = -1
            _stream_cache['jpeg'] = None

        reset_session_state()
        current_session['audio_monitoring_active'] = False
        scoring_engine.stop_session()
        current_session['avatar'] = avatar_controller.reset()
        logger.info("Proctoring session ended; camera and microphone released")


def _ema(previous, value, alpha=0.2):
    return value if previous == 0.0 else (previous * (1.0 - alpha) + value * alpha)


def _record_stage(name, elapsed_ms):
    ema = perf['stage_ema_ms']
    ema[name] = _ema(ema[name], elapsed_ms)


def _risk_snapshot():
    """Collect current detector state for the scoring engine."""
    gaze_code = eye_tracker.get_current_gaze_code() if eye_tracker else 'no_face'
    head_code = (head_detector.head_tracking_stats.get('head_direction')
                 if head_detector else 'no_face')
    phone_visible = False
    phone_confidence = None
    if object_detector is not None and current_session['object_detection_active']:
        for detection in object_detector.get_current_detections():
            if detection.get('object') == 'cell phone':
                phone_visible = True
                phone_confidence = max(
                    phone_confidence or 0.0,
                    float(detection.get('confidence', 0.0)),
                )
    return {
        'verification_status': current_session['verification_status'],
        'verification_complete': current_session['verification_complete'],
        'verification_confidence': current_session['verification_confidence'],
        'verification_elapsed': (
            time.time() - current_session['verification_start_time']
            if current_session['verification_start_time'] else 0.0
        ),
        'face_count': current_session['face_count'],
        'no_face': gaze_code == 'no_face' or head_code == 'no_face',
        'gaze_away': gaze_code in (
            'looking_up', 'looking_down', 'looking_left', 'looking_right'),
        'head_away': head_code in (
            'looking_up', 'looking_down', 'looking_left', 'looking_right',
            'head_tilted_left', 'head_tilted_right'),
        'phone_visible': phone_visible,
        'phone_confidence': phone_confidence,
    }


def _monitoring_snapshot(risk_snapshot=None):
    snapshot = risk_snapshot or _risk_snapshot()
    return {
        'camera': frame_source.is_opened,
        'face_visible': not snapshot.get('no_face', False),
    }

def allowed_file(filename):
    """Check if the file has an allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def _scene_signature(frame, width=160, height=120):
    """Cheap grayscale thumbnail used by the optional object motion gate."""
    small = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)


def eye_movement_detection_thread():
    """Analysis loop: one capture, one FaceMesh run, time-gated heavy models."""
    global current_frame, frame_version, last_status

    if eye_tracker is None or head_detector is None:
        logger.error("Cannot start detection thread - trackers not initialized")
        return

    logger.info("Starting detection thread (analysis target %.1f fps)", config.ANALYSIS_FPS)

    analysis_period = (1.0 / config.ANALYSIS_FPS) if config.ANALYSIS_FPS > 0 else 0.0
    last_frame_id = -1
    last_status = None
    last_gaze_code = None
    pending_gaze_code = None
    pending_gaze_since = 0.0
    last_metrics_log = time.time()
    last_score_update = 0.0
    fps_window_start = time.time()
    fps_window_count = 0

    while True:
        if not session_active.is_set():
            session_active.wait(timeout=0.5)
            continue
        try:
            raw_frame, frame_id, captured_at = frame_source.latest()
            if raw_frame is None or frame_id == last_frame_id:
                time.sleep(0.002)
                continue

            if last_frame_id >= 0:
                dropped = max(0, frame_id - last_frame_id - 1)
                with perf_lock:
                    perf['dropped_frames'] += dropped

            last_frame_id = frame_id
            tick_start = time.perf_counter()
            frame = cv2.flip(raw_frame, 1)  # Mirror once for display and models
            now = time.time()

            # -- eye + head share a single FaceMesh pass ----------------------
            stage = time.perf_counter()
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_results = eye_tracker.detect_face(rgb)
            landmarks = face_results.multi_face_landmarks
            mesh_ms = (time.perf_counter() - stage) * 1000

            stage = time.perf_counter()
            eye_tracker.process_frame(frame, face_landmarks=landmarks)
            eye_ms = (time.perf_counter() - stage) * 1000

            stage = time.perf_counter()
            head_detector.process_frame(frame, face_landmarks=landmarks)
            head_ms = (time.perf_counter() - stage) * 1000

            # -- behavioural risk score (once per second) --------------------
            if (now - last_score_update) >= 1.0 and current_session['user_id'] is not None:
                risk_snapshot = _risk_snapshot()
                with scoring_lock:
                    risk = scoring_engine.update(risk_snapshot, now)
                    avatar = avatar_controller.update(
                        risk, _monitoring_snapshot(risk_snapshot), now=now)
                current_session['risk'] = risk
                current_session['avatar'] = avatar
                last_score_update = now

            # If End Session was pressed while this tick was in flight, do not
            # publish a stale frame or update per-session metrics.
            if not session_active.is_set():
                continue

            # -- metrics -----------------------------------------------------
            _record_stage('face_mesh', mesh_ms)
            _record_stage('eye', eye_ms)
            _record_stage('head', head_ms)

            fps_window_count += 1
            if now - fps_window_start >= 2.0:
                with perf_lock:
                    perf['capture_fps'] = frame_source.fps
                    perf['analysis_fps'] = fps_window_count / (now - fps_window_start)
                    perf['processed_frames'] += fps_window_count
                    perf['last_frame_latency_ms'] = max(0.0, (time.time() - captured_at) * 1000)
                fps_window_start = now
                fps_window_count = 0

            current_status = eye_tracker.get_current_gaze_status()
            current_code = eye_tracker.get_current_gaze_code()
            if current_code != last_gaze_code:
                if current_code != pending_gaze_code:
                    pending_gaze_code = current_code
                    pending_gaze_since = now
                elif now - pending_gaze_since >= config.GAZE_LOG_DEBOUNCE:
                    last_gaze_code = current_code
                    last_status = current_status
                    logger.info(f"Gaze change: {current_status}")
            else:
                pending_gaze_code = None

            if now - last_metrics_log >= config.METRICS_LOG_INTERVAL:
                logger.info("Reading metrics: %s", eye_tracker.get_reading_metrics())
                logger.info("Head tracking metrics: %s", head_detector.get_head_tracking_metrics())
                logger.info("Perf: %s", perf)
                last_metrics_log = now

            # Rate-limit analysis (capture keeps running independently).
            if analysis_period:
                elapsed = time.perf_counter() - tick_start
                if elapsed < analysis_period:
                    time.sleep(analysis_period - elapsed)

        except Exception as e:
            logger.error(f"Error in detection thread: {e}")
            time.sleep(0.5)

        
def auto_audio_monitoring_thread():
    """Keep audio monitoring alive only while a proctoring session is active."""
    if audio_detector is None:
        return
    _audio_wakeup.wait(timeout=2)  # Let the camera/model stack finish starting
    _audio_wakeup.clear()
    retry_delay = 10.0
    while True:
        if not session_active.is_set():
            current_session['audio_monitoring_active'] = False
            _audio_wakeup.wait(timeout=1.0)
            _audio_wakeup.clear()
            continue

        if not current_session['audio_monitoring_active']:
            success = audio_detector.start_audio_monitoring()

            # End Session can land while the microphone is being opened. If so,
            # close it again instead of leaving hardware active after the end.
            if not session_active.is_set():
                audio_detector.stop_audio_monitoring()
                current_session['audio_monitoring_active'] = False
                retry_delay = 10.0
            else:
                current_session['audio_monitoring_active'] = success
                if success:
                    logger.info("Audio monitoring started successfully")
                    retry_delay = 10.0
                else:
                    logger.warning("Audio monitoring unavailable; retrying in %.0fs", retry_delay)
                    retry_delay = min(retry_delay * 1.5, 60.0)
        else:
            retry_delay = 10.0

        # Wake immediately when a new session starts instead of waiting out
        # the retry interval.
        _audio_wakeup.wait(timeout=retry_delay)
        _audio_wakeup.clear()


def face_verification_thread():
    """Run face verification and face counting off the video analysis thread.

    A verification check costs roughly 0.5 s on this CPU.  Keeping it inside
    the analysis loop made the MJPEG feed freeze once per second; this worker
    lets frames continue to publish while the encoder runs.
    """
    if face_verifier is None:
        return

    last_check = 0.0
    last_face_count = 0.0
    while True:
        if not session_active.is_set():
            session_active.wait(timeout=0.5)
            continue
        if current_session['user_id'] is None:
            time.sleep(0.1)
            continue

        raw_frame, _frame_id, _captured_at = frame_source.latest()
        if raw_frame is None:
            time.sleep(0.05)
            continue
        frame = cv2.flip(raw_frame, 1)
        now = time.time()

        # Multiple-face signal at a low cadence; downscaled to keep it cheap.
        if now - last_face_count >= 5.0:
            last_face_count = now
            try:
                count = face_verifier.count_faces(frame, scale=0.5)
                if count is not None:
                    current_session['face_count'] = count
            except Exception as e:
                logger.error("Face count failed: %s", e)

        in_verification = (current_session['verification_mode']
                           and not current_session['verification_complete'])
        monitoring = (config.FACE_MONITORING_ENABLED
                      and not in_verification
                      and current_session['is_verified'])

        if (in_verification or monitoring) and (now - last_check) >= config.FACE_VERIFY_INTERVAL:
            stage = time.perf_counter()
            try:
                is_match, result, confidence = face_verifier.verify_face(
                    frame, current_session['user_id'])
                elapsed_ms = (time.perf_counter() - stage) * 1000

                # End Session may have landed while the encoder was running.
                if not session_active.is_set() or current_session['user_id'] is None:
                    last_check = time.time()
                    continue

                with perf_lock:
                    perf['verification_runs'] += 1
                    _record_stage('verify', elapsed_ms)

                current_session['verification_checks'] += 1
                current_session['verification_status'] = "Verified" if is_match else "Failed"
                current_session['verification_confidence'] = confidence
                current_session['last_verification_time'] = time.time()

                if confidence > current_session['max_confidence']:
                    current_session['max_confidence'] = confidence

                if is_match:
                    current_session['is_verified'] = True
                    current_session['verification_complete'] = True
                    logger.info(
                        "User %s verified after consecutive face matches (confidence %.1f%%)",
                        current_session['user_id'], confidence)
                elif monitoring and current_session['is_verified'] and confidence < 60:
                    current_session['is_verified'] = False
                    logger.warning(
                        "User %s verification lost - confidence dropped to %.1f%%",
                        current_session['user_id'], confidence)

                if (in_verification
                        and current_session['verification_start_time'] is not None
                        and now - current_session['verification_start_time']
                        >= current_session['verification_timeout']):
                    current_session['verification_complete'] = True
                    if current_session['max_confidence'] >= 70:
                        current_session['is_verified'] = True
                        current_session['verification_status'] = "Verified"
                        current_session['verification_confidence'] = current_session['max_confidence']
                        logger.info(
                            "User %s verified at timeout (max confidence %.1f%%)",
                            current_session['user_id'], current_session['max_confidence'])
                    else:
                        current_session['is_verified'] = False
                        logger.warning(
                            "Verification failed for user %s - timeout at max confidence %.1f%%",
                            current_session['user_id'], current_session['max_confidence'])
            except Exception as e:
                logger.error("Face verification worker failed: %s", e)
            finally:
                last_check = time.time()

        time.sleep(0.05)


def stream_publisher_thread():
    """Publish the newest camera frame to the MJPEG clients independently."""
    global current_frame, frame_version
    last_frame_id = -1
    interval = (1.0 / config.STREAM_FPS) if config.STREAM_FPS > 0 else 0.0
    next_allowed = 0.0

    while True:
        if not session_active.is_set():
            session_active.wait(timeout=0.5)
            continue
        raw_frame, frame_id, _captured_at = frame_source.latest()
        if raw_frame is None or frame_id == last_frame_id:
            time.sleep(0.005)
            continue

        now = time.perf_counter()
        if now < next_allowed:
            time.sleep(min(next_allowed - now, 0.02))
            continue

        frame = cv2.flip(raw_frame, 1)
        with frame_lock:
            current_frame = frame
            frame_version += 1
        last_frame_id = frame_id
        next_allowed = time.perf_counter() + interval


def object_detection_thread():
    """Run YOLO off the MJPEG analysis thread.

    YOLO costs ~100-170 ms per inference.  Keeping it in the analysis loop
    caused a visible freeze on every run; this worker lets the camera stream
    keep publishing while the phone detector runs.
    """
    if object_detector is None:
        return

    last_object_time = 0.0
    prev_gray = None
    motion_peak = 0.0
    while True:
        if not session_active.is_set():
            session_active.wait(timeout=0.5)
            continue
        if (current_session['user_id'] is None
                or not current_session['object_detection_active']):
            time.sleep(0.2)
            continue

        raw_frame, _frame_id, _captured_at = frame_source.latest()
        if raw_frame is None:
            time.sleep(0.05)
            continue

        frame = cv2.flip(raw_frame, 1)
        now = time.time()
        due = (now - last_object_time) >= config.OBJECT_INTERVAL

        if due and config.OBJECT_MOTION_GATE:
            gray = _scene_signature(frame)
            if prev_gray is not None:
                motion_peak = max(
                    motion_peak, float(cv2.absdiff(gray, prev_gray).mean()))
            prev_gray = gray
            if (motion_peak < config.OBJECT_MOTION_THRESHOLD
                    and (now - last_object_time) < config.OBJECT_MOTION_HEARTBEAT):
                due = False

        if not due:
            time.sleep(0.05)
            continue

        last_object_time = now
        motion_peak = 0.0
        stage = time.perf_counter()
        try:
            object_detector.process_frame(frame)
            elapsed_ms = (time.perf_counter() - stage) * 1000
            with perf_lock:
                perf['object_runs'] += 1
                _record_stage('object', elapsed_ms)

            metrics = object_detector.get_detection_metrics()
            current_session['objects_detected'] = metrics['total_objects_detected']
            if metrics['time_since_last_detection'] is not None:
                current_session['last_object_detection'] = (
                    time.time() - metrics['time_since_last_detection'])
            if metrics.get('recent_detections'):
                current_session['most_recent_object'] = metrics['recent_detections'][-1]['object']
        except Exception as e:
            logger.error("Object detection worker failed: %s", e)

        time.sleep(0.02)


def start_background_services():
    """Start capture consumers once (idempotent, safe for WSGI warm-up)."""
    global _services_started
    with _services_lock:
        if _services_started:
            return
        _services_started = True

    if config.AUDIO_AUTOSTART and audio_detector is not None:
        threading.Thread(target=auto_audio_monitoring_thread, name="audio-monitor", daemon=True).start()

    threading.Thread(target=face_verification_thread, name="face-verify", daemon=True).start()
    threading.Thread(target=object_detection_thread, name="object-detect", daemon=True).start()
    threading.Thread(target=stream_publisher_thread, name="mjpeg-publisher", daemon=True).start()
    threading.Thread(target=eye_movement_detection_thread, name="analysis", daemon=True).start()


@app.before_request
def _ensure_background_services():
    if not _services_started:
        start_background_services()

@app.route('/start_verification/<user_id>')
def start_verification(user_id):
    """Route to start a dedicated verification process for a user"""
    if not start_proctoring_session():
        reset_session_state()
        flash('The camera is unavailable. Please check it and try again.')
        return redirect(url_for('register_page'))

    # Reset the verification session
    current_session['user_id'] = user_id
    current_session['verification_mode'] = True
    current_session['verification_start_time'] = time.time()
    current_session['verification_complete'] = False
    current_session['is_verified'] = False
    current_session['verification_confidence'] = 0.0
    current_session['max_confidence'] = 0.0
    current_session['verification_checks'] = 0
    current_session['risk'] = scoring_engine.start_session(session_id=user_id, user_id=user_id)
    current_session['avatar'] = avatar_controller.reset(now=time.time())

    flash(f'Started verification for User {user_id}')
    return redirect(url_for('index'))

def generate():
    """MJPEG generator that encodes each new frame at most once.

    The original generator copied and JPEG-encoded the same frame every 30 ms
    (~33 fps) even though analysis only published ~15 fps, and every connected
    client repeated that work independently.
    """
    last_version = -1
    min_interval = (1.0 / config.STREAM_FPS) if config.STREAM_FPS > 0 else 0.0
    next_allowed = 0.0

    while True:
        if not session_active.is_set():
            return
        with frame_lock:
            frame_to_send = current_frame
            version = frame_version

        if frame_to_send is None:
            time.sleep(0.03)
            continue

        if version == last_version:
            time.sleep(0.005)
            continue

        now = time.perf_counter()
        if now < next_allowed:
            time.sleep(min(next_allowed - now, 0.02))
            continue

        with stream_encode_lock:
            if _stream_cache['version'] != version:
                image = frame_to_send
                if config.STREAM_WIDTH and image.shape[1] > config.STREAM_WIDTH:
                    scale = config.STREAM_WIDTH / image.shape[1]
                    image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                flag, encoded_image = cv2.imencode(
                    ".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), int(config.JPEG_QUALITY)])
                if not flag:
                    continue
                _stream_cache['version'] = version
                _stream_cache['jpeg'] = encoded_image.tobytes()
            payload = _stream_cache['jpeg']

        last_version = version
        next_allowed = time.perf_counter() + min_interval

        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + payload + b'\r\n')

@app.route('/')
def index():
    """Main page route - Now checks if user is registered"""
    # Check if there's a registered user in the session
    if current_session.get('user_id') is None:
        # No registered user, redirect to registration
        return redirect(url_for('register_page'))
        
    try:
        users = face_verifier.get_all_users() if face_verifier else []
        formatted_users = []
        for user in users:
            try:
                formatted_users.append({
                    'id': user['id'],
                    'name': user.get('name', 'Unknown'),
                    'registration_date': user.get('registration_date', 'Unknown'),
                    'last_verification': user.get('last_verification', 'Never')
                })
            except Exception as e:
                logger.error(f"Error formatting user data: {str(e)}")
                continue
                
        return render_template('index.html', users=formatted_users, current_user=current_session)
    except Exception as e:
        logger.error(f"Error in index route: {str(e)}")
        flash('An error occurred while loading the page')
        return render_template('index.html', users=[], current_user=current_session)

def _format_timestamp(value):
    """Format Mongo datetimes for the registration page's student list."""
    if not value:
        return None
    if hasattr(value, 'strftime'):
        try:
            return value.strftime('%Y-%m-%d %H:%M')
        except Exception:
            pass
    return str(value)


def _existing_students():
    """Return registered students for the registration page's picker."""
    students = []
    try:
        cursor = db.users.find(
            {},
            {"name": 1, "student_id": 1, "registration_date": 1, "last_verification": 1},
        ).sort("name", 1)
        for user in cursor:
            students.append({
                'id': str(user['_id']),
                'name': user.get('name', 'Unknown'),
                'student_id': user.get('student_id'),
                'registration_date': _format_timestamp(user.get('registration_date')),
                'last_verification': _format_timestamp(user.get('last_verification')),
            })
    except Exception as e:
        logger.error("Error loading existing students: %s", e)
    return students


@app.route('/register', methods=['GET'])
def register_page():
    """Show the registration page."""
    # If user is already registered and verified, redirect to index
    if current_session.get('user_id') is not None and current_session.get('is_verified', False):
        return redirect(url_for('index'))
    return render_template('register.html', users=_existing_students())

@app.route('/register', methods=['POST'])
def register():
    """Handle registration form submission"""
    try:
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        student_id = request.form.get('student_id')
        photo = request.files.get('photo')
        
        if not all([name, email, phone, student_id, photo]):
            flash('All fields are required')
            return redirect(url_for('register_page'))
            
        # Validate student ID (numbers only)
        if not student_id.isdigit():
            flash('Student ID must contain only numbers')
            return redirect(url_for('register_page'))
            
        # Check if student ID already exists
        existing_user = db.users.find_one({"student_id": student_id})
        if existing_user:
            flash('This Student ID is already registered')
            return redirect(url_for('register_page'))
            
        # Process and save photo
        if photo and allowed_file(photo.filename):
            # Create a secure filename with student ID
            filename = f"student_{student_id}_{secure_filename(photo.filename)}"
            photo_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            photo.save(photo_path)
            
            # Register user with face verifier
            user_id = face_verifier.register_user(name, email, phone, photo_path)
            
            if user_id:
                # Update user document with student ID
                db.users.update_one(
                    {"_id": ObjectId(user_id)},
                    {"$set": {"student_id": student_id}}
                )

                # Finish any previous session before opening a fresh one.
                if current_session.get('user_id') is not None:
                    end_proctoring_session()
                else:
                    reset_session_state()

                # Set the current session
                current_session['user_id'] = user_id
                current_session['verification_status'] = None
                current_session['verification_confidence'] = 0.0
                current_session['is_verified'] = False
                current_session['verification_mode'] = True
                current_session['verification_start_time'] = time.time()
                current_session['verification_complete'] = False
                current_session['max_confidence'] = 0.0

                if not start_proctoring_session(reset_tracking=True):
                    # Do not leave a half-registered user behind when the
                    # camera cannot be opened for the new session.
                    face_verifier.delete_user(user_id)
                    reset_session_state()
                    flash('Registration succeeded, but the camera could not be started. Please try again.')
                    return redirect(url_for('register_page'))

                flash('Registration successful! Please complete face verification.')
                # Start verification process
                return redirect(url_for('start_verification', user_id=user_id))
            else:
                # Clean up photo if registration failed
                if os.path.exists(photo_path):
                    os.remove(photo_path)
                flash('Failed to register user. Please try again.')
                return redirect(url_for('register_page'))
        else:
            flash('Invalid photo format. Please use PNG, JPG or JPEG')
            return redirect(url_for('register_page'))
            
    except Exception as e:
        logger.error(f"Error during registration: {str(e)}")
        flash('An error occurred during registration')
        return redirect(url_for('register_page'))

@app.route('/select_user/<user_id>')
def select_user(user_id):
    """Route to select a user for verification"""
    if not start_proctoring_session():
        flash('The camera is unavailable. Please check it and try again.')
        return redirect(url_for('register_page'))

    # Reset the session so a new student starts with clean metrics.
    reset_session_state()
    current_session['user_id'] = user_id
    current_session['verification_status'] = None
    current_session['verification_confidence'] = 0.0
    current_session['session_id'] = None
    current_session['is_verified'] = False
    current_session['last_verification_time'] = None
    current_session['verification_checks'] = 0
    current_session['risk'] = scoring_engine.start_session(session_id=user_id, user_id=user_id)
    current_session['avatar'] = avatar_controller.reset(now=time.time())

    flash(f'User {user_id} selected for verification')
    return redirect(url_for('index'))

@app.route('/end_session', methods=['POST'])
def end_session():
    """End the active proctoring session and release all hardware."""
    end_proctoring_session()
    flash('Session ended. The camera and microphone have been released.')
    return redirect(url_for('register_page'))


@app.route('/tab_switch', methods=['POST'])
def tab_switch():
    """Record one browser tab-switch event in the risk engine."""
    if not session_active.is_set():
        return jsonify({"ok": False, "risk": scoring_engine.snapshot()}), 409
    with scoring_lock:
        risk = scoring_engine.on_tab_switch()
    current_session['risk'] = risk
    return jsonify({"ok": True, "risk": risk})

@app.route('/video_feed')
def video_feed():
    """Route for video feed"""
    return Response(generate(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/calibrate')
def calibrate():
    """Route to trigger calibration"""
    if eye_tracker is not None:
        eye_tracker.start_calibration()
    if head_detector is not None:
        head_detector.start_calibration()
    return "Calibration started", 200

@app.route('/status')
def get_status():
    """Route to get current gaze, head, and audio status as JSON"""
    try:
        # Initialize with default values
        gaze_status = "No data"
        head_status = "No data"

        eye_metrics = {
            "blink_rate": 0.0,
            "gaze_confidence": 0.0,
            "gaze_direction": "unknown",
            "last_blink_time": None
        }

        head_metrics = {
            "head_direction": "unknown",
            "head_movement_count": 0,
            "straight_time_percentage": 0.0,
            "movement_intensity": 0.0,
            "last_movement_time": None
        }

        audio_metrics = {
            "audio_monitoring_active": False,
            "headphones_detected": False,
            "headphones_with_mic": False,
            "total_words_detected": 0,
            "total_sentences": 0,
            "last_spoken_text": "",
            "last_detection_time": None,
            "most_common_words": [],
            "background_noise_level": 0
        }

        # Eye tracking data
        if eye_tracker is not None:
            try:
                gaze_status = eye_tracker.get_current_gaze_status()
                eye_metrics = eye_tracker.get_reading_metrics() or eye_metrics
                
                # Extract blink rate and other metrics
                eye_metrics["blink_rate"] = eye_tracker.blink_rate
                eye_metrics["last_blink_time"] = eye_tracker.last_blink_time
                
                # Extract confidence from gaze status if available
                confidence_match = re.search(r'\((\d+)%', gaze_status)
                if confidence_match:
                    eye_metrics["gaze_confidence"] = float(confidence_match.group(1))
                else:
                    # get_reading_metrics() may not include this key (e.g. while
                    # no face is visible); keep the response schema stable.
                    eye_metrics.setdefault("gaze_confidence", 0.0)
                
            except Exception as e:
                logger.error(f"Error getting eye tracking metrics: {e}")

        # Head tracking data
        if head_detector is not None:
            try:
                head_status = head_detector.get_current_head_status()
                head_metrics = head_detector.get_head_tracking_metrics() or head_metrics
                
                # Calculate movement intensity
                if head_metrics["head_direction"] != "head_straight":
                    head_metrics["movement_intensity"] = min(100, (1 - head_metrics["straight_time_percentage"] / 100) * 200)
                else:
                    head_metrics["movement_intensity"] = 0.0
                    
            except Exception as e:
                logger.error(f"Error getting head tracking metrics: {e}")

        # Audio monitoring data
        if audio_detector is not None:
            try:
                audio_metrics = audio_detector.get_audio_metrics() or audio_metrics
            except Exception as e:
                logger.error(f"Error getting audio metrics: {e}")

        # Determine status class based on gaze status
        status_class = "no-face"
        if "Looking at Screen" in gaze_status:
            status_class = "on-screen"
        elif "Blinking" in gaze_status:
            status_class = "blink"
        elif any(direction in gaze_status for direction in ["Looking Up", "Looking Down", "Looking Left", "Looking Right"]):
            status_class = "off-screen"

        # Face verification metrics
        verification_time_remaining = 0
        if current_session['verification_mode'] and not current_session['verification_complete'] and current_session['verification_start_time']:
            elapsed_time = time.time() - current_session['verification_start_time']
            verification_time_remaining = max(0, current_session['verification_timeout'] - elapsed_time)

        verification_info = {
            "is_verified": current_session['is_verified'],
            "user_id": current_session['user_id'],
            "verification_status": current_session['verification_status'],
            "verification_confidence": current_session['verification_confidence'],
            "max_confidence": current_session['max_confidence'],
            "last_verification_time": current_session['last_verification_time'],
            "verification_checks": current_session['verification_checks'],
            "verification_mode": current_session['verification_mode'],
            "verification_complete": current_session['verification_complete'],
            "verification_time_remaining": verification_time_remaining
        }

        # Audio status
        audio_status = {
            "audio_monitoring_active": audio_metrics.get("audio_monitoring_active", False),
            "headphones_detected": audio_metrics.get("headphones_detected", False),
            "headphones_with_mic": audio_metrics.get("headphones_with_mic", False),
            "total_words_detected": audio_metrics.get("total_words_detected", 0),
            "total_sentences": audio_metrics.get("total_sentences", 0),
            "last_spoken_text": audio_metrics.get("last_spoken_text", ""),
            "last_detection_time": audio_metrics.get("last_detection_time"),
            "most_common_words": audio_metrics.get("most_common_words", []),
            "background_noise_level": audio_metrics.get("background_noise_level", 0)
        }

        # Object detection metrics
        object_info = {
            "object_detection_active": current_session['object_detection_active'],
            "objects_detected": current_session['objects_detected'],
            "last_object_detection": current_session['last_object_detection'],
            "recent_objects": [],
            "most_common_objects": []
        }

        if object_detector is not None:
            metrics = object_detector.get_detection_metrics()
            object_info["recent_objects"] = metrics.get("recent_detections", [])
            object_info["most_common_objects"] = metrics.get("most_common_objects", [])

        risk = current_session.get('risk')
        avatar = current_session.get('avatar')
        if (session_active.is_set()
                and current_session['user_id'] is not None
                and (not risk or time.time() - risk.get('updated_at', 0) >= 2.0)):
            risk_snapshot = _risk_snapshot()
            now_ts = time.time()
            with scoring_lock:
                risk = scoring_engine.update(risk_snapshot, now_ts)
                avatar = avatar_controller.update(
                    risk, _monitoring_snapshot(risk_snapshot), now=now_ts)
            current_session['risk'] = risk
            current_session['avatar'] = avatar
        elif risk and avatar is None:
            now_ts = time.time()
            with scoring_lock:
                avatar = avatar_controller.update(
                    risk, _monitoring_snapshot(), now=now_ts)
            current_session['avatar'] = avatar

        return jsonify({
            "gaze_status": gaze_status,
            "head_status": head_status,
            "status_class": status_class,
            "blink_rate": eye_metrics["blink_rate"],
            "gaze_confidence": eye_metrics["gaze_confidence"],
            "last_blink_time": eye_metrics["last_blink_time"],
            "head_direction": head_metrics["head_direction"],
            "head_movement_count": head_metrics["head_movement_count"],
            "straight_time_percentage": head_metrics["straight_time_percentage"],
            "movement_intensity": head_metrics["movement_intensity"],
            "last_movement_time": head_metrics["last_movement_time"],
            "verification": verification_info,
            "audio": audio_status,
            "object_detection": object_info,
            "risk": risk or scoring_engine.snapshot(),
            "avatar": avatar or avatar_controller.snapshot(),
        })

    except Exception as e:
        logger.error(f"Error in status API: {str(e)}")
        return jsonify({
            "error": f"Internal server error: {str(e)}",
            "status": "error"
        }), 500


@app.route('/reading_metrics')
def get_reading_metrics():
    """Route to get reading metrics as JSON"""
    if eye_tracker is None:
        return jsonify({"error": "Eye tracker not available"}), 404
    return jsonify(eye_tracker.get_reading_metrics() or {})

@app.route('/head_metrics')
def get_head_metrics():
    """Route to get head tracking metrics as JSON"""
    if head_detector is None:
        return jsonify({"error": "Head detector not available"}), 404
    return jsonify(head_detector.get_head_tracking_metrics() or {})

@app.route('/verification_metrics')
def get_verification_metrics():
    """Route to get face verification metrics as JSON"""
    if face_verifier is None:
        return jsonify({"error": "Face verifier not available"}), 404
    return jsonify(face_verifier.get_verification_metrics() or {})

@app.route('/delete_user/<user_id>')
def delete_user(user_id):
    """Route to delete a user"""
    if face_verifier is None:
        flash('Face verification system is not available')
        return redirect(url_for('index'))

    was_current_user = current_session.get('user_id') == user_id
    success = face_verifier.delete_user(user_id)
    if success:
        if was_current_user:
            end_proctoring_session()
            flash(f'User {user_id} deleted and the proctoring session was ended')
            return redirect(url_for('register_page'))
        flash(f'User {user_id} deleted successfully')
    else:
        flash(f'Failed to delete user {user_id}')
    return redirect(url_for('index'))

@app.route('/check_headphones')
def check_headphones():
    """Route to check if headphones with mic are detected"""
    if audio_detector is None:
        return jsonify({"error": "Audio detector not available"}), 404
        
    result = audio_detector.detect_headphones()
    
    # Update session state
    current_session['headphones_detected'] = result['headphones_detected']
    current_session['headphones_with_mic'] = result['headphones_with_mic']
    
    return jsonify(result)

# Add a route to test the microphone
@app.route('/test_microphone')
def test_microphone():
    """Route to test if the microphone is working"""
    if audio_detector is None:
        return jsonify({"error": "Audio detector not available"}), 404
        
    result = audio_detector.test_microphone(duration=3)
    return jsonify(result)

# Add a route to start audio monitoring
@app.route('/start_audio_monitoring')
def start_audio_monitoring():
    """Route to start audio monitoring"""
    if audio_detector is None:
        flash('Audio detection system is not available')
        return redirect(url_for('index'))
        
    success = audio_detector.start_audio_monitoring()
    current_session['audio_monitoring_active'] = success
    
    if success:
        flash('Audio monitoring started')
    else:
        flash('Failed to start audio monitoring')
    
    return redirect(url_for('index'))

# Add a route to stop audio monitoring
@app.route('/stop_audio_monitoring')
def stop_audio_monitoring():
    """Route to stop audio monitoring"""
    if audio_detector is None:
        flash('Audio detection system is not available')
        return redirect(url_for('index'))
        
    success = audio_detector.stop_audio_monitoring()
    current_session['audio_monitoring_active'] = not success
    
    if success:
        flash('Audio monitoring stopped')
    else:
        flash('Failed to stop audio monitoring')
    
    return redirect(url_for('index'))

# Add a route to get audio metrics
@app.route('/audio_metrics')
def get_audio_metrics():
    """Route to get audio monitoring metrics"""
    if audio_detector is None:
        return jsonify({"error": "Audio detector not available"}), 404
        
    metrics = audio_detector.get_audio_metrics()
    
    # Update session state
    current_session['audio_words_detected'] = metrics['total_words_detected']
    current_session['audio_sentences_detected'] = metrics['total_sentences']
    current_session['audio_monitoring_active'] = metrics.get("audio_monitoring_active", False)  # Important!

    return jsonify(metrics)

# Add a route to get all spoken content
@app.route('/spoken_content')
def get_spoken_content():
    """Route to get all detected spoken content"""
    if audio_detector is None:
        return jsonify({"error": "Audio detector not available"}), 404
        
    content = audio_detector.get_all_spoken_content()
    return jsonify(content)

# Add a route to save all spoken content
@app.route('/save_spoken_content')
def save_spoken_content():
    """Route to save all detected spoken content to a file"""
    if audio_detector is None:
        flash('Audio detection system is not available')
        return redirect(url_for('index'))
        
    success = audio_detector.save_spoken_content_to_file()
    
    if success:
        flash('Spoken content saved to file')
    else:
        flash('Failed to save spoken content')
    
    return redirect(url_for('index'))

@app.route('/debug_audio_levels')
def debug_audio_levels():
    """Route to debug audio levels"""
    if audio_detector is None:
        flash('Audio detection system is not available')
        return redirect(url_for('index'))
        
    success = audio_detector.debug_audio_levels(duration=10)
    
    if success:
        flash('Audio level debugging completed - check logs')
    else:
        flash('Failed to run audio level debugging')
    
    return redirect(url_for('index'))


# Add a new route to get object detection metrics
@app.route('/object_metrics')
def get_object_metrics():
    """Route to get object detection metrics as JSON"""
    if object_detector is None:
        return jsonify({"error": "Object detector not available"}), 404
    return jsonify(object_detector.get_detection_metrics())

# Add a route to get all object detections
@app.route('/object_detections')
def get_object_detections():
    """Route to get all detected objects with timestamps"""
    if object_detector is None:
        return jsonify({"error": "Object detector not available"}), 404
    return jsonify(object_detector.get_all_detections())

# Add a route to save object detections to a file
@app.route('/save_object_detections')
def save_object_detections():
    """Route to save all detected objects to a CSV file"""
    if object_detector is None:
        flash('Object detection system is not available')
        return redirect(url_for('index'))
        
    success = object_detector.save_detections_to_file("object_detections.csv")
    
    if success:
        flash('Object detections saved to file')
    else:
        flash('Failed to save object detections')
    
    return redirect(url_for('index'))

# Add a route to toggle object detection
@app.route('/toggle_object_detection')
def toggle_object_detection():
    """Route to toggle object detection on/off"""
    current_session['object_detection_active'] = not current_session['object_detection_active']
    
    status = "enabled" if current_session['object_detection_active'] else "disabled"
    flash(f'Object detection {status}')
    
    return redirect(url_for('index'))

@app.route('/perf_metrics')
def get_perf_metrics():
    """Lightweight runtime counters for profiling without a debugger."""
    with perf_lock:
        snapshot = {k: (dict(v) if isinstance(v, dict) else v) for k, v in perf.items()}
    snapshot['capture_fps'] = frame_source.fps
    snapshot['components'] = {
        'camera': frame_source.is_opened,
        'eye_tracker': eye_tracker is not None,
        'head_detector': head_detector is not None,
        'face_verifier': face_verifier is not None,
        'object_detector': object_detector is not None and object_detector.net is not None,
        'audio_detector': audio_detector is not None,
    }
    return jsonify(snapshot)


@app.route('/generate_report')
def generate_report():
    duration = request.args.get('duration', default=10, type=int)
    
    # Collect system metrics
    eye_metrics = eye_tracker.get_reading_metrics() if eye_tracker else {}
    head_metrics = head_detector.get_head_tracking_metrics() if head_detector else {}
    audio_metrics = audio_detector.get_audio_metrics() if audio_detector else {}
    object_metrics = object_detector.get_detection_metrics() if object_detector else {}
    verification_info = {
        "user_id": current_session['user_id'],
        "verified": current_session['is_verified'],
        "confidence": current_session['verification_confidence'],
        "max_confidence": current_session['max_confidence'],
        "checks": current_session['verification_checks']
    }
    risk = scoring_engine.snapshot()
    risk_info = {
        "score": f"{risk['score']}/100 ({risk['category']})",
        "peak": f"{risk['peak_score']}/100",
        "identity_verified": risk['identity_ok'],
        "tab_switches": risk['tab_switch_count'],
        "top_contributions": ", ".join(
            f"{item['event']}={item['points']}" for item in risk['contributions']
        ) or "None",
    }

    # Create PDF
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    y = height - 50
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y, f"Cheating Detection Report - Last {duration} Minutes")
    y -= 30

    def draw_section(title, data):
        nonlocal y
        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y, title)
        y -= 20
        p.setFont("Helvetica", 10)
        for key, value in data.items():
            p.drawString(60, y, f"{key}: {value}")
            y -= 15
            if y < 50:
                p.showPage()
                y = height - 50

    draw_section("Cheating Risk", risk_info)
    draw_section("Face Verification Info", verification_info)
    draw_section("Eye Tracking Metrics", eye_metrics)
    draw_section("Head Tracking Metrics", head_metrics)
    draw_section("Audio Metrics", audio_metrics)
    draw_section("Object Detection Metrics", object_metrics)

    p.showPage()
    p.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="cheating_detection_report.pdf", mimetype='application/pdf')

if __name__ == '__main__':
    start_background_services()
    logger.info("Eye and head tracking system started")
    try:
        # Run the Flask app
        app.run(host='0.0.0.0', port=5001, debug=False)
    finally:
        frame_source.stop()