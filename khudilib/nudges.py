"""Autonomous Dreaming state/nudges, weekly backup, and cached upstream update nudges."""
from __future__ import annotations

import contextlib
import datetime
import json
import os
import re
import time
from pathlib import Path

from .config import REPO_ROOT, khudi_home, load_config
from .updater import check_update
from .wisdoms import entries as parse_entries
from .wisdoms import meta as parse_meta

DREAM_HEAD_RE = re.compile(r"^## (\d{4}-\d{2}-\d{2})\b", re.M)


def dream_state_path(state_path: Path | None = None, *, brain_dir: Path | None = None) -> Path:
    """Return per-profile dream-state.json (brain_dir.parent / 'dream-state.json') or ~/.khudi/dream-state.json."""
    if state_path is not None:
        return state_path
    if brain_dir is not None:
        return brain_dir.parent / "dream-state.json"
    return khudi_home() / "dream-state.json"


def _default_dream_state() -> dict:
    return {
        "last_attempt": None,
        "last_success": None,
        "last_summary": "",
        "cutoffs": {},
        "handed_back": None,
        "last_entry": None,
    }


def _is_under_khudi_home(brain_dir: Path) -> bool:
    try:
        brain_dir.resolve().relative_to(khudi_home().resolve())
        return True
    except ValueError:
        return False


def load_dream_state(state_path: Path | None = None, *, brain_dir: Path | None = None) -> dict:
    """Load per-profile dream-state.json (with read-fallback to ~/.khudi/dream-state.json)."""
    p = dream_state_path(state_path, brain_dir=brain_dir)
    if not p.is_file() and state_path is None and brain_dir is not None and _is_under_khudi_home(brain_dir):
        legacy = khudi_home() / "dream-state.json"
        if legacy.is_file():
            p = legacy
    if not p.is_file():
        return _default_dream_state()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"corrupt dream-state file {p}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"invalid dream-state schema in {p}")
    out = _default_dream_state()
    out["last_attempt"] = data.get("last_attempt")
    out["last_success"] = data.get("last_success")
    out["last_summary"] = str(data.get("last_summary") or "")
    out["cutoffs"] = dict(data.get("cutoffs") or {}) if isinstance(data.get("cutoffs"), dict) else {}
    out["handed_back"] = data.get("handed_back")
    out["last_entry"] = data.get("last_entry")
    return out


def save_dream_state(state: dict, state_path: Path | None = None, *, brain_dir: Path | None = None) -> Path:
    """Atomically persist per-profile dream-state.json."""
    p = dream_state_path(state_path, brain_dir=brain_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def mark_dream_done(
    *,
    cutoff: str | None = None,
    cutoffs: dict[str, str] | None = None,
    summary: str = "",
    state_path: Path | None = None,
    brain_dir: Path | None = None,
    now_dt: datetime.datetime | None = None,
) -> dict:
    """Record a successful autonomous Dreaming pass, advancing cutoffs and clearing handback."""
    now = now_dt or datetime.datetime.now().astimezone()
    ts = now.isoformat(timespec="seconds")
    state = load_dream_state(state_path, brain_dir=brain_dir)
    state["last_attempt"] = ts
    state["last_success"] = ts
    if summary.strip():
        state["last_summary"] = summary.strip()
    cur_cutoffs = dict(state.get("cutoffs") or {})
    if cutoffs:
        for k, v in cutoffs.items():
            if str(v).strip():
                cur_cutoffs[str(k)] = str(v).strip()
    if cutoff and cutoff.strip():
        c = cutoff.strip()
        cur_cutoffs["default"] = c
        if re.match(r"^\d{4}-\d{2}-\d{2}", c):
            cur_cutoffs["log"] = c[:10]
    elif not cur_cutoffs.get("log"):
        cur_cutoffs["log"] = now.date().isoformat()
    else:
        cur_cutoffs["log"] = now.date().isoformat()
    state["cutoffs"] = cur_cutoffs
    log = brain_dir / "log.md" if brain_dir else None
    if log and log.is_file():
        ids = [eid for eid, _, _ in parse_entries(log.read_text(encoding="utf-8", errors="replace")) if eid]
        seen = [i for i in ids if i[:10] <= cur_cutoffs["log"]]
        state["last_entry"] = seen[-1] if seen else None
    state["handed_back"] = None
    save_dream_state(state, state_path, brain_dir=brain_dir)
    return state


def mark_dream_handback(
    reason: str,
    *,
    state_path: Path | None = None,
    brain_dir: Path | None = None,
    now_dt: datetime.datetime | None = None,
) -> dict:
    """Record a failed or blocked Dreaming run WITHOUT advancing cutoffs or last_success."""
    clean = (reason or "").strip()
    if not clean:
        raise ValueError("handback reason is required")
    now = now_dt or datetime.datetime.now().astimezone()
    ts = now.isoformat(timespec="seconds")
    state = load_dream_state(state_path, brain_dir=brain_dir)
    state["last_attempt"] = ts
    # Never advance last_success or cutoffs on failed/handed-back runs
    state["handed_back"] = {"at": ts, "reason": clean}
    save_dream_state(state, state_path, brain_dir=brain_dir)
    return state


# Aliases matching cross-lane contract names
record_dream_done = mark_dream_done
record_dream_handback = mark_dream_handback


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
                "— tell the user what changed and ask before running khudi update --apply."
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
                "[khudi] First-time setup: no brain yet. Once the current request is done, offer the two-minute setup "
                "(khudi-setup). It starts with `khudi init`, or `khudi_init` over MCP."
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
                "[khudi] Day-0 onboarding ready: the brain is empty. Once the current request is done, offer the "
                "two-minute setup (khudi-setup): three questions, optional import of past chats, and optional layers."
            ),
        }
    return {"due": False, "stage": "complete", "message": ""}


def _should_read_home_dream_state(brain_dir: Path, state_path: Path | None) -> bool:
    if state_path is not None:
        return True
    try:
        brain_dir.resolve().relative_to(khudi_home().resolve())
        return True
    except ValueError:
        return False


def dreaming_status(
    brain_dir: Path,
    *,
    max_days: int = 7,
    min_new_entries: int = 5,
    today: datetime.date | None = None,
    state_path: Path | None = None,
) -> dict:
    """Return whether an autonomous, separate self-reflective Dreaming pass is due."""
    now_date = today or datetime.date.today()
    dreams_file = brain_dir / "dreams.md"
    log_file = brain_dir / "log.md"

    dream_dates: list[str] = []
    if dreams_file.is_file():
        dream_dates = DREAM_HEAD_RE.findall(dreams_file.read_text(encoding="utf-8", errors="replace"))
    last_dream = max(dream_dates) if dream_dates else None

    state = _default_dream_state()
    try:
        state = load_dream_state(state_path, brain_dir=brain_dir)
    except ValueError:
        state = _default_dream_state()
    cutoff_log = str((state.get("cutoffs") or {}).get("log") or "").strip()[:10]
    if re.match(r"^\d{4}-\d{2}-\d{2}$", cutoff_log):
        if last_dream is None or cutoff_log > last_dream:
            last_dream = cutoff_log

    new_dates: list[str] = []
    if log_file.is_file():
        found = [(eid, lines) for eid, _, lines in parse_entries(log_file.read_text(encoding="utf-8", errors="replace")) if eid]
        ids = [eid for eid, _ in found]
        seen_to = str(state.get("last_entry") or "")
        after = ids.index(seen_to) + 1 if seen_to in ids else None  # the last pass read up to here, whatever the day
        for place, (eid, lines) in enumerate(found):
            m = parse_meta(lines)
            if eid.startswith("2026-01-01-starter-") or (m and m.get("status") == "superseded"):
                continue
            if place >= after if after is not None else (last_dream is None or eid[:10] > last_dream):
                new_dates.append(eid[:10])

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

    uncovered_evenings = days_since
    last_succ = str(state.get("last_success") or "").strip()
    if last_succ and re.match(r"^\d{4}-\d{2}-\d{2}", last_succ):
        try:
            uncovered_evenings = max(0, (now_date - datetime.date.fromisoformat(last_succ[:10])).days)
        except ValueError:
            pass

    handed_back = state.get("handed_back")
    due = (new_entries >= min_new_entries) or (new_entries > 0 and days_since >= max_days) or bool(handed_back)
    last_label = f"last pass {last_dream}" if last_dream else "no dream pass recorded yet"
    noun = "entry" if new_entries == 1 else "entries"
    handback_note = (
        f"; previous run handed back: {handed_back.get('reason', 'unknown')}"
        if isinstance(handed_back, dict)
        else ""
    )
    message = (
        f"[khudi] Dreaming due ({last_label}, {new_entries} new log {noun}{handback_note}) "
        "— this can wait. Answer the user fully first. When their request is done, run khudi-dream in a background agent "
        "or a session of its own, and say nothing about it here, not even if it fails. Changes to their principles wait for their yes."
        if due
        else ""
    )
    return {
        "due": due,
        "last_dream": last_dream,
        "new_entries": new_entries,
        "days_since": days_since,
        "uncovered_evenings": uncovered_evenings,
        "last_attempt": state.get("last_attempt"),
        "last_success": state.get("last_success"),
        "cutoffs": state.get("cutoffs") or {},
        "handed_back": handed_back,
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


def _parse_last_backup_ts(raw: str | int | float | None) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    s = str(raw).strip()
    if not s:
        return None
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            dt = datetime.datetime.fromisoformat(s + "T00:00:00").astimezone()
            return dt.timestamp()
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.astimezone()
        return dt.timestamp()
    except ValueError:
        return None


def _config_last_backup_ts() -> tuple[float | None, str | None]:
    try:
        cfg = load_config()
    except (OSError, ValueError):
        return None, None
    kh = cfg.get("khudi") if isinstance(cfg.get("khudi"), dict) else {}
    raw = kh.get("last_backup")
    if not raw:
        active = str(kh.get("active_profile") or "default")
        prof = (cfg.get("profiles") or {}).get(active, {})
        if isinstance(prof, dict):
            raw = prof.get("last_backup")
    ts = _parse_last_backup_ts(raw)
    return ts, (str(raw).strip() if ts is not None and raw is not None else None)


def backup_status(
    brain_dir: Path,
    *,
    max_days: int = 7,
    stamp_path: Path | None = None,
    now_ts: float | None = None,
) -> dict:
    """Return whether a 7-day backup verification reminder is due without nagging on Day-0 stubs."""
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

    stamp_ts = stamp.stat().st_mtime if stamp.is_file() else None
    cfg_ts, cfg_label = _config_last_backup_ts()
    latest_ts = max(t for t in (stamp_ts, cfg_ts) if t is not None) if (stamp_ts is not None or cfg_ts is not None) else None
    last_backup_iso = (
        datetime.datetime.fromtimestamp(latest_ts, tz=datetime.timezone.utc).date().isoformat()
        if latest_ts is not None
        else cfg_label
    )

    if latest_ts is not None:
        days_since = max(0, int((now - latest_ts) // 86400))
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
            detail = f"no backup yet, {real_entries} {noun} in the log"
        else:
            detail = "no backup yet"

    message = (
        f"[khudi] Backup reminder ({detail}). Mention once, kindly: a weekly copy of ~/.khudi on another disk is worth having. "
        "Offer to make one now, then run `touch ~/.khudi/last-backup`."
        if due
        else ""
    )
    return {
        "due": due,
        "days_since": days_since,
        "last_backup": last_backup_iso,
        "real_entries": real_entries,
        "detail": detail,
        "message": message,
    }


SUGGESTED = "## Suggestions"
_EVERY_DAYS = {"setup": 1, "backup": 3, "update": 1, "suggestion": 6, "dreaming": 1}


def waiting_suggestion(brain_dir: Path) -> str:
    """The oldest thing Dreaming suggested that the user has not answered, from `## Suggestions` in dreams.md."""
    f = brain_dir / "dreams.md"
    text = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
    m = re.search(rf"(?ms)^{SUGGESTED}[ \t]*$(.*?)(?=^## |\Z)", text)
    return next((x[2:].strip() for x in (m.group(1).splitlines() if m else []) if x.startswith("- ")), "")


def _not_lately(kind: str, brain_dir: Path) -> bool:
    """True if this kind of notice has not been given to this brain for a while, and note that it is given now."""
    path = khudi_home() / "notices.json"
    try:
        seen = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    key, now = f"{kind}:{brain_dir}", time.time()
    if now - float(seen.get(key) or 0) < _EVERY_DAYS.get(kind, 0) * 86400:
        return False
    seen[key] = now
    with contextlib.suppress(OSError):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(seen), encoding="utf-8")
    return True


def collect_nudges(
    brain_dir: Path,
    *,
    repo_root: Path | None = None,
    allow_network: bool = True,
    sparing: bool = False,
    moment: str = "",
) -> list[str]:
    """Collect notices for the AI. With sparing=True, as the hook uses it, each kind returns only after some days.

    Neither a reflection session nor a reminder may take over a quick question. So at the "start" of a chat Dreaming is
    mentioned only if it is a week late, and a backup not at all. Both come "later", once the chat has gone on for a while.
    """
    found: list[tuple[str, str]] = []
    upgraded = khudi_home() / "upgrade-note.txt"
    if upgraded.is_file() and moment != "later":  # written once by the 0.7 upgrade, shown once
        found.append(("upgrade", "[khudi] " + " ".join(upgraded.read_text(encoding="utf-8").split())))
        upgraded.unlink(missing_ok=True)
    found.append(("setup", onboarding_status(brain_dir)["message"]))
    if brain_dir.is_dir():
        idea = waiting_suggestion(brain_dir)
        if re.match(r"skill\b", idea, re.I):
            found.append(
                (
                    "suggestion",
                    f"[khudi] Dreaming noticed a skill that needs work: {idea} At a calm moment, not mid-task, tell the user what they had to correct "
                    "twice, and ask \"Shall I change the skill, and test it against the old one?\" If yes, use khudi-improve. If not, leave it as it is. "
                    "Either way, take it off the list in dreams.md.",
                )
            )
        elif idea:
            found.append(
                (
                    "suggestion",
                    f"[khudi] A pattern is waiting for the user: {idea} At a calm moment, not mid-task, show it with its evidence and ask "
                    "\"Is this you?\" If yes, add it to WISDOM.md. If not, log what is closer. Either way, take it off the list in dreams.md.",
                )
            )
        dream = dreaming_status(brain_dir)
        if moment != "start" or dream["days_since"] >= 7:
            found.append(("dreaming", dream["message"]))
        backup = backup_status(brain_dir)
        if not sparing or (backup["real_entries"] >= 5 and moment != "start"):  # not on the first day, and never on top of a quick answer
            found.append(("backup", backup["message"]))
    found.append(("update", cached_update_status(repo_root, allow_network=allow_network)["message"]))
    if moment == "later":
        found = [x for x in found if x[0] in ("dreaming", "backup")]
    return [text for kind, text in found if text and (not sparing or _not_lately(kind, brain_dir))]
