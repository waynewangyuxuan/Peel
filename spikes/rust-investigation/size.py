import subprocess
import sys
from collections import defaultdict
from pathlib import Path

CODE = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".mts": "TypeScript", ".cts": "TypeScript",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".rs": "Rust", ".swift": "Swift", ".kt": "Kotlin", ".c": "C", ".h": "C",
    ".cpp": "C++", ".cc": "C++", ".m": "ObjC", ".mm": "ObjC", ".zig": "Zig", ".go": "Go",
}
TEST_MARKS = (".test.", ".spec.", "/__tests__/", "/test/", "/tests/", "/e2e/", "/fixtures/", "-testing/")
GENERATED_MARKS = (".gen.", ".generated.", "/generated/", "/vendor/", "/third-party", "routeTree")


def area(path: str) -> str:
    parts = path.split("/")
    if parts[0] in ("apps", "packages", "native") and len(parts) > 2:
        return "/".join(parts[:2])
    return parts[0] if len(parts) > 1 else "(root)"


def kind(path: str) -> str:
    if any(m in path for m in GENERATED_MARKS):
        return "generated"
    if any(m in path for m in TEST_MARKS):
        return "test"
    return "source"


def main(repo: Path) -> None:
    files = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
    lines = defaultdict(int)
    count = defaultdict(int)
    for rel in files:
        lang = CODE.get(Path(rel).suffix)
        if lang is None:
            continue
        try:
            n = (repo / rel).read_bytes().count(b"\n")
        except OSError:
            continue
        key = (area(rel), lang, kind(rel))
        lines[key] += n
        count[key] += 1
    print("area\tlanguage\tkind\tfiles\tlines")
    for key in sorted(lines, key=lambda k: -lines[k]):
        print("\t".join([*key, str(count[key]), str(lines[key])]))


main(Path(sys.argv[1]))
