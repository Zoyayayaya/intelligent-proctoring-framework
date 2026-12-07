// script.js
let isTabLocked = true;
let lockDuration = 30; // seconds
let tabLockEndTime = Date.now() + lockDuration * 1000;
let tabSwitchCount = 0;
const maxTabWarnings = 3;
let mediaRecorder;
let recordedChunks = [];
let tabHiddenTime = null;
let isAlertShowing = false;
let isWarningOpen = false;

const { PHASES, SessionStateMachine, PollController } = window.ProctorSession;

// Single source of truth for the screen. Every phase change re-renders the
// controls; every /status response reconciles the phase first.
const sessionState = new SessionStateMachine();
const pendingActions = new Set();

function setDisabled(elementId, disabled) {
    const element = document.getElementById(elementId);
    if (element) {
        element.disabled = Boolean(disabled);
    }
}

function syncControls() {
    const live = sessionState.isLive();
    const audio = (sessionState.status && sessionState.status.audio) || {};
    const audioActive = Boolean(audio.audio_monitoring_active);
    const pending = (name) => pendingActions.has(name);

    document.body.dataset.sessionPhase = sessionState.phase;

    setDisabled('end-session-btn', !live);
    setDisabled('calibrate-btn', !live || pending('calibrate'));
    setDisabled('check-headphones-btn', !live || pending('headphones'));
    setDisabled('test-mic-btn', !live || pending('mic'));
    setDisabled('start-audio-btn', !live || audioActive || pending('audio'));
    setDisabled('stop-audio-btn', !live || !audioActive || pending('audio'));
    setDisabled('toggle-object-detection-btn', !live || pending('object-toggle'));
    setDisabled('save-object-detections-btn', !live || pending('save-objects'));

    const endSessionBtn = document.getElementById('end-session-btn');
    if (endSessionBtn) {
        endSessionBtn.textContent = sessionState.phase === PHASES.ENDING
            ? 'Ending session...'
            : 'End Session';
    }
}

function beginAction(name) {
    if (!sessionState.isLive() || pendingActions.has(name)) {
        return false;
    }
    pendingActions.add(name);
    syncControls();
    return true;
}

function endAction(name) {
    pendingActions.delete(name);
    syncControls();
}

sessionState.subscribe(syncControls);


// 🛑 Disable Right Click
document.addEventListener("contextmenu", (e) => e.preventDefault());

// 🛑 Block Dev Tools & Shortcut Keys
document.addEventListener("keydown", (e) => {
    // F12
    if (e.key === "F12") {
        e.preventDefault();
    }
    // Ctrl+Shift+I/J/U or Ctrl+U
    if ((e.ctrlKey && e.shiftKey && (e.key === "I" || e.key === "J" || e.key === "C")) || (e.ctrlKey && e.key === "U")) {
        e.preventDefault();
    }
});

// ✅ Unlock After Duration
function unlockTabAfterDuration() {
    setTimeout(() => {
        isTabLocked = false;
        const info = document.getElementById("tab-lock-info");
        if (info) info.textContent = "Tab is now unlocked.";
        console.log("Tab is now unlocked.");
    }, lockDuration * 1000);
}

// 🕒 Show Countdown Timer
function updateTabLockTimer() {
    const timerSpan = document.getElementById("tab-timer");
    if (!timerSpan) return;

    const interval = setInterval(() => {
        const remaining = Math.max(0, Math.ceil((tabLockEndTime - Date.now()) / 1000));
        timerSpan.textContent = remaining;

        if (remaining <= 0) {
            clearInterval(interval);
            document.getElementById("tab-lock-info").textContent = "Tab is now unlocked.";
        }
    }, 1000);
}

function bindClick(elementId, handler) {
    const element = document.getElementById(elementId);
    if (element) {
        element.addEventListener('click', handler);
    }
}

function initializeApp() {
    // Tabs --------------------------------------------------------------
    document.querySelectorAll('.tab').forEach((tab) => {
        tab.addEventListener('click', () => {
            const tabId = tab.getAttribute('data-tab');
            document.querySelectorAll('.tab').forEach((item) => item.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach((content) => content.classList.remove('active'));
            tab.classList.add('active');
            const content = document.getElementById(tabId);
            if (content) {
                content.classList.add('active');
            }
        });
    });

    // Feature controls -------------------------------------------------
    bindClick('calibrate-btn', recalibrate);
    bindClick('check-headphones-btn', checkHeadphones);
    bindClick('test-mic-btn', testMicrophone);
    bindClick('start-audio-btn', startAudioMonitoring);
    bindClick('stop-audio-btn', stopAudioMonitoring);
    bindClick('toggle-object-detection-btn', toggleObjectDetection);
    bindClick('save-object-detections-btn', saveObjectDetections);
    bindClick('get-object-detections-btn', getObjectDetections);
    bindClick('download-recording-btn', stopRecording);

    // End Session ------------------------------------------------------
    const endSessionForm = document.getElementById('end-session-form');
    if (endSessionForm) {
        endSessionForm.addEventListener('submit', (event) => {
            if (!window.confirm('End the proctoring session? The camera and microphone will be released.')) {
                event.preventDefault();
                return;
            }
            if (!sessionState.beginEnding()) {
                event.preventDefault();
                return;
            }
            stopRecording();
        });
    }

    // User management --------------------------------------------------
    document.querySelectorAll('.delete-user-btn').forEach((button) => {
        button.addEventListener('click', function () {
            if (!sessionState.isLive()) {
                return;
            }
            const userId = this.getAttribute('data-user-id');
            if (confirm(`Are you sure you want to delete user #${userId}?`)) {
                window.location.href = `/delete_user/${userId}`;
            }
        });
    });

    // Local recording --------------------------------------------------
    startRecording();

    // Tab guard + flash messages --------------------------------------
    unlockTabAfterDuration();
    updateTabLockTimer();

    const flashMessages = document.querySelectorAll('.flash-message');
    if (flashMessages.length > 0) {
        setTimeout(() => {
            flashMessages.forEach((message) => {
                message.style.transition = 'opacity 1s';
                message.style.opacity = '0';
                setTimeout(() => {
                    message.style.display = 'none';
                }, 1000);
            });
        }, 5000);
    }

    // Calibration is part of session start, not of End Session.
    if (sessionState.isLive()) {
        setTimeout(recalibrate, 1000);
    }

    // One poller owns every timer. It stops on terminal phases and while
    // the tab is hidden, then resumes with a fresh status read.
    poller.start();
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            poller.stop();
        } else {
            poller.start();
            updateStatus();
        }
    });
    window.addEventListener('pagehide', () => {
        poller.stop();
        stopRecording();
    });
}

// Function to start verification for a specific user
function startVerification(userId) {
    if (!sessionState.isLive()) {
        return;
    }
    fetch(`/start_verification/${userId}`)
        .then(response => {
            if (response.ok) {
                // Add a verification status message to the UI
                const statusArea = document.getElementById('verification-status');
                if (statusArea) {
                    statusArea.innerText = `User #${userId}: Verification in progress...`;
                    statusArea.className = 'status-indicator verifying';
                }
            } else {
                alert('Failed to start verification.');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('An error occurred while trying to start verification.');
        });
}

// Function to trigger recalibration
function recalibrate() {
    if (!beginAction('calibrate')) {
        return;
    }
    fetch('/calibrate')
        .then(response => {
            if (response.ok) {
                const eyeStatus = document.getElementById('eye-status');
                if (eyeStatus) {
                    eyeStatus.innerText = 'Eyes: Calibrating... Please look at the center of the screen.';
                    eyeStatus.className = 'status-indicator status-box no-face';
                }
                const headStatus = document.getElementById('head-status');
                if (headStatus) {
                    headStatus.innerText = 'Head: Calibrating... Please look straight ahead.';
                    headStatus.className = 'status-indicator status-box no-face';
                }
            } else {
                alert('Failed to start calibration.');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('An error occurred while trying to recalibrate.');
        })
        .finally(() => endAction('calibrate'));
}

const RISK_EVENT_LABELS = {
    gaze_away: 'Gaze away',
    head_away: 'Head away',
    phone: 'Phone',
    face_absent: 'Face absent',
    multiple_faces: 'Multiple faces',
    identity_failure: 'Identity mismatch',
    tab_switch: 'Tab switch'
};

function renderRisk(risk) {
    const panel = document.getElementById('risk-panel');
    if (!panel || !risk) {
        return;
    }

    const scoreElement = document.getElementById('risk-score');
    const categoryElement = document.getElementById('risk-category');
    const barElement = document.getElementById('risk-bar-fill');
    const contributionsElement = document.getElementById('risk-contributions');
    const metaElement = document.getElementById('risk-meta');

    if (risk.pending_identity) {
        panel.dataset.category = 'pending';
        if (scoreElement) scoreElement.textContent = '--';
        if (categoryElement) categoryElement.textContent = 'Identity check';
        if (barElement) barElement.style.width = '0%';
        if (contributionsElement) {
            contributionsElement.textContent = 'Score starts after identity verification.';
        }
        if (metaElement) metaElement.textContent = '';
        return;
    }

    if (risk.identity_failed) {
        panel.dataset.category = 'high';
        if (scoreElement) scoreElement.textContent = '--';
        if (categoryElement) categoryElement.textContent = 'Identity not established';
        if (barElement) barElement.style.width = '0%';
        if (contributionsElement) {
            contributionsElement.textContent = 'Human review required; no behavioural score is reported.';
        }
        if (metaElement) metaElement.textContent = '';
        return;
    }

    const score = Math.max(0, Math.min(100, Number(risk.score) || 0));
    panel.dataset.category = String(risk.category || 'normal').toLowerCase();
    if (scoreElement) scoreElement.textContent = String(score);
    if (categoryElement) categoryElement.textContent = risk.category || 'Normal';
    if (barElement) barElement.style.width = score + '%';

    if (contributionsElement) {
        const contributions = (risk.contributions || []).slice(0, 3);
        if (contributions.length) {
            contributionsElement.innerHTML = contributions.map((item) => {
                const label = RISK_EVENT_LABELS[item.event] || item.event;
                return `<span class="risk-contribution">${label} +${item.points}</span>`;
            }).join(' · ');
        } else {
            contributionsElement.textContent = 'No scored risk evidence.';
        }
    }

    if (metaElement) {
        metaElement.textContent =
            `Tabs: ${risk.tab_switch_count || 0} · Peak: ${risk.peak_score || 0}/100`;
    }
}

function renderAvatar(avatar) {
    const card = document.getElementById('avatar-card');
    if (!card || !avatar) {
        return;
    }

    const state = ['neutral', 'alert', 'warning', 'critical'].includes(avatar.state)
        ? avatar.state
        : 'neutral';
    const asset = ['neutral', 'alert', 'warning', 'critical'].includes(avatar.asset)
        ? avatar.asset
        : state;

    card.dataset.state = state;
    card.dataset.tone = avatar.tone || state;

    const image = document.getElementById('avatar-image');
    if (image && image.dataset.asset !== asset) {
        image.src = `${card.dataset.avatarBase}${asset}.svg`;
        image.dataset.asset = asset;
        image.alt = `Virtual invigilator — ${avatar.label || state}`;
    }

    const stateLabel = document.getElementById('avatar-state');
    if (stateLabel) {
        stateLabel.textContent = avatar.label || 'All good';
    }

    const bubble = document.getElementById('avatar-bubble');
    if (bubble) {
        const message = avatar.message || '';
        bubble.textContent = message;
        bubble.style.display = message ? 'block' : 'none';
    }
}

// Function to update status information from the server
function updateStatus() {
    if (sessionState.isFinal()) {
        return Promise.resolve();
    }
    return fetch('/status', { cache: 'no-store' })
        .then(response => {
            if (!response.ok) {
                throw new Error(`Status request failed (${response.status})`);
            }
            return response.json();
        })
        .then(data => {
            if (sessionState.isFinal()) {
                return;
            }
            // Reconcile the screen's phase before touching the DOM.
            sessionState.applyStatus(data);
            renderRisk(data.risk);
            renderAvatar(data.avatar);

            // ==== EYE STATUS ====
            const eyeStatusElement = document.getElementById('eye-status');
            if (eyeStatusElement) {
                eyeStatusElement.innerText = 'Eyes: ' + (data.gaze_status || 'Unknown Status');
                eyeStatusElement.className = 'status-indicator status-box ' + (data.status_class || 'no-face');
            }

            // Detailed eye tracking metrics
            if (document.getElementById('current-gaze')) {
                document.getElementById('current-gaze').innerText = data.gaze_status || 'Unknown';
            }

            if (document.getElementById('detailed-eye-status')) {
                document.getElementById('detailed-eye-status').innerText = data.gaze_status || 'Not detected';
                document.getElementById('detailed-eye-status').className = 'status-box ' + (data.status_class || 'no-face');
            }

            // Extract confidence from gaze status (e.g., "Looking at Screen (85% confidence)")
            const confidenceMatch = (data.gaze_status || '').match(/\((\d+)%/);
            const gazeConfidence = confidenceMatch ? parseInt(confidenceMatch[1]) : 0;
            
            if (document.getElementById('gaze-confidence-progress')) {
                document.getElementById('gaze-confidence-progress').style.width = gazeConfidence + '%';
            }
            
            if (document.getElementById('gaze-confidence-text')) {
                document.getElementById('gaze-confidence-text').innerText = gazeConfidence + '%';
            }

            if (document.getElementById('blink-rate')) {
                document.getElementById('blink-rate').innerText = 
                    (data.blink_rate || 0).toFixed(1) + ' blinks/min';
            }

            // ==== HEAD STATUS ====
            const headStatusElement = document.getElementById('head-status');
            if (headStatusElement) {
                headStatusElement.innerText = 'Head: ' + (data.head_status || 'Unknown Status');
                const headClass = data.head_direction === 'head_straight' ? 'head-straight' : 'head-moved';
                headStatusElement.className = 'status-indicator status-box ' + headClass;
            }

            // Update head position
            if (document.getElementById('head-position')) {
                document.getElementById('head-position').innerText = 
                    formatHeadDirection(data.head_direction || 'unknown');
            }

            // Update head movement count
            if (document.getElementById('head-movement-count')) {
                document.getElementById('head-movement-count').innerText = 
                    data.head_movement_count || 0;
            }

            if (document.getElementById('total-head-movements')) {
                document.getElementById('total-head-movements').innerText = 
                    data.head_movement_count || 0;
            }

            // Update head straight time percentage
            const straightPercentage = data.straight_time_percentage || 0;
            if (document.getElementById('head-straight-progress')) {
                document.getElementById('head-straight-progress').style.width = straightPercentage + '%';
            }
            
            if (document.getElementById('head-straight-text')) {
                document.getElementById('head-straight-text').innerText = straightPercentage.toFixed(1) + '%';
            }

            // Update head movement status
            if (document.getElementById('head-movement-status')) {
                const status = data.head_direction === 'head_straight' ? 'Stable' : 'Moving';
                document.getElementById('head-movement-status').innerText = status;
                document.getElementById('head-movement-status').className = 
                    'status-box ' + (data.head_direction === 'head_straight' ? 'head-straight' : 'head-moved');
            }

            // Update head direction in detailed view
            if (document.getElementById('head-direction')) {
                document.getElementById('head-direction').innerText =
                    formatHeadDirection(data.head_direction || 'unknown');
            }

            // Update movement intensity (based on how far from straight position)
            const movementIntensity = data.head_direction === 'head_straight' ? 0 : 
                Math.min(100, (1 - (data.straight_time_percentage || 0) / 100) * 200);
            
            if (document.getElementById('head-movement-intensity-progress')) {
                document.getElementById('head-movement-intensity-progress').style.width = movementIntensity + '%';
            }
            
            if (document.getElementById('head-movement-intensity-text')) {
                document.getElementById('head-movement-intensity-text').innerText = movementIntensity.toFixed(1) + '%';
            }

            // Update head position history
            if (document.getElementById('head-position-history')) {
                const historyElement = document.getElementById('head-position-history');
                if (data.head_direction && data.head_direction !== 'unknown') {
                    const timestamp = new Date().toLocaleTimeString();
                    const newEntry = document.createElement('div');
                    newEntry.className = 'history-entry';
                    newEntry.innerHTML = `${timestamp}: ${formatHeadDirection(data.head_direction)}`;
                    
                    // Keep only last 5 entries
                    while (historyElement.childNodes.length >= 5) {
                        historyElement.removeChild(historyElement.firstChild);
                    }
                    historyElement.appendChild(newEntry);
                } else if (historyElement.innerText === 'No movements recorded') {
                    // Keep the default text if no movements
                    historyElement.innerText = 'No movements recorded';
                }
            }

            // ==== EYE TRACKING METRICS ====
            if (document.getElementById('total-reading-time')) {
                const totalReadingTime = parseFloat(data.total_reading_time || 0);
                document.getElementById('total-reading-time').innerText =
                    totalReadingTime.toFixed(1) + ' seconds';
            }
            
            if (document.getElementById('reading-sessions')) {
                document.getElementById('reading-sessions').innerText =
                    parseInt(data.reading_sessions || 0);
            }

            const continuousReading = parseFloat(data.continuous_reading_time || 0);
            const continuousProgress = Math.min((continuousReading / 30) * 100, 100);
            if (document.getElementById('continuous-reading-progress')) {
                document.getElementById('continuous-reading-progress').style.width = continuousProgress + '%';
            }
            
            if (document.getElementById('continuous-reading-text')) {
                document.getElementById('continuous-reading-text').innerText = continuousReading.toFixed(1) + 's';
            }

            const onScreenPercentage = parseFloat(data.on_screen_percentage || 0);
            if (document.getElementById('on-screen-progress')) {
                document.getElementById('on-screen-progress').style.width = onScreenPercentage + '%';
            }
            
            if (document.getElementById('on-screen-text')) {
                document.getElementById('on-screen-text').innerText = onScreenPercentage.toFixed(1) + '%';
            }

            // ==== FACE VERIFICATION ====
            const verificationStatus = document.getElementById('verification-status');
            const faceVerificationStatus = document.getElementById('face-verification-status');

            if (data.verification) {
                const verification = data.verification;

                if (verification.verification_mode && !verification.verification_complete) {
                    if (verificationStatus) {
                        verificationStatus.innerText = `User #${verification.user_id}: Verifying... ${verification.verification_time_remaining.toFixed(1)}s remaining`;
                        verificationStatus.className = 'status-indicator verifying';
                    }

                    if (faceVerificationStatus) {
                        faceVerificationStatus.innerText = 'Verification in progress';
                    }

                    if (document.getElementById('verification-time-progress') && document.getElementById('verification-time-text')) {
                        const timePercentage = (1 - verification.verification_time_remaining / 20) * 100;
                        document.getElementById('verification-time-progress').style.width = `${timePercentage}%`;
                        document.getElementById('verification-time-text').innerText =
                            `${verification.verification_time_remaining.toFixed(1)}s remaining`;
                    }

                } else if (verification.is_verified) {
                    if (faceVerificationStatus) {
                        faceVerificationStatus.innerText = 'Verified';
                    }
                    
                    if (verificationStatus) {
                        verificationStatus.innerText = `User #${verification.user_id}: Verified`;
                        verificationStatus.className = 'status-indicator verified';
                    }
                } else {
                    if (faceVerificationStatus) {
                        faceVerificationStatus.innerText = verification.verification_status || 'Not Verified';
                    }
                    
                    if (verificationStatus) {
                        verificationStatus.innerText = `User #${verification.user_id}: Not Verified`;
                        verificationStatus.className = 'status-indicator not-verified';
                    }
                }

                const confidencePercentage = verification.verification_confidence || 0;
                if (document.getElementById('verification-confidence-progress')) {
                    document.getElementById('verification-confidence-progress').style.width = confidencePercentage + '%';
                }
                
                if (document.getElementById('verification-confidence-text')) {
                    document.getElementById('verification-confidence-text').innerText = confidencePercentage.toFixed(1) + '%';
                }

                if (document.getElementById('max-verification-confidence')) {
                    const maxConfidencePercentage = verification.max_confidence || 0;
                    document.getElementById('max-verification-confidence').innerText = maxConfidencePercentage.toFixed(1) + '%';
                }

                if (document.getElementById('verification-checks')) {
                    document.getElementById('verification-checks').innerText = verification.verification_checks || 0;
                }

                if (document.getElementById('last-verification-time')) {
                    if (verification.last_verification_time) {
                        const verificationTime = new Date(verification.last_verification_time * 1000);
                        document.getElementById('last-verification-time').innerText = verificationTime.toLocaleTimeString();
                    } else {
                        document.getElementById('last-verification-time').innerText = 'Never';
                    }
                }
            }

            // ==== AUDIO ====
            if (data.audio) {
                const audioStatusElement = document.getElementById('audio-status');
                if (audioStatusElement) {
                    if (data.audio.audio_monitoring_active) {
                        audioStatusElement.innerText = 'Audio: Monitoring';
                        audioStatusElement.className = 'status-indicator status-box active';
                    } else {
                        audioStatusElement.innerText = 'Audio: Inactive';
                        audioStatusElement.className = 'status-indicator status-box inactive';
                    }
                }

                const monitoringStatusElement = document.getElementById('audio-monitoring-status');
                if (monitoringStatusElement) {
                    monitoringStatusElement.innerText = data.audio.audio_monitoring_active
                        ? 'Active - Monitoring Speech'
                        : 'Inactive';
                    monitoringStatusElement.className = data.audio.audio_monitoring_active
                        ? 'status-indicator verified'
                        : 'status-indicator not-verified';
                }

                if (document.getElementById('words-detected')) {
                    document.getElementById('words-detected').innerText = data.audio.total_words_detected || 0;
                }
                
                if (document.getElementById('sentences-detected')) {
                    document.getElementById('sentences-detected').innerText = data.audio.total_sentences || 0;
                }

                const lastSpokenElement = document.getElementById('last-spoken-text');
                if (lastSpokenElement) {
                    lastSpokenElement.innerText = data.audio.last_spoken_text || 'None';
                    if (data.audio.last_detection_time &&
                        (Date.now() / 1000 - data.audio.last_detection_time) < 5) {
                        lastSpokenElement.className = 'speech-text recent';
                        setTimeout(() => {
                            lastSpokenElement.className = 'speech-text';
                        }, 3000);
                    }
                }

                const commonWordsElement = document.getElementById('common-words');
                if (commonWordsElement && data.audio.most_common_words) {
                    if (data.audio.most_common_words.length > 0) {
                        let wordsList = '';
                        data.audio.most_common_words.forEach(wordData => {
                            wordsList += `<span class="word-item">${wordData[0]}: ${wordData[1]}</span>`;
                        });
                        commonWordsElement.innerHTML = wordsList;
                    } else {
                        commonWordsElement.innerText = 'None';
                    }
                }

                if (document.getElementById('noise-level-progress') && document.getElementById('noise-level-text')) {
                    const noisePercentage = Math.min((data.audio.background_noise_level / 1000) * 100, 100);
                    document.getElementById('noise-level-progress').style.width = noisePercentage + '%';
                    document.getElementById('noise-level-text').innerText = data.audio.background_noise_level;
                }

                const headphonesStatusElement = document.getElementById('headphones-status');
                if (headphonesStatusElement) {
                    if (data.audio.headphones_with_mic) {
                        headphonesStatusElement.innerText = 'Headphones with Microphone Detected';
                        headphonesStatusElement.className = 'status-indicator verified';
                    } else if (data.audio.headphones_detected) {
                        headphonesStatusElement.innerText = 'Headphones Detected (No Microphone)';
                        headphonesStatusElement.className = 'status-indicator warning';
                    } else {
                        headphonesStatusElement.innerText = 'No Headphones Detected';
                        headphonesStatusElement.className = 'status-indicator not-verified';
                    }
                }
                
                if (document.getElementById('time-since-detection')) {
                    if (data.audio.last_detection_time) {
                        document.getElementById('time-since-detection').innerText = 
                            formatTimeSince(data.audio.last_detection_time);
                    } else {
                        document.getElementById('time-since-detection').innerText = 'Never';
                    }
                }
            }

            // ==== OBJECT DETECTION ====
            if (data.object_detection) {
                const objectDetectionStatus = document.getElementById('object-detection-status');
                if (objectDetectionStatus) {
                    objectDetectionStatus.innerText = data.object_detection.object_detection_active ? 'Active' : 'Inactive';
                    objectDetectionStatus.className = data.object_detection.object_detection_active 
                        ? 'status-indicator verified' 
                        : 'status-indicator not-verified';
                }
                
                if (document.getElementById('objects-detected')) {
                    document.getElementById('objects-detected').innerText = data.object_detection.objects_detected || 0;
                }
                
                if (document.getElementById('last-object-detection')) {
                    if (data.object_detection.last_object_detection) {
                        document.getElementById('last-object-detection').innerText = 
                            formatTimeSince(data.object_detection.last_object_detection);
                    } else {
                        document.getElementById('last-object-detection').innerText = 'Never';
                    }
                }
                
                // Display recent objects detected
                const recentObjectsElement = document.getElementById('recent-objects');
                if (recentObjectsElement && data.object_detection.recent_objects) {
                    if (data.object_detection.recent_objects.length > 0) {
                        let objectsList = '';
                        data.object_detection.recent_objects.slice(0, 5).forEach(objData => {
                            objectsList += `<div class="object-item">
                                <span class="object-name">${objData.object}</span>
                                <span class="object-time">${formatTimeSince(objData.timestamp)}</span>
                                <span class="object-confidence">${(objData.confidence * 100).toFixed(1)}%</span>
                            </div>`;
                        });
                        recentObjectsElement.innerHTML = objectsList;
                    } else {
                        recentObjectsElement.innerText = 'None';
                    }
                }
                
                // Display most common objects
                const commonObjectsElement = document.getElementById('common-objects');
                if (commonObjectsElement && data.object_detection.most_common_objects) {
                    if (data.object_detection.most_common_objects.length > 0) {
                        let objectsList = '';
                        data.object_detection.most_common_objects.forEach(objData => {
                            objectsList += `<span class="object-item">${objData[0]}: ${objData[1]}</span>`;
                        });
                        commonObjectsElement.innerHTML = objectsList;
                    } else {
                        commonObjectsElement.innerText = 'None';
                    }
                }
            }
        })
        .catch(error => {
            console.error('Error fetching status:', error);
        });
}

// Function to update object detection metrics
function updateObjectMetrics() {
    if (sessionState.isFinal()) {
        return Promise.resolve();
    }
    return fetch('/object_metrics', { cache: 'no-store' })
        .then(response => {
            if (!response.ok) {
                throw new Error(`Object metrics request failed (${response.status})`);
            }
            return response.json();
        })
        .then(data => {
            if (sessionState.isFinal()) {
                return;
            }
            // Update the object detection metrics in the UI
            if (document.getElementById('objects-detected')) {
                document.getElementById('objects-detected').innerText = data.total_objects_detected || 0;
            }
            
            if (document.getElementById('object-detection-status')) {
                const statusElement = document.getElementById('object-detection-status');
                statusElement.innerText = data.detection_active ? 'Active' : 'Inactive';
                statusElement.className = data.detection_active ? 'status-indicator verified' : 'status-indicator not-verified';
            }
            
            if (document.getElementById('last-object-detection')) {
                if (data.time_since_last_detection) {
                    document.getElementById('last-object-detection').innerText = 
                        formatTimeSince(Date.now()/1000 - data.time_since_last_detection);
                } else {
                    document.getElementById('last-object-detection').innerText = 'Never';
                }
            }
            
            if (document.getElementById('object-classes-detected')) {
                const classesElement = document.getElementById('object-classes-detected');
                if (data.detected_classes && data.detected_classes.length > 0) {
                    let classesList = '';
                    data.detected_classes.forEach(classData => {
                        classesList += `<span class="class-item">${classData[0]}: ${classData[1]}</span>`;
                    });
                    classesElement.innerHTML = classesList;
                } else {
                    classesElement.innerText = 'None';
                }
            }
        })
        .catch(error => {
            console.error('Error fetching object metrics:', error);
        });
}

function formatTimeSince(timestamp) {
    if (!timestamp) return 'Unknown time';
    
    const seconds = Date.now() / 1000 - timestamp;
    
    if (seconds < 60) {
        return `${seconds.toFixed(1)} seconds ago`;
    } else if (seconds < 3600) {
        return `${(seconds / 60).toFixed(1)} minutes ago`;
    } else if (seconds < 86400) {
        return `${(seconds / 3600).toFixed(1)} hours ago`;
    } else {
        return `${(seconds / 86400).toFixed(1)} days ago`;
    }
}

// Format head direction for display
function formatHeadDirection(direction) {
    if (!direction) return 'Unknown';
    
    // Convert from code to readable format
    switch(direction) {
        case 'head_straight': return 'Straight';
        case 'looking_up': return 'Looking Up';
        case 'looking_down': return 'Looking Down';
        case 'looking_left': return 'Looking Left';
        case 'looking_right': return 'Looking Right';
        case 'head_tilted_left': return 'Tilted Left';
        case 'head_tilted_right': return 'Tilted Right';
        case 'no_face': return 'No Face Detected';
        default: return direction.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    }
}

// Function to check headphones status
function checkHeadphones() {
    if (!beginAction('headphones')) {
        return;
    }
    fetch('/check_headphones', { cache: 'no-store' })
        .then(response => response.json())
        .then(data => {
            const headphonesStatusElement = document.getElementById('headphones-status');
            if (!headphonesStatusElement) {
                return;
            }

            if (data.headphones_with_mic) {
                headphonesStatusElement.innerText = 'Headphones with Microphone Detected';
                headphonesStatusElement.className = 'status-indicator verified';
            } else if (data.headphones_detected) {
                headphonesStatusElement.innerText = 'Headphones Detected (No Microphone)';
                headphonesStatusElement.className = 'status-indicator warning';
            } else {
                headphonesStatusElement.innerText = 'No Headphones Detected';
                headphonesStatusElement.className = 'status-indicator not-verified';
            }
        })
        .catch(error => {
            console.error('Error checking headphones:', error);
        })
        .finally(() => endAction('headphones'));
}

// Function to test microphone
function testMicrophone() {
    if (!beginAction('mic')) {
        return;
    }
    const headphonesStatusElement = document.getElementById('headphones-status');
    if (headphonesStatusElement) {
        headphonesStatusElement.innerText = 'Testing Microphone...';
        headphonesStatusElement.className = 'status-indicator verifying';
    }

    fetch('/test_microphone', { cache: 'no-store' })
        .then(response => response.json())
        .then(data => {
            if (!headphonesStatusElement) {
                return;
            }
            if (data.microphone_working) {
                headphonesStatusElement.innerText = `Microphone Working (Level: ${data.audio_level.toFixed(2)})`;
                headphonesStatusElement.className = 'status-indicator verified';
            } else {
                headphonesStatusElement.innerText = 'Microphone Not Working or Not Detected';
                headphonesStatusElement.className = 'status-indicator not-verified';
            }
        })
        .catch(error => {
            console.error('Error testing microphone:', error);
            if (headphonesStatusElement) {
                headphonesStatusElement.innerText = 'Error Testing Microphone';
                headphonesStatusElement.className = 'status-indicator not-verified';
            }
        })
        .finally(() => endAction('mic'));
}

// Function to start audio monitoring
async function startAudioMonitoring() {
    if (!beginAction('audio')) {
        return;
    }
    try {
        const response = await fetch('/start_audio_monitoring', { cache: 'no-store' });
        if (!response.ok) {
            throw new Error(`Start audio request failed (${response.status})`);
        }
        // Read the confirmed server state rather than writing an optimistic UI.
        await updateStatus();
    } catch (error) {
        console.error('Error starting audio monitoring:', error);
        alert('An error occurred while trying to start audio monitoring.');
    } finally {
        endAction('audio');
    }
}

// Function to stop audio monitoring
async function stopAudioMonitoring() {
    if (!beginAction('audio')) {
        return;
    }
    try {
        const response = await fetch('/stop_audio_monitoring', { cache: 'no-store' });
        if (!response.ok) {
            throw new Error(`Stop audio request failed (${response.status})`);
        }
        await updateStatus();
    } catch (error) {
        console.error('Error stopping audio monitoring:', error);
        alert('An error occurred while trying to stop audio monitoring.');
    } finally {
        endAction('audio');
    }
}

// Function to toggle object detection
async function toggleObjectDetection() {
    if (!beginAction('object-toggle')) {
        return;
    }
    try {
        const response = await fetch('/toggle_object_detection', { cache: 'no-store' });
        if (!response.ok) {
            throw new Error(`Toggle object detection request failed (${response.status})`);
        }
        await Promise.all([updateStatus(), updateObjectMetrics()]);
    } catch (error) {
        console.error('Error toggling object detection:', error);
        alert('An error occurred while trying to toggle object detection.');
    } finally {
        endAction('object-toggle');
    }
}

// Function to save object detections
function saveObjectDetections() {
    if (!beginAction('save-objects')) {
        return;
    }
    fetch('/save_object_detections', { cache: 'no-store' })
        .then(response => {
            if (response.ok) {
                alert('Object detections saved successfully.');
            } else {
                alert('Failed to save object detections.');
            }
        })
        .catch(error => {
            console.error('Error saving object detections:', error);
            alert('An error occurred while trying to save object detections.');
        })
        .finally(() => endAction('save-objects'));
}

// Function to get object detections
function getObjectDetections() {
    if (sessionState.isFinal()) {
        return Promise.resolve();
    }
    return fetch('/object_detections', { cache: 'no-store' })
        .then(response => {
            if (!response.ok) {
                throw new Error(`Object detections request failed (${response.status})`);
            }
            return response.json();
        })
        .then(data => {
            if (sessionState.isFinal()) {
                return;
            }
            console.log("Object detection data:", data); // ADD THIS LINE

            const container = document.getElementById('object-detections-list');
            if (container) {
                container.innerHTML = ''; // Clear previous data
                if (data.length > 0) {
                    let detectionsHTML = '';
                    data.slice(-20).reverse().forEach(detection => {
                        const detectionTime = new Date(detection.timestamp * 1000).toLocaleTimeString();
                        detectionsHTML += `
                            <div class="detection-item">
                                <strong>${detection.object}</strong> – 
                                <span>${(detection.confidence * 100).toFixed(1)}%</span> @ 
                                <span>${detectionTime}</span>
                            </div>`;
                    });
                    container.innerHTML = detectionsHTML;
                } else {
                    container.innerText = 'No detections found.';
                }
            }
        })
        .catch(error => {
            console.error('Error fetching object detections:', error);
            const container = document.getElementById('object-detections-list');
            if (container) {
                container.innerText = 'Error loading detections.';
            }
        });
}

window.addEventListener("blur", () => {
    if (sessionState.isLive()) {
        tabHiddenTime = Date.now();
    }
});

window.addEventListener("focus", () => {
    if (!sessionState.isLive() || !tabHiddenTime || isWarningOpen) {
        return;
    }
    tabHiddenTime = null;
    tabSwitchCount += 1;
    console.log("Tab switch count:", tabSwitchCount);

    fetch('/tab_switch', { method: 'POST', keepalive: true }).catch((error) => {
        console.error('Failed to record tab switch:', error);
    });

    if (tabSwitchCount < maxTabWarnings) {
        showTabWarning(`⚠️ Warning ${tabSwitchCount}/${maxTabWarnings - 1}: Please do not switch tabs!`);
    } else {
        showTabWarning("❌ You switched tabs 3 times. The exam is now terminated.", true);
    }
});

function terminateExam() {
    if (!sessionState.terminate()) {
        return;
    }
    poller.stop();
    stopRecording();

    // Release camera/microphone. The terminated screen is client-side, so a
    // normal form submit would navigate away and lose the recording link.
    fetch('/end_session', { method: 'POST', keepalive: true }).catch((error) => {
        console.error('Failed to end the session after tab termination:', error);
    });

    setTimeout(showTerminatedScreen, 500);
}

function showTerminatedScreen() {
    const downloadUrl = recordedChunks.length > 0
        ? URL.createObjectURL(new Blob(recordedChunks, { type: 'video/webm' }))
        : null;

    document.documentElement.innerHTML = `
        <body style="text-align:center; padding:50px;">
            <h1 style="color:red;">❌ Exam Ended</h1>
            <p>You switched tabs too many times. The exam has been terminated.</p>
            <a id="download-recording-btn" style="display:none; margin-top:20px; font-size:18px;"
               class="btn btn-primary" download="exam_recording.webm">Download Recording</a>
        </body>
    `;

    const downloadBtn = document.getElementById('download-recording-btn');
    if (downloadBtn && downloadUrl) {
        downloadBtn.href = downloadUrl;
        downloadBtn.style.display = 'inline-block';
    }
}

function startRecording() {
    if (mediaRecorder) {
        return;
    }

    const videoElement = document.getElementById('video');
    if (!videoElement) {
        return;
    }

    const canvas = document.createElement('canvas');
    canvas.width = videoElement.width || 640;
    canvas.height = videoElement.height || 480;
    const ctx = canvas.getContext('2d');
    if (!ctx) {
        return;
    }

    const stream = canvas.captureStream(15); // 15 fps
    mediaRecorder = new MediaRecorder(stream);
    recordedChunks = [];

    mediaRecorder.ondataavailable = function (event) {
        if (event.data.size > 0) {
            recordedChunks.push(event.data);
        }
    };

    mediaRecorder.onstop = function () {
        const downloadBtn = document.getElementById('download-recording-btn');
        if (downloadBtn && recordedChunks.length > 0) {
            const blob = new Blob(recordedChunks, { type: 'video/webm' });
            downloadBtn.href = URL.createObjectURL(blob);
            downloadBtn.download = 'exam_recording.webm';
            downloadBtn.style.display = 'inline-block';
        }
    };

    mediaRecorder.start();

    function drawFrame() {
        if (!mediaRecorder || mediaRecorder.state === 'inactive') {
            return;
        }
        // The MJPEG image may not have decoded yet when the page boots.
        if (videoElement.complete && videoElement.naturalWidth > 0) {
            ctx.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
        }
        requestAnimationFrame(drawFrame);
    }

    drawFrame();
}

function stopRecording() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
    }
    mediaRecorder = null;
}

function showTabWarning(message, shouldEndExam = false) {
    if (sessionState.isFinal() && !shouldEndExam) {
        return;
    }

    const modal = document.getElementById('tab-warning-modal');
    const text = document.getElementById('tab-warning-text');
    const closeBtn = document.getElementById('close-warning-btn');

    if (!modal || !text || !closeBtn) {
        return;
    }

    text.innerText = message;
    modal.style.display = 'block';
    isWarningOpen = true;

    closeBtn.onclick = () => {
        modal.style.display = 'none';
        isWarningOpen = false;

        if (shouldEndExam) {
            terminateExam();
        }
    };
}

// ---------------------------------------------------------------------------
// Runtime wiring
// ---------------------------------------------------------------------------
// Exactly one poller owns every periodic request. Tasks stop automatically
// when the session reaches a terminal phase.
const poller = new PollController(
    [
        { name: 'status', intervalMs: 1500, immediate: true, run: updateStatus },
        { name: 'object-metrics', intervalMs: 2000, immediate: true, run: updateObjectMetrics },
        { name: 'object-detections', intervalMs: 5000, immediate: true, run: getObjectDetections }
    ],
    () => sessionState.isLive()
);

// Entering ENDING/TERMINATED must stop timers immediately, not on the next tick.
sessionState.subscribe((state) => {
    if (state.isFinal()) {
        poller.stop();
    }
});

// Debug/verification surface for the browser QA pass.
window.__proctorUI = { sessionState, poller, syncControls, updateStatus, terminateExam };

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeApp);
} else {
    initializeApp();
}
