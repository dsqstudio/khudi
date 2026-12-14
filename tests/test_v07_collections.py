"""Any skill collection works with Khudi: those made for `npx skills add`, one-skill repositories, and sorted ones."""
from __future__ import annotations


from test_v07_setup_layers_migration import Isolated


class Collections(Isolated):
    def repo(self, name: str, *skills: str, extra: dict[str, str] | None = None) -> str:
        root = self.home / "src" / name
        for s in skills:
            f = root / s / "SKILL.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"---\nname: {f.parent.name}\ndescription: Use when the user wants {f.parent.name}.\n---\nBody\n", encoding="utf-8")
        for path, text in (extra or {}).items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
        self.git(root, "init", "-q")
        self.git(root, "add", ".")
        self.git(root, "commit", "-qm", "one")
        return root.as_uri()

    def community(self) -> set[str]:
        return {s for s in self.skills() if not s.startswith("khudi-")}

    def setUp(self) -> None:
        super().setUp()
        (self.home / ".claude").mkdir(exist_ok=True)
        self.khudi("init")

    def test_choose_some_skills_from_a_collection(self) -> None:
        from khudilib import layers

        url = self.repo("pack", "skills/pdf", "skills/docx", "skills/.curated/slides", "skills/office/sheets")
        with_choice = lambda names: f"https://example.com/maya/pack@{names}"  # noqa: E731
        self.assertEqual(layers.split_choice(with_choice("pdf,docx")), ("https://example.com/maya/pack", ["docx", "pdf"]))
        for plain in ("git@example.com:maya/pack", "people", "/srv/a@b", "maya/pack"):
            self.assertEqual(layers.split_choice(plain), (plain, []))
        for link in ("tree/main/skills/pdf", "blob/main/skills/pdf/SKILL.md"):
            self.assertEqual(layers._expand_source(f"https://github.com/maya/pack/{link}")[1], "maya/pack@pdf")
        gitconfig = self.home / "gitconfig"  # github.com leads to the folder here, so nothing goes online
        gitconfig.write_text(f'[url "{url}"]\n\tinsteadOf = https://github.com/maya/pack.git\n[protocol "file"]\n\tallow = always\n', encoding="utf-8")
        self.env["GIT_CONFIG_GLOBAL"] = str(gitconfig)

        out = self.khudi("layer", "add", "maya/pack", "--list").stdout
        for s in ("pdf: Use when", "docx", "slides", "sheets", "Nothing was added"):
            self.assertIn(s, out)
        self.assertEqual(self.community(), set())
        self.assertIn("It has: docx, pdf, sheets, slides", self.khudi("layer", "add", "maya/pack@nope", ok=False).stderr)
        self.khudi("layer", "add", "maya/pack", "--skill", "pdf")
        self.assertEqual(self.community(), {"pdf"})
        self.khudi("layer", "add", "maya/pack@docx")  # a second choice joins the first
        self.assertEqual(self.community(), {"pdf", "docx"})
        self.assertIn('"maya/pack@docx,pdf"', (self.home / ".khudi/khudi.toml").read_text(encoding="utf-8"))
        self.khudi("sync")
        self.assertEqual(self.community(), {"pdf", "docx"})
        toml = self.home / ".khudi/khudi.toml"  # changing the line by hand is just as good
        toml.write_text(toml.read_text(encoding="utf-8").replace("@docx,pdf", "@slides,docx,pdf"), encoding="utf-8")
        for _ in range(2):
            self.assertNotIn("removed", self.khudi("sync").stdout)
            self.assertEqual(self.community(), {"pdf", "docx", "slides"})
        self.assertEqual(toml.read_text(encoding="utf-8").count("maya/pack"), 1)
        self.assertNotIn("skill:sheets", self.khudi("hydrate", "sheets").stdout)
        self.khudi("layer", "update", "maya/pack")
        self.khudi("layer", "add", "maya/pack")
        self.assertEqual(self.community(), {"pdf", "docx", "slides", "sheets"})
        self.assertIn("Now off: docx, sheets, slides", self.khudi("layer", "add", "maya/pack@pdf").stdout)
        self.khudi("layer", "remove", "maya/pack")
        self.assertEqual(self.community(), set())

    def test_one_skill_and_agents_folders(self) -> None:
        one = self.repo("one", extra={"SKILL.md": "---\nname: tidy\ndescription: Use when someone wants it tidy.\n---\nx\n"})
        self.khudi("layer", "add", one)
        self.khudi("layer", "add", self.repo("two", ".agents/skills/plan", "examples/skills/other"))
        self.assertEqual(self.community(), {"tidy", "plan"})
        self.assertIn('Test whether my tidy skill', self.khudi("test", "tidy", ok=False).stderr)
        self.assertIn('Test whether my one skill', self.khudi("test", "one", ok=False).stderr)

    def test_scripts_inside_a_skill_can_be_run(self) -> None:
        self.khudi("layer", "add", self.repo("calc", "skills/add", extra={"skills/add/scripts/sum.py": "import sys\nprint(sum(map(int, sys.argv[1:])))\n"}))
        self.assertEqual(self.khudi("run", "calc", "2", "3").stdout.strip(), "5")

    def test_a_hidden_skill_and_a_skill_inside_a_skill_stay_out(self) -> None:
        from khudilib.layers import layer_skills

        self.repo("deep", "skills/a", "skills/a/template/b", extra={"skills/c/SKILL.md": "---\nname: c\ndescription: x\nmetadata:\n  internal: true\n---\n"})
        self.assertEqual(set(layer_skills(self.home / "src/deep")), {"a"})
        # What the user put away in their own folder stays away.
        old = self.brain / "skills/_archive/remember/SKILL.md"
        old.parent.mkdir(parents=True)
        old.write_text("---\nname: remember\ndescription: old\n---\nOLD\n", encoding="utf-8")
        self.khudi("sync")
        self.assertNotIn("OLD", (self.home / ".claude/skills/khudi-remember/SKILL.md").read_text(encoding="utf-8"))
