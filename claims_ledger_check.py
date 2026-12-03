#!/usr/bin/env python3
"""Claims Ledger Check: every claim a report cites must point to a ledger entry
with a source and a status that permits the wording.

The check is formal. Whether a source supports a claim, and whether a sentence keeps
the meaning the ledger allows, stays with a person. Standard library only.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

#: Source classes and the highest claim strength each may carry (S0 no positive claim,
#: S1 descriptive, S2 bounded inference, S3 governed human evidence, S4 blocked).
MAX_STRENGTH = {
    "VPF": 2,  # verified public fact
    "PA": 1,  # practitioner anecdote
    "SBI": 2,  # source-based inference
    "ASS": 1,  # design assumption
    "HYP": 2,  # falsifiable hypothesis
    "NDC": 1,  # normative design choice
    "AI-QA": 2,  # synthetic internal quality assurance
    "AI-PX": 1,  # synthetic AI proxy assessment
    "UNR": 1,  # unresolved claim
}
CLAIM_ID = r"[A-Z]{2,5}-\d{3}[A-Z]?"
REFERENCE = re.compile(r"\[(" + CLAIM_ID + r"(?:\s*,\s*" + CLAIM_ID + r")*)\]")
HEADERS = {
    "id": ("id",),
    "claim": ("exact claim", "claim"),
    "source_class": ("status / source class", "source class", "status"),
    "strength": ("strength",),
    "evidence": ("current evidence", "evidence", "source"),
    "prohibited": ("prohibited wording", "prohibited"),
}
EMPTY = {"", "-", "—", "none", "n/a", "tbd"}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    severity: str  # error, warning or notice
    rule: str
    message: str


@dataclass
class Claim:
    claim_id: str
    line: int
    classes: tuple[str, ...]
    strengths: tuple[int, ...]
    evidence: str
    prohibited: tuple[str, ...]
    problems: list[str] = field(default_factory=list)


def _norm(text: str) -> str:
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("`", "")
    return re.sub(r"\s+", " ", text).strip().lower()


def _cells(line: str) -> list[str]:
    body = line.strip().removeprefix("|")
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return [cell.replace("\\|", "|").strip() for cell in re.split(r"(?<!\\)\|", body)]


def _phrases(cell: str) -> tuple[str, ...]:
    quoted = re.findall(r"[\u201c\"]([^\u201d\"]+)[\u201d\"]", cell)
    parts = quoted or [part for part in cell.split(";")]
    return tuple(p for p in (_norm(part).strip(" .,") for part in parts) if p and p not in EMPTY)


def parse_ledger(path: Path) -> tuple[dict[str, Claim], list[Finding]]:
    claims: dict[str, Claim] = {}
    findings: list[Finding] = []
    columns: dict[str, int] | None = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.lstrip().startswith("|"):
            columns = None
            continue
        cells = _cells(line)
        names = [_norm(cell) for cell in cells]
        if names and names[0] == "id":
            columns = {}
            for key, options in HEADERS.items():
                for index, name in enumerate(names):
                    if name in options:
                        columns[key] = index
                        break
            continue
        if columns is None or all(set(cell) <= set("-: ") for cell in cells):
            continue
        claim_id = cells[columns["id"]].strip("` ")
        if not re.fullmatch(CLAIM_ID, claim_id):
            continue

        def cell(key: str, cells: list[str] = cells, columns: dict[str, int] = columns) -> str:
            index = columns.get(key)
            return cells[index] if index is not None and index < len(cells) else ""

        classes = tuple(code for code in MAX_STRENGTH if re.search(r"(?<![A-Z-])" + re.escape(code) + r"(?![A-Z-])", cell("source_class")))
        strengths = tuple(int(level) for level in re.findall(r"S([0-4])", cell("strength")))
        claim = Claim(claim_id, number, classes, strengths, cell("evidence"), _phrases(cell("prohibited")))
        if claim_id in claims:
            findings.append(Finding(str(path), number, "error", "ledger.duplicate_id",
                                    f"{claim_id} already appears on line {claims[claim_id].line}"))
            continue
        claims[claim_id] = claim
        if not classes or not strengths:
            missing = "source class" if not classes else "strength"
            claim.problems.append("unknown_code")
            findings.append(Finding(str(path), number, "error", "ledger.unknown_code",
                                    f"{claim_id} has no known {missing} code"))
            continue
        if _norm(claim.evidence) in EMPTY:
            claim.problems.append("missing_source")
            findings.append(Finding(str(path), number, "error", "ledger.missing_source",
                                    f"{claim_id} names no evidence"))
        elif classes == ("VPF",) and "http" not in claim.evidence:
            claim.problems.append("missing_source")
            findings.append(Finding(str(path), number, "error", "ledger.missing_source",
                                    f"{claim_id} is a verified public fact without a public link"))
        top, allowed = max(strengths), max(MAX_STRENGTH[code] for code in classes)
        if top == 4:
            claim.problems.append("status_conflict")
            findings.append(Finding(str(path), number, "error", "ledger.status_conflict",
                                    f"{claim_id} is at strength S4, which is blocked"))
        elif top == 3:
            findings.append(Finding(str(path), number, "warning", "ledger.needs_human_evidence",
                                    f"{claim_id} is at S3; a person confirms the governed human evidence"))
        elif top > allowed:
            claim.problems.append("status_conflict")
            findings.append(Finding(str(path), number, "error", "ledger.status_conflict",
                                    f"{claim_id} is {'/'.join(classes)} at S{top}; this class allows at most S{allowed}"))
    return claims, findings


def check_report(path: Path, claims: dict[str, Claim]) -> tuple[list[Finding], set[str]]:
    findings: list[Finding] = []
    cited: set[str] = set()
    lines = path.read_text(encoding="utf-8").splitlines()
    start = 0
    paragraphs: list[tuple[int, list[str]]] = []
    block: list[str] = []
    for number, line in enumerate(lines + [""], start=1):
        if line.strip():
            if not block:
                start = number
            block.append(line)
        elif block:
            paragraphs.append((start, block))
            block = []
    for first, block in paragraphs:
        text = _norm(" ".join(block))
        for offset, line in enumerate(block):
            for match in REFERENCE.finditer(line):
                number = first + offset
                for claim_id in re.findall(CLAIM_ID, match.group(1)):
                    cited.add(claim_id)
                    claim = claims.get(claim_id)
                    if claim is None:
                        findings.append(Finding(str(path), number, "error", "report.unknown_claim",
                                                f"[{claim_id}] is not in the ledger"))
                        continue
                    if "missing_source" in claim.problems:
                        findings.append(Finding(str(path), number, "error", "report.cites_unsourced",
                                                f"[{claim_id}] has no source in the ledger (line {claim.line})"))
                    if "status_conflict" in claim.problems:
                        findings.append(Finding(str(path), number, "error", "report.cites_conflict",
                                                f"[{claim_id}] has a status the ledger does not allow (line {claim.line})"))
                    for phrase in claim.prohibited:
                        if phrase in text:
                            findings.append(Finding(str(path), number, "error", "report.prohibited_wording",
                                                    f"the paragraph citing [{claim_id}] uses prohibited wording: \"{phrase}\""))
                    if "UNR" in claim.classes:
                        findings.append(Finding(str(path), number, "notice", "report.cites_unresolved",
                                                f"[{claim_id}] is unresolved; a person checks that the sentence states the gap"))
    return findings, cited


def run(ledger: Path, reports: Sequence[Path]) -> list[Finding]:
    claims, findings = parse_ledger(ledger)
    cited: set[str] = set()
    for report in reports:
        more, ids = check_report(report, claims)
        findings += more
        cited |= ids
    for claim_id, claim in claims.items():
        if claim_id not in cited:
            findings.append(Finding(str(ledger), claim.line, "notice", "ledger.unused",
                                    f"{claim_id} is not cited in the checked reports"))
    order = {"error": 0, "warning": 1, "notice": 2}
    return sorted(findings, key=lambda f: (f.path, f.line, order[f.severity], f.rule))


def render_markdown(findings: Sequence[Finding]) -> str:
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    head = [f"### Claims Ledger Check: {'PASS' if errors == 0 else 'FAIL'}", "",
            f"{errors} errors, {warnings} warnings", ""]
    shown = [f for f in findings if f.severity != "notice"]
    if not shown:
        return "\n".join(head + ["Every cited claim has a ledger entry, a source and a permitted status.", ""])
    rows = ["| File | Line | Severity | Rule | Finding |", "|---|---:|---|---|---|"]
    rows += [f"| {Path(f.path).name} | {f.line} | {f.severity} | `{f.rule}` | {f.message.replace('|', '/')} |" for f in shown]
    return "\n".join(head + rows + [""])


def _expand(patterns: Sequence[str]) -> list[Path]:
    paths: list[Path] = []
    for pattern in patterns:
        for item in pattern.split():
            matches = sorted(glob.glob(item, recursive=True)) or [item]
            paths += [Path(match) for match in matches]
    return paths


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that cited claims have a ledger entry, a source and a permitted status.")
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--reports", required=True, nargs="+", help="report files or glob patterns")
    parser.add_argument("--format", choices=("text", "github"), default="text")
    parser.add_argument("--fail-on", choices=("error", "warning", "never"), default="error")
    parser.add_argument("--summary", type=Path, help="also write a Markdown summary to this file")
    args = parser.parse_args(argv)
    reports = _expand(args.reports)
    missing = [str(p) for p in [args.ledger, *reports] if not p.is_file()]
    if missing:
        print("file not found: " + ", ".join(missing), file=sys.stderr)
        return 2
    findings = run(args.ledger, reports)
    for f in findings:
        if args.format == "github":
            print(f"::{f.severity} file={f.path},line={f.line},title={f.rule}::{f.message}")
        elif f.severity != "notice":
            print(f"{f.path}:{f.line}: {f.severity} {f.rule}: {f.message}")
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    print(f"{errors} errors, {warnings} warnings in {len(reports)} report(s)")
    summary = args.summary or (Path(os.environ["GITHUB_STEP_SUMMARY"]) if os.environ.get("GITHUB_STEP_SUMMARY") else None)
    if summary:
        with summary.open("a", encoding="utf-8") as handle:
            handle.write(render_markdown(findings))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
            handle.write(f"errors={errors}\nwarnings={warnings}\n")
    if args.fail_on == "never":
        return 0
    return 1 if errors or (args.fail_on == "warning" and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
