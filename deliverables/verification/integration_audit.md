# Integration audit

Target: http://127.0.0.1:5001
Run: 2026-12-09 03:51:19
Checks: 33/33 passed

| Check | Result | Detail |
|---|---|---|
| GET / reachable | pass | status=200 |
| GET / renders a known page | pass | matched=['Student Registration'] len=19178 |
| GET /register reachable | pass | status=200 |
| GET /register renders a known page | pass | matched=['Start Session'] len=19178 |
| GET /status 200 JSON | pass | keys=['audio', 'avatar', 'blink_rate', 'gaze_confidence', 'gaze_status', 'head_direction', 'head_movement_count', 'head_ |
| GET /perf_metrics 200 JSON | pass | keys=['analysis_fps', 'capture_fps', 'components', 'dropped_frames', 'last_frame_latency_ms', 'object_runs', 'processed_ |
| GET /object_metrics 200 JSON | pass | keys=['last_processed_time', 'most_common_objects', 'recent_detections', 'time_since_last_detection', 'total_objects_det |
| GET /audio_metrics 200 JSON | pass | keys=['audio_monitoring_active', 'background_noise_level', 'energy_threshold', 'headphones_detected', 'headphones_with_m |
| GET /head_metrics 200 JSON | pass | keys=['head_direction', 'head_direction_vector', 'head_movement_count', 'last_movement_time', 'last_status_change_time', |
| GET /verification_metrics 200 JSON | pass | keys=['last_verification_time', 'success_rate', 'successful_verifications', 'verification_count'] |
| GET /reading_metrics 200 JSON | pass | keys=['blink_rate', 'continuous_reading_time', 'gaze_confidence', 'last_blink_time', 'on_screen_percentage', 'reading_se |
| metric endpoints respond under 250 ms | pass | n=7 max=3.5 ms |
| status payload has all documented groups | pass | missing=[] |
| perf stage 'eye' present | pass | 0.01866796936556444 |
| perf stage 'head' present | pass | 0.004647511625779614 |
| perf stage 'object' present | pass | 107.43238177959329 |
| perf stage 'verify' present | pass | 51.37902551183291 |
| perf stage 'face_mesh' present | pass | 5.348698039227186 |
| analysis_fps reported | pass | 13.283250732010798 |
| registered student available | pass | ['6b0c7ea07039289d5589df76'] |
| start_verification starts session | pass | status=200 |
| dashboard includes 3D avatar | pass | len=13524 |
| status responds during session | pass | samples=8 |
| gaze status produced | pass | ['Not initialized', 'No Face Detected', 'No Face Detected'] |
| gaze calibration state recorded | pass | ['No Face Detected', 'Not initialized'] |
| avatar state exposed | pass | ['neutral', 'neutral', 'neutral'] |
| risk snapshot exposed | pass | [0, 0, 0] |
| tab_switch accepted | pass | status=200 |
| tab counter increments | pass | 1 |
| identity gate withholds score | pass | 0 |
| generate_report returns a PDF | pass | status=200 bytes=3132 ctype=application/pdf |
| end_session redirects | pass | status=200 |
| session ended / audio released | pass | {'audio_active': False, 'avatar_state': 'neutral'} |
