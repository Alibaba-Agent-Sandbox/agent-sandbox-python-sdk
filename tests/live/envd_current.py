"""Opt-in method acceptance on one disposable Express sandbox.

Set E2B_API_URL, E2B_DOMAIN and E2B_API_KEY in the launching process and choose
a real template using --template-id or SDK_ACCEPTANCE_READ_TEMPLATE_ID. Run
with an installed preview Python; optionally pass --target-python pointing to
an installed target wheel. Reports contain method outcomes, never connection data.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import sys
import time
from urllib.parse import quote

import httpx


@contextmanager
def owned_instance(report, template_id):
    base = os.environ["E2B_API_URL"].rstrip("/")
    domain = os.environ["E2B_DOMAIN"]
    match = re.fullmatch(r"([a-z0-9-]+)\.e2b\.fc\.aliyuncs\.com", domain)
    if not match or base != "https://api." + domain:
        raise ValueError("Use the matching official Express region API URL and domain")
    marker = {"sdkAcceptance": secrets.token_hex(16)}
    with httpx.Client(base_url=base, headers={"X-API-Key": os.environ["E2B_API_KEY"]},
                      verify=ssl.create_default_context(), trust_env=False,
                      timeout=15, follow_redirects=False) as control:
        assert control.get("/sandboxes").status_code == 200
        owned = None
        try:
            response = control.post("/sandboxes", json={
                "templateID": template_id, "timeout": 600, "secure": True,
                "network": {"allowPublicTraffic": False}, "metadata": marker,
            })
            report["create"] = response.status_code
            assert response.status_code in (200, 201)
            result = response.json()
            sid = result["sandboxID"]
            assert re.fullmatch(r"[A-Za-z0-9-]+", sid)
            candidate = "/sandboxes/" + quote(sid, safe="")
            get = control.get(candidate)
            report["independent_get"] = get.status_code
            assert get.status_code == 200
            detail = get.json()
            assert detail.get("sandboxID") == sid and (detail.get("metadata") or {}).get("sdkAcceptance") == marker["sdkAcceptance"]
            owned = candidate
            assert result.get("domain") == domain
            assert re.fullmatch(r"\d+\.\d+\.\d+", result["envdVersion"])
            assert result["envdAccessToken"]
            report["envd_version"] = result["envdVersion"]
            report["region"] = match.group(1)
            result["region"] = match.group(1)
            result["http_status"] = response.status_code
            yield result
        finally:
            if owned is None and (report.get("create", 500) >= 500 or report.get("create") in (200, 201)):
                # A lost create response may have allocated a resource. Inspect
                # the unique marker; do not delete based only on a name or count.
                for attempt in range(5):
                    listed = control.get("/sandboxes")
                    listed.raise_for_status()
                    matches = [item.get("sandboxID") for item in listed.json()
                               if (item.get("metadata") or {}).get("sdkAcceptance") == marker["sdkAcceptance"]]
                    report["uncertain_create_matches"] = len(matches)
                    if matches:
                        break
                    if attempt < 4:
                        time.sleep(1)
                if len(matches) != 1 or not isinstance(matches[0], str) or not re.fullmatch(r"[A-Za-z0-9-]+", matches[0]):
                    raise RuntimeError("could not uniquely reconcile an uncertain create")
                owned = "/sandboxes/" + quote(matches[0], safe="")
            if owned:
                for _ in range(3):
                    try:
                        report["delete"] = control.delete(owned).status_code
                        final = control.get(owned)
                        report["independent_final_get"] = final.status_code
                        if final.status_code == 404:
                            body = final.json() if final.content else {}
                            if body.get("code", body.get("Code")) not in (None, "", 404, "404", "SandboxNotFound"):
                                raise RuntimeError("unexpected error during cleanup verification")
                            break
                    except httpx.RequestError as error:
                        report["cleanup_error"] = type(error).__name__
                    time.sleep(1)
                if report.get("independent_final_get") != 404:
                    raise RuntimeError("owned test instance cleanup unconfirmed")


def exercise(source, workers, output, only=()):
    script = Path(__file__).with_name("envd_methods.py")
    # Only the control process has the management key. Workers need the owned
    # instance token, which is sent through stdin and never persisted.
    child_env = {key: value for key, value in os.environ.items()
                 if key in ("HOME", "PATH", "LANG", "SSL_CERT_FILE", "SSL_CERT_DIR")}
    payload = {k: source[k] for k in ("sandboxID", "domain", "envdVersion", "envdAccessToken", "region", "http_status")}
    jobs = {}
    with ThreadPoolExecutor(max_workers=len(workers) * 2) as pool:
        for label, python in workers.items():
            for mode in ("sync", "async"):
                name = label + "-" + mode
                command = [str(python), "-I", str(script), "--mode", mode,
                           "--output", str(output / (name + ".json"))]
                if only:
                    command += ["--only", *only]
                jobs[name] = pool.submit(subprocess.run, command, input=json.dumps(payload),
                    text=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                    env=child_env, timeout=320, check=False)
        result = {}
        for name, job in jobs.items():
            try:
                result[name] = job.result().returncode
            except subprocess.TimeoutExpired:
                result[name] = "worker_timeout"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--template-id", default=os.environ.get("SDK_ACCEPTANCE_READ_TEMPLATE_ID"),
                        help="Ready template ID in this Team (or set SDK_ACCEPTANCE_READ_TEMPLATE_ID)")
    parser.add_argument("--target-python", type=Path)
    args = parser.parse_args()
    if args.template_id is not None and not args.template_id.strip():
        parser.error("--template-id requires a nonempty template ID")
    if not __debug__:
        parser.error("run without Python optimization so assertions are enabled")
    args.output_dir.mkdir(parents=True, exist_ok=False)
    report_file = args.output_dir / "control.json"
    missing = [name for name in ("E2B_API_URL", "E2B_DOMAIN", "E2B_API_KEY") if not os.environ.get(name)]
    if args.template_id is None:
        missing.append("--template-id or SDK_ACCEPTANCE_READ_TEMPLATE_ID")
    if missing:
        report_file.write_text(json.dumps({"status": "NOT_RUN", "missing_configuration": missing}, indent=2))
        return 2
    report = {}
    workers = {"preview": sys.executable}
    if args.target_python is not None:
        workers["target"] = args.target_python
    try:
        with owned_instance(report, args.template_id) as source:
            report["workers"] = exercise(source, workers, args.output_dir)
    except Exception as error:
        report["error"] = type(error).__name__
    report_file.write_text(json.dumps(report, indent=2, sort_keys=True))
    return int("error" in report or any(report.get("workers", {}).values()))


if __name__ == "__main__":
    sys.exit(main())
