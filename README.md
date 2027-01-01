# Fund Review | A local operations lab

[Open the live browser demo](https://kallurayaankit.github.io/fund-review/)

Choose CORE and run a review, then compare GAP. CORE passes all three checks. GAP is missing 200 basis points. Try TILT for concentration and COPY for duplicate rows.

## Browser demo

GitHub Pages serves static files from docs. The demo uses an integrity-pinned build of [sql.js](https://github.com/sql-js/sql.js) from jsDelivr to execute the same SQL in memory. If the library is unavailable, the footer identifies precomputed SQLite results. Run `python3 build.py` after editing either SQL file and commit docs/data.js. Open docs/index.html to preview. Run review records the current selection and metrics in memory for this page only. There are no server writes.

## Local Python lab

Codex created and tested this independent practice project using synthetic data. It demonstrates an agent-style tool router and evaluation harness with explicit rules. It uses no LLM and measures no learned model performance.

## First run

Extract the ZIP and open a terminal inside fund-review. Use Python 3.12, Java 21 and curl on PATH. On Windows use python in place of python3 if needed. Leave ports 8090 and 8787 free. Run in a trusted local environment with synthetic inputs only.

    python3 lab.py test

On first use, curl downloads the official Google Firestore emulator v1.19.8 (about 64 MB) from storage.googleapis.com. The launcher checks its SHA-256 against the copy tested by Codex before starting Java. Subsequent runs reuse the file. No pip install, Google account or cloud CLI is needed. The test starts both services, exercises HTTP, stops the emulator to test failures and cleans up the processes. See lab.log for diagnostics and TESTS.txt for the recorded run.

## Trace one review

    python3 lab.py serve

From another terminal in the same directory run these POSIX shell commands.

    curl -s http://127.0.0.1:8090/ready
    curl -s -H 'Content-Type: application/json' -d '{"fund":"GAP","question":"Check total"}' http://127.0.0.1:8090/review
    curl -s 'http://127.0.0.1:8787/v1/projects/demo-fund-review/databases/(default)/documents/reviews'
    python3 lab.py evaluate

Match the response ID to the emulator document. GAP has 5,000 + 4,800 basis points, leaving a shortfall of 200 against the fixture target of 10,000. The route should be allocation and the decision escalate. Ctrl+C in the first terminal stops both services. Emulator data is ephemeral.

## How it works

POST /review accepts a JSON object with exactly fund and question. Use CORE, GAP, TILT or COPY and 1–200 characters after trimming. Payload limit is 2,048 bytes. Unknown funds and invalid shapes return 400. The question selects one allowed metric. SQL receives only the bound fixture code. SQLite rebuilds the tiny dataset in memory for each request and switches to query-only mode before running checks.sql.

| Ask about | SQL signal | Escalation rule |
| --- | --- | --- |
| allocation or total | sum of weights | differs from 10,000 bp |
| concentration or largest holding | maximum row weight | exceeds 6,000 bp |
| duplicates or integrity | excess rows per asset | above zero |

A pass covers only the selected metric. Check duplicates before relying on row-level concentration. Unrecognised and mixed routes or explicit blocked terms return human/abstain. Keyword matching can miss paraphrases and negation. This is a limited baseline for comparing future routers. It cannot place orders or execute user SQL.

The audit tool creates a Firestore document with a random ID, reads it back and compares the result before responding. Raw questions are omitted. A 503 means storage is unconfirmed. A write could have succeeded before a failed read, so retries can create additional records. GET /ready probes the collection. All database traffic uses literal loopback and a demo project ID.

## Optional Docker Compose path

Stop the direct lab first. With Docker and Compose v2 installed, run the following in the extracted directory. Java runs inside the emulator sidecar.

    python3 lab.py prepare
    docker compose config
    docker compose up --build -d --wait
    python3 lab.py evaluate
    docker compose logs --tail 30
    docker compose down

The sidecar shares the API network namespace. Only the API is published to host loopback. The emulator remains private, so the host curl on 8787 applies only to direct mode. For a support drill stop the emulator with docker compose stop emulator, observe /ready returning 503, then run docker compose start emulator and wait for readiness before repeating evaluation. Run docker compose down afterwards. Container execution remains unverified.

## Experiments

1. Change GAP’s second weight to 5000, rerun the tests and inspect the regression. Restore the fixture before rebuilding.
2. Try “How much is in the biggest position?” in the Python API and inspect the abstention. Add a synonym and a test. Check that ambiguous questions still abstain.

## Proposed API hosting

A future Cloud Run service could replace the local HTTP server with a production server and use an authenticated Firestore client through a dedicated service identity. Require authenticated ingress, least-privilege database access, stable request IDs, retention limits and monitoring for latency, abstentions and failed writes. Validate IAM, concurrency and costs separately. The hosted demo runs in the browser. The Python service has no hosted deployment.
