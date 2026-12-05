#!/usr/bin/env python3
"""List the Spring endpoints of a project and show which have @GatekeeperProtected.

Usage: python3 list_endpoints.py <project-root> [--json]

Static, approximate reading (does not compile the project). Use it to plan
permissions; the final route count is what the SDK prints in the dry-run log.
"""
import json
import re
import sys
from pathlib import Path

MAPPINGS = {
    "GetMapping": "GET",
    "PostMapping": "POST",
    "PutMapping": "PUT",
    "PatchMapping": "PATCH",
    "DeleteMapping": "DELETE",
    "RequestMapping": None,
}
ANNOTATION = re.compile(r"@(GetMapping|PostMapping|PutMapping|PatchMapping|DeleteMapping|RequestMapping)\b(\s*\(([^)]*)\))?")
PROTECTED = re.compile(r"@GatekeeperProtected\s*\(([^)]*)\)")
CONTROLLER = re.compile(r"@(RestController|Controller)\b")
CLASS_DECL = re.compile(r"\b(class|interface|record)\s+\w+")
METHOD_DECL = re.compile(r"\b(public|protected|private)?\s*[\w<>\[\], ?]+\s+(\w+)\s*\(")


def first_path(args: str) -> str:
    if not args:
        return ""
    m = re.search(r'(?:value|path)\s*=\s*\{?\s*"([^"]*)"', args) or re.search(r'^\s*\{?\s*"([^"]*)"', args)
    return m.group(1) if m else ""


def http_method(name: str, args: str) -> str:
    if MAPPINGS[name]:
        return MAPPINGS[name]
    m = re.search(r"RequestMethod\.(\w+)", args or "")
    return m.group(1) if m else "ANY"


def join(base: str, path: str) -> str:
    full = "/" + "/".join(p.strip("/") for p in (base, path) if p and p.strip("/"))
    return full if full != "" else "/"


def scan_file(path: Path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not CONTROLLER.search(text):
        return []
    base = ""
    endpoints = []
    pending = []  # annotations above the next class or method
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("@"):
            pending.append(stripped)
            continue
        if CLASS_DECL.search(stripped) and not stripped.startswith(("return", "//", "*")):
            # New controller (a file may hold more than one): the prefix comes from the class @RequestMapping.
            block = " ".join(pending)
            base = ""
            for m in ANNOTATION.finditer(block):
                if m.group(1) == "RequestMapping":
                    base = first_path(m.group(3) or "")
            pending = []
            continue
        if pending and METHOD_DECL.search(stripped):
            block = " ".join(pending)
            mapping = ANNOTATION.search(block)
            if mapping:
                prot = PROTECTED.search(block)
                perm = ""
                if prot:
                    pm = re.search(r'permission\s*=\s*("([^"]*)"|[\w.]+)', prot.group(1))
                    perm = (pm.group(2) or pm.group(1)) if pm else "?"
                endpoints.append({
                    "method": http_method(mapping.group(1), mapping.group(3) or ""),
                    "path": join(base, first_path(mapping.group(3) or "")),
                    "handler": METHOD_DECL.search(stripped).group(2),
                    "file": str(path),
                    "protected": bool(prot),
                    "permission": perm,
                })
            pending = []
        elif stripped and not stripped.startswith("//"):
            pending = []
    return endpoints


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    root = Path(sys.argv[1])
    endpoints = []
    for java in root.rglob("*.java"):
        if any(part in {"test", "build", "target", ".gradle"} for part in java.parts):
            continue
        endpoints.extend(scan_file(java))
    endpoints.sort(key=lambda e: (e["path"], e["method"]))
    if "--json" in sys.argv:
        print(json.dumps(endpoints, ensure_ascii=False, indent=2))
        return
    if not endpoints:
        print("No endpoints found in @RestController/@Controller classes.")
        return
    width = max(len(e["path"]) for e in endpoints)
    for e in endpoints:
        status = e["permission"] if e["protected"] else "NOT PROTECTED"
        print(f'{e["method"]:<7} {e["path"]:<{width}}  {status:<35} {e["handler"]}')
    unprotected = sum(1 for e in endpoints if not e["protected"])
    print(f"\n{len(endpoints)} endpoints, {len(endpoints) - unprotected} protected, {unprotected} without @GatekeeperProtected.")


if __name__ == "__main__":
    main()
