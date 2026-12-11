from copy import deepcopy
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def test_regional_catalog_tracks_public_operations_and_reachable_schemas(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    fingerprint = import_module("project_native_templates").public_contract_sha256

    def ref(name):
        return {"$ref": "#/components/schemas/" + name}

    operation = {"methods": ["get"], "path": "/items", "responses": {"200": {"schema": ref("Page")}}}
    schemas = {"Page": {"items": ref("Item")}, "Item": {"type": "string"}}
    document = {"info": {"product": "Sandbox", "version": "2026-08-20"},
                "apis": {"List": operation}, "components": {"schemas": schemas}}
    original = fingerprint(document)
    schemas["Internal"] = {"items": ref("Unpublished")}
    assert fingerprint(document) == original
    for field, value in (("path", "/other"), ("methods", ["post"]), ("responses", {"403": ref("Item")})):
        updated = deepcopy(document)
        updated["apis"]["List"][field] = value
        assert fingerprint(updated) != original
    schemas["Item"]["nullable"] = True
    assert fingerprint(document) != original
    schemas.pop("Item")
    with pytest.raises(KeyError):
        fingerprint(document)


def test_regeneration_requires_reviewed_catalog_bytes(tmp_path):
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps({"info": {}, "apis": {}, "components": {"schemas": {}}}))
    result = subprocess.run([sys.executable, str(SCRIPTS / "project_native_templates.py"), str(catalog)],
                            capture_output=True, text=True)
    assert result.returncode == 2
    assert "generation requires the pinned native template catalog" in result.stderr
