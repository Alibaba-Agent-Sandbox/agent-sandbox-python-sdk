"""Read-only checks for maintained documentation and its generated contracts.

Uses only the standard library. Does not import downloaded SDKs, install packages,
write evidence, regenerate files or contact a backend.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
AREAS = ("docs", ".agents/design", "src", "tests", "specs", "examples", "scripts", ".github")
SKIP_DIRS = {"__pycache__", ".git", ".venv", "node_modules"}
PUBLIC_ENTRIES = {Path("README.md"), Path("README.en.md"), Path("CONTRIBUTING.md"), Path("examples/README.md")}
GITHUB_SOURCE_PATH = re.compile(
    r"/(?i:Alibaba-Agent-Sandbox/agent-sandbox-python-sdk)/(?:blob|tree)/([^/]+)(?:/(.*))?"
)


def walk_files(directory: Path, suffix: str):
    if not directory.exists():
        return
    for parent, children, filenames in os.walk(directory):
        children[:] = sorted(name for name in children if name not in SKIP_DIRS)
        for name in sorted(filenames):
            if name.endswith(suffix):
                yield Path(parent) / name


def markdown_files():
    paths = list(ROOT.glob("*.md"))
    for area in AREAS:
        paths.extend(walk_files(ROOT / area, ".md"))
    paths.extend((ROOT / ".agents").glob("*.md"))
    research_index = ROOT / ".agents/research/README.md"
    if research_index.exists():
        paths.append(research_index)
    for area in ("notes", "templates"):
        paths.extend(walk_files(ROOT / ".agents" / area, ".md"))
    return sorted(set(paths))


def without_fences(content: str):
    inside = None
    for line in content.splitlines():
        fence = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence:
            marker = fence.group(1)[0]
            if inside is None:
                inside = marker
            elif marker == inside:
                inside = None
            continue
        if inside is None:
            yield line


def anchors(path: Path):
    seen = {}
    result = set()
    for line in without_fences(path.read_text(encoding="utf-8")):
        heading = re.match(r"^#{1,6}\s+(.+?)(?:\s+#+)?$", line)
        if heading:
            text = re.sub(r"<[^>]*>", "", heading.group(1)).strip().lower()
            slug = re.sub(r"[^\w\s-]", "", text).replace(" ", "-")
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            result.add(slug if count == 0 else f"{slug}-{count}")
        result.update(re.findall(r'\bid=["\']([^"\']+)["\']', line))
    return result


def main():
    failures = []
    for path in ("docs/design", "docs/development", "docs/AGENTS.md"):
        if (ROOT / path).exists():
            failures.append(f"Non-user material in docs: {path}")
    files = markdown_files()
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    release = re.sub(r"-preview(?:\.\d+)?$", "", version)
    version_token = rf"(?<![\w.-])v?{re.escape(release)}(?![\w+-]|\.\d)"
    release_mention = re.compile(
        rf"{version_token}\s*(?:分支|branch\b|版?\s*SDK\b)|"
        rf"(?:分支|\bbranch\b|\bSDK\b(?:\s*(?:版本|version|release))?|正式版)\s*(?:[:：]|为|是)?\s*{version_token}",
        re.IGNORECASE | re.ASCII,
    )
    link_count = 0
    heading_cache = {}
    for path in files:
        if not path.is_file():
            failures.append(f"Missing maintained file: {path.relative_to(ROOT)}")
            continue
        origin = path.relative_to(ROOT)
        public_page = origin in PUBLIC_ENTRIES or origin.parts[0] == "docs"
        preview_page = public_page and version != release
        content = "\n".join(without_fences(path.read_text(encoding="utf-8")))
        if origin.parts[0] == "docs":
            for table in re.findall(r"^\| 入参 \|[^\n]*(?:\n\|[^\n]*)*", content, re.MULTILINE):
                rows = table.splitlines()
                if rows[0] != "| 入参 | Python 类型 | 填写条件 | 含义和取值 |":
                    failures.append(f"{origin}: expected a required/optional column in {rows[0]}")
                for row in rows[2:]:
                    cells = [cell.strip() for cell in row.strip("|").split("|")]
                    if len(cells) != 4 or cells[2] not in {"必填", "非必填"}:
                        failures.append(f"{origin}: invalid argument row: {row}")
        if preview_page and (mention := release_mention.search(content.replace("`", "").replace("*", ""))):
            failures.append(f"{origin}: preview documentation refers to the release: {mention[0]}")
        for raw in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", content):
            destination = raw.strip()
            if destination.startswith("<"):
                destination = destination[1:].split(">", 1)[0]
            else:
                destination = destination.split(' "', 1)[0]
            parts = urlsplit(destination)
            fragment = unquote(parts.fragment)
            if parts.scheme or parts.netloc:
                if not public_page or parts.hostname != "github.com":
                    continue
                source = GITHUB_SOURCE_PATH.fullmatch(unquote(parts.path))
                if not source:
                    continue
                ref, repo_path = source.groups()
                if preview_page and ref == release:
                    failures.append(f"{origin}: preview documentation links to the release branch: {destination}")
                    continue
                if ref not in ("main", f"v{version}"):
                    continue
                target = (ROOT / (repo_path or "")).resolve()
                if fragment and target.is_dir():
                    target = (target / "README.md").resolve()
                    if fragment == "readme":  # GitHub's directory README panel
                        fragment = ""
            else:
                target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            link_count += 1
            if not target.is_relative_to(ROOT):
                failures.append(f"{origin}: local link escapes project: {destination}")
            elif not target.exists():
                failures.append(f"{origin}: missing link target: {destination}")
            elif fragment and target.suffix == ".md":
                if target not in heading_cache:
                    heading_cache[target] = anchors(target)
                if fragment not in heading_cache[target]:
                    failures.append(f"{origin}: missing anchor: {destination}")

    scripts = list(walk_files(ROOT / "scripts", ".py"))
    for path in scripts:
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path.relative_to(ROOT)))
        except SyntaxError as error:
            failures.append(str(error))

    print(f"Markdown: {len(files)} files, {link_count} local links/anchors; tooling: {len(scripts)} Python files")
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    generators = (
        ".agents/research/2026-11-30-express-capability-audit/build_capabilities.py",
        ".agents/research/2026-11-30-envd-compatibility/analyze_compatibility.py",
        ".agents/research/2026-11-30-preview-api/build_reference.py",
        ".agents/research/2026-11-30-sdk-plan/build_plan.py",
        ".agents/research/2026-11-30-dual-design/build_direct_design.py",
        ".agents/research/2026-12-01-e2b-style-design/build_design.py",
        "scripts/check_e2b_style_design.py",
    )
    # A source checkout can include the research archive and the independently
    # maintained design. Runtime/package checkouts carry the compiled contracts.
    if not (ROOT / ".agents/research/2026-11-30-pop-e2b/sources/sandbox-api.json").exists():
        generators = ()
        print("Original research pack absent; upstream regeneration checks not run")
    for generator in (*generators, "scripts/generate_control_sdk.py"):
        command = [sys.executable, generator, "--check"]
        try:
            result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True,
                                    text=True, timeout=60, check=False)
        except subprocess.TimeoutExpired:
            failures.append(f"Generator check timed out: {generator}")
            continue
        if result.returncode:
            failures.append(f"Generator check failed ({result.returncode}): {generator}\n"
                            f"{result.stdout}{result.stderr}".strip())
        else:
            print(f"PASS: {generator} --check")

    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    print("PASS: documentation/scaffold checks" if not failures else f"FAIL: {len(failures)} checks")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
