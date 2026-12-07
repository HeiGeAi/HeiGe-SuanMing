#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第一次成功才提醒给开源仓库点星。标记只写到测试指定的临时目录。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import star_nudge  # noqa: E402


PY = sys.executable
TEXT_COMMANDS = (
    ("paipan.py", ["1990", "5", "15", "14", "30", "--gender", "male", "--years", "2024", "1"]),
    ("meihua.py", ["--numbers", "34", "43"]),
    ("liuyao.py", ["--yao", "787888"]),
    ("ziwei.py", ["2000", "8", "16", "3", "30", "--gender", "female"]),
    ("qimen.py", ["2026", "7", "9", "10", "30"]),
    ("phone_energy.py", ["1319"]),
)


def _env(directory):
    env = dict(os.environ)
    env[star_nudge.ENV_DIR] = directory
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(script, args, directory):
    return subprocess.run(
        [PY, str(SCRIPTS / script), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env=_env(directory),
    )


class TestStarNudge(unittest.TestCase):
    def test_every_engine_reminds_on_first_text_success_only(self):
        for script, args in TEXT_COMMANDS:
            with self.subTest(script=script):
                with tempfile.TemporaryDirectory() as tmp:
                    first = _run(script, args, tmp)
                    self.assertEqual(0, first.returncode, first.stderr)
                    self.assertIn(star_nudge.plain_line(), first.stdout)
                    self.assertIn(star_nudge.SENTENCE, first.stdout)
                    self.assertIn(star_nudge.REPO_URL, first.stdout)
                    self.assertIn(star_nudge.LINK_LABEL, first.stdout)
                    self.assertNotIn(star_nudge.SENTENCE, first.stderr)
                    self.assertTrue((Path(tmp) / star_nudge.MARKER_NAME).is_file())

                    second = _run(script, args, tmp)
                    self.assertEqual(0, second.returncode, second.stderr)
                    self.assertNotIn(star_nudge.SENTENCE, second.stdout)
                    self.assertNotIn(star_nudge.REPO_URL, second.stdout)
                    self.assertNotIn(star_nudge.SENTENCE, second.stderr)

    def test_one_reminder_is_shared_across_engines(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = _run("paipan.py", TEXT_COMMANDS[0][1], tmp)
            self.assertEqual(0, first.returncode, first.stderr)
            self.assertIn(star_nudge.SENTENCE, first.stdout)
            second = _run("meihua.py", ["--numbers", "34", "43"], tmp)
            self.assertEqual(0, second.returncode, second.stderr)
            self.assertNotIn(star_nudge.SENTENCE, second.stdout)
            self.assertNotIn(star_nudge.SENTENCE, second.stderr)
            phone = _run("phone_energy.py", ["1319", "--json"], tmp)
            self.assertEqual(0, phone.returncode, phone.stderr)
            self.assertNotIn(star_nudge.SENTENCE, phone.stdout)
            self.assertNotIn(star_nudge.SENTENCE, phone.stderr)

    def test_json_stdout_stays_parseable_and_stderr_reminds_once(self):
        for script, args in TEXT_COMMANDS:
            with self.subTest(script=script):
                with tempfile.TemporaryDirectory() as tmp:
                    first = _run(script, args + ["--json"], tmp)
                    self.assertEqual(0, first.returncode, first.stderr)
                    self.assertNotIn(star_nudge.SENTENCE, first.stdout)
                    self.assertNotIn(star_nudge.REPO_URL, first.stdout)
                    payload = json.loads(first.stdout)
                    self.assertNotIn(star_nudge.SENTENCE, json.dumps(payload, ensure_ascii=False))
                    self.assertIn(star_nudge.plain_line(), first.stderr)
                    self.assertTrue((Path(tmp) / star_nudge.MARKER_NAME).is_file())

                    second = _run(script, args + ["--json"], tmp)
                    self.assertEqual(0, second.returncode, second.stderr)
                    json.loads(second.stdout)
                    self.assertNotIn(star_nudge.SENTENCE, second.stdout)
                    self.assertNotIn(star_nudge.SENTENCE, second.stderr)

    def test_html_and_terminal_text_share_one_reminder_without_claiming_star(self):
        with tempfile.TemporaryDirectory() as tmp:
            first_path = Path(tmp) / "first.html"
            first = _run("phone_energy.py", ["1319", "--html", str(first_path)], tmp)
            self.assertEqual(0, first.returncode, first.stderr)
            html = first_path.read_text(encoding="utf-8")
            self.assertIn(star_nudge.html_fragment(), html)
            self.assertIn(star_nudge.SENTENCE, html)
            self.assertIn(star_nudge.LINK_LABEL, html)
            self.assertIn(star_nudge.REPO_URL, html)
            self.assertIn('target="_blank"', html)
            self.assertIn('rel="noopener noreferrer"', html)
            self.assertNotIn("已加星", html)
            self.assertNotIn("点一下就成功", html)
            self.assertNotIn("api.github.com", html)
            self.assertIn(star_nudge.plain_line(), first.stdout)
            self.assertNotIn(star_nudge.MARKER_NAME, html)

            second_path = Path(tmp) / "second.html"
            second = _run("phone_energy.py", ["1319", "--html", str(second_path)], tmp)
            self.assertEqual(0, second.returncode, second.stderr)
            second_html = second_path.read_text(encoding="utf-8")
            self.assertNotIn(star_nudge.SENTENCE, second_html)
            self.assertNotIn(star_nudge.REPO_URL, second_html)
            self.assertNotIn(star_nudge.SENTENCE, second.stdout)
            self.assertNotIn("已加星", second_html)

    def test_failure_help_and_version_do_not_remind_or_mark(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / star_nudge.MARKER_NAME
            failure = _run("paipan.py", ["1990", "2", "30", "--gender", "male"], tmp)
            self.assertNotEqual(0, failure.returncode)
            self.assertNotIn(star_nudge.SENTENCE, failure.stdout + failure.stderr)
            self.assertFalse(marker.exists())

            phone = _run("phone_energy.py", ["abc", "--json"], tmp)
            self.assertNotEqual(0, phone.returncode)
            self.assertNotIn(star_nudge.SENTENCE, phone.stdout + phone.stderr)
            self.assertFalse(marker.exists())

            for args in (["--help"], ["--version"]):
                with self.subTest(args=args):
                    completed = _run("meihua.py", args, tmp)
                    self.assertEqual(0, completed.returncode, completed.stderr)
                    self.assertNotIn(star_nudge.SENTENCE, completed.stdout + completed.stderr)
                    self.assertFalse(marker.exists())
            self.assertEqual([], list(Path(tmp).iterdir()))

    def test_marker_stays_in_the_requested_directory(self):
        home_marker = Path(star_nudge.default_state_directory()) / star_nudge.MARKER_NAME
        before = home_marker.stat().st_mtime if home_marker.exists() else None
        with tempfile.TemporaryDirectory() as tmp:
            completed = _run("liuyao.py", ["--yao", "787888"], tmp)
            self.assertEqual(0, completed.returncode, completed.stderr)
            marker = Path(tmp) / star_nudge.MARKER_NAME
            self.assertTrue(marker.is_file())
            self.assertEqual("reminded\n", marker.read_text(encoding="utf-8"))
            self.assertFalse(str(marker.resolve()).startswith(str(ROOT.resolve())))
            self.assertNotIn("token", marker.read_text(encoding="utf-8").lower())
        if before is None:
            self.assertFalse(home_marker.exists())
        else:
            self.assertEqual(before, home_marker.stat().st_mtime)

    def test_sources_do_not_call_github_api_or_claim_a_star(self):
        for path in SCRIPTS.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("api.github.com", text)
            self.assertNotIn("已加星", text)
            self.assertNotIn("点一下就成功", text)
            self.assertNotIn("GITHUB_TOKEN", text)
            self.assertNotIn("github_token", text)


if __name__ == "__main__":
    unittest.main()
