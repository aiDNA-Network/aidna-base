#!/usr/bin/env python3
"""RED-before-GREEN cross-platform test suite for how/tools/aidna.py.

Tests 02-16 run on isolated synthetic fixture graphs so user forks that add
custom MANIFEST.md extensions, files, or domains never break CI.

SPDX-License-Identifier: Apache-2.0
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Iterator

REPO_ROOT = Path(__file__).resolve().parents[3]
CLI = REPO_ROOT / "how" / "tools" / "aidna.py"


def _rm_readonly(func, path, _exc_info) -> None:
    try:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        func(path)
    except OSError:
        pass


@contextlib.contextmanager
def clean_tempdir() -> Iterator[Path]:
    td = Path(tempfile.mkdtemp(prefix="aidna_test_"))
    try:
        yield td
    finally:
        shutil.rmtree(td, onerror=_rm_readonly)


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
    )


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def make_synthetic_graph(root: Path, *, status: str = "active") -> Path:
    """Create a minimal, self-contained valid aiDNA graph fixture."""
    write_lf(
        root / "AGENTS.md",
        "---\ntype: governance\ntitle: \"Fixture\"\nstatus: active\n---\n# Fixture\nSee [STATE.md](STATE.md).\n",
    )
    write_lf(root / "CLAUDE.md", "@AGENTS.md\n")
    write_lf(root / "GEMINI.md", "@AGENTS.md\n")
    write_lf(
        root / "MANIFEST.md",
        "---\ntype: manifest\ntitle: \"Fixture\"\nstatus: active\nlicense: \"Apache-2.0\"\n"
        "aidna_conformance: \"standard+aidna_v3.full\"\n---\n# MANIFEST\n\n**Purpose.** Fixture graph.\n",
    )
    write_lf(
        root / "STATE.md",
        f"---\ntype: state\ntitle: \"STATE\"\nstatus: {status}\nnext_prompt: how/missions/LAUNCH_s1.md\n---\n"
        "# STATE\n\n## Now\n\n- Ready.\n\n## Blockers\n\nNone.\n",
    )
    write_lf(
        root / "STATE_history.md",
        "---\ntype: state_history\ntitle: \"STATE History\"\nstatus: active\n---\n# STATE History\n",
    )
    write_lf(root / "CHANGELOG.md", "# CHANGELOG\n\n- 2026-12-14 — Init.\n")
    write_lf(
        root / "how" / "missions" / "LAUNCH_s1.md",
        "---\ntype: mission\ntitle: \"S1\"\nstatus: planned\n---\n# S1\n",
    )
    (root / "how" / "sessions" / "active").mkdir(parents=True, exist_ok=True)
    (root / "how" / "sessions" / "history").mkdir(parents=True, exist_ok=True)
    write_lf(
        root / "what" / "AGENTS.md",
        "---\ntype: governance\ntitle: \"what/\"\nstatus: active\n---\n| Path | What |\n|---|---|\n| `what/ontology.md` | Ontology |\n",
    )
    write_lf(
        root / "what" / "ontology.md",
        "---\ntype: context\ntitle: \"Ontology\"\nstatus: active\n---\n# Ontology\n",
    )
    write_lf(
        root / "who" / "AGENTS.md",
        "---\ntype: governance\ntitle: \"who/\"\nstatus: active\n---\n# who/\n",
    )
    write_lf(
        root / ".obsidian" / "graph-colorgroups.json",
        json.dumps(
            {
                "defaults": {"showArrow": True},
                "colorGroups": [
                    {"query": "path:who/", "color": {"a": 1, "rgb": 13805823}},
                    {"query": "path:what/", "color": {"a": 1, "rgb": 6607615}},
                    {"query": "path:how/", "color": {"a": 1, "rgb": 9429158}},
                ],
            }
        )
        + "\n",
    )
    write_lf(
        root / ".obsidian" / "bookmarks.json",
        json.dumps({"items": [{"type": "file", "path": "STATE.md", "title": "STATE"}]}) + "\n",
    )
    return root


class AidnaCLITests(unittest.TestCase):
    def test_01_repo_passes_check_and_home_determinism(self) -> None:
        r = run_cli("check", "--root", str(REPO_ROOT))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        h = run_cli("home", "--root", str(REPO_ROOT), "--check")
        self.assertEqual(h.returncode, 0, h.stdout + h.stderr)

    def test_02_red_ceiling_exceeded(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            write_lf(g / "STATE.md", "---\ntype: state\nstatus: active\nnext_prompt: none\n---\n\n" + ("x" * 9000))
            r = run_cli("check", "--root", str(g))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("ceiling exceeded: STATE.md", r.stdout)

    def test_03_red_invalid_or_missing_frontmatter_vocab(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            write_lf(g / "what" / "context" / "bad_vocab.md", "---\ntype: banana\nstatus: vibes\n---\n# Bad\n")
            write_lf(g / "what" / "context" / "no_fm.md", "# Missing frontmatter\n")
            r = run_cli("check", "--root", str(g))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("invalid type `banana`", r.stdout)
            self.assertIn("invalid status `vibes`", r.stdout)
            self.assertIn("frontmatter missing in `what/context/no_fm.md`", r.stdout)

    def test_04_red_path_traversal_and_broken_links_but_obsidian_spaces_green(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            write_lf(g / "what" / "context" / "Meeting Notes.md", "---\ntype: context\nstatus: active\n---\n# Notes\n")
            write_lf(
                g / "what" / "context" / "ok_space.md",
                "---\ntype: context\nstatus: active\n---\nSee [Notes](Meeting%20Notes.md) and inline `[fake](nope.md)`.\n",
            )
            r_ok = run_cli("check", "--root", str(g))
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

            # Now inject traversal & broken link -> RED
            write_lf(
                g / "STATE.md",
                "---\ntype: state\nstatus: active\nnext_prompt: /etc/passwd\n---\n# S\n",
            )
            write_lf(
                g / "what" / "context" / "escape.md",
                "---\ntype: context\nstatus: active\n---\nSee [esc](../../../../etc/hosts) and [dead](./ghost.md).\n",
            )
            r_bad = run_cli("check", "--root", str(g))
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertIn("next_prompt must be relative", r_bad.stdout)
            self.assertIn("escapes graph root", r_bad.stdout)
            self.assertIn("broken link", r_bad.stdout)

    def test_05_red_active_session_lock_in_check_and_close(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            run_cli("home", "--root", str(g))
            act = g / "how" / "sessions" / "active"
            write_lf(act / "s1.md", "---\ntype: session\nstatus: active\n---\n# 1\n")
            # close MUST fail when active lock still held
            rc_close = run_cli("close", "--root", str(g))
            self.assertNotEqual(rc_close.returncode, 0)
            self.assertIn("active session lock not released", rc_close.stdout)
            # second file MUST fail check
            write_lf(act / "s2.md", "---\ntype: session\nstatus: active\n---\n# 2\n")
            rc_chk = run_cli("check", "--root", str(g))
            self.assertNotEqual(rc_chk.returncode, 0)
            self.assertIn("collision lock violated", rc_chk.stdout)

    def test_06_red_unexpected_root_entry_and_broken_canvas(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            write_lf(g / "random_dump.txt", "oops\n")
            write_lf(
                g / "what" / "canvas" / "map.canvas",
                json.dumps({"nodes": [{"id": "n1", "type": "file", "file": "does/not/exist.md"}], "edges": []}),
            )
            r = run_cli("check", "--root", str(g))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("root_shape: unexpected root entry `random_dump.txt`", r.stdout)
            self.assertIn("broken canvas node file", r.stdout)

    def test_07_red_tracked_obsidian_and_secrets_and_env(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            subprocess.run(["git", "-C", str(g), "init", "-q"], check=True)
            write_lf(g / ".obsidian" / "graph.json", '{"scale": 1.0}\n')
            write_lf(g / ".env", "KEY=value\n")
            write_lf(
                g / "what" / "context" / "leak.md",
                "---\ntype: context\nstatus: active\n---\nToken: " + "ghp_" + "A" * 30 + "\n",
            )
            subprocess.run(["git", "-C", str(g), "add", "-f", ".obsidian/graph.json", ".env", "what/context/leak.md"], check=True)
            r = run_cli("check", "--root", str(g))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("volatile/disallowed Obsidian file `.obsidian/graph.json`", r.stdout)
            self.assertIn("secret env file `.env`", r.stdout)
            self.assertIn("secret hygiene: `github_pat`", r.stdout)

    def test_08_init_bare_updates_canvas_and_agents_and_guards_overwrite(self) -> None:
        with clean_tempdir() as td:
            g_bare = Path(td) / "bare"
            g_bare.mkdir()
            r = run_cli(
                "init",
                "--root",
                str(g_bare),
                "--name",
                'Coral "Atlas"',
                "--summary",
                "Open reef genomics context graph.",
                "--profile",
                "full",
                "--mode",
                "bare",
                "--persona",
                "Linnaeus",
                "--license",
                "Apache-2.0",
                "--non-interactive",
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((g_bare / "how" / "missions" / "LAUNCH_s1.md").is_file())
            self.assertFalse((g_bare / "how" / "missions" / "LAUNCH_onboarding.md").is_file())
            self.assertTrue((g_bare / ".obsidian" / "graph.json").is_file())
            # Canvas & how/AGENTS.md must point to LAUNCH_s1.md, NOT deleted onboarding
            canvas_txt = (g_bare / "what" / "canvas" / "graph_map.canvas").read_text(encoding="utf-8")
            self.assertIn("how/missions/LAUNCH_s1.md", canvas_txt)
            self.assertNotIn("LAUNCH_onboarding.md", canvas_txt)
            how_txt = (g_bare / "how" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("how/missions/LAUNCH_s1.md", how_txt)
            # Archived onboarding must be status: done
            archived = list((g_bare / "how" / "sessions" / "history").rglob("archived_LAUNCH_onboarding_*.md"))
            self.assertEqual(len(archived), 1)
            self.assertIn("status: done", archived[0].read_text(encoding="utf-8"))
            # Re-running init without --force MUST refuse
            r_again = run_cli("init", "--root", str(g_bare), "--name", "Clobber", "--non-interactive")
            self.assertNotEqual(r_again.returncode, 0)
            self.assertIn("already initialized", r_again.stderr)

    def test_09_init_embedded_into_real_software_repo_and_embedded_secret_scan(self) -> None:
        with clean_tempdir() as td:
            app_repo = Path(td) / "my-app"
            write_lf(app_repo / "src" / "app.py", "print('hello')\n")
            write_lf(app_repo / "README.md", "# My App\n")
            subprocess.run(["git", "-C", str(app_repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(app_repo), "add", "src/app.py", "README.md"], check=True)

            r = run_cli(
                "init",
                "--root",
                str(app_repo),
                "--name",
                "MyApp",
                "--summary",
                "Embedded context graph for MyApp.",
                "--profile",
                "min",
                "--mode",
                "embedded",
                "--non-interactive",
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((app_repo / ".agentic" / "how" / "tools" / "aidna.py").is_file())
            self.assertFalse((app_repo / ".agentic" / ".obsidian").exists())
            self.assertIn(".agentic/AGENTS.md", (app_repo / "AGENTS.md").read_text(encoding="utf-8"))

            # Running bundled embedded CLI from software repo root with NO --root flag must auto-detect .agentic/
            emb_cli = app_repo / ".agentic" / "how" / "tools" / "aidna.py"
            r_auto = subprocess.run([sys.executable, str(emb_cli), "check"], cwd=str(app_repo), capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r_auto.returncode, 0, r_auto.stdout + r_auto.stderr)

            # Secret tracked inside .agentic/ MUST be caught even though .git lives in parent app_repo!
            write_lf(
                app_repo / ".agentic" / "what" / "context" / "secret.md",
                "---\ntype: context\nstatus: active\n---\nKey: " + "AKIA" + "1234567890ABCDEF\n",
            )
            subprocess.run(["git", "-C", str(app_repo), "add", ".agentic/what/context/secret.md"], check=True)
            r_sec = subprocess.run([sys.executable, str(emb_cli), "check"], cwd=str(app_repo), capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertNotEqual(r_sec.returncode, 0)
            self.assertIn("secret hygiene: `aws_access_key`", r_sec.stdout)

    def test_10_graduate_preserves_subbullets_and_auto_detects_order(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "grad")
            # Chronological (oldest-first) with indented sub-bullet on newest item
            bullets = "\n".join(
                f"- 2026-12-{i:02d}: Milestone {i}\n  - detail for {i}" for i in range(1, 8)
            )
            write_lf(
                g / "STATE.md",
                f"---\ntype: state\nstatus: active\nnext_prompt: none\n---\n\n# STATE\n\n## Now\n\n{bullets}\n\n## Blockers\n\nNone.\n",
            )
            r = run_cli("graduate", "--root", str(g), "--force", "--keep", "2", "--apply")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("oldest-first", r.stdout)
            self.assertIn("loss-gate PASS", r.stdout)
            state_now = (g / "STATE.md").read_text(encoding="utf-8")
            hist = (g / "STATE_history.md").read_text(encoding="utf-8")
            # Kept newest 2 (6 & 7) intact with their sub-bullets; archived oldest 1..5
            self.assertIn("Milestone 7", state_now)
            self.assertIn("detail for 7", state_now)
            self.assertNotIn("Milestone 1", state_now)
            self.assertIn("Milestone 1", hist)
            self.assertIn("detail for 1", hist)

    def test_11_obsidian_sync_preserves_user_scale(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "obs")
            gp = g / ".obsidian" / "graph.json"
            write_lf(gp, json.dumps({"scale": 0.42, "linkDistance": 210}))
            r = run_cli("obsidian-sync", "--root", str(g))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            merged = json.loads(gp.read_text(encoding="utf-8"))
            self.assertEqual(merged["scale"], 0.42)
            self.assertEqual(merged["linkDistance"], 210)
            self.assertEqual(len(merged["colorGroups"]), 3)

    def test_12_federation_pin_command(self) -> None:
        with clean_tempdir() as td:
            peer = make_synthetic_graph(Path(td) / "PeerGraph")
            subprocess.run(["git", "-C", str(peer), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(peer), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(peer), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(peer), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(peer), "commit", "-q", "-m", "init"], check=True)
            r = run_cli("pin", str(peer), "what/ontology.md")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertRegex(r.stdout.strip(), r"^PeerGraph/what/ontology\.md @ [0-9a-f]{7}$")

    def test_13_nonexistent_root_fails_cleanly_without_traceback(self) -> None:
        r = run_cli("check", "--root", "/nonexistent/aidna/path/that/does/not/exist")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
