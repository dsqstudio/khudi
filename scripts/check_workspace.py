"""Check nested project links with 330 real local Git clones and a disposable home.

Run python3 scripts/check_workspace.py ./khudi or supply an installed executable.
The fixture uses synthetic cases, a local MCP session and no AI provider.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from time import monotonic


SEATS = 15
NAMES = ["web", "mobile"] + [f"app-{i:02}" for i in range(3, 22)]
NORMAL = "Keep the opaque cursor between requests."
VARIANT = "Use the cursor in the continuation header."
CHANGED = "Use the cursor in the continuation field."
PRIVATE = "Contract authors only."
LIMIT = "For live feeds only."
EXCEPTION = "Frozen exports may use offsets."
QUERY = "Repair events/feed"
OFF_TOPIC = "Choose a toolbar colour"


def check_result(text, expected, context):
    """Check complete decisions, exclusions, and absence on negative queries."""
    assert PRIVATE not in text, context
    found = [call for call in (NORMAL, VARIANT, CHANGED) if call in text]
    assert found == ([expected] if expected else []), (context, text[:1300])
    if expected:
        assert all(part in text for part in (LIMIT, EXCEPTION, "PR #412")), (context, text)


def exercise(exe, home):
    env = dict(HOME=str(home), PATH=str(exe.parent) + os.pathsep + os.environ["PATH"],
               LC_ALL="C.UTF-8", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
               KHUDI_NO_UPDATE_CHECK="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file")

    def run(*cmd, cwd=home, stdin="", reject=False):
        p = subprocess.run(cmd, cwd=cwd, env=env, text=True, input=stdin,
                           capture_output=True, timeout=180)
        if (p.returncode == 0) == reject:
            raise RuntimeError(f"{cwd.name} {cmd}: {p.returncode}\n{p.stderr[:1200]}\n{p.stdout[:800]}")
        return p.stdout

    def cli(*args, **kwargs):
        return run(exe, *args, **kwargs)

    def git(*args, **kwargs):
        run("git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=Release Test",
            "-c", "user.email=test@example.invalid", *args, **kwargs)

    def clone(origin, dest):
        git("clone", "-q", "--no-hardlinks", origin, dest)

    def commit(repo):
        git("add", ".", cwd=repo)
        git("commit", "-qm", "Workspace fixture", cwd=repo)

    def status(member):
        return json.loads(cli("project", "status", "--json", cwd=member))

    def recall(member, expected, query=QUERY):
        text = cli("hydrate", "--offline", "--no-nudges", "--no-core", query, cwd=member / "src")
        check_result(text, expected, (member, query))

    def review(*extra, reject=False):
        start = monotonic()
        text = cli("project", "review", "--file", manifest, "--json", *extra, reject=reject)
        timing = f"{monotonic() - start:.3f}s"
        phase = "trust" if "--trust" in extra else "link"
        operation = "confirm" if "--confirm" in extra else "preview"
        print(phase, operation, timing, "rejected" if reject else f"{len(text.encode())} bytes", flush=True)
        if not reject:
            return json.loads(text)

    def approve(*extra):
        review(*extra, "--confirm", review(*extra)["token"])

    print(cli("--version").strip(), flush=True)
    cli("init", "--no-hooks")
    start = monotonic()
    origins = home / "origins"
    base, parent = origins / "base", origins / "project"
    for seed in (base, parent):
        git("init", "-q", seed)
        cli("repo", "init", cwd=seed)
    audience = [part for name in NAMES for part in ("--share-with", name)]
    cli("remember", NORMAL, "--repo", "--surface", "events/feed", "--source", "PR #412",
        "--limits", LIMIT, "--counterexample", EXCEPTION, *audience, cwd=parent)
    case = next((parent / ".khudi/cases").glob("*.md")).relative_to(parent)
    cli("remember", PRIVATE, "--repo", "--surface", "events/feed", "--source", "PR #413", cwd=parent)
    commit(parent)
    commit(base)
    for name in NAMES:
        origin = origins / name
        clone(base, origin)
        (origin / "src").mkdir()
        (origin / "src/README.md").write_text(name + "\n")
        commit(origin)

    root = home / "workspace"
    manifest = root / "links.json"
    groups = []
    seats = [root / f"seat-{n:02}" / "project" for n in range(1, SEATS + 1)]
    for source in seats:
        clone(parent, source)
        for name in NAMES:
            clone(origins / name, source / name)
        groups.append({"source": str(source.relative_to(root)), "recipients": [
            str((source / name).relative_to(root)) for name in NAMES]})
    first, last = seats[0], seats[-1]
    web, variant = first / "web", last / "web"
    original = (last / case).read_text()
    (last / case).write_text(original.replace(NORMAL, VARIANT))
    git("add", case, cwd=last)
    git("commit", "-qm", "Variant of the same case", cwd=last)
    manifest.write_text(json.dumps({"groups": groups}))
    print(f"Created {len(seats)} parent and {len(seats) * len(NAMES)} child Git clones "
          f"in {monotonic() - start:.3f}s", flush=True)
    recall(web, None)
    approve("--trust")
    assert not status(web)["linked"]
    recall(web, None)
    token = review()["token"]
    assert not status(variant)["linked"]
    (last / case).write_text(original.replace(NORMAL, CHANGED))
    review("--confirm", token, reject=True)
    assert not status(web)["linked"] and not status(variant)["linked"]
    (last / case).write_text(original.replace(NORMAL, VARIANT))
    approve()
    assert review()["changes"] == 0
    for member, expected in ((web, NORMAL), (variant, VARIANT)):
        info = status(member)
        assert info["linked"] and info["cases"] == [case.stem], info
        recall(member, expected)
        recall(member, None, OFF_TOPIC)

    # One real MCP session, with only the outer workspace root supplied.
    requests = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25",
         "capabilities": {"roots": {"listChanged": True}},
         "clientInfo": {"name": "workspace-check", "version": "1"}}},
        {"method": "notifications/initialized"},
        {"id": "khudi-roots-1", "result": {"roots": [{"uri": root.as_uri()}]}},
    ]
    checks = {}
    for source in seats:
        for name in NAMES:
            member = source / name
            for query, expected in [(QUERY, VARIANT if source == last else NORMAL), (OFF_TOPIC, None)]:
                i = len(requests)
                checks[i] = (member, query, expected)
                requests.append({"id": i, "method": "tools/call", "params": {
                    "name": "khudi_hydrate", "arguments": {"query": query, "cwd": str(member / "src")}}})
    payload = "".join(json.dumps({"jsonrpc": "2.0", **r}) + "\n" for r in requests)
    start = monotonic()
    replies = [json.loads(line) for line in cli("mcp", "--cwd", root, stdin=payload).splitlines()]
    assert any(r.get("method") == "roots/list" for r in replies)
    for response in replies:
        if response.get("id") not in checks:
            continue
        member, query, expected = checks.pop(response["id"])
        assert not response["result"]["isError"], response
        check_result(response["result"]["content"][0]["text"], expected, (member, query))
    assert not checks, list(checks)[:3]
    print(f"{len(seats) * len(NAMES)} correct and as many unrelated MCP lookups passed "
          f"in {monotonic() - start:.3f}s", flush=True)

    # Drift, reapproval and withdrawal in one seat must leave the others alone.
    manifest.write_text(json.dumps({"groups": [groups[0]]}))
    (first / case).write_text(original.replace(NORMAL, CHANGED))
    recall(web, None)
    cli("repo", "trust", cwd=first)
    recall(web, None)
    approve()
    recall(web, CHANGED)
    recall(variant, VARIANT)
    cli("project", "unlink", cwd=web)
    recall(web, None)
    recall(first / "mobile", CHANGED)
    approve()
    recall(web, CHANGED)

    web.rename(home / "previous-web")
    clone(origins / "web", web)
    recall(web, None)
    cli("repo", "trust", cwd=web)
    recall(web, None)
    cli("project", "unlink", cwd=web)
    approve()
    recall(web, CHANGED)
    (first / case).write_text((first / case).read_text().replace("**Share with:** web, ", "**Share with:** "))
    cli("repo", "trust", cwd=first)
    recall(web, None)
    recall(first / "mobile", None)
    manifest.write_text(json.dumps({"groups": [{"source": groups[0]["source"],
                                                 "recipients": groups[0]["recipients"][1:]}]}))
    approve()
    recall(web, None)
    recall(first / "mobile", CHANGED)
    recall(variant, VARIANT)
    print("Passed stale review, drift, reapproval, unlink, same-path replacement and audience removal.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("khudi", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="khudi-workspace-") as temp:
        exercise(args.khudi.resolve(strict=True), Path(temp).resolve())
