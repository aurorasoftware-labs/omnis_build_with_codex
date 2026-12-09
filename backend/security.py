"""Scoped deterministic source checks. This is not a comprehensive security audit."""
import ast
import re


def inspect_changes(patch: dict) -> dict:
    findings = []
    checked = []
    for change in patch["changes"]:
        path, content = change["path"], change["after"]
        checked.append(path)
        for line_no, line in enumerate(content.splitlines(), 1):
            if re.search(r"(?:AIza[\w-]{30,}|sk-[A-Za-z0-9_-]{24,}|ghp_[A-Za-z0-9]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)", line):
                findings.append({"path": path, "line": line_no, "severity": "high", "rule": "potential-secret",
                                 "message": "Possible credential or private key material detected; value omitted."})
        if not path.endswith(".py"):
            continue
        try:
            tree = ast.parse(content)
        except SyntaxError as exc:
            findings.append({"path": path, "line": exc.lineno, "severity": "high", "rule": "syntax-error", "message": "Changed Python source does not parse."})
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = (node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else "")
            rule = None
            if name in {"eval", "exec", "system"}:
                rule = ("high", "dynamic-execution", "Dynamic code or shell execution requires manual review.")
            elif name in {"load", "loads"} and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id in {"pickle", "marshal"}:
                rule = ("high", "unsafe-deserialization", "Untrusted deserialization can execute code.")
            elif any(k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True for k in node.keywords):
                rule = ("high", "shell-true", "Subprocess shell execution expands the command-injection surface.")
            elif any(k.arg == "verify" and isinstance(k.value, ast.Constant) and k.value.value is False for k in node.keywords):
                rule = ("medium", "tls-disabled", "TLS certificate verification is disabled.")
            if rule:
                severity, code, message = rule
                findings.append({"path": path, "line": node.lineno, "severity": severity, "rule": code, "message": message})
    return {"scope": "Changed source only: syntax, common dynamic execution, unsafe deserialization, TLS bypass and secret patterns.",
            "checks": ["python-ast", "dangerous-call-patterns", "secret-patterns"], "files_checked": checked,
            "findings": findings, "dependency_scan": "NOT_RUN",
            "limitations": ["Pattern checks can miss vulnerabilities and report false positives.",
                            "Authentication, authorization, dependency advisories and full OWASP coverage require separate checks."]}
