#!/usr/bin/env python3
"""Inspect a locally built Vercel artifact before it is uploaded.

Two leak paths are checked, because they fail differently.

1. Packaging. `vercel build` does not apply `.vercelignore`, so the function's
   filePathMap lists the whole project file set. The check reports what is mapped
   and fails when a mapped file holds a credential-shaped value.

2. Build-time inlining. Vite inlines every `VITE_` variable into the browser
   bundle, as CRA does for `REACT_APP_` and Next for `NEXT_PUBLIC_`. A secret in
   one of those never appears in the file map; it is compiled into a JavaScript
   file anyone can download. So the check also audits the public variable names
   and scans the shipped bundle bytes for credential shapes.

Prove the control fails before trusting a pass:
    cp -r .vercel/output /tmp/artifact-planted
    python scripts/test_artifact_check.py
    # expect exit 1, naming the planted file

Run after `vercel build --prod`:
    python scripts/check_deployment_artifact.py
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_PREFIX = re.compile(r"^(VITE_|REACT_APP_|NEXT_PUBLIC_)")

ENV_SHAPED = re.compile(r"(^|/)\.env(\..*)?$|(^|/)env\.(local|production|preview|development)$")
CACHE_SHAPED = re.compile(r"(\.pytest_cache|\.mypy_cache|__pycache__|node_modules)(/|$)")

# Value shapes, not file names. A name is a convention; the value is the secret.
CREDENTIALS = [
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("openai-key", re.compile(r"sk-(?!ant-)(proj-)?[A-Za-z0-9_-]{20,}")),
    ("anthropic-key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("aws-secret-value", re.compile(r"aws_secret_access_key\s*[=:]\s*[\"']?[A-Za-z0-9/+=]{30,}", re.I)),
    ("slack-token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("stripe-live-key", re.compile(r"sk_live_[0-9A-Za-z]{16,}")),
    ("sendgrid-key", re.compile(r"SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("postgres-uri-with-password", re.compile(r"postgres(?:ql)?://[^:/\s]+:[^@\s]{3,}@")),
    ("supabase-service-role", re.compile(r"service_role[\"']?\s*[:,]\s*[\"']?[A-Za-z0-9._-]{20,}")),
    ("vercel-oidc-token", re.compile(r"VERCEL_OIDC_TOKEN\s*[=:]\s*[\"']?[A-Za-z0-9._-]{40,}")),
]
PLACEHOLDER = re.compile(
    r"(change|your|example|placeholder|dummy|sample|localhost|127\.0\.0\.1|xxx|redacted|fake|test-?key)",
    re.I,
)


def placeholderish(text: str) -> bool:
    return bool(PLACEHOLDER.search(text))


def scan_text(name: str, text: str, findings: list):
    for label, pattern in CREDENTIALS:
        for match in pattern.finditer(text):
            window = text[max(0, match.start() - 20): match.end() + 20]
            if placeholderish(window):
                continue
            findings.append((name, label, match.group(0)[:6] + "..."))


def parse_env(path: Path):
    pairs = []
    if not path.is_file():
        return pairs
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        pairs.append((key.strip(), value.strip().strip('"').strip("'")))
    return pairs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact", default=str(ROOT / ".vercel" / "output"))
    args = parser.parse_args()
    output = Path(args.artifact)

    print("== artifact: %s" % output)
    if not output.exists():
        sys.exit("No built artifact. Run: vercel build --prod")

    configs = sorted(output.glob("functions/*/*.func/.vc-config.json"))
    total = 0
    env_files, cache_files, findings = [], [], []
    for config in configs:
        mapping = json.loads(config.read_text()).get("filePathMap", {})
        total += len(mapping)
        print("function %s: %d mapped files" % (config.parent.name, len(mapping)))
        for relative in mapping:
            if ENV_SHAPED.search(relative):
                env_files.append(relative)
            if CACHE_SHAPED.search(relative):
                cache_files.append(relative)
            source = ROOT / relative
            if not source.is_file() or source.resolve() == Path(__file__).resolve():
                continue
            scan_text(relative, source.read_text(encoding="utf-8", errors="ignore"), findings)

    print("mapped files total: %d" % total)
    print("env-shaped files: %d" % len(env_files))
    for name in env_files:
        print("  env: %s" % name)
    print("cache-shaped files: %d" % len(cache_files))

    print("== public build-time variables")
    env_sources = [ROOT / ".vercel" / ".env.production.local", ROOT / ".env.local"]
    env_sources += sorted(ROOT.glob(".env*"))
    seen = set()
    public_count = 0
    for source in env_sources:
        for key, value in parse_env(source):
            if not PUBLIC_PREFIX.match(key) or (source.name, key) in seen:
                continue
            seen.add((source.name, key))
            public_count += 1
            suspect = bool(value) and not placeholderish(value)
            for label, pattern in CREDENTIALS:
                if value and pattern.search(value):
                    findings.append((str(source), "%s in %s" % (label, key), value[:6] + "..."))
                    suspect = False
            print("  %s: %s value_length=%d %s" % (source.name, key, len(value),
                  "SECRET-SHAPED" if suspect and value else "ok"))

    print("== shipped browser bundles")
    bundles = sorted((output / "static").rglob("*.js")) + sorted((output / "static").rglob("*.css"))
    for bundle in bundles:
        scan_text(str(bundle.relative_to(output)), bundle.read_text(encoding="utf-8", errors="ignore"), findings)
    print("bundle files scanned: %d" % len(bundles))
    print("public variables checked: %d" % public_count)
    print("credential-shaped values outside placeholders: %d" % len(findings))
    for name, label, fragment in findings:
        print("  MATCH %s [%s] value starting %s" % (name, label, fragment))

    if findings:
        print("FAIL: a secret-shaped value would ship.")
        return 1
    print("PASS: no credential-shaped value in the mapped files, the public variables or the shipped bundles.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
