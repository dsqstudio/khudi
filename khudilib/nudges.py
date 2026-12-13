"""Pull-based Dreaming, weekly backup, and cached upstream update nudges (zero cron needed)."""
from __future__ import annotations

import datetime
import json
import os
import re
import time
from pathlib import Path

from .config import REPO_ROOT, khudi_home
from .updater import check_update
from .wisdoms import entries as parse_entries
from .wisdoms import meta as parse_meta

DREAM_HEAD_RE = re.compile(r"^## (\d{4}-\d{2}-\d{2})\b", re.M)


def _format_update_message(res: dict) -> dict:
    out = dict(res)
    if out.get("status") == "update-available" and int(out.get("behind", 0)) > 0:
        upstream = out.get("upstream", "origin/main")
        behind = int(out["behind"])
        if upstream == "PyPI":
            detail = out.get("detail") or "newer release on PyPI"
            out["message"] = (
                f"[khudi] Update available ({detail}) "
                "— tell the user what changed and ask before running uv tool upgrade khudi (or pip install -U khudi)."
            )
        else:
            out["message"] = (
                f"[khudi] Update available ({behind} commit(s) behind {upstream}) "
                "— tell the user what changed and ask before running ./khudi update --apply."
            )
    else:
        out["message"] = ""
    return out


def onboarding_status(brain_dir: Path) -> dict:
    """Detect whether first-time setup or Day-0 onboarding still needs to run."""
    if not brain_dir.is_dir() or not (brain_dir / "log.md").is_file():
        return {
            "due": True,
            "stage": "uninitialised",
            "message": (
                "[khudi] First-time setup: no local Khudi brain exists yet — warmly offer the 60-second onboarding "
                "(khudi-onboarding / packs/onboarding/SKILL.md): run khudi init, ask permission to scan local histories "
                "for Day-0 Seed Dreaming, offer to add any custom personal skills in brain/skills/, invite them to explore "
                "their local Web Hub (khudi ui at http://127.0.0.1:8420/), and show how to nudge Memory, Social Codex, "
                "Layers & Tool Building, and Consensus Research."
            ),
        }

    log_txt = (brain_dir / "log.md").read_text(encoding="utf-8", errors="replace")
    real_entries = 0
    for eid, _, lines in parse_entries(log_txt):
        if not eid or eid.startswith("2026-01-01-starter-"):
            continue
        m = parse_meta(lines)
        if m and m.get("status") == "superseded":
            continue
        real_entries += 1

    has_real_dream = False
    dreams_file = brain_dir / "dreams.md"
    if dreams_file.is_file():
        for d in DREAM_HEAD_RE.findall(dreams_file.read_text(encoding="utf-8", errors="replace")):
            if d != "2026-01-01":
                has_real_dream = True
                break

    if real_entries == 0 and not has_real_dream:
        return {
            "due": True,
            "stage": "starter-only",
            "message": (
                "[khudi] Day-0 onboarding ready (only starter defaults exist) — offer to check local histories with "
                "permission (khudi import --discover) for Day-0 Seed Dreaming, ask if they want personal skills in "
                "brain/skills/, capture their first 3 preferences via khudi-onboarding, and offer to open their local "
                "Web Hub (khudi ui at http://127.0.0.1:8420/)."
            ),
        }
    return {"due": False, "stage": "complete", "message": ""}


def dreaming_status(
    brain_dir: Path,
    *,
    max_days: int = 7,
    min_new_entries: int = 5,
    today: datetime.date | None = None,
) -> dict:
    """Return whether a separate, self-reflective Dreaming pass is due."""
    now_date = today or datetime.date.today()
    dreams_file = brain_dir / "dreams.md"
    log_file = brain_dir / "log.md"

    dream_dates: list[str] = []
    if dreams_file.is_file():
        dream_dates = DREAM_HEAD_RE.findall(dreams_file.read_text(encoding="utf-8", errors="replace"))
    last_dream = max(dream_dates) if dream_dates else None

    new_dates: list[str] = []
    if log_file.is_file():
        log_txt = log_file.read_text(encoding="utf-8", errors="replace")
        for eid, _, lines in parse_entries(log_txt):
            if not eid or eid.startswith("2026-01-01-starter-"):
                continue
            m = parse_meta(lines)
            if m and m.get("status") == "superseded":
                continue
            edate = eid[:10]
            if last_dream is None or edate > last_dream:
                new_dates.append(edate)

    new_entries = len(new_dates)
    days_since = 0
    if last_dream:
        try:
            days_since = max(0, (now_date - datetime.date.fromisoformat(last_dream)).days)
        except ValueError:
            days_since = 0
    elif new_dates:
        try:
            days_since = max(0, (now_date - datetime.date.fromisoformat(min(new_dates))).days)
        except ValueError:
            days_since = 0

    due = (new_entries >= min_new_entries) or (new_entries > 0 and days_since >= max_days)
    last_label = f"last pass {last_dream}" if last_dream else "no dream pass recorded yet"
    noun = "entry" if new_entries == 1 else "entries"
    message = (
        f"[khudi] Dreaming due ({last_label}, {new_entries} new log {noun}) "
        "— offer a separate self-reflective Dreaming pass (agent/dreaming/SKILL.md) "
        "over everything since the last check; never run it inline during live work."
        if due
        else ""
    )
    return {
        "due": due,
        "last_dream": last_dream,
        "new_entries": new_entries,
        "days_since": days_since,
        "message": message,
    }


def cached_update_status(
    repo_root: Path | None = None,
    *,
    cache_path: Path | None = None,
    ttl_seconds: int = 86400,
    timeout: int = 3,
    allow_network: bool = True,
) -> dict:
    """Return upstream update status using a local TTL cache so hooks stay sub-10ms."""
    cpath = cache_path or (khudi_home() / "update-check.json")
    now = time.time()
    if cpath.is_file():
        try:
            cached = json.loads(cpath.read_text(encoding="utf-8"))
            checked_at = float(cached.get("checked_at", 0))
            if now - checked_at < ttl_seconds:
                return _format_update_message(cached)
        except (OSError, ValueError, TypeError):
            pass

    if os.environ.get("KHUDI_NO_UPDATE_CHECK") == "1":
        res = {"status": "skipped", "behind": 0, "commits": [], "detail": "skipped via KHUDI_NO_UPDATE_CHECK"}
        return _format_update_message(res)

    res = check_update(repo_root or REPO_ROOT, fetch=allow_network, timeout=timeout)
    if res.get("status") in {"up-to-date", "update-available"}:
        payload = {**res, "checked_at": now}
        try:
            cpath.parent.mkdir(parents=True, exist_ok=True)
            cpath.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass
    return _format_update_message(res)


def backup_status(
    brain_dir: Path,
    *,
    max_days: int = 7,
    stamp_path: Path | None = None,
    now_ts: float | None = None,
) -> dict:
    """Return whether a weekly backup reminder is due without nagging on brand-new Day-0 stubs."""
    stamp = stamp_path or (khudi_home() / "last-backup")
    now = time.time() if now_ts is None else now_ts

    real_entries = 0
    log_file = brain_dir / "log.md"
    if log_file.is_file():
        log_txt = log_file.read_text(encoding="utf-8", errors="replace")
        for eid, _, lines in parse_entries(log_txt):
            if not eid or eid.startswith("2026-01-01-starter-"):
                continue
            m = parse_meta(lines)
            if m and m.get("status") == "superseded":
                continue
            real_entries += 1

    if stamp.is_file():
        days_since = max(0, int((now - stamp.stat().st_mtime) // 86400))
        due = days_since >= max_days
        detail = f"last backup {days_since}d ago"
    elif (brain_dir / ".git").exists() or (brain_dir.parent / ".git").exists():
        days_since = 0
        due = False
        detail = "git-tracked"
    else:
        cfg = khudi_home() / "khudi.toml"
        cfg_age_days = max(0, int((now - cfg.stat().st_mtime) // 86400)) if cfg.is_file() else 0
        due = (real_entries > 0) or (cfg_age_days >= max_days)
        days_since = cfg_age_days
        if real_entries > 0:
            noun = "entry" if real_entries == 1 else "entries"
            detail = f"no backup recorded yet, {real_entries} personal log {noun}"
        else:
            detail = "no backup recorded yet"

    message = (
        f"[khudi] Backup reminder ({detail}) — gently remind the user that sync is not backup "
        "and offer a quick encrypted rclone or tar snapshot of ~/.khudi/ "
        "(then touch ~/.khudi/last-backup)."
        if due
        else ""
    )
    return {
        "due": due,
        "days_since": days_since,
        "real_entries": real_entries,
        "detail": detail,
        "message": message,
    }


def collect_nudges(
    brain_dir: Path,
    *,
    repo_root: Path | None = None,
    allow_network: bool = True,
) -> list[str]:
    """Collect active pull-based Onboarding, Dreaming, Backup, and Update nudges for hydrated context."""
    notes: list[str] = []
    ob = onboarding_status(brain_dir)
    if ob.get("message"):
        notes.append(ob["message"])
    if brain_dir.is_dir():
        dr = dreaming_status(brain_dir)
        if dr.get("message"):
            notes.append(dr["message"])
        bk = backup_status(brain_dir)
        if bk.get("message"):
            notes.append(bk["message"])
    up = cached_update_status(repo_root, allow_network=allow_network)
    if up.get("message"):
        notes.append(up["message"])
    return notes
