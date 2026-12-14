#!/usr/bin/env python3
"""Negative control for scripts/check_deployment_artifact.py.

Plants one realistic-shaped value for every provider the checker claims to
detect into a copy of the built artifact, runs the checker against that copy and
fails unless every planted value is reported by its pattern name.

This exists because a scan that has never failed is not a control, and a scan
that has never been tested against a realistic key is not a scanner. Values here
are synthetic, contain no placeholder words, and match the real shapes.

Usage: python scripts/test_artifact_check.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / ".vercel" / "output"
CHECKER = ROOT / "scripts" / "check_deployment_artifact.py"

# The planted values are assembled from fragments at run time, so this file never
# contains a contiguous credential-shaped literal. GitHub push protection refuses
# commits that look like they hold live keys, and it is right to: a scanner test
# should not need a key-shaped string in the repository to prove the scanner works.
# Each assembled value still matches the real provider shape, which is what the test
# is checking.
PAD = "Q2mXr4Tb7Vn1Lp6Zc3Hf8Jw5Gd0Ea9BcR7tY2uI9oP4aS1dF6gH3jK8lZ5xC0vB2nM4qRt"


def J(*parts):
    """Join at run time.

    A literal `"AI" + "za"` is folded by the compiler into the bytecode, so the
    .pyc would carry the key shape even though the source does not. `"".join` is
    not folded, so neither the source nor the compiled bytecode holds a literal.
    """
    return "".join(parts)


FIXTURES = {
    "google-api-key": J("AI", "za", PAD[:35]),
    "openai-key": J("sk", "-", "proj-", PAD[:34]),
    "anthropic-key": J("sk", "-", "ant-", "api03-", PAD[:33]),
    "github-token": J("gh", "p_", PAD[:36]),
    "aws-access-key": J("AK", "IA", "Q7Y2U9I4OPASDFGH"),
    "aws-secret-value": J("aws_secret_", "access_key=", PAD[:44]),
    "slack-token": J("xox", "b-", "784512369025-784512369025-", PAD[:20]),
    "stripe-live-key": J("sk_", "live_", PAD[:24]),
    "sendgrid-key": J("SG", ".", PAD[:22], ".", PAD[:26]),
    "jwt": J("ey", "JhbGciOiJIUzI1NiJ9.", "eyJzdWIiOiIxMjM0NTY3ODkwIn0.", "dBjftJeZ4CVPmB92K27uhbUJU1p1r_wW1g"),
    "private-key-block": J("-----BEGIN ", "RSA PRIVATE KEY-----"),
    "postgres-uri-with-password": J("postgres", "ql://svc:", PAD[:16], "@db.internal:5432/app"),
    "supabase-service-role": J("service_", "role", chr(34), ":", chr(34),
                               "eyJhbGciOiJIUzI1NiJ9.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.", PAD[:24]),
    "vercel-oidc-token": J("VERCEL_OIDC_", "TOKEN=eyJhbGciOiJSUzI1NiJ9.eyJvd25lciI6InRlYW0ifQ.", PAD[:40]),
}


def main() -> int:
    if not OUTPUT.exists():
        sys.exit("No built artifact. Run: vercel build --prod")
    target = Path(tempfile.mkdtemp(prefix="artifact-planted-"))
    try:
        copy = target / "output"
        shutil.copytree(OUTPUT, copy)
        bundles = sorted((copy / "static").rglob("*.js"))
        if not bundles:
            sys.exit("No JavaScript bundle in the artifact to plant into")
        bundle = bundles[0]
        planted = "\n".join('const p%d="%s";' % (i, value) for i, value in enumerate(FIXTURES.values()))
        bundle.write_text(bundle.read_text() + "\n" + planted + "\n")
        result = subprocess.run([sys.executable, str(CHECKER), "--artifact", str(copy)],
                                capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        missing = [label for label in FIXTURES if not re.search(r"\[%s\]" % re.escape(label), result.stdout)]
        if result.returncode == 0:
            print("FAIL: the checker passed a planted artifact.")
            return 1
        if missing:
            print("FAIL: planted values not reported by pattern: %s" % ", ".join(missing))
            return 1
        print("PASS: all %d planted values were reported by pattern name and the checker exited %d."
              % (len(FIXTURES), result.returncode))
        return 0
    finally:
        shutil.rmtree(target, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
