"""Tests: the clean example passes, the broken one shows each fault, and the rules hold."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import claims_ledger_check as clc

EXAMPLES = ROOT / "examples"
HEAD = "| ID | Claim | Source class | Strength | Evidence | Prohibited wording |\n|---|---|---|---|---|---|\n"


def line_of(path: Path, needle: str) -> int:
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if needle in line:
            return number
    raise AssertionError(f"{needle} not in {path}")


def errors(findings: list[clc.Finding]) -> set[tuple[str, int, str]]:
    return {(Path(f.path).name, f.line, f.rule) for f in findings if f.severity == "error"}


class Examples(unittest.TestCase):
    def test_the_clean_example_passes(self) -> None:
        findings = clc.run(EXAMPLES / "clean" / "ledger.md", [EXAMPLES / "clean" / "report.md"])
        self.assertEqual([f for f in findings if f.severity != "notice"], [])

    def test_the_broken_example_shows_each_fault_by_file_line_and_rule(self) -> None:
        ledger, report = EXAMPLES / "broken" / "ledger.md", EXAMPLES / "broken" / "report.md"
        expected = {
            ("ledger.md", line_of(ledger, "| PL-006 |"), "ledger.status_conflict"),
            ("ledger.md", line_of(ledger, "| PL-008 |"), "ledger.missing_source"),
            ("report.md", line_of(report, "[PL-003]"), "report.prohibited_wording"),
            ("report.md", line_of(report, "[PL-006]"), "report.cites_conflict"),
            ("report.md", line_of(report, "[PL-008]"), "report.cites_unsourced"),
            ("report.md", line_of(report, "[PL-009]"), "report.unknown_claim"),
        }
        self.assertEqual(errors(clc.run(ledger, [report])), expected)


class Rules(unittest.TestCase):
    def check(self, ledger: str, report: str) -> list[clc.Finding]:
        folder = Path(tempfile.mkdtemp())
        (folder / "ledger.md").write_text(ledger, encoding="utf-8")
        (folder / "report.md").write_text(report, encoding="utf-8")
        return clc.run(folder / "ledger.md", [folder / "report.md"])

    def test_prohibited_wording_is_found_across_line_breaks_and_case(self) -> None:
        ledger = HEAD + "| AB-001 | x | `AI-QA` | `S2` | Log 1 | “validated in production” |\n"
        found = self.check(ledger, "It is Validated\nin   production [AB-001].\n")
        self.assertIn("report.prohibited_wording", {f.rule for f in found})

    def test_a_duplicate_id_and_an_unknown_code_are_ledger_errors(self) -> None:
        ledger = HEAD + "| AB-001 | x | `NDC` | `S1` | Doc | |\n| AB-001 | y | `NDC` | `S1` | Doc | |\n"
        ledger += "| AB-002 | z | `XYZ` | `S1` | Doc | |\n"
        rules = {f.rule for f in self.check(ledger, "[AB-001] [AB-002]\n") if f.severity == "error"}
        self.assertEqual(rules, {"ledger.duplicate_id", "ledger.unknown_code"})

    def test_s4_is_blocked_and_s3_needs_a_person(self) -> None:
        ledger = HEAD + "| AB-001 | x | `HYP` | `S4` | Doc | |\n| AB-002 | y | `HYP` | `S3` | Doc | |\n"
        found = {(f.severity, f.rule) for f in self.check(ledger, "[AB-001] [AB-002]\n")}
        self.assertIn(("error", "ledger.status_conflict"), found)
        self.assertIn(("warning", "ledger.needs_human_evidence"), found)

    def test_a_verified_public_fact_needs_a_link(self) -> None:
        ledger = HEAD + "| AB-001 | x | `VPF` | `S1` | Annual report, p. 4 | |\n"
        self.assertIn("ledger.missing_source", {f.rule for f in self.check(ledger, "[AB-001]\n")})

    def test_the_ledger_layout_with_more_columns_and_ranges_parses(self) -> None:
        ledger = (
            "| ID | Exact claim | Category | Status / source class | Strength | Current evidence |"
            " Allowed paper wording | Prohibited wording | Confidence |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
            "| CP-005 | x | Scope | `HYP` plus `NDC`; red-team correction | `S0–S1` | Charter, F-01 |"
            " “…” | “is demonstrated” | High |\n"
        )
        claims, findings = clc.parse_ledger(self._file(ledger))
        self.assertEqual(claims["CP-005"].classes, ("HYP", "NDC"))
        self.assertEqual(claims["CP-005"].strengths, (0, 1))
        self.assertEqual(claims["CP-005"].prohibited, ("is demonstrated",))
        self.assertEqual(findings, [])

    def _file(self, text: str) -> Path:
        path = Path(tempfile.mkdtemp()) / "ledger.md"
        path.write_text(text, encoding="utf-8")
        return path


class CommandLine(unittest.TestCase):
    def main(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out):
            code = clc.main(list(args))
        return code, out.getvalue()

    def test_github_format_annotates_file_and_line_and_fails(self) -> None:
        code, out = self.main("--format", "github", "--ledger", str(EXAMPLES / "broken" / "ledger.md"),
                              "--reports", str(EXAMPLES / "broken" / "report.md"))
        self.assertEqual(code, 1)
        self.assertIn("::error file=", out)
        self.assertIn("title=report.unknown_claim", out)
        self.assertIn("6 errors, 0 warnings", out)

    def test_the_clean_example_exits_zero_and_never_mode_always_does(self) -> None:
        code, out = self.main("--ledger", str(EXAMPLES / "clean" / "ledger.md"), "--reports", str(EXAMPLES / "clean" / "rep*.md"))
        self.assertEqual(code, 0)
        self.assertIn("0 errors, 0 warnings in 1 report(s)", out)
        code, _ = self.main("--fail-on", "never", "--ledger", str(EXAMPLES / "broken" / "ledger.md"),
                            "--reports", str(EXAMPLES / "broken" / "report.md"))
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
