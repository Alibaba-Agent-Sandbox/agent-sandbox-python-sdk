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
    for area in ("notes", "templates", "evidence"):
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
    link_count = 0
    heading_cache = {}
    for path in files:
        if not path.is_file():
            failures.append(f"Missing maintained file: {path.relative_to(ROOT)}")
            continue
        content = "\n".join(without_fences(path.read_text(encoding="utf-8")))
        for raw in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", content):
            destination = raw.strip()
            if destination.startswith("<"):
                destination = destination[1:].split(">", 1)[0]
            else:
                destination = destination.split(' "', 1)[0]
            parts = urlsplit(destination)
            if parts.scheme or parts.netloc:
                continue
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            link_count += 1
            origin = path.relative_to(ROOT)
            if not target.is_relative_to(ROOT):
                failures.append(f"{origin}: local link escapes project: {destination}")
            elif not target.exists():
                failures.append(f"{origin}: missing link target: {destination}")
            elif parts.fragment and target.suffix == ".md":
                if target not in heading_cache:
                    heading_cache[target] = anchors(target)
                if unquote(parts.fragment) not in heading_cache[target]:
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
        print("Historical design pack absent; historical comparisons skipped")
    generators = (*generators, "scripts/generate_control_sdk.py", "scripts/render_control_reference.py")
    for generator in generators:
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
