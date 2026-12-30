"""Exercise the learning path and the original engineering entry point."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHELL = shutil.which("pwsh") or shutil.which("powershell")
COMMON = {"AGENTS.md", "handoff.md", "roadmap.md", "learning-notes.md"}
LEARNING = COMMON | {"mind-map.md"}
ENGINEERING = COMMON | {"requirements.md", "test-plan.md", "test-log.md", "report.md"}


@unittest.skipUnless(SHELL, "PowerShell is required for project initialization")
class Projects(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.skill = self.root / "example skill"
        for subdir in ("scripts", "assets"):
            shutil.copytree(ROOT / subdir, self.skill / subdir)

    def start(self, name, directory, *args, success=True):
        run = subprocess.run(
            [SHELL, "-NoProfile", "-NonInteractive", "-File",
             str(self.skill / "scripts" / name), "-ProjectPath", str(directory), *args],
            cwd=self.root, capture_output=True, timeout=30,
        )
        self.assertEqual(run.returncode == 0, success, run.stderr)

    def test_learning_resume(self):
        project = self.root / "学习 目录"
        self.start("Initialize-Project.ps1", project, "-Mode", "Learning")
        self.assertEqual({p.name for p in project.iterdir()}, LEARNING)
        for name in LEARNING:
            self.assertEqual((project / name).read_bytes(),
                             (ROOT / "assets" / "learning" / name).read_bytes())
        for name in ("mind-map.md", "handoff.md", "learning-notes.md"):
            (project / name).write_text("我的原文 " + name, encoding="utf-8")
        before = {p.name: p.read_bytes() for p in project.iterdir()}
        self.start("Initialize-Project.ps1", project)
        self.assertEqual({p.name: p.read_bytes() for p in project.iterdir()}, before)

    def test_existing_engineering_project(self):
        project = self.root / "风扇 旧项目"
        project.mkdir()
        old = {"test-log.md": b"R01", "AGENTS.md": b"custom", "raw.csv": b"42"}
        for name, body in old.items():
            (project / name).write_bytes(body)
        self.start("Initialize-TestProject.ps1", project)
        self.assertEqual({p.name for p in project.iterdir()}, ENGINEERING | set(old))
        for name, body in old.items():
            self.assertEqual((project / name).read_bytes(), body)
        for name in ENGINEERING - set(old):
            self.assertEqual((project / name).read_bytes(),
                             (ROOT / "assets" / "templates" / name).read_bytes())

    def test_keep_projects_outside_skill(self):
        for name in ("Initialize-Project.ps1", "Initialize-TestProject.ps1"):
            self.start(name, self.skill / "work", success=False)
            self.assertFalse((self.skill / "work").exists())


if __name__ == "__main__":
    unittest.main()
