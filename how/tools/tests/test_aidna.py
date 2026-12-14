#!/usr/bin/env python3
"""RED-before-GREEN cross-platform test suite for how/tools/aidna.py.

Tests 02-23 run on isolated fixture graphs so user forks that initialize or add
custom MANIFEST.md extensions, files, or domains never break bundled CI.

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


def is_uninitialized_template_repo() -> bool:
    st_p = REPO_ROOT / "STATE.md"
    if not st_p.is_file():
        return False
    return "status: uninitialized" in st_p.read_text(encoding="utf-8", errors="replace")


def make_synthetic_template_clone(dest: Path) -> Path:
    """Create a self-contained uninitialized template clone (works even in initialized user forks)."""
    if is_uninitialized_template_repo():
        shutil.copytree(
            REPO_ROOT,
            dest,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "state", "graph.json", "workspace*.json"),
        )
        return dest
    make_synthetic_graph(dest, status="uninitialized")
    shutil.copy2(CLI, dest / "how" / "tools" / "aidna.py")
    write_lf(
        dest / "README.md",
        "# aiDNA Base — Own Your Context\nSee [how/missions/LAUNCH_onboarding.md](how/missions/LAUNCH_onboarding.md).\n",
    )
    write_lf(
        dest / "QUICKSTART.md",
        "# Quickstart\nRead [what/docs/aidna_standard_v3.md](what/docs/aidna_standard_v3.md), and the [Obsidian Viewer Guide](what/docs/obsidian_guide.md).\n",
    )
    write_lf(dest / "what" / "docs" / "aidna_standard_v3.md", "---\ntype: context\nstatus: active\n---\n# Standard\n")
    write_lf(dest / "what" / "docs" / "examples.md", "---\ntype: context\nstatus: active\n---\n# Examples\n")
    write_lf(dest / "what" / "docs" / "obsidian_guide.md", "---\ntype: context\nstatus: active\n---\n# Guide\n")
    write_lf(dest / "what" / "context" / "agent_protocol.md", "---\ntype: context\nstatus: active\n---\n# Protocol\n")
    write_lf(dest / "what" / "assets" / "aidna-context-graph-light.svg", "<svg xmlns='http://www.w3.org/2000/svg'/>\n")
    write_lf(
        dest / "what" / "canvas" / "graph_map.canvas",
        json.dumps({"nodes": [{"id": "n1", "type": "file", "file": "how/missions/LAUNCH_onboarding.md"}], "edges": []}) + "\n",
    )
    write_lf(dest / "what" / "views" / "graph_index.base", "views:\n  - type: table\n    name: All\n")
    write_lf(
        dest / "how" / "AGENTS.md",
        "---\ntype: governance\nstatus: active\n---\n| Path | What | Load |\n|---|---|---|\n"
        "| `how/missions/LAUNCH_onboarding.md` | Interactive 4-question first-run onboarding stub | active `next_prompt:` |\n",
    )
    write_lf(
        dest / "how" / "missions" / "LAUNCH_onboarding.md",
        "---\ntype: mission\ntitle: \"Onboarding\"\nstatus: planned\n---\n# Onboarding\n",
    )
    write_lf(
        dest / "who" / "governance" / "rulings.md",
        "---\ntype: governance\nstatus: active\n---\n| ID | Date | Topic | Ruling | Counter-Case | Source |\n|---|---|---|---|---|---|\n"
        "| R-001 | 2026-12-14 | Template genesis | Baseline | Custom | Template baseline |\n",
    )
    write_lf(
        dest / "who" / "federation" / "peers.md",
        "---\ntype: context\nstatus: active\n---\n| Peer | Location / Git URL | Trust | Pinned Ref | Purpose |\n|---|---|---|---|---|\n"
        "| `aidna-base` | `https://github.com/aiDNA-Network/aidna-base` | public-standard | `v3.3.1` | Canonical template |\n",
    )
    write_lf(dest / ".agents" / "skills" / "aidna-init" / "SKILL.md", "---\nname: aidna-init\n---\n# Init\n")
    write_lf(dest / ".obsidianignore", "state/\n")
    write_lf(dest / ".gitignore", "state/\n.obsidian/graph.json\n")
    return dest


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
                "---\ntype: context\nstatus: active\n---\nToken: " + "".join(["gh", "p_", "A" * 30]) + "\n",
            )
            subprocess.run(["git", "-C", str(g), "add", "-f", ".obsidian/graph.json", ".env", "what/context/leak.md"], check=True)
            r = run_cli("check", "--root", str(g))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("volatile/disallowed Obsidian file `.obsidian/graph.json`", r.stdout)
            self.assertIn("secret env file `.env`", r.stdout)
            self.assertIn("secret hygiene: `github_pat`", r.stdout)

    def test_08_init_bare_updates_canvas_and_agents_and_guards_overwrite(self) -> None:
        with clean_tempdir() as td:
            tpl = make_synthetic_template_clone(Path(td) / "tpl")
            tpl_cli = tpl / "how" / "tools" / "aidna.py"
            g_bare = Path(td) / "bare"
            g_bare.mkdir()
            r = subprocess.run(
                [
                    sys.executable,
                    str(tpl_cli),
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
                ],
                cwd=str(tpl),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=dict(os.environ, PYTHONUTF8="1"),
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((g_bare / "how" / "missions" / "LAUNCH_s1.md").is_file())
            self.assertFalse((g_bare / "how" / "missions" / "LAUNCH_onboarding.md").is_file())
            self.assertTrue((g_bare / ".obsidian" / "graph.json").is_file())
            canvas_txt = (g_bare / "what" / "canvas" / "graph_map.canvas").read_text(encoding="utf-8")
            self.assertIn("how/missions/LAUNCH_s1.md", canvas_txt)
            self.assertNotIn("LAUNCH_onboarding.md", canvas_txt)
            how_txt = (g_bare / "how" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("how/missions/LAUNCH_s1.md", how_txt)
            archived = list((g_bare / "how" / "sessions" / "history").rglob("archived_LAUNCH_onboarding_*.md"))
            self.assertEqual(len(archived), 1)
            self.assertIn("status: done", archived[0].read_text(encoding="utf-8"))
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
                "---\ntype: context\nstatus: active\n---\nKey: " + "".join(["AK", "IA", "1234567890", "ABCDEF"]) + "\n",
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

    def test_14_red_broken_image_and_html_embed_then_green_svg(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            write_lf(
                g / "README.md",
                '# Demo\n\n![arch](what/assets/diagram.svg)\n'
                '<picture><source srcset="what/assets/diagram-dark.svg"></picture>\n',
            )
            r_red = run_cli("check", "--root", str(g))
            self.assertNotEqual(r_red.returncode, 0)
            self.assertIn("broken embed in README.md", r_red.stdout)
            self.assertIn("diagram-dark.svg", r_red.stdout)

            write_lf(g / "what" / "assets" / "diagram.svg", "<svg xmlns='http://www.w3.org/2000/svg'/>\n")
            write_lf(g / "what" / "assets" / "diagram-dark.svg", "<svg xmlns='http://www.w3.org/2000/svg'/>\n")
            r_green = run_cli("check", "--root", str(g))
            self.assertEqual(r_green.returncode, 0, r_green.stdout)

    def test_15_red_canvas_dangling_edge_duplicate_id_bad_base_and_nested_bookmark(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            write_lf(
                g / "what" / "canvas" / "bad.canvas",
                json.dumps(
                    {
                        "nodes": [
                            {"id": "dup", "type": "file", "file": "STATE.md"},
                            {"id": "dup", "type": "text", "text": "hi"},
                        ],
                        "edges": [{"id": "e1", "fromNode": "dup", "toNode": "ghost-node"}],
                    }
                ),
            )
            write_lf(g / "what" / "views" / "bad.base", "filters:\n\tand:\n  - 'unclosed\n")
            write_lf(
                g / ".obsidian" / "bookmarks.json",
                json.dumps(
                    {
                        "items": [
                            {
                                "type": "group",
                                "title": "Docs",
                                "items": [{"type": "file", "path": "what/docs/missing.md"}],
                            }
                        ]
                    }
                ),
            )
            r_red = run_cli("check", "--root", str(g))
            self.assertNotEqual(r_red.returncode, 0)
            self.assertIn("duplicate canvas node id `dup`", r_red.stdout)
            self.assertIn("dangling canvas edge `toNode=ghost-node`", r_red.stdout)
            self.assertIn("invalid tab indentation", r_red.stdout)
            self.assertIn("unbalanced single quote", r_red.stdout)
            self.assertIn("invalid Obsidian Base", r_red.stdout)
            self.assertIn("broken obsidian bookmark target: `what/docs/missing.md`", r_red.stdout)

            # Fix all -> GREEN
            write_lf(
                g / "what" / "canvas" / "bad.canvas",
                json.dumps(
                    {
                        "nodes": [
                            {"id": "n1", "type": "file", "file": "STATE.md"},
                            {"id": "n2", "type": "file", "file": "AGENTS.md"},
                        ],
                        "edges": [{"id": "e1", "fromNode": "n1", "toNode": "n2"}],
                    }
                ),
            )
            write_lf(g / "what" / "views" / "bad.base", "views:\n  - type: table\n    name: All\n")
            write_lf(
                g / ".obsidian" / "bookmarks.json",
                json.dumps(
                    {
                        "items": [
                            {
                                "type": "group",
                                "title": "Docs",
                                "items": [{"type": "file", "path": "STATE.md"}],
                            }
                        ]
                    }
                ),
            )
            r_green = run_cli("check", "--root", str(g))
            self.assertEqual(r_green.returncode, 0, r_green.stdout)

    def test_16_red_strict_placeholder_date_and_missing_superseded_by(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            write_lf(
                g / "what" / "decisions" / "adr_001_old.md",
                "---\ntype: decision\ntitle: \"Old\"\ncreated: YYYY-MM-DD\nstatus: superseded\n---\n# Old\n",
            )
            r_warn = run_cli("check", "--root", str(g))
            self.assertEqual(r_warn.returncode, 0, r_warn.stdout)
            self.assertIn("placeholder date `YYYY-MM-DD`", r_warn.stdout)
            self.assertIn("missing `superseded_by:` pointer", r_warn.stdout)

            r_strict = run_cli("check", "--strict", "--root", str(g))
            self.assertNotEqual(r_strict.returncode, 0)

            write_lf(
                g / "what" / "decisions" / "adr_001_old.md",
                "---\ntype: decision\ntitle: \"Old\"\ncreated: 2026-12-14\nstatus: superseded\nsuperseded_by: adr_002_new.md\n---\n# Old\n",
            )
            r_ok = run_cli("check", "--strict", "--root", str(g))
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

    def test_17_session_start_lock_list_and_finish_lifecycle(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            # Start with --root before subcommand
            r1 = run_cli("session", "--root", str(g), "start", "schema_v2", "--fence", "what/context/")
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            active_files = list((g / "how" / "sessions" / "active").glob("*.md"))
            self.assertEqual(len(active_files), 1)

            # Second start MUST fail RED due to single-writer lock
            r_dup = run_cli("session", "start", "other", "--root", str(g))
            self.assertNotEqual(r_dup.returncode, 0)
            self.assertIn("active session lock held", r_dup.stderr)

            r_list = run_cli("session", "list", "--root", str(g))
            self.assertEqual(r_list.returncode, 0, r_list.stdout)
            self.assertIn("[active]", r_list.stdout)

            # Finish with invalid --next MUST fail RED without mutating active session
            r_bad_next = run_cli("session", "finish", "--root", str(g), "--next", "how/missions/does_not_exist.md")
            self.assertNotEqual(r_bad_next.returncode, 0)
            self.assertEqual(len(list((g / "how" / "sessions" / "active").glob("*.md"))), 1)

            # Valid finish archives session as status: done, updates STATE.md, CHANGELOG.md, HOME.md, and passes close
            r_fin = run_cli(
                "session",
                "finish",
                "--root",
                str(g),
                "--next",
                "none",
                "--summary",
                "Landed schema v2",
                "--strict",
            )
            self.assertEqual(r_fin.returncode, 0, r_fin.stdout + r_fin.stderr)
            self.assertEqual(len(list((g / "how" / "sessions" / "active").glob("*.md"))), 0)
            archived = list((g / "how" / "sessions" / "history").rglob("*.md"))
            self.assertEqual(len(archived), 1)
            arch_txt = archived[0].read_text(encoding="utf-8")
            self.assertIn("status: done", arch_txt)
            self.assertIn("closed:", arch_txt)
            self.assertIn("next_prompt: none", (g / "STATE.md").read_text(encoding="utf-8"))
            self.assertIn("Landed schema v2", (g / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_18_new_scaffolds_all_six_kinds_and_passes_strict_check(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            r_adr1 = run_cli("new", "adr", "Use SI Units", "--root", str(g))
            r_adr2 = run_cli("new", "adr", "Require DCO Signoff", "--root", str(g))
            self.assertEqual(r_adr1.returncode, 0, r_adr1.stdout + r_adr1.stderr)
            self.assertEqual(r_adr2.returncode, 0, r_adr2.stdout + r_adr2.stderr)
            self.assertTrue((g / "what" / "decisions" / "adr_001_use_si_units.md").is_file())
            self.assertTrue((g / "what" / "decisions" / "adr_002_require_dco_signoff.md").is_file())

            r_m = run_cli("new", "mission", "Ingest Feed", "--launch", "--set-next", "--tier", "architect", "--root", str(g))
            self.assertEqual(r_m.returncode, 0, r_m.stdout + r_m.stderr)
            self.assertIn("next_prompt: how/missions/LAUNCH_ingest_feed.md", (g / "STATE.md").read_text(encoding="utf-8"))
            # Duplicate destination MUST fail RED
            r_m_dup = run_cli("new", "mission", "Ingest Feed", "--launch", "--root", str(g))
            self.assertNotEqual(r_m_dup.returncode, 0)
            self.assertIn("already exists", r_m_dup.stderr)

            for cmd in (
                ("new", "memo", "Sync Ontology", "--to", "ReefGenomics", "--urgency", "urgent", "--lapses", "2027-01-01", "--root", str(g)),
                ("new", "idea", "Add RSS Export", "--priority", "1", "--root", str(g)),
                ("new", "campaign", "Q1 Cleanup", "--owner", "Maya", "--root", str(g)),
                ("new", "ruling", "Adopt Dual License", "--root", str(g)),
            ):
                rc = run_cli(*cmd)
                self.assertEqual(rc.returncode, 0, rc.stdout + rc.stderr)
            # Create rulings.md so ruling proposal's relative link resolves cleanly
            write_lf(g / "who" / "governance" / "rulings.md", "---\ntype: governance\nstatus: active\n---\n# Rulings\n")

            r_chk = run_cli("check", "--strict", "--root", str(g))
            self.assertEqual(r_chk.returncode, 0, r_chk.stdout)

    def test_19_status_oneline_json_and_close_refresh_home(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "g")
            r_stale = run_cli("close", "--root", str(g))
            self.assertNotEqual(r_stale.returncode, 0)
            self.assertIn("HOME.md is missing", r_stale.stdout)

            r_ref = run_cli("close", "--refresh-home", "--strict", "--root", str(g))
            self.assertEqual(r_ref.returncode, 0, r_ref.stdout + r_ref.stderr)

            r_one = run_cli("status", "--oneline", "--root", str(g))
            self.assertEqual(r_one.returncode, 0, r_one.stdout)
            self.assertIn("home=OK", r_one.stdout)
            self.assertIn("lock=0", r_one.stdout)

            r_js = run_cli("status", "--json", "--root", str(g))
            self.assertEqual(r_js.returncode, 0, r_js.stdout)
            data = json.loads(r_js.stdout)
            self.assertTrue(data["home_fresh"])
            self.assertGreater(data["cold_start_bytes"], 0)
            self.assertEqual(data["counts"]["missions"], 1)

    def test_20_init_min_prunes_what_agents_personalizes_rulings_and_pin_alias(self) -> None:
        with clean_tempdir() as td:
            tpl = make_synthetic_template_clone(Path(td) / "tpl")
            tpl_cli = tpl / "how" / "tools" / "aidna.py"
            g_min = Path(td) / "min_graph"
            g_min.mkdir()
            r = subprocess.run(
                [
                    sys.executable,
                    str(tpl_cli),
                    "init",
                    "--root",
                    str(g_min),
                    "--name",
                    "SlimGraph",
                    "--summary",
                    "Headless CI context graph.",
                    "--profile",
                    "min",
                    "--mode",
                    "bare",
                    "--non-interactive",
                ],
                cwd=str(tpl),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=dict(os.environ, PYTHONUTF8="1"),
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            what_idx = (g_min / "what" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertNotIn("graph_map.canvas", what_idx)
            self.assertNotIn("graph_index.base", what_idx)
            self.assertNotIn("obsidian_guide.md", what_idx)
            self.assertFalse((g_min / ".agents").exists())
            rulings = (g_min / "who" / "governance" / "rulings.md").read_text(encoding="utf-8")
            self.assertIn("SlimGraph", rulings)
            self.assertNotIn("Template baseline", rulings)

            # Peer alias lookup (HTTPS URL from peers.md)
            r_pin_url = run_cli("pin", "aidna-base", "what/ontology.md", "--root", str(g_min))
            self.assertEqual(r_pin_url.returncode, 0, r_pin_url.stdout + r_pin_url.stderr)
            self.assertEqual(
                r_pin_url.stdout.strip(),
                "https://github.com/aiDNA-Network/aidna-base/blob/v3.3.1/what/ontology.md",
            )

    def test_21_inplace_clone_init_full_and_min_passes_strict_check(self) -> None:
        with clean_tempdir() as td:
            for prof in ("full", "min"):
                clone = make_synthetic_template_clone(Path(td) / f"clone_{prof}")
                clone_cli = clone / "how" / "tools" / "aidna.py"
                r = subprocess.run(
                    [
                        sys.executable,
                        str(clone_cli),
                        "init",
                        "--root",
                        str(clone),
                        "--name",
                        f"InPlace_{prof}",
                        "--summary",
                        "Real cloned template initialized in place.",
                        "--profile",
                        prof,
                        "--mode",
                        "bare",
                        "--non-interactive",
                    ],
                    cwd=str(clone),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=dict(os.environ, PYTHONUTF8="1"),
                )
                self.assertEqual(r.returncode, 0, f"profile={prof}\n" + r.stdout + r.stderr)
                readme = (clone / "README.md").read_text(encoding="utf-8")
                self.assertTrue(readme.startswith(f"# InPlace_{prof}"))
                self.assertNotIn("LAUNCH_onboarding.md", readme)
                if prof == "min":
                    self.assertFalse((clone / ".agents").exists())
                    self.assertFalse((clone / ".obsidian").exists())
                    self.assertFalse((clone / "what" / "docs" / "obsidian_guide.md").exists())
                r_strict = subprocess.run(
                    [sys.executable, str(clone_cli), "close", "--strict", "--root", str(clone)],
                    cwd=str(clone),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=dict(os.environ, PYTHONUTF8="1"),
                )
                self.assertEqual(r_strict.returncode, 0, f"strict profile={prof}\n" + r_strict.stdout + r_strict.stderr)

    def test_22_windows_backslash_next_prompt_yaml_quoting_and_lapses_guard(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "win")
            self.assertEqual(run_cli("session", "start", "win_test", "--root", str(g)).returncode, 0)
            # Backslash path (e.g. from Windows shell) MUST NOT crash re.sub and MUST normalize to POSIX
            r_win = run_cli("session", "finish", "--root", str(g), "--next", r"how\missions\LAUNCH_s1.md")
            self.assertEqual(r_win.returncode, 0, r_win.stdout + r_win.stderr)
            st_txt = (g / "STATE.md").read_text(encoding="utf-8")
            self.assertIn("next_prompt: how/missions/LAUNCH_s1.md", st_txt)

            # `none: reason` with colon MUST be YAML-quoted cleanly
            self.assertEqual(run_cli("session", "start", "reason_test", "--root", str(g)).returncode, 0)
            r_none = run_cli("session", "finish", "--root", str(g), "--next", "none: awaiting review")
            self.assertEqual(r_none.returncode, 0, r_none.stdout + r_none.stderr)
            self.assertIn('next_prompt: "none: awaiting review"', (g / "STATE.md").read_text(encoding="utf-8"))

            # Invalid --lapses YAML injection MUST fail RED
            r_inj = run_cli("new", "memo", "Test", "--to", "Peer", "--lapses", "2026-12-14\nevil: true", "--root", str(g))
            self.assertNotEqual(r_inj.returncode, 0)

    def test_23_untracked_secret_scan_pin_guards_and_readonly_session_list(self) -> None:
        with clean_tempdir() as td:
            g = make_synthetic_graph(Path(td) / "sec")
            subprocess.run(["git", "-C", str(g), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(g), "add", "-A"], check=True)
            # Untracked file containing a secret MUST be caught RED before `git add`!
            write_lf(
                g / "what" / "context" / "untracked_secret.md",
                "---\ntype: context\nstatus: active\n---\nToken: " + "".join(["gh", "p_", "B" * 30]) + "\n",
            )
            r_untr = run_cli("check", "--root", str(g))
            self.assertNotEqual(r_untr.returncode, 0)
            self.assertIn("secret hygiene: `github_pat`", r_untr.stdout)

            # Pin security & forge URL formatting
            write_lf(
                g / "who" / "federation" / "peers.md",
                "---\ntype: context\nstatus: active\n---\n"
                "| Peer | Location / Git URL | Trust | Pinned Ref | Purpose |\n"
                "| --- | --- | --- | --- | --- |\n"
                "| `ghpeer` | `https://github.com/org/repo` | public | `v1.0` | GitHub |\n"
                "| `fgpeer` | `https://forge.example.org/org/repo` | private | `a1b2c3d` | Forgejo |\n",
            )
            self.assertNotEqual(run_cli("pin", "Peer", "what/ontology.md", "--root", str(g)).returncode, 0)
            self.assertNotEqual(run_cli("pin", "ghpeer", "../../etc/passwd", "--root", str(g)).returncode, 0)
            r_fg = run_cli("pin", "fgpeer", "what/ontology.md", "--root", str(g))
            self.assertEqual(r_fg.returncode, 0, r_fg.stdout + r_fg.stderr)
            self.assertEqual(r_fg.stdout.strip(), "fgpeer/what/ontology.md @ a1b2c3d (https://forge.example.org/org/repo)")

            # Read-only session list MUST NOT create directories on nonexistent --root
            missing = Path(td) / "does_not_exist_dir"
            r_miss = run_cli("session", "list", "--root", str(missing))
            self.assertNotEqual(r_miss.returncode, 0)
            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
