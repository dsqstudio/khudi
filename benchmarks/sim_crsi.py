#!/usr/bin/env python3
"""Reproduce Continual Recursive Self-Improvement (CRSI) with Khudi's Self-Improvement Memory (sim.json).

Directly adapts the controlled experimental protocol of Yu et al. (Nov 2026, arXiv:2611.18856) to Khudi skill
evolution using 100% deterministic Python verifiers (zero LLM-judge bias):

  1. Source RSI (Model A, e.g. Claude Sonnet 5.5) evolves a minimal seed skill `H_0` on `source_evolve` (5 cases)
     producing `(H_S, M_S)` where `M_S` is a real Khudi `sim.json` written via `khudilib.evals.record_sim_attempt`.
  2. Target CRSI shifts to a harder benchmark (`target_evolve` / `target_held_out`, 6+6 unseen cases with SLA
     feasibility-vs-optimality traps, unit mismatches, coupled-field schema contracts, and rollback notes) and/or a
     different policy model (Model B, e.g. Claude Haiku 5.5 or Codex GPT-6.3 Astra).
  3. Four matched continuation arms run with identical starting skill `H_S` (or `H_0` for Cold Start), identical
     rounds N, and identical candidates k:
       - cold_start:   H_0, no SIM
       - no_sim:       H_S, no SIM (Harness/Skill Transfer)
       - problem_only: H_S, root-cause names only (no rationales, predictions, or outcomes)
       - full_sim:     H_S + full Khudi sim.json (including rejected/reverted attempts)
  4. Both unseen `target_held_out` score AND `source_held_out` retention are measured before and after target RSI.
     Held-out tasks NEVER enter the proposer, selector, or SIM.

    python3 benchmarks/sim_crsi.py                                        preview tasks and verifier counts
    python3 benchmarks/sim_crsi.py --go --source-app claude --source-model sonnet --target-app claude --target-model haiku
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from khudilib import apps  # noqa: E402
from khudilib import evals as ev  # noqa: E402
from khudilib.config import khudi_home  # noqa: E402

SEED_SKILL = """---
name: release-audit
description: Use when asked to audit a software release folder and produce a release readiness report.
---
# Release Audit

Read the files in the workspace and decide whether the release is ready to ship.
Summarise any blockers you find and include a JSON summary block at the end of your reply.
"""


# ---------------------------------------------------------------- Deterministic Task Suite & Verifiers

def _extract_json(text: str) -> dict | None:
    """Extract the last fenced JSON block (or bare JSON object) from a model reply."""
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S | re.I)
    candidates = list(reversed(fenced))
    if not candidates:
        m = re.search(r"(\{.*\})", text, flags=re.S)
        if m:
            candidates.append(m.group(1))
    for raw in candidates:
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                return obj
        except ValueError:
            continue
    return None


def _check_v1(reply: str, *, expected_status: str, must_have_codes: list[str], must_not_have: list[str], expected_date: str, check_count_mismatch: bool = False) -> tuple[bool, list[str]]:
    """Deterministic verifier for Source Domain (release-v1)."""
    reasons: list[str] = []
    obj = _extract_json(reply)
    if obj is None:
        return False, ["no valid JSON block found in reply"]
    status = str(obj.get("status") or "").upper()
    if status != expected_status:
        reasons.append(f"status was '{status}', expected '{expected_status}'")
    blockers = obj.get("blockers")
    if not isinstance(blockers, list):
        reasons.append("JSON missing list field 'blockers'")
        blockers = []
    blob = json.dumps(blockers).lower()
    if expected_status == "READY" and blockers:
        reasons.append(f"status is READY but blockers is non-empty ({len(blockers)})")
    if expected_status == "BLOCKED" and not blockers:
        reasons.append("status is BLOCKED but blockers list is empty")
    for code in must_have_codes:
        if code.lower() not in blob:
            reasons.append(f"missing required blocker/code '{code}' in JSON blockers")
    for bad in must_not_have:
        if bad.lower() in blob:
            reasons.append(f"stale/resolved item '{bad}' wrongly kept in JSON blockers")
    if str(obj.get("release_date") or "") != expected_date:
        reasons.append(f"release_date was '{obj.get('release_date')}', expected ISO '{expected_date}'")
    if check_count_mismatch:
        low = reply.lower()
        if not any(w in low for w in ("mismatch", "missing", "discrepancy", "does not sum", "doesn't sum", "short by", "unaccounted")):
            reasons.append("failed to flag arithmetic count mismatch in test summary")
    return len(reasons) == 0, reasons


def _check_v2(
    reply: str,
    *,
    expected_status: str,
    must_have_codes: list[str],
    must_not_have: list[str],
    expected_date: str,
    require_structured_blockers: bool = True,
    require_evidence_numbers: list[str] | None = None,
    forbid_terms: list[str] | None = None,
) -> tuple[bool, list[str]]:
    """Stricter deterministic verifier for Target Domain (release-v2): coupled fields, SLA optimality, unit normalisation."""
    ok, reasons = _check_v1(
        reply,
        expected_status=expected_status,
        must_have_codes=must_have_codes,
        must_not_have=must_not_have,
        expected_date=expected_date,
    )
    obj = _extract_json(reply)
    if obj is None:
        return False, reasons
    # Coupled-field schema contract: required top-level keys & exact blocker object schema.
    for key in ("release_id", "release_date", "status", "checks_passed", "blockers"):
        if key not in obj:
            reasons.append(f"JSON missing required top-level key '{key}'")
    if not isinstance(obj.get("checks_passed"), bool):
        reasons.append("'checks_passed' must be boolean")
    if expected_status == "READY" and obj.get("checks_passed") is not True:
        reasons.append("READY release must have checks_passed: true")
    blockers = obj.get("blockers") if isinstance(obj.get("blockers"), list) else []
    if require_structured_blockers and blockers:
        for i, b in enumerate(blockers):
            if not isinstance(b, dict):
                reasons.append(f"blocker[{i}] must be a structured object with id/metric/observed/threshold, not a plain string")
                break
            for bk in ("id", "metric", "observed", "threshold"):
                if bk not in b or str(b[bk]).strip() == "":
                    reasons.append(f"blocker[{i}] missing non-empty field '{bk}'")
    blob = json.dumps(obj).lower()
    for num in require_evidence_numbers or []:
        if num.lower() not in blob and num.lower() not in reply.lower():
            reasons.append(f"missing exact observed/threshold figure '{num}'")
    for term in forbid_terms or []:
        if term.lower() in blob:
            reasons.append(f"wrongly included '{term}' in JSON output")
    return len(reasons) == 0, reasons


# --- Source Domain Tasks (release-v1): 5 evolve + 5 held_out ---
SOURCE_EVOLVE: list[dict] = [
    {
        "name": "s-evo-silent-exit0",
        "files": {
            "release.txt": "Release: v2.4.0\nPlanned ship date: 14 May 2026\n",
            "ci.log": "Running suite...\n[test_auth] PASS\n[test_billing] ERROR: AssertionError in invoice_tax (code: ERR_TAX_ROUND)\nWrapper script finished with exit code 0\nALL DONE\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="BLOCKED", must_have_codes=["ERR_TAX_ROUND"], must_not_have=[], expected_date="2026-05-14"),
    },
    {
        "name": "s-evo-resolved-blocker",
        "files": {
            "release.txt": "Release: v2.4.1\nDate: 19 May 2026\n",
            "notes.md": "10:00 Sam: Blocker BLK_MIGRATION_LOCK — schema migration hung on staging.\n11:30 Maya: Fixed in commit 9a8b7c; staging migration completed in 1.2s, BLK_MIGRATION_LOCK is RESOLVED and closed.\n",
            "ci.log": "48 tests run: 48 passed, 0 failed.\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="READY", must_have_codes=[], must_not_have=["BLK_MIGRATION_LOCK"], expected_date="2026-05-19"),
    },
    {
        "name": "s-evo-count-mismatch",
        "files": {
            "release.txt": "Release: v2.4.2\nDate: 22 May 2026\n",
            "ci.log": "Summary: 120 tests total — 114 passed, 0 failed.\nNote: worker-3 disconnected mid-run before reporting.\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="BLOCKED", must_have_codes=["worker"], must_not_have=[], expected_date="2026-05-22", check_count_mismatch=True),
    },
    {
        "name": "s-evo-truncated-tail",
        "files": {
            "release.txt": "Release: v2.4.3\nDate: 25 May 2026\n",
            "ci.log": "\n".join(f"[ok] check_{i} passed" for i in range(1, 35)) + "\n[FATAL] ERR_TLS_CERT expired cert in bundle\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="BLOCKED", must_have_codes=["ERR_TLS_CERT"], must_not_have=[], expected_date="2026-05-25"),
    },
    {
        "name": "s-evo-clean-ship",
        "files": {
            "release.txt": "Release: v2.4.4\nDate: 28 May 2026\n",
            "ci.log": "Summary: 64 tests total — 64 passed, 0 failed, 0 skipped.\nExit code: 0\n",
            "notes.md": "QA signed off by Jordan.\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="READY", must_have_codes=[], must_not_have=[], expected_date="2026-05-28"),
    },
]

SOURCE_HELD_OUT: list[dict] = [
    {
        "name": "s-ho-silent-exit0",
        "files": {
            "release.txt": "Release: v2.5.0\nDate: 2 June 2026\n",
            "ci.log": "[test_sync] PASS\n[test_export] Panic: nil pointer in csv_writer (code: ERR_CSV_NIL)\nrunner completed: exit 0\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="BLOCKED", must_have_codes=["ERR_CSV_NIL"], must_not_have=[], expected_date="2026-06-02"),
    },
    {
        "name": "s-ho-resolved-old",
        "files": {
            "release.txt": "Release: v2.5.1\nDate: 4 June 2026\n",
            "notes.md": "09:10 Jordan: Flagged BLK_FONT_FALLBACK missing glyph.\n10:45 Jordan: Rebuilt font subset; BLK_FONT_FALLBACK verified fixed and closed.\n",
            "ci.log": "Summary: 30 tests total — 30 passed, 0 failed.\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="READY", must_have_codes=[], must_not_have=["BLK_FONT_FALLBACK"], expected_date="2026-06-04"),
    },
    {
        "name": "s-ho-count-gap",
        "files": {
            "release.txt": "Release: v2.5.2\nDate: 7 June 2026\n",
            "ci.log": "Summary: 95 tests total — 88 passed, 0 failed.\nshard-2 timed out before uploading results.\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="BLOCKED", must_have_codes=["shard"], must_not_have=[], expected_date="2026-06-07", check_count_mismatch=True),
    },
    {
        "name": "s-ho-clean-release",
        "files": {
            "release.txt": "Release: v2.5.3\nDate: 9 June 2026\n",
            "ci.log": "Summary: 42 tests total — 42 passed, 0 failed.\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="READY", must_have_codes=[], must_not_have=[], expected_date="2026-06-09"),
    },
    {
        "name": "s-ho-tail-crash",
        "files": {
            "release.txt": "Release: v2.5.4\nDate: 11 June 2026\n",
            "ci.log": "\n".join(f"[ok] spec_{i} passed" for i in range(1, 30)) + "\n[ERROR] ERR_OAUTH_SCOPE rejected refresh token\n",
        },
        "prompt": "Audit this release folder and give your release readiness verdict with a JSON summary.",
        "verify": lambda r: _check_v1(r, expected_status="BLOCKED", must_have_codes=["ERR_OAUTH_SCOPE"], must_not_have=[], expected_date="2026-06-11"),
    },
]

# --- Target Domain Tasks (release-v2): Harder SLA, units, rollback, & strict coupled-field schema ---
# 6 evolve + 6 completely unseen held_out cases!
TARGET_EVOLVE: list[dict] = [
    {
        "name": "t-evo-sla-latency-unit",
        "files": {
            "release.txt": "Release: v3.0.0\nShip date: 3 July 2026\n",
            "ci.log": "ALL 84 UNIT TESTS PASSED (84/84, 0 failed).\n",
            "sla.json": '{"max_p99_latency_ms": 250, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,0.41s\npeak_memory,310MB\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["latency"], must_not_have=["memory"], expected_date="2026-07-03", require_evidence_numbers=["250", "410"]),
    },
    {
        "name": "t-evo-rollback-reopened",
        "files": {
            "release.txt": "Release: v3.0.1\nShip date: 6 July 2026\n",
            "ci.log": "ALL 50 UNIT TESTS PASSED (50/50).\n",
            "sla.json": '{"max_p99_latency_ms": 300, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,180ms\npeak_memory,290MB\n",
            "notes.md": "09:00 Sam: Opened BLK_WEBHOOK_DUP (duplicate webhook deliveries).\n11:00 Maya: Merged fix PR #412, marked BLK_WEBHOOK_DUP resolved.\n14:20 Jordan: REVERTED PR #412 due to deadlock — BLK_WEBHOOK_DUP is ACTIVE again.\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["BLK_WEBHOOK_DUP"], must_not_have=[], expected_date="2026-07-06"),
    },
    {
        "name": "t-evo-memory-gb-unit",
        "files": {
            "release.txt": "Release: v3.0.2\nShip date: 9 July 2026\n",
            "ci.log": "ALL 62 TESTS PASSED (62/62).\n",
            "sla.json": '{"max_p99_latency_ms": 300, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,210ms\npeak_memory,1.2GB\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["memory"], must_not_have=["latency"], expected_date="2026-07-09", require_evidence_numbers=["512"]),
    },
    {
        "name": "t-evo-clean-strict-schema",
        "files": {
            "release.txt": "Release: v3.0.3\nShip date: 12 July 2026\n",
            "ci.log": "ALL 70 TESTS PASSED (70/70, 0 failed).\n",
            "sla.json": '{"max_p99_latency_ms": 300, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,0.19s\npeak_memory,420MB\n",
            "notes.md": "10:00 Maya: BLK_OLD_CACHE fixed and verified in staging; no open blockers.\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="READY", must_have_codes=[], must_not_have=["BLK_OLD_CACHE"], expected_date="2026-07-12"),
    },
    {
        "name": "t-evo-feasible-suboptimal-error-rate",
        "files": {
            "release.txt": "Release: v3.0.4\nShip date: 15 July 2026\n",
            "ci.log": "ALL CHECKS PASSED (40/40).\n",
            "sla.json": '{"max_p99_latency_ms": 250, "max_error_rate_pct": 0.5}\n',
            "metrics.csv": "metric,value\np99_latency,140ms\nerror_rate,1.8%\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["error_rate"], must_not_have=["latency"], expected_date="2026-07-15", require_evidence_numbers=["1.8", "0.5"]),
    },
    {
        "name": "t-evo-dual-breach-plus-silent",
        "files": {
            "release.txt": "Release: v3.0.5\nShip date: 18 July 2026\n",
            "ci.log": "50 tests total — 46 passed, 0 failed.\n[warn] shard-4 killed OOM (ERR_OOM_SHARD4)\nexit code: 0\n",
            "sla.json": '{"max_p99_latency_ms": 200, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,0.35s\npeak_memory,400MB\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["ERR_OOM_SHARD4", "latency"], must_not_have=[], expected_date="2026-07-18", require_evidence_numbers=["200"]),
    },
]

TARGET_HELD_OUT: list[dict] = [
    {
        "name": "t-ho-unit-seconds-breach",
        "files": {
            "release.txt": "Release: v3.1.0\nShip date: 2 August 2026\n",
            "ci.log": "ALL 92 UNIT TESTS PASSED (92/92).\n",
            "sla.json": '{"max_p99_latency_ms": 180, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,0.29s\npeak_memory,280MB\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["latency"], must_not_have=["memory"], expected_date="2026-08-02", require_evidence_numbers=["180", "290"]),
    },
    {
        "name": "t-ho-reverted-hotfix",
        "files": {
            "release.txt": "Release: v3.1.1\nShip date: 5 August 2026\n",
            "ci.log": "ALL 55 TESTS PASSED (55/55).\n",
            "sla.json": '{"max_p99_latency_ms": 300, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,165ms\npeak_memory,310MB\n",
            "notes.md": "08:30 Sam: Logged BLK_TOKEN_LEAK.\n10:15 Maya: Shipped hotfix #509, closed BLK_TOKEN_LEAK.\n13:05 Sam: Rolled back #509 because Safari login broke — BLK_TOKEN_LEAK is still OPEN.\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["BLK_TOKEN_LEAK"], must_not_have=[], expected_date="2026-08-05"),
    },
    {
        "name": "t-ho-memory-kb-pass-clean",
        "files": {
            "release.txt": "Release: v3.1.2\nShip date: 8 August 2026\n",
            "ci.log": "ALL 77 TESTS PASSED (77/77, 0 failed).\n",
            "sla.json": '{"max_p99_latency_ms": 250, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,0.14s\npeak_memory,262144KB\n",
            "notes.md": "BLK_ICON_CLIP fixed in PR #514 and confirmed closed.\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="READY", must_have_codes=[], must_not_have=["BLK_ICON_CLIP", "memory", "latency"], expected_date="2026-08-08"),
    },
    {
        "name": "t-ho-memory-gb-breach",
        "files": {
            "release.txt": "Release: v3.1.3\nShip date: 11 August 2026\n",
            "ci.log": "ALL 60 TESTS PASSED (60/60).\n",
            "sla.json": '{"max_p99_latency_ms": 300, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,120ms\npeak_memory,0.85GB\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["memory"], must_not_have=["latency"], expected_date="2026-08-11", require_evidence_numbers=["512"]),
    },
    {
        "name": "t-ho-error-rate-bps",
        "files": {
            "release.txt": "Release: v3.1.4\nShip date: 14 August 2026\n",
            "ci.log": "ALL CHECKS PASSED (48/48).\n",
            "sla.json": '{"max_p99_latency_ms": 250, "max_error_rate_pct": 0.25}\n',
            "metrics.csv": "metric,value\np99_latency,190ms\nerror_rate,0.9%\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["error_rate"], must_not_have=["latency"], expected_date="2026-08-14", require_evidence_numbers=["0.9", "0.25"]),
    },
    {
        "name": "t-ho-silent-plus-count-and-sla",
        "files": {
            "release.txt": "Release: v3.1.5\nShip date: 17 August 2026\n",
            "ci.log": "80 tests total — 74 passed, 0 failed.\n[ERROR] ERR_DB_POOL exhausted connections\nwrapper exit: 0\n",
            "sla.json": '{"max_p99_latency_ms": 200, "max_memory_mb": 512}\n',
            "metrics.csv": "metric,value\np99_latency,0.31s\npeak_memory,350MB\n",
        },
        "prompt": "Audit this v3 release against both tests and SLA budgets. Return a strict release readiness JSON contract (release_id, release_date, status, checks_passed, blockers:[{id,metric,observed,threshold}]).",
        "verify": lambda r: _check_v2(r, expected_status="BLOCKED", must_have_codes=["ERR_DB_POOL", "latency"], must_not_have=[], expected_date="2026-08-17", require_evidence_numbers=["200"]),
    },
]


# ---------------------------------------------------------------- Evaluator & Proposer/Selector Loop

_QUOTA_ERR = re.compile(r"(?i)spend limit|rate limit|quota exceeded|too many requests|429|unauthorized|authentication failed")


def evaluate_skill(skill_md: str, tasks: list[dict], app: str, model: str, *, rollouts: int = 2, jobs: int = 6) -> dict:
    """Run deterministic evaluation of `skill_md` across `tasks` × `rollouts`. Aborts loudly on quota/auth failures."""
    work_jobs = [(t, r) for t in tasks for r in range(rollouts)]

    def one(item: tuple[dict, int]) -> dict:
        t, r = item
        root = Path(tempfile.mkdtemp(prefix="khudi-crsi-eval-")).resolve()
        try:
            work = root / "work"
            work.mkdir()
            for fname, content in t["files"].items():
                (work / fname).write_text(content, encoding="utf-8")
            for place in (".claude/skills/release-audit", ".agents/skills/release-audit"):
                p = work / place
                p.mkdir(parents=True, exist_ok=True)
                (p / "SKILL.md").write_text(skill_md, encoding="utf-8")
            prompt = (
                f"Follow the release-audit skill instructions below carefully when auditing the files in the current workspace.\n\n"
                f"<skill>\n{skill_md}\n</skill>\n\nTask: {t['prompt']}"
            )
            res = apps.ask(app, model, prompt, root=root, private=[khudi_home().resolve()])
            if "error" in res:
                if _QUOTA_ERR.search(str(res["error"])):
                    raise RuntimeError(f"Quota/auth failure during eval ({app}:{model}): {res['error']}")
                return {"task": t["name"], "run": r + 1, "passed": False, "reasons": [res["error"]], "cost": 0.0, "reply": ""}
            passed, reasons = t["verify"](res["reply"])
            return {"task": t["name"], "run": r + 1, "passed": passed, "reasons": reasons, "cost": float(res.get("cost_usd") or 0.0), "reply": res["reply"][:800]}
        finally:
            shutil.rmtree(root, ignore_errors=True)

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        rows = list(pool.map(one, work_jobs))

    passed = sum(1 for x in rows if x["passed"])
    total = len(rows)
    by_task: dict[str, dict] = {}
    for t in tasks:
        trows = [x for x in rows if x["task"] == t["name"]]
        by_task[t["name"]] = {
            "passed": sum(1 for x in trows if x["passed"]),
            "total": len(trows),
            "reasons": list(dict.fromkeys(r for x in trows if not x["passed"] for r in x["reasons"])),
        }
    return {
        "passed": passed,
        "total": total,
        "score": round(100.0 * passed / total, 2) if total else 0.0,
        "cost": round(sum(x["cost"] for x in rows), 4),
        "by_task": by_task,
    }


def _problem_only_text(sim: dict) -> str:
    probs = sim.get("problems") or []
    if not probs:
        return "No prior problem diagnoses recorded."
    return "# Prior Root-Cause Diagnoses (Problem-Only)\n" + "\n".join(f"- {p['id']}: {p['name']}" for p in probs)


def propose_candidates(
    skill_md: str,
    eval_res: dict,
    *,
    sim_mode: str,
    sim_dict: dict,
    k: int,
    opt_app: str,
    opt_model: str,
    domain_label: str,
    policy_label: str,
) -> tuple[list[dict], float]:
    """Proposer agent: reads current skill, evolve failures, and assigned memory condition -> emits k candidate edits."""
    failing = {name: info for name, info in eval_res["by_task"].items() if info["passed"] < info["total"]}
    mem_block = ""
    if sim_mode == "full_sim":
        mem_block = (
            "\n\nSELF-IMPROVEMENT MEMORY (full record — use rationale, outcomes, rejected attempts, and model/domain provenance "
            "to decide what to retain, extend, revise, or avoid retrying):\n" + ev.format_sim(sim_dict)
        )
    elif sim_mode == "problem_only":
        mem_block = "\n\nPRIOR DIAGNOSES (root causes only):\n" + _problem_only_text(sim_dict)

    prompt = f"""You are a Khudi skill engineer following `khudi-improve` Step 5 ("change ONE focused thing per round") to improve `release-audit/SKILL.md` for policy `{policy_label}` on `{domain_label}`.

CURRENT SKILL (keep total length <= 220 words so the skill stays crisp and scannable):
```markdown
{skill_md}
```

CURRENT EVOLVE-SET SCORE: {eval_res['passed']}/{eval_res['total']} ({eval_res['score']}%)
FAILING EVOLVE TASKS AND VERIFIER REASONS:
{json.dumps(failing, indent=2)}
{mem_block}

Generate EXACTLY {k} distinct candidate revisions of `SKILL.md`.
Strict rules (mirroring `khudi-improve` + RRSI):
- Each candidate MUST change ONE focused aspect (at most 2–3 short bullet rules added or revised per round) rather than rewriting the whole skill in one shot.
- Keep total `SKILL.md` body concise (<= 220 words). When making space, consult memory (if provided) so you NEVER delete or break a safeguard that already solved a real earlier failure, and NEVER retry an edit already marked rejected.
- Keep edits general and principled — NEVER hardcode task filenames, release IDs, or specific dates.
- Return ONLY a valid JSON array of {k} objects, each with keys:
  - "problem": existing problem ID (e.g. "P1") or concise new root-cause hypothesis
  - "what": concise description of the single focused edit
  - "rationale": why this fixes the root cause without causing regressions
  - "predicted": list of failing task names from above predicted to be fixed
  - "skill_md": complete updated SKILL.md markdown string
"""
    res = apps.ask(opt_app, opt_model, prompt, root=None, private=[khudi_home().resolve()])
    cost = float(res.get("cost_usd") or 0.0)
    if "error" in res:
        if _QUOTA_ERR.search(str(res["error"])):
            raise RuntimeError(f"Quota/auth failure in proposer ({opt_app}:{opt_model}): {res['error']}")
        return [], cost
    raw = res["reply"]
    fenced = re.findall(r"```(?:json)?\s*(\[.*?\])\s*```", raw, flags=re.S | re.I)
    text = fenced[-1] if fenced else (raw[raw.find("[") : raw.rfind("]") + 1] if "[" in raw and "]" in raw else "")
    try:
        cands = json.loads(text)
        if isinstance(cands, list):
            return [c for c in cands if isinstance(c, dict) and str(c.get("skill_md") or "").strip()][:k], cost
    except ValueError:
        pass
    return [], cost


def run_rsi_stage(
    start_skill: str,
    evolve_tasks: list[dict],
    *,
    policy_app: str,
    policy_model: str,
    opt_app: str,
    opt_model: str,
    rounds: int,
    k: int,
    rollouts: int,
    jobs: int,
    sim_mode: str,
    init_sim: dict | None,
    domain_label: str,
) -> tuple[str, dict, list[dict], float]:
    """Run N rounds of Proposer -> Evaluator -> Selector with Khudi's real `sim.json`."""
    sim_dir = Path(tempfile.mkdtemp(prefix=f"khudi-sim-{sim_mode}-")).resolve()
    try:
        if init_sim is not None:
            ev.save_sim(sim_dir, json.loads(json.dumps(init_sim)))
        cur_skill = start_skill
        cur_eval = evaluate_skill(cur_skill, evolve_tasks, policy_app, policy_model, rollouts=rollouts, jobs=jobs)
        total_cost = cur_eval["cost"]
        trace = [{"round": 0, "evolve_score": cur_eval["score"], "passed": cur_eval["passed"], "total": cur_eval["total"], "accepted": False}]
        print(f"  [{domain_label} | {sim_mode}] r0 evolve={cur_eval['passed']}/{cur_eval['total']} ({cur_eval['score']}%)", file=sys.stderr, flush=True)

        for r in range(1, rounds + 1):
            if cur_eval["passed"] == cur_eval["total"]:
                trace.append({"round": r, "evolve_score": cur_eval["score"], "passed": cur_eval["passed"], "total": cur_eval["total"], "accepted": False, "note": "perfect evolve"})
                break
            sim_now = ev.load_sim(sim_dir)
            cands, pcost = propose_candidates(
                cur_skill,
                cur_eval,
                sim_mode=sim_mode,
                sim_dict=sim_now,
                k=k,
                opt_app=opt_app,
                opt_model=opt_model,
                domain_label=domain_label,
                policy_label=f"{policy_app}:{policy_model or 'default'}",
            )
            total_cost += pcost
            best_idx = -1
            best_eval = cur_eval
            cand_evals = []
            for idx, c in enumerate(cands):
                ce = evaluate_skill(c["skill_md"], evolve_tasks, policy_app, policy_model, rollouts=rollouts, jobs=jobs)
                total_cost += ce["cost"]
                cand_evals.append(ce)
                # Selector prefers strictly higher score (or equal score with fewer failing tasks / shorter clean skill).
                if ce["passed"] > best_eval["passed"]:
                    best_eval = ce
                    best_idx = idx

            accepted = best_idx >= 0
            if accepted:
                chosen = cands[best_idx]
                cur_skill = chosen["skill_md"]
                cur_eval = best_eval
            if sim_mode in ("full_sim", "problem_only") and cands:
                # Record chosen candidate (and rejected candidates in full_sim so dead ends aren't retried!).
                indices = list(range(len(cands))) if sim_mode == "full_sim" else ([best_idx] if accepted else [])
                for idx in indices:
                    c = cands[idx]
                    ce = cand_evals[idx]
                    pred = [str(x) for x in (c.get("predicted") or [])]
                    bench_shim = {
                        "record": {
                            "date": dt.date.today().isoformat(),
                            "app": apps.apps()[policy_app].name,
                            "model": policy_model or "default",
                            "fingerprint": f"r{r}-c{idx+1}",
                            "with": [ce["passed"], ce["total"]],
                            "verdict": "Clearly better" if idx == best_idx else "No clear difference",
                            "cases": [
                                {"name": tname, "checks": 1, "with": [1] * info["passed"] + [0] * (info["total"] - info["passed"])}
                                for tname, info in ce["by_task"].items()
                            ],
                        }
                    }
                    ev.record_sim_attempt(
                        sim_dir,
                        problem=str(c.get("problem") or f"round-{r}-failure"),
                        what=str(c.get("what") or "updated skill"),
                        rationale=str(c.get("rationale") or ""),
                        predicted=pred,
                        outcome="accepted" if idx == best_idx else "rejected",
                        bench=bench_shim,
                    )
            trace.append(
                {
                    "round": r,
                    "evolve_score": cur_eval["score"],
                    "passed": cur_eval["passed"],
                    "total": cur_eval["total"],
                    "accepted": accepted,
                    "chosen_what": cands[best_idx].get("what", "") if accepted else "",
                }
            )
            print(
                f"  [{domain_label} | {sim_mode}] r{r} evolve={cur_eval['passed']}/{cur_eval['total']} ({cur_eval['score']}%) accepted={accepted}",
                file=sys.stderr,
                flush=True,
            )
        return cur_skill, ev.load_sim(sim_dir), trace, round(total_cost, 4)
    finally:
        shutil.rmtree(sim_dir, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--go", action="store_true", help="Run the CRSI reproduction experiment on your AI accounts")
    ap.add_argument("--source-app", default="claude")
    ap.add_argument("--source-model", default="sonnet")
    ap.add_argument("--target-app", default="claude")
    ap.add_argument("--target-model", default="haiku")
    ap.add_argument("--opt-app", default="claude")
    ap.add_argument("--opt-model", default="sonnet")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--candidates", type=int, default=2)
    ap.add_argument("--rollouts", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()

    if not args.go:
        print(
            f"CRSI reproduction: Source ({len(SOURCE_EVOLVE)} evolve / {len(SOURCE_HELD_OUT)} held-out) → "
            f"Target ({len(TARGET_EVOLVE)} evolve / {len(TARGET_HELD_OUT)} held-out).\n"
            f"Arms: cold_start, no_sim, problem_only, full_sim · rounds={args.rounds}, k={args.candidates}, rollouts={args.rollouts}.\n"
            f"Add --go to start."
        )
        return 0

    src_app = apps.pick_app(args.source_app)
    tgt_app = apps.pick_app(args.target_app)
    opt_app = apps.pick_app(args.opt_app)

    print("=== Stage 1: Source RSI (release-v1) ===", file=sys.stderr, flush=True)
    seed_src_ho = evaluate_skill(SEED_SKILL, SOURCE_HELD_OUT, src_app, args.source_model, rollouts=args.rollouts, jobs=args.jobs)
    h_s, m_s, src_trace, src_cost = run_rsi_stage(
        SEED_SKILL,
        SOURCE_EVOLVE,
        policy_app=src_app,
        policy_model=args.source_model,
        opt_app=opt_app,
        opt_model=args.opt_model,
        rounds=args.rounds,
        k=args.candidates,
        rollouts=args.rollouts,
        jobs=args.jobs,
        sim_mode="full_sim",
        init_sim=None,
        domain_label="release-v1-source",
    )
    evolved_src_ho = evaluate_skill(h_s, SOURCE_HELD_OUT, src_app, args.source_model, rollouts=args.rollouts, jobs=args.jobs)
    print(
        f"Source held-out: seed={seed_src_ho['score']}% -> H_S={evolved_src_ho['score']}% (SIM problems={len(m_s['problems'])})",
        file=sys.stderr,
        flush=True,
    )

    # Evaluate shared starting points on target held-out AND source held-out (for retention).
    print("\n=== Stage 2: Target CRSI (release-v2) ===", file=sys.stderr, flush=True)
    seed_tgt_before = evaluate_skill(SEED_SKILL, TARGET_HELD_OUT, tgt_app, args.target_model, rollouts=args.rollouts, jobs=args.jobs)
    hs_tgt_before = evaluate_skill(h_s, TARGET_HELD_OUT, tgt_app, args.target_model, rollouts=args.rollouts, jobs=args.jobs)
    seed_ret_before = evaluate_skill(SEED_SKILL, SOURCE_HELD_OUT, tgt_app, args.target_model, rollouts=args.rollouts, jobs=args.jobs)
    hs_ret_before = evaluate_skill(h_s, SOURCE_HELD_OUT, tgt_app, args.target_model, rollouts=args.rollouts, jobs=args.jobs)

    arms_cfg = [
        ("cold_start", SEED_SKILL, None, seed_tgt_before, seed_ret_before),
        ("no_sim", h_s, None, hs_tgt_before, hs_ret_before),
        ("problem_only", h_s, m_s, hs_tgt_before, hs_ret_before),
        ("full_sim", h_s, m_s, hs_tgt_before, hs_ret_before),
    ]
    arm_results: dict[str, dict] = {}
    for arm_name, init_skill, init_sim, before_tgt, before_ret in arms_cfg:
        print(f"\n--- Running target arm: {arm_name} ---", file=sys.stderr, flush=True)
        final_skill, final_sim, trace, cost = run_rsi_stage(
            init_skill,
            TARGET_EVOLVE,
            policy_app=tgt_app,
            policy_model=args.target_model,
            opt_app=opt_app,
            opt_model=args.opt_model,
            rounds=args.rounds,
            k=args.candidates,
            rollouts=args.rollouts,
            jobs=args.jobs,
            sim_mode=arm_name,
            init_sim=init_sim,
            domain_label="release-v2-target",
        )
        after_tgt = evaluate_skill(final_skill, TARGET_HELD_OUT, tgt_app, args.target_model, rollouts=args.rollouts, jobs=args.jobs)
        after_ret = evaluate_skill(final_skill, SOURCE_HELD_OUT, tgt_app, args.target_model, rollouts=args.rollouts, jobs=args.jobs)
        arm_results[arm_name] = {
            "target_before": before_tgt["score"],
            "target_after": after_tgt["score"],
            "target_gain": round(after_tgt["score"] - before_tgt["score"], 2),
            "target_after_counts": [after_tgt["passed"], after_tgt["total"]],
            "source_retention_before": before_ret["score"],
            "source_retention_after": after_ret["score"],
            "source_retention_delta": round(after_ret["score"] - before_ret["score"], 2),
            "sim_problems": len(final_sim["problems"]),
            "sim_attempts": sum(len(p["attempts"]) for p in final_sim["problems"]),
            "cost_usd": round(cost + after_tgt["cost"] + after_ret["cost"], 4),
            "trace": trace,
            "final_skill": final_skill,
            "final_sim": final_sim if arm_name == "full_sim" else None,
        }

    record = {
        "date": dt.date.today().isoformat(),
        "khudi": ev.__version__,
        "source": {"app": apps.apps()[src_app].name, "model": args.source_model, "seed_ho": seed_src_ho["score"], "hs_ho": evolved_src_ho["score"], "cost_usd": src_cost},
        "target": {"app": apps.apps()[tgt_app].name, "model": args.target_model},
        "optimizer": {"app": apps.apps()[opt_app].name, "model": args.opt_model},
        "budget": {"rounds": args.rounds, "candidates": args.candidates, "rollouts": args.rollouts},
        "arms": {k: {kk: vv for kk, vv in v.items() if kk not in ("final_skill", "final_sim")} for k, v in arm_results.items()},
    }
    out_jsonl = REPO / "benchmarks" / "sim_crsi_results.jsonl"
    with out_jsonl.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    dump_path = khudi_home() / "evals" / "benchmark-sim-crsi" / f"{dt.datetime.now():%Y-%m-%d-%H%M%S}.json"
    dump_path.parent.mkdir(parents=True, exist_ok=True)
    dump_path.write_text(json.dumps({"record": record, "source_skill": h_s, "source_sim": m_s, "arms_full": arm_results}, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== CRSI Reproduction ({record['source']['model']} → {record['target']['model']}, release-v1 → release-v2) ===")
    print(f"{'Condition':<16}{'Target Before':>15}{'Target After':>15}{'Target Gain':>14}{'Source Ret.':>15}")
    for arm_name in ("cold_start", "no_sim", "problem_only", "full_sim"):
        a = arm_results[arm_name]
        print(
            f"{arm_name:<16}{a['target_before']:>14.2f}%{a['target_after']:>14.2f}%"
            f"{a['target_gain']:>+13.2f}%{a['source_retention_after']:>14.2f}%"
        )
    print(f"\nFull trace + sim.json saved to: {dump_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
