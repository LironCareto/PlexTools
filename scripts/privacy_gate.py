#!/usr/bin/env python3
"""Local publication gate. Diagnostics never echo matched values or paths."""
import argparse
import ipaddress
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

SUFFIXES = {".log", ".tsv", ".csv", ".jsonl", ".db", ".sqlite", ".sqlite3", ".bak", ".pyc",
            ".db-wal", ".db-shm", ".sqlite-wal", ".sqlite-shm"}
NAMES = {"config.json", "plextools.json", "mp4-normalizer.json", ".env"}
PATTERNS = (
    ("private key", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
    ("credential token", r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{30,})\b"),
    ("credential literal", r"""(?im)\b(?:password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret)\s*['"]?\s*[:=]\s*['"][^'"\r\n]{8,}['"]"""),
    ("personal filesystem path", r"(?i)(?:/(?:home|Users)/[^/\s]+/|/volume[0-9]+/|[A-Z]:[\\/]+Users[\\/]+[^\\/\s]+[\\/])"),
)
IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
NETWORKS = tuple(ipaddress.ip_network(n) for n in ("10." + "0.0.0/8", "172." + "16.0.0/12", "192." + "168.0.0/16"))
MAX_BYTES = 5 * 1024 * 1024


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL)


def private_rules():
    path = Path(os.fsdecode(git("rev-parse", "--git-path", "privacy-deny.txt").rstrip(b"\r\n")))
    if not path.exists():
        return ()
    return tuple(line.strip().casefold() for line in path.read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.lstrip().startswith("#"))


def inspect(path, data, rules=()):
    findings = set()
    p = PurePosixPath(path)
    name = p.name.casefold()
    if (name in NAMES or (name.startswith(".env.") and name != ".env.example")
            or p.suffix.casefold() in SUFFIXES
            or any(part.casefold() in {"logs", "reports", "__pycache__", ".venv"} for part in p.parts)
            or name.endswith(".review.json")
            or re.match(r"(?:dryrun|maintenance-|residues-|renames-).*\.txt$", name)):
        findings.add("runtime artifact")
    if len(data) > MAX_BYTES or b"\0" in data:
        findings.add("binary or oversized content")
        return findings
    try:
        body = data.decode("utf-8")
    except UnicodeDecodeError:
        findings.add("non-UTF-8 content")
        return findings
    text = path + "\n" + body
    for label, pattern in PATTERNS:
        if re.search(pattern, text):
            findings.add(label)
    for match in IP.finditer(text):
        try:
            ip = ipaddress.ip_address(match.group())
        except ValueError:
            continue
        if any(ip in net for net in NETWORKS):
            findings.add("private IPv4 address")
    if any(rule in text.casefold() for rule in rules):
        findings.add("private local rule")
    return findings


def paths(raw):
    return [os.fsdecode(p) for p in raw.split(b"\0") if p]


def scan_entries(entries, rules):
    count = 0
    for path, data in entries:
        findings = inspect(path, data, rules)
        if findings:
            count += 1
            print("Blocked item {}: {}".format(count, ", ".join(sorted(findings))), file=sys.stderr)
    return count


def staged():
    for path in paths(git("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z")):
        yield path, git("show", ":" + path)


def snapshot(ref):
    for path in paths(git("ls-tree", "-r", "--name-only", "-z", ref)):
        yield path, git("show", ref + ":" + path)


def commit_entries(ref):
    yield "<commit message>", git("show", "-s", "--format=%B", ref)
    yield from snapshot(ref)


def outgoing(lines):
    commits = set()
    for line in lines:
        local_ref, local_sha, remote_ref, remote_sha = line.split()
        if set(local_sha) == {"0"}:
            continue
        args = ["rev-list", local_sha]
        if set(remote_sha) != {"0"}:
            args.append("^" + remote_sha)
        commits.update(git(*args).decode().splitlines())
    for ref in sorted(commits):
        yield from commit_entries(ref)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("staged", "snapshot", "outgoing", "commit", "message"))
    parser.add_argument("ref", nargs="?", default="HEAD")
    args = parser.parse_args()
    try:
        rules = private_rules()
        entries = {"staged": lambda: staged(), "snapshot": lambda: snapshot(args.ref),
                   "outgoing": lambda: outgoing(sys.stdin), "commit": lambda: commit_entries(args.ref),
                   "message": lambda: [("<commit message>", Path(args.ref).read_bytes())]}[args.mode]()
        count = scan_entries(entries, rules)
    except (OSError, ValueError, subprocess.SubprocessError):
        print("Privacy gate failed to complete; publication blocked.", file=sys.stderr)
        return 2
    if count:
        print("Privacy gate blocked {} item(s). Review locally.".format(count), file=sys.stderr)
        return 1
    print("Privacy gate passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
