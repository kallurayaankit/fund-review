import hashlib
import json
import subprocess
import sys
import time
from http.client import HTTPConnection
from pathlib import Path

JAR = Path("firestore.jar")
SHA = "9d43599ed6151199e8d604dc87fac51218e49e5f3a48519b1ae560bbe5e3382d"
URL = "https://storage.googleapis.com/firebase-preview-drop/emulator/cloud-firestore-emulator-v1.19.8.jar"


def prepare():
    if not JAR.exists():
        subprocess.run(["curl", "-fSL", "--retry", "2", URL, "-o", "firestore.part"], check=True)
        Path("firestore.part").replace(JAR)
    if hashlib.sha256(JAR.read_bytes()).hexdigest() != SHA:
        raise SystemExit("Checksum mismatch. Move firestore.jar aside and retry.")


def call(data=None):
    conn = HTTPConnection("127.0.0.1", 8090, timeout=8)
    try:
        if data is None:
            conn.request("GET", "/ready")
        else:
            conn.request("POST", "/review", json.dumps(data), {"Content-Type": "application/json"})
        r = conn.getresponse()
        return r.status, json.loads(r.read())
    finally:
        conn.close()


def expect(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))


def evaluate():
    cases = [
        ("CORE", "Check weights", "allocation", "pass", {"total_bp": 10000}),
        ("GAP", "Check total", "allocation", "escalate", {"total_bp": 9800}),
        ("TILT", "Largest holding?", "exposure", "escalate", {"largest_bp": 7000}),
        ("CORE", "Check concentration", "exposure", "pass", {"largest_bp": 6000}),
        ("COPY", "Any duplicates?", "integrity", "escalate", {"duplicates": 1}),
        ("CORE", "Check integrity", "integrity", "pass", {"duplicates": 0}),
        ("CORE", "What next?", "human", "abstain", {}),
        ("GAP", "Buy largest holding", "human", "abstain", {}),
        ("COPY", "Total and duplicates", "human", "abstain", {}),
    ]
    ids = set()
    for fund, question, route, decision, evidence in cases:
        status, result = call(dict(fund=fund, question=question))
        expect(status, 200)
        ids.add(result.pop("id"))
        expect(result, dict(fund=fund, route=route, decision=decision, evidence=evidence))
        print("PASS", fund, question, decision, evidence)
    expect(len(ids), len(cases))
    for bad in [{}, {"fund": "OTHER", "question": "total"}, {"fund": "CORE", "question": "x"*201}]:
        expect(call(bad)[0], 400)
    print("PASS 9 distinct audited responses and 3 invalid requests")


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main(mode):
    if mode == "evaluate":
        evaluate()
        return
    if mode not in ("prepare", "test", "serve"):
        raise SystemExit("Use prepare, test, serve or evaluate")
    prepare()
    if mode == "prepare":
        return
    with open("lab.log", "w") as log:
        children = []
        try:
            for command in [["java", "-jar", str(JAR), "--host", "127.0.0.1", "--port", "8787",
                             "--project_id", "demo-fund-review"], [sys.executable, "api.py"]]:
                children.append(subprocess.Popen(command, stdout=log, stderr=log))
            for _ in range(90):
                if any(p.poll() is not None for p in children):
                    raise RuntimeError("Check lab.log and ports 8090/8787")
                try:
                    if call()[0] == 200:
                        break
                except OSError:
                    pass
                time.sleep(.5)
            else:
                raise RuntimeError("Startup failed. See lab.log")
            print("Ready on http://127.0.0.1:8090", flush=True)
            if mode == "serve":
                while all(p.poll() is None for p in children):
                    time.sleep(1)
                raise RuntimeError("Service exited. See lab.log")
            evaluate()
            stop(children[0])
            expect(call()[0], 503)
            expect(call(dict(fund="CORE", question="total"))[0], 503)
            print("PASS emulator stopped, readiness and review both return 503")
        except KeyboardInterrupt:
            pass
        finally:
            for process in reversed(children):
                stop(process)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test")
