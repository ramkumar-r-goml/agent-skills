#!/usr/bin/env python3
"""Find HIPAA-relevant signals in a codebase. Standard library only.

Usage: python3 scripts/scan_signals.py PATH [--json] [--max-signals N]

Prints an inventory (stack, AWS services, routes, control markers) and a list of
signals. A signal is a lead for the agent to read in context, not a finding.
The script never prints the matched line, so no secret or PHI value is copied
into a report or a terminal. Add `hipaa-ignore` in a comment on a line to
suppress a signal there.
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build", ".next",
             ".terraform", "vendor", "site-packages", ".mypy_cache", ".pytest_cache", "coverage"}
CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".kt", ".go", ".rb", ".cs", ".php",
            ".tf", ".yml", ".yaml", ".json", ".toml", ".env", ".sh", ".sql", ".html", ".cfg", ".ini"}
MAX_BYTES = 1_000_000

PHI = (r"patient|mrn|ssn|social_?security|dob|date_?of_?birth|birth_?date|diagnos|icd_?10|"
       r"medication|prescription|insurance|member_?id|beneficiary|npi|health_?record|"
       r"clinical|\bphi\b|ehr|fhir")
LOG = r"(?:logger|logging|log|console|print|println|Log)\b[.\w]*\s*\("

# (id, domain, severity, regex, only_ext or None)
RULES = [
    ("LOG-PHI", "audit-and-logging", "high", r"%s[^\n]*(?:%s)" % (LOG, PHI), None),
    ("LOG-PAYLOAD", "audit-and-logging", "medium",
     r"%s[^\n]*\b(?:request\.(?:body|json|data)|req\.body|payload|event\b|prompt|completion)" % LOG, None),
    ("TLS-PLAIN-HTTP", "transmission-security", "high",
     r"""['"]http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|host\.docker|[\w.-]*example\.|www\.w3\.org|schemas\.)""", None),
    ("TLS-VERIFY-OFF", "transmission-security", "high",
     r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['\"]?0|InsecureSkipVerify\s*:\s*true|CERT_NONE", None),
    ("SECRET-LITERAL", "secrets", "high",
     r"""AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"""
     r"""(?i:(?:api[_-]?key|secret|passw(?:or)?d|token|client_secret)\w*)\s*[:=]\s*['"](?!\s*['"])(?![^'"]*(?:\$\{|<|your_|xxx|example|placeholder|os\.environ|process\.env))[^'"\n]{8,}['"]""", None),
    ("WEAK-CRYPTO", "encryption", "medium",
     r"hashlib\.(?:md5|sha1)\(|createHash\(\s*['\"](?:md5|sha1)|\bDES\b|\bRC4\b|AES/ECB|MODE_ECB|\bECB\b", None),
    ("CORS-WILDCARD", "access-control", "medium",
     r"""allow_origins\s*=\s*\[\s*['"]\*['"]|Access-Control-Allow-Origin['"]?\s*[:,]\s*['"]\*|origin\s*:\s*['"]\*['"]|CORS_ALLOW_ALL_ORIGINS\s*=\s*True""", None),
    ("DEBUG-ON", "application-security", "medium",
     r"\bDEBUG\s*=\s*True|app\.run\([^)]*debug\s*=\s*True|NODE_ENV\s*=\s*['\"]?development", None),
    ("SQL-STRING-BUILD", "integrity", "medium",
     r"""execute\(\s*f['"]|execute\([^)\n]*['"]\s*%\s|execute\([^)\n]*\.format\(|query\(\s*`[^`]*\$\{""", None),
    ("PHI-IN-URL", "audit-and-logging", "medium",
     r"""\?[^'"\s]*(?:ssn|mrn|dob|patient_?id|birth)[^'"\s]*=""", None),
    ("IAC-OPEN-CIDR", "access-control", "medium", r"0\.0\.0\.0/0", {".tf", ".yml", ".yaml", ".json"}),
    ("IAC-NOT-ENCRYPTED", "encryption", "high",
     r"""storage_encrypted\s*=\s*false|encrypted\s*=\s*false|acl\s*=\s*['"]public-read|publicly_accessible\s*=\s*true|PubliclyAccessible['"]?\s*:\s*true|BlockPublicAcls['"]?\s*[:=]\s*false""", {".tf", ".yml", ".yaml", ".json"}),
    ("LLM-PHI-IN-PROMPT", "llm", "high",
     r"(?:prompt|messages|invoke_model|converse|InvokeModel|completions?\.create|content)[^\n]*(?:%s)" % PHI, {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go"}),
    ("LLM-THIRD-PARTY", "llm", "medium",
     r"api\.openai\.com|generativelanguage\.googleapis\.com|api\.anthropic\.com|api\.cohere|api\.mistral\.ai|huggingface\.co/api|import openai|from openai|require\(['\"]openai", None),
    ("LLM-LOGS-IO", "llm", "medium",
     r"%s[^\n]*\b(?:prompt|completion|llm_?response|model_?output|messages)\b" % LOG, None),
]

ROUTE = re.compile(r"""@(?:app|router|api|bp|blueprint)\.(?:get|post|put|patch|delete|route)\(|"""
                   r"""\b(?:app|router)\.(?:get|post|put|patch|delete)\(\s*['"`/]|@(?:Get|Post|Put|Patch|Delete|Controller)\(|"""
                   r"""@RequestMapping|@(?:Get|Post|Put|Delete)Mapping""")
AUTH = re.compile(r"Depends\(|Security\(|login_required|jwt|authenticate|verifyToken|authorize|@UseGuards|passport|requireAuth|"
                  r"Authorization|bearer|@PreAuthorize|@Secured|auth_required|isAuthenticated|cognito|oauth", re.I)
MARKERS = {
    "audit": re.compile(r"audit[_-]?(?:log|trail|event)|AuditLog|write_audit|log_access", re.I),
    "encryption": re.compile(r"\bkms\b|encrypt|SSEAlgorithm|ServerSideEncryption|storage_encrypted|fernet|aes[-_]?gcm", re.I),
    "mfa": re.compile(r"\bmfa\b|\btotp\b|multi[-_]?factor|software_token", re.I),
    "session-timeout": re.compile(r"session[_-]?timeout|idle[_-]?timeout|auto[_-]?logoff|expires_?in|max_?age|ACCESS_TOKEN_EXPIRE", re.I),
    "rbac": re.compile(r"\brole\b|\brbac\b|permission|scope|policy", re.I),
    "unique-user-id": re.compile(r"user_?id|sub\b|principal", re.I),
    "retention": re.compile(r"retention|ttl|expir(?:e|ation)|lifecycle|purge|hard_?delete", re.I),
    "integrity": re.compile(r"checksum|sha256|hmac|signature|etag|version(?:ing)?", re.I),
}
STACK_FILES = {
    "requirements.txt": "python", "pyproject.toml": "python", "package.json": "node", "pom.xml": "java",
    "build.gradle": "java", "go.mod": "go", "Gemfile": "ruby", "composer.json": "php",
    "Dockerfile": "docker", "docker-compose.yml": "docker", "serverless.yml": "serverless", "template.yaml": "sam/cloudformation",
}
FRAMEWORKS = {"fastapi": "FastAPI", "flask": "Flask", "django": "Django", "express": "Express", "@nestjs": "NestJS",
              "next": "Next.js", "react": "React", "vue": "Vue", "spring": "Spring", "streamlit": "Streamlit",
              "boto3": "boto3", "langchain": "LangChain", "llama": "LlamaIndex"}
AWS_PY = re.compile(r"""boto3\.(?:client|resource)\(\s*['"]([\w-]+)['"]""")
AWS_JS = re.compile(r"@aws-sdk/client-([\w-]+)")
AWS_TF = re.compile(r'resource\s+"aws_(\w+?)_', re.I)


def walk(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
        for fn in sorted(fns):
            path = os.path.join(dp, fn)
            ext = os.path.splitext(fn)[1].lower()
            if ext in CODE_EXT or fn in STACK_FILES or fn.startswith(".env"):
                try:
                    if os.path.getsize(path) <= MAX_BYTES:
                        yield path, ext
                except OSError:
                    continue


def scan(root, max_signals=500):
    root = os.path.abspath(root)
    stack, frameworks, services = set(), set(), set()
    markers = {k: 0 for k in MARKERS}
    routes, signals = [], []
    compiled = [(i, d, s, re.compile(rx, re.I if i.startswith("LLM") or i == "LOG-PHI" else 0), ext) for i, d, s, rx, ext in RULES]
    files = 0
    for path, ext in walk(root):
        rel = os.path.relpath(path, root)
        base = os.path.basename(path)
        if base in STACK_FILES:
            stack.add(STACK_FILES[base])
        try:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
        except OSError:
            continue
        files += 1
        low = text.lower()
        if base in ("requirements.txt", "pyproject.toml", "package.json", "pom.xml", "build.gradle"):
            for key, name in FRAMEWORKS.items():
                if key in low:
                    frameworks.add(name)
        for rx in (AWS_PY, AWS_JS, AWS_TF):
            services.update(m.lower() for m in rx.findall(text))
        for k, rx in MARKERS.items():
            markers[k] += len(rx.findall(text))
        route_lines = [n for n, line in enumerate(text.splitlines(), 1) if ROUTE.search(line)]
        if route_lines:
            routes.append({"file": rel, "routes": len(route_lines), "auth_marker_in_file": bool(AUTH.search(text))})
        is_test = bool(re.search(r"(^|/)(tests?|__tests__|spec|fixtures?|mocks?)(/|$)|\.(test|spec)\.", rel))
        for n, line in enumerate(text.splitlines(), 1):
            if "hipaa-ignore" in line or len(line) > 2000:
                continue
            for rid, domain, sev, rx, only in compiled:
                if only and ext not in only:
                    continue
                if rx.search(line):
                    signals.append({"rule": rid, "domain": domain, "severity": sev, "file": rel, "line": n,
                                    "in_tests": is_test})
    signals.sort(key=lambda s: ({"high": 0, "medium": 1, "low": 2}[s["severity"]], s["file"], s["line"]))
    counts = {}
    for s in signals:
        counts[s["rule"]] = counts.get(s["rule"], 0) + 1
    return {
        "root": root, "files_scanned": files, "stack": sorted(stack), "frameworks": sorted(frameworks),
        "aws_services": sorted(services), "route_files": routes, "control_markers": markers,
        "signal_counts": counts, "signals": signals[:max_signals], "signals_truncated": max(0, len(signals) - max_signals),
        "note": "Signals are leads. Read each in context. Matched lines are not printed, by design.",
    }


def render(result):
    out = ["Root: %s (%d files scanned)" % (result["root"], result["files_scanned"]),
           "Stack: %s" % (", ".join(result["stack"] + result["frameworks"]) or "not detected"),
           "AWS services seen: %s" % (", ".join(result["aws_services"]) or "none"),
           "Control markers (match counts): " + ", ".join("%s=%d" % kv for kv in result["control_markers"].items()),
           ""]
    no_auth = [r for r in result["route_files"] if not r["auth_marker_in_file"]]
    out.append("Route files: %d (%d with no auth marker in the file; auth may sit in middleware or a router)" %
               (len(result["route_files"]), len(no_auth)))
    for r in no_auth[:15]:
        out.append("  - %s (%d routes)" % (r["file"], r["routes"]))
    out += ["", "Signal counts: " + (", ".join("%s=%d" % kv for kv in sorted(result["signal_counts"].items())) or "none"), ""]
    for s in result["signals"][:80]:
        out.append("%-6s %-18s %s:%d%s" % (s["severity"], s["rule"], s["file"], s["line"], " (tests)" if s["in_tests"] else ""))
    if len(result["signals"]) > 80 or result["signals_truncated"]:
        out.append("... use --json for the full list")
    out += ["", result["note"]]
    return "\n".join(out)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    max_signals = 500
    if "--max-signals" in argv:
        i = argv.index("--max-signals")
        try:
            max_signals = int(argv[i + 1])
        except (IndexError, ValueError):
            print("--max-signals needs a number", file=sys.stderr)
            return 2
        del argv[i:i + 2]
    argv = [a for a in argv if a != "--json"]
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print("usage: scan_signals.py PATH [--json] [--max-signals N]", file=sys.stderr)
        return 2
    result = scan(argv[0], max_signals)
    print(json.dumps(result, indent=2) if as_json else render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
