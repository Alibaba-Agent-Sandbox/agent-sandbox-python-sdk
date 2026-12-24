"""Check a pair of same-version user guides against their published resource methods."""
import argparse
import ast
from pathlib import Path
import re


def normalize(name):
    return name.replace("_", "").replace("`", "").casefold()


def guide_files(repo):
    # Retain the public preview reference URL in the Python repository.
    return {("control.md" if path.name == "preview-methods.md" else path.name): path
            for path in (repo / "docs").glob("*.md")}


def headings(text):
    """Yield Markdown headings with offsets, excluding sample code and its comments."""
    fence = None
    for line in re.finditer(r"^.*$", text, re.MULTILINE):
        value = line.group()
        marker = re.match(r"^\s*(`{3,}|~{3,})", value)
        if marker:
            if fence == marker[1][0]:
                fence = None
            elif fence is None:
                fence = marker[1][0]
            continue
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*$", value)
        if fence is None and heading:
            yield len(heading[1]), heading[2].strip("`"), line.start()


def sections(text, wanted):
    marks = list(headings(text))
    found = {}
    for i, (depth, title, start) in enumerate(marks):
        key = normalize(title.removeprefix("sb."))
        if key in wanted:
            if key in found:
                raise ValueError(f"duplicate method heading {title}")
            stop = next((off for level, _, off in marks[i + 1:] if level <= depth), len(text))
            found[key] = text[start:stop]
    return found


def resources(python, go):
    module = ast.parse((python / "src/agent_sandbox_sdk/_resources.py").read_text())
    py = {normalize(f"{cls.name}.{fn.name}") for cls in module.body
          if isinstance(cls, ast.ClassDef) and not cls.name.startswith("Async")
          for fn in cls.body if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("_")}
    source = (go / "control_gen.go").read_text()
    actual = {normalize(f"{resource}.{name}") for resource, name in re.findall(
        r"^func \(s (\w+)Service\) (\w+)\(ctx context.Context, req ", source, re.MULTILINE)}
    if py != actual:
        raise ValueError(f"different version or control surface: {sorted(py ^ actual)}")
    return py


def data_methods(go):
    # Use the same Go/Python mapping that the installed e2b signature check verifies.
    spec = ast.parse((go / "scripts/check_data_parity.py").read_text())
    data, helpers, git = set(), [], set()
    for expr in spec.body:
        if not isinstance(expr, ast.Expr) or not isinstance(expr.value, ast.Call):
            continue
        call = expr.value
        if not isinstance(call.func, ast.Name) or call.func.id != "methods":
            continue
        family, names, go_names = (ast.literal_eval(arg) for arg in call.args[:3])
        for py_name, go_name in zip(names.split(), go_names.split(), strict=True):
            if family in {"sandbox", "commands", "pty", "files"}:
                data.add(normalize(py_name if family == "sandbox" else f"{family}.{py_name}"))
            elif family == "git":
                git.add(normalize(f"git.{py_name}"))
            else:
                helpers.append((family, py_name, go_name.split(".")[-1]))
    return data, helpers, git


def check_methods(path, controls, data, language):
    text = path.read_text()
    expected = controls | data
    parts = sections(text, expected)
    errors = [f"{path}: missing method heading {key}" for key in sorted(expected - parts.keys())]
    for key, block in parts.items():
        required = ["**入参**", "**出参**", f"```{language}"]
        snippets = re.findall(rf"^```{language}\n(.*?)\n```", block, re.MULTILINE | re.DOTALL)
        code = normalize("\n".join(snippets))
        method = key.rsplit(".", 1)[-1]
        if key in controls:
            resource = key.split(".")[0]
            if not re.search(rf"\b(?:client\.(?:async)?{resource}|sb|copy)\.{method}\s*\(", code):
                errors.append(f"{path}: {key} example does not call the documented method")
            if language == "go":
                required.append(".Result.ResponseMetadata.RequestID" if key in {"sandbox.create", "sandbox.connect"}
                                else ".ResponseMetadata.RequestID")
            else:
                required.append(".last_metadata.request_id" if key.endswith(".list")
                                else ".result.api_metadata.request_id" if key in {"sandbox.create", "sandbox.connect"}
                                else ".api_metadata.request_id")
        elif not re.search(rf"\b(?:sb|asyncsb)\.{re.escape(key)}\s*\(", code):
            errors.append(f"{path}: {key} example does not call the documented data method")
        for item in required:
            if item not in block:
                errors.append(f"{path}: {key} missing {item}")
    return errors


def guide_topics(path, title):
    topics = []
    model_appendix = False
    for level, name, _ in headings(path.read_text()):
        if level == 2:
            model_appendix = title == "control.md" and name == "嵌套输入字段"
        # The two model appendices retain their language-specific concrete type names.
        if level == 2 or level == 3 and not model_appendix:
            topics.append((level, normalize(name.removeprefix("sb."))))
    return topics


def migration_rows(path):
    aliases = {"sdk-new-client": "sdk-client", "sdk-agentsandbox": "sdk-client"}
    identifiers = re.findall(r'<a id="(sdk-[^"]+)"', path.read_text())
    if not identifiers or len(set(identifiers)) != len(identifiers):
        raise ValueError(f"{path}: missing or duplicate migration rows")
    return [aliases.get(key, key) for key in identifiers]


def resource_page(docs, resource):
    return next(path for name, path in docs.items() if name.replace("-", "") == resource + ".md")


def audit(python, go):
    py_docs, go_docs = guide_files(python), guide_files(go)
    errors = []
    if py_docs.keys() != go_docs.keys():
        errors.append(f"different guides: {sorted(py_docs.keys() ^ go_docs.keys())}")
    for title in sorted(py_docs.keys() & go_docs.keys()):
        py_topics, go_topics = (guide_topics(files[title], title) for files in (py_docs, go_docs))
        if py_topics != go_topics:
            errors.append(f"{title}: task headings differ: {py_topics} vs {go_topics}")
        if title == "versions.md":
            # Only Python moves these imports and the paginator exception out
            # of the E2B dependency. Check those rows as well as the shared set.
            plugin_rows = [
                "sdk-connection-config", "sdk-volume-config", "sdk-file-signature",
                "sdk-entry-info", "sdk-write-info", "sdk-pages-next-items",
            ]
            if migration_rows(py_docs[title]) != migration_rows(go_docs[title]) + plugin_rows:
                errors.append("versions.md: the migration rows are missing or out of order")
    for title in ("README.md", "README.en.md"):
        first, second = ([name for level, name, _ in headings((repo / title).read_text()) if level == 2]
                         for repo in (python, go))
        if first != second:
            errors.append(f"{title}: first-page task headings differ: {first} vs {second}")
    controls = resources(python, go)
    data, helpers, git = data_methods(go)
    data_tocs = []
    for docs, language in ((py_docs, "python"), (go_docs, "go")):
        if "control.md" not in docs:
            errors.append(f"{language}: missing control reference")
            continue
        control = docs["control.md"]
        for resource in {method.split(".")[0] for method in controls}:
            page = resource_page(docs, resource)
            expected = {method for method in controls if method.startswith(resource + ".")}
            observed = {normalize(title) for depth, title, _ in headings(page.read_text())
                        if depth == 2 and "." in title}
            if observed != expected:
                errors.append(f"{page}: missing or outdated methods: {sorted(observed ^ expected)}")
            errors.extend(check_methods(page, expected, set(), language))
        if git:
            if "git.md" in docs:
                errors.extend(check_methods(docs["git.md"], set(), git, language))
            else:
                errors.append(f"{language}: missing Git reference")
        reference = docs.get("data-examples.md", control)
        data_tocs.append([(depth, normalize(title.removeprefix("sb.")))
                          for depth, title, _ in headings(reference.read_text())
                          if normalize(title.removeprefix("sb.")) in data])
        errors.extend(check_methods(reference, set(), data, language))
        # A file method such as remove should not satisfy the check for a recipe step.
        pages = reference.read_text() + "\n" + control.read_text()
        recipes = docs["recipes.md"].read_text()
        for family, python_name, go_name in helpers:
            guide = recipes if family in {"template", "recipe"} else pages
            name = python_name if language == "python" else go_name
            if not re.search(rf"\b{re.escape(name)}(?:\b|\()", guide):
                errors.append(f"{reference.parent}: missing helper {name}")
        public = control.read_text()
        if language == "python":
            error_type, id_accessors = "CloudApiError", ("exc.request_id", "error.request_id")
        else:
            error_type, id_accessors = "APIError", ("apiErr.RequestID", "apiError.RequestID")
        if error_type not in public or not any(field in public for field in id_accessors):
            errors.append(f"{control}: missing service error and its request ID")
    if len(data_tocs) == 2 and data_tocs[0] != data_tocs[1]:
        errors.append("the data method index differs in order or heading level")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("python_sdk", type=Path)
    parser.add_argument("go_sdk", type=Path)
    args = parser.parse_args()
    issues = audit(args.python_sdk, args.go_sdk)
    if issues:
        raise SystemExit("\n".join(issues))
    print("Paired user guides cover matching tasks, public methods, calls, results and request IDs.")
