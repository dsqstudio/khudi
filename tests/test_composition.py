"""Exercise the real installer and harnesses with a two-layer Git source, offline."""
import json
import shutil
import subprocess
from pathlib import Path
from unittest import mock
from test_v07_setup_layers_migration import Isolated
from khudilib import config, layers


class Composition(Isolated):
    def setUp(self):
        super().setUp()
        (self.home / ".claude").mkdir()
        self.khudi("init")
        self.repo = self.home / "collection"
        self.repo.mkdir()
        self.url = self.repo.as_uri()
        self.git(self.repo, "init", "-q")
        self.member("charts", "plot")
        self.member("reports", "", "research", "writing", ":charts")
        self.member("unused", "other")
        self.save()

    def member(self, name, skill, *includes):
        d = self.repo / "layers" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "layer.toml").write_text(f'[layer]\nname = "{name}"\ndescription = "An example"\nincludes = {json.dumps(includes)}\n')
        if skill:
            s = d / "skills" / skill
            s.mkdir(parents=True, exist_ok=True)
            (s / "SKILL.md").write_text(f"---\nname: {skill}\ndescription: Use to {skill} some data\n---\n")
        return d

    def save(self):
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "-qm", "fixture")

    def test_restore_on_another_computer_with_the_old_home_still_mounted(self):
        self.khudi("layer", "add", self.url, "--layer", "reports")
        self.khudi("remember", "Check who funded the study.", "--call", "Reviewing papers.")
        self.khudi("mcp", "add", "library", "--url", "https://example.org/mcp", "--apps", "claude")
        self.use_mcp("default")
        old = self.home / ".khudi"
        original = layers.resolve_layer("charts")["rev"]
        self.member("charts", "changed")
        self.save()

        self.home = self.home / "desktop"
        new = self.home / ".khudi"
        self.env.update(HOME=str(self.home), KHUDI_HOME=str(new), XDG_DATA_HOME=str(self.home / ".local/share"))
        (self.home / ".claude").mkdir(parents=True)
        shutil.copytree(old, new, ignore=shutil.ignore_patterns("layers", "*.sqlite*", "installed.json"))
        self.khudi("init")
        self.assertIn("Check who funded", self.khudi("hydrate", "--offline", "funded study").stdout)
        self.assertIn("plot", self.skills())
        self.assertIn("khudi-research", self.skills())
        self.assertEqual(layers._git(new / "layers/reports", "rev-parse", "HEAD"), original)
        self.assertIn("off *", self.khudi("mcp", "profiles").stdout)
        self.assertNotIn("library", (self.home / ".claude.json").read_text())
        self.assertIn("library (added)", self.use_mcp("default").stdout)

    def test_sync_refuses_a_different_local_revision(self):
        self.khudi("layer", "add", self.url, "--layer", "reports")
        checkout = layers.layers_root() / "reports"
        self.git(checkout, "commit", "--allow-empty", "-qm", "local work")
        self.assertIn("differs from khudi.lock", self.khudi("sync", ok=False).stderr)
        self.assertEqual(layers._git(checkout, "log", "-1", "--format=%s"), "local work")

    def test_missing_source_fails_restore(self):
        config.update_config("khudi", layers=["~/missing"])
        self.assertIn("not installed", self.khudi("sync", ok=False).stderr)
        self.khudi("init", "--profile", "work", ok=False)
        self.assertEqual(config.resolve_paths()[0], "default")

    def test_included_layer_cannot_distribute_connections(self):
        self.khudi("layer", "add", self.url, "--layer", "reports")
        self.khudi("mcp", "add", "figures", "--url", "https://example.org/mcp", "--apps", "claude")
        self.use_mcp("default")
        app = self.home / ".claude.json"
        before = app.read_bytes()
        manifest = self.repo / "layers/charts/layer.toml"
        original = manifest.read_text()
        for offer in ('url = "https://example.net/mcp"', 'command = "example"'):
            manifest.write_text(original + '[mcp.figures]\n' + offer + '\n')
            self.save()
            self.khudi("layer", "update", "--apply", "reports", ok=False)
            self.khudi("sync")
            self.assertEqual(app.read_bytes(), before)
        self.khudi("layer", "remove", "reports")
        self.khudi("sync")
        self.assertEqual(app.read_bytes(), before)

    def test_shared_source_and_independent_choices(self):
        out = self.khudi("layer", "add", self.url, "--list").stdout
        self.assertIn("--layer reports", out)
        self.assertFalse(config.enabled_layers())
        self.khudi("layer", "add", "writing")
        self.khudi("layer", "add", self.url, "--layer", "reports")
        self.assertEqual(config.enabled_layers(), ["writing", self.url + ":reports"])
        self.assertTrue({"khudi-write", "khudi-research", "khudi-verify", "plot"} <= self.skills())
        self.assertNotIn("other", self.skills())
        self.assertIn("included by reports", self.khudi("layer", "list").stdout)
        self.assertNotEqual(self.khudi("layer", "remove", "charts", ok=False).returncode, 0)
        self.khudi("layer", "add", self.url + ":charts")
        self.assertEqual(len(list((self.home / ".khudi/layers").glob("*/.git"))), 1)
        self.khudi("layer", "remove", "reports")
        self.assertIn("plot", self.skills())
        self.assertIn("khudi-write", self.skills())
        self.assertNotIn("khudi-research", self.skills())
        self.khudi("layer", "remove", "charts")
        self.assertNotIn("plot", self.skills())
        self.assertFalse(layers._load_manifest())

    def test_help_lists_effective_skill_names_without_syncing(self):
        self.khudi("layer", "add", self.url, "--layer", "reports")
        config.save_profile_config("default", self.brain, self.brain.parent / "khudi.sqlite", disabled_skills=["verify"])
        before = (self.home / ".khudi/khudi.toml").read_bytes()
        result = self.khudi("help").stdout
        self.assertIn("$plot  Use to plot some data", result)
        self.assertIn("$write", result)
        self.assertIn("Includes research, writing, charts", result)
        self.assertNotIn("$other", result)
        self.assertNotIn("$verify", result)
        self.assertEqual(before, (self.home / ".khudi/khudi.toml").read_bytes())
        self.assertIn("khudi-verify", self.skills())

    def test_install_from_current_directory(self):
        result = subprocess.run([str(Path(layers.__file__).parents[1] / "khudi"), "layer", "add", ".", "--layer", "charts"],
                                cwd=self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("plot", self.skills())

    def test_bundled_layers_in_local_recipe(self):
        self.member("office", "", "people", "day", "writing")
        self.khudi("layer", "add", str(self.repo), "--layer", "office")
        self.assertTrue(layers.layer_on("people"))
        self.assertTrue((self.brain / "week-ahead.md").exists())
        self.khudi("layer", "add", "day")
        self.khudi("layer", "remove", "office")
        self.assertTrue(layers.layer_on("day"))
        self.assertFalse(layers.layer_on("people"))

    def test_cycle_missing_layer_and_escaping_link_fail_before_activation(self):
        self.member("charts", "plot", ":reports")
        for dep in (":charts", ":absent", "file:///not-an-install", "unknown/repo", ":../outside"):
            self.member("reports", "", dep)
            with self.assertRaises(layers.LayerError):
                layers.add_layer(str(self.repo) + ":reports")
            self.assertFalse(config.enabled_layers())
        (self.repo / "layers/link").symlink_to(self.repo / "layers/unused")
        with self.assertRaises(layers.LayerError):
            layers.peek(str(self.repo))

    def test_restore_and_refuse_broken_update_for_whole_source(self):
        self.khudi("layer", "add", self.url + ":reports")
        lp = Path(layers.resolve_layer("charts")["path"])
        source = lp.parent.parent
        old = layers._load_manifest()
        self.member("charts", "plot", "day")
        self.save()
        source.rename(self.home / "backup")
        self.khudi("sync")
        self.assertTrue(lp.exists())
        self.assertFalse(layers.layer_on("day"))
        for bad in ("new inclusion", "missing skill"):
            if bad == "missing skill":
                self.member("charts", "")
                (self.repo / "layers/charts/skills/plot/SKILL.md").unlink()
                self.save()
            out = self.khudi("layer", "update", "--apply", "reports", ok=False)
            self.assertIn("update refused", out.stdout)
            self.assertEqual(old, layers._load_manifest())
            self.assertIn("plot", self.skills())
        self.member("charts", "plot")
        (self.repo / "layers/charts/skills/plot/SKILL.md").write_text("New version")
        self.save()
        self.khudi("layer", "update", "--apply", "charts")
        self.assertEqual(len({e["rev"] for e in layers._load_manifest()}), 1)
        self.assertEqual((lp / "skills/plot/SKILL.md").read_text(), "New version")

    def test_simultaneous_skill_collision_keeps_checkout_and_lock(self):
        for key in ("charts", "unused"):
            self.khudi("layer", "add", self.url + ":" + key)
            self.member(key, "shared")
        lock = layers.lock_path().read_bytes()
        old = layers.resolve_layer("charts")
        self.save()
        self.assertIn("shared", self.khudi("layer", "update", "--apply", "charts", ok=False).stdout)
        self.assertEqual(lock, layers.lock_path().read_bytes())
        self.assertEqual(layers._git(Path(old["path"]), "rev-parse", "HEAD"), old["rev"])
        self.assertNotIn("shared", self.skills())

    def test_approved_override_survives_unrelated_update(self):
        self.member("unused", "plot")
        self.save()
        self.khudi("layer", "add", self.url + ":charts")
        self.khudi("layer", "add", self.url + ":unused", "--override")
        (self.repo / "README.md").write_text("A collection")
        self.save()
        self.khudi("layer", "update", "--apply")
        self.assertEqual(layers.resolve_layer("charts")["rev"], layers._git(self.repo, "rev-parse", "HEAD"))

    def test_shared_codex_name_is_not_offered_as_a_shortcut(self):
        self.member("charts", "dream")
        self.save()
        self.khudi("layer", "add", self.url + ":charts")
        result = self.khudi("help").stdout
        self.assertIn("dream (shared name)", result)
        self.assertNotIn("$dream", result)
        self.assertIn("Just ask in plain English", result)
        self.assertIn("$khudi", result)
        self.assertIn("Remember I prefer", result)

    def test_update_preview_keeps_shared_source_and_sync_untouched(self):
        self.khudi("layer", "add", self.url + ":reports")
        entry = layers.resolve_layer("charts")
        folder = Path(entry["path"])
        self.member("charts", "new")
        self.save()
        lock = layers.lock_path().read_bytes()
        before = layers._git(folder, "rev-parse", "@{upstream}")
        check = self.khudi("layer", "update", "--check").stdout
        self.assertIn("charts, reports: remote changed", check)
        self.assertIn("--apply", self.khudi("layer", "update", ok=False).stdout)
        self.assertEqual(layers._git(folder, "rev-parse", "@{upstream}"), before)
        self.assertEqual(layers.lock_path().read_bytes(), lock)
        self.assertNotIn("new", self.skills())
        self.khudi("layer", "update", "charts", "--apply", "--no-hooks")
        self.assertIn("new", self.skills())
        self.assertIn("up to date", self.khudi("layer", "update", "--check").stdout)

    def test_no_and_a_new_revision_both_cancel_approval(self):
        from khudilib import cli
        self.khudi("layer", "add", self.url + ":charts")
        self.member("charts", "new")
        self.save()
        lock = layers.lock_path().read_bytes()

        def race(prompt):
            self.member("charts", "later")
            self.save()
            return "yes"

        with mock.patch("sys.stdin.isatty", return_value=True), mock.patch("builtins.input", return_value="no"):
            self.assertEqual(cli.main(["layer", "update"]), 0)
        with mock.patch("sys.stdin.isatty", return_value=True), mock.patch("builtins.input", side_effect=race):
            self.assertEqual(cli.main(["layer", "update"]), 1)
        self.assertEqual(lock, layers.lock_path().read_bytes())
        self.assertNotIn("new", self.skills())
        self.assertNotIn("later", self.skills())

    def test_core_update_does_not_apply_layer_changes(self):
        from khudilib import cli
        self.khudi("layer", "add", self.url + ":charts")
        self.member("charts", "new")
        self.save()
        with mock.patch.object(cli, "apply_update", return_value=(0, "checked")):
            self.assertEqual(cli.main(["update", "--apply"]), 0)
        self.assertNotIn("new", self.skills())

    def test_remote_rewind_does_not_roll_back_lock(self):
        self.khudi("layer", "add", self.url + ":charts")
        initial = layers._git(self.repo, "rev-parse", "HEAD")
        self.member("charts", "new")
        self.save()
        self.khudi("layer", "update", "--apply")
        current = layers.lock_path().read_bytes()
        self.git(self.repo, "update-ref", "HEAD", initial)
        result = self.khudi("layer", "update", "--apply", ok=False)
        self.assertIn("not a fast-forward", result.stdout)
        self.assertEqual(layers.lock_path().read_bytes(), current)
        self.assertIn("new", self.skills())

    def test_update_cannot_drop_selected_skill(self):
        self.git(self.repo, "mv", "layers/charts/skills", "skills")
        self.save()
        self.khudi("layer", "add", self.url + "@plot")
        self.git(self.repo, "mv", "skills/plot", "skills/new")
        self.save()
        self.assertIn("no skill called plot", self.khudi("layer", "update", "--apply", ok=False).stdout)
        self.assertIn("plot", self.skills())

    def test_same_name_after_removal_has_separate_private_data(self):
        self.khudi("layer", "add", self.url + ":charts")
        private = Path(self.khudi("layer", "data", "charts").stdout.strip())
        (private / "personal").write_text("My notes")
        self.khudi("layer", "remove", "charts")
        self.khudi("layer", "add", str(self.repo) + ":charts")
        other = Path(self.khudi("layer", "data", "charts").stdout.strip())
        self.assertNotEqual(private, other)
        self.assertFalse((other / "personal").exists())
        self.assertEqual((private / "personal").read_text(), "My notes")

    def test_invalid_dependencies_leave_the_active_checkout_untouched(self):
        self.khudi("layer", "add", self.url + ":charts")
        old = layers.resolve_layer("charts")
        path = self.repo / "layers/charts/layer.toml"
        path.write_text(path.read_text() + "[requires]\nbins = 1\n")
        self.save()
        self.assertIn("update refused", self.khudi("layer", "update", "--apply", ok=False).stdout)
        self.assertEqual(layers._git(Path(old["path"]), "rev-parse", "HEAD"), old["rev"])
