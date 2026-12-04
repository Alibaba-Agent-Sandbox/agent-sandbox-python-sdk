from importlib.metadata import distribution
from pathlib import Path


def test_installed_license():
    package = distribution("agent-sandbox-python-sdk")
    assert package.metadata["License-Expression"] == "Apache-2.0"
    assert package.metadata.get_all("License-File") == ["LICENSE"]
    source_license = Path(__file__).resolve().parents[1] / "LICENSE"
    assert package.read_text("licenses/LICENSE") == source_license.read_text(encoding="utf-8")
