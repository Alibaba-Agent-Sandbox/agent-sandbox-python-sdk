"""Offline failure and ownership checks for the opt-in envd acceptance programs."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest


PROGRAM_DIR = Path(__file__).resolve().parent


@pytest.mark.parametrize("choice", ["TYPO", "H09"])
def test_invalid_or_inapplicable_selection_fails_before_reading_credentials(tmp_path, choice):
    output = tmp_path / "results.json"
    result = subprocess.run([sys.executable, "-I", str(PROGRAM_DIR / "envd_methods.py"),
                             "--mode", "sync", "--output", str(output), "--only", choice],
                            stdin=subprocess.DEVNULL, capture_output=True)
    assert result.returncode == 2 and not output.exists()


@pytest.mark.parametrize(("options", "expected_template", "missing"), [
    ([], "configured-gen2-template", None),
    (["--template-id", "team-approved-generation-two"], "team-approved-generation-two", {"code": 404}),
    ([], "configured-gen2-template", {"Code": "InvalidAction"}),
])
def test_malformed_successful_create_is_reconciled_by_unique_marker(
    monkeypatch, tmp_path, options, expected_template, missing
):
    spec = importlib.util.spec_from_file_location("envd_current", PROGRAM_DIR / "envd_current.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("E2B_API_KEY", "synthetic-key")
    monkeypatch.setenv("E2B_DOMAIN", "cn-hangzhou.e2b.fc.aliyuncs.com")
    monkeypatch.setenv("E2B_API_URL", "https://api.cn-hangzhou.e2b.fc.aliyuncs.com")
    monkeypatch.setenv("SDK_ACCEPTANCE_READ_TEMPLATE_ID", "configured-gen2-template")
    client_type = httpx.Client
    seen = []
    allocated = []

    def service(request):
        seen.append((request.method, request.url.path))
        if request.method == "POST":
            # An accepted write loses its instance ID from the response.
            payload = json.loads(request.content)
            assert payload["templateID"] == expected_template
            allocated.append({"sandboxID": "owned", "metadata": payload["metadata"]})
            return httpx.Response(201, json={})
        if request.url.path == "/sandboxes":
            return httpx.Response(200, json=[{"sandboxID": "borrowed", "metadata": {}}, *allocated])
        assert request.url.path == "/sandboxes/owned"
        return httpx.Response(204) if request.method == "DELETE" else httpx.Response(404, json=missing)

    def client(**kwargs):
        return client_type(transport=httpx.MockTransport(service), base_url=kwargs["base_url"])

    monkeypatch.setattr(module.httpx, "Client", client)
    output = tmp_path / "results"
    monkeypatch.setattr(sys, "argv", ["envd_current.py", "--output-dir", str(output), *options])
    assert module.main() == 1
    report = json.loads((output / "control.json").read_text())
    assert report["error"] == ("RuntimeError" if missing == {"Code": "InvalidAction"} else "KeyError")
    assert "workers" not in report
    assert seen == [("GET", "/sandboxes"), ("POST", "/sandboxes"), ("GET", "/sandboxes"),
                    ("DELETE", "/sandboxes/owned"), ("GET", "/sandboxes/owned")]
    assert report["uncertain_create_matches"] == 1 and report["independent_final_get"] == 404


def test_no_cloud_credentials_records_method_run_as_not_executed(tmp_path):
    import os
    env = {k: v for k, v in os.environ.items() if k not in {"E2B_API_KEY", "E2B_DOMAIN", "E2B_API_URL"}}
    output = tmp_path / "envd"
    run = subprocess.run([sys.executable, "-I", str(PROGRAM_DIR / "envd_current.py"),
                          "--output-dir", str(output)], env=env, capture_output=True)
    assert run.returncode == 2
    assert json.loads((output / "control.json").read_text())["status"] == "NOT_RUN"


def test_no_template_cannot_silently_create_a_first_generation_instance(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("envd_current", PROGRAM_DIR / "envd_current.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.delenv("SDK_ACCEPTANCE_READ_TEMPLATE_ID", raising=False)
    for name in ("E2B_API_URL", "E2B_DOMAIN", "E2B_API_KEY"):
        monkeypatch.setenv(name, "synthetic")
    monkeypatch.setattr(module.httpx, "Client", lambda **_: pytest.fail("unexpected network access"))
    output = tmp_path / "no-template"
    monkeypatch.setattr(sys, "argv", ["envd_current.py", "--output-dir", str(output)])
    assert module.main() == 2
    assert json.loads((output / "control.json").read_text()) == {
        "status": "NOT_RUN", "missing_configuration": ["--template-id or SDK_ACCEPTANCE_READ_TEMPLATE_ID"]}


def test_create_with_unrelated_response_identity_cleans_only_the_marked_allocation(monkeypatch):
    spec = importlib.util.spec_from_file_location("envd_current", PROGRAM_DIR / "envd_current.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for key, value in {"E2B_DOMAIN": "cn-hangzhou.e2b.fc.aliyuncs.com",
                       "E2B_API_URL": "https://api.cn-hangzhou.e2b.fc.aliyuncs.com",
                       "E2B_API_KEY": "local-fixture"}.items():
        monkeypatch.setenv(key, value)
    allocated = []
    deleted = []
    unrelated = {"sandboxID": "not-ours", "metadata": {"owner": "another"}}

    def service(request):
        if request.method == "POST":
            metadata = json.loads(request.content)["metadata"]
            allocated.append({"sandboxID": "ours", "metadata": {**metadata, "service": "extra"}})
            return httpx.Response(201, json=unrelated)
        if request.url.path == "/sandboxes":
            return httpx.Response(200, json=[unrelated, *allocated])
        if request.method == "DELETE":
            deleted.append(request.url.path)
            assert deleted == ["/sandboxes/ours"]
            return httpx.Response(204)
        if request.url.path == "/sandboxes/not-ours":
            return httpx.Response(200, json=unrelated)
        assert request.url.path == "/sandboxes/ours"
        return httpx.Response(404)

    client_type = httpx.Client
    monkeypatch.setattr(module.httpx, "Client", lambda **kwargs: client_type(
        base_url=kwargs["base_url"], transport=httpx.MockTransport(service)))
    with pytest.raises(AssertionError), module.owned_instance({}, "selected-template"):
        pytest.fail("unrelated identity accepted")
    assert deleted == ["/sandboxes/ours"]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_worker_binds_the_installed_model_before_running_envd_methods(mode):
    spec = importlib.util.spec_from_file_location("envd_methods", PROGRAM_DIR / "envd_methods.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = {
        "region": "cn-hangzhou", "sandboxID": "sandbox-test", "domain": "cn-hangzhou.e2b.fc.aliyuncs.com",
        "envdVersion": "0.5.2", "envdAccessToken": "sample-instance-token", "http_status": 201,
    }
    installed = module.version("agent-sandbox-python-sdk")
    sandbox, direct, binding = module.bind_sandbox(source, installed, mode)
    assert sandbox.sandbox_id == source["sandboxID"]
    assert direct == "https://49983-sandbox-test.cn-hangzhou.e2b.fc.aliyuncs.com"
    if installed == "0.0.1rc0":
        assert binding == "current-response" and sandbox.result.api_metadata.status_code == 201
    else:
        assert binding == "fixture-target-envelope-real-current-envd" and sandbox.result.api_metadata.status_code == 200
