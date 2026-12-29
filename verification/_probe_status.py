import json
import time
import urllib.request

BASE = "http://localhost:5001"
USER = "6b0c7ea07039289d5589df76"


def get(path, timeout=30):
    t = time.perf_counter()
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        body = r.read()
    return (time.perf_counter() - t) * 1000.0, body


ms, _ = get(f"/start_verification/{USER}")
print(f"start_verification {ms:.0f} ms")
for i in range(14):
    ms, body = get("/status")
    s = json.loads(body)
    v = s["verification"]
    print(f"{i:02d} {ms:6.0f} ms | gaze={s['gaze_status']!r} "
          f"head={s['head_status']!r} | verif={v['verification_status']} "
          f"conf={v['verification_confidence']} checks={v['verification_checks']} "
          f"risk={s['risk']['score']} avatar={s['avatar']['state']}")
    time.sleep(1.0)
