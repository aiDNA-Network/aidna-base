#!/usr/bin/env python3
"""aidna.py — Portable, zero-dependency CLI for aiDNA context graphs.

Subcommands:
  init           Initialize a template repo into a concrete aiDNA graph (bare or embedded)
  check          Validate ceilings, frontmatter vocab, root shape, links, canvas, lock, and hygiene
  home           Deterministically generate HOME.md from governance files (no external deps)
  graduate       Verbatim-graduate older STATE.md entries into STATE_history.md with loss-gate
  obsidian-sync  Merge tracked .obsidian/graph-colorgroups.json into gitignored graph.json
  pin            Print an immutable `<peer>/<path> @ <sha7>` federation pointer for a peer repo
  close          Run full sitting-close conformance gate (enforces empty active session lock)
  doctor         Inspect environment, hooks, harness entrypoints, and Obsidian viewer health

SPDX-License-Identifier: Apache-2.0
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

VERSION = "3.3.0"

CEILINGS = {
    "AGENTS.md": 12288,
    "CLAUDE.md": 12288,
    "GEMINI.md": 12288,
    "STATE.md": 8192,
    "MANIFEST.md": 6144,
    "HOME.md": 12288,
}
STATE_GRADUATE_TRIGGER = 6144
TEMPLATE_CEILING = 8192
SKILL_CEILING = 8192
OBSIDIAN_BUDGET = 25600

BASE_TYPES = {
    "governance",
    "state",
    "state_history",
    "manifest",
    "session",
    "campaign",
    "mission",
    "decision",
    "context",
    "coordination",
    "idea",
    "census",
    "brief",
    "skill",
}

BASE_STATUSES = {
    "uninitialized",
    "proposed",
    "planned",
    "open",
    "active",
    "done",
    "accepted",
    "rejected",
    "deferred",
    "superseded",
}

ROOT_ALLOWED = {
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "STATE.md",
    "STATE_history.md",
    "MANIFEST.md",
    "CHANGELOG.md",
    "HOME.md",
    "README.md",
    "QUICKSTART.md",
    "LICENSE",
    "NOTICE",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "manifest_sha256.txt",
    ".gitignore",
    ".gitattributes",
    ".git",
    ".github",
    ".obsidian",
    ".obsidianignore",
    ".agents",
    ".claude",
    ".codex",
    ".cursor",
    ".gemini",
    ".vscode",
    ".env",
    ".env.example",
    ".venv",
    ".pytest_cache",
    "Thumbs.db",
    "what",
    "how",
    "who",
    "state",
}

SECRET_PATTERNS = [
    ("github_pat", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}\b")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9\-_]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-proj-[A-Za-z0-9\-_]{20,}\b")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b")),
    ("stripe_live_key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{20,}\b")),
    ("hf_token", re.compile(r"\bhf_[A-Za-z0-9]{24,}\b")),
    (
        "private_key_block",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |ED25519 |PGP |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    ),
]

LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
FM_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def read_text_lf(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")


def yaml_quote(val: str) -> str:
    clean = re.sub(r"[\r\n]+", " ", val).strip()
    return json.dumps(clean, ensure_ascii=False)


def sanitize_single_line(val: str) -> str:
    return re.sub(r"[\r\n]+", " ", val).strip()


def is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def resolve_graph_root(root_arg: str | None) -> Path:
    base = Path(root_arg).resolve() if root_arg else Path.cwd().resolve()
    if (base / ".agentic" / "MANIFEST.md").is_file() and not (base / "MANIFEST.md").is_file():
        return base / ".agentic"
    return base


def _strip_inline_comment(val: str) -> str:
    if not val:
        return val
    if val[0] in ("'", '"'):
        quote = val[0]
        idx = 1
        while idx < len(val):
            if val[idx] == "\\" and quote == '"':
                idx += 2
                continue
            if val[idx] == quote:
                return val[1:idx]
            idx += 1
        return val
    if " #" in val:
        return val.split(" #", 1)[0].strip()
    return val.strip()


def parse_frontmatter(text: str) -> dict[str, str]:
    clean = text.lstrip("\ufeff")
    m = FM_RE.match(clean)
    if not m:
        return {}
    out: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#") or line.startswith((" ", "\t", "-")):
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = _strip_inline_comment(v.strip())
    return out


def parse_manifest_tables(manifest_text: str) -> tuple[set[str], set[str]]:
    """Extract registered extra root entries and extra type values from MANIFEST.md."""
    extra_roots: set[str] = set()
    extra_types: set[str] = set()
    section = ""
    for line in manifest_text.splitlines():
        s = line.strip()
        if s.startswith("## "):
            section = s[3:].strip().lower()
            continue
        if not s.startswith("|") or s.startswith("|---") or s.startswith("| ---"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() in ("entry", "extension", "path"):
            continue
        if section.startswith("root exceptions"):
            for tok in re.findall(r"`([^`]+)`", cells[0]):
                extra_roots.add(tok.rstrip("/"))
        elif section.startswith("extensions"):
            kind = cells[1].lower()
            if "type" in kind:
                for tok in re.findall(r"`([^`]+)`", cells[0]):
                    extra_types.add(tok)
    return extra_roots, extra_types


def extract_section(text: str, heading: str) -> str:
    lines = text.splitlines()
    buf: list[str] = []
    capture = False
    target = f"## {heading}".lower()
    for line in lines:
        if line.strip().lower() == target:
            capture = True
            continue
        if capture and line.startswith("## "):
            break
        if capture:
            buf.append(line)
    return "\n".join(buf).strip()


def run_git(root: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        probe = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode != 0 or probe.stdout.strip() != "true":
            return None
        return subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None


def _scan_file_for_secrets(fp: Path, label_path: str, errors: list[str]) -> None:
    if fp.is_symlink() or not fp.is_file():
        return
    try:
        if fp.stat().st_size > 2_000_000:
            return
        raw = fp.read_bytes()
    except OSError:
        return
    if b"\x00" in raw[:8192]:
        return
    content = raw.decode("utf-8", errors="replace")
    for label, pat in SECRET_PATTERNS:
        if pat.search(content):
            errors.append(f"secret hygiene: `{label}` pattern detected in `{label_path}`")


def cmd_check(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    if not root.is_dir():
        print(f"aidna check [FAIL] root does not exist: {root}")
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {"root": str(root), "bytes": {}}

    manifest_path = root / "MANIFEST.md"
    extra_roots: set[str] = set()
    extra_types: set[str] = set()
    if manifest_path.is_file():
        extra_roots, extra_types = parse_manifest_tables(read_text_lf(manifest_path))
    else:
        errors.append("missing required MANIFEST.md at graph root")

    # 1. Required core files & byte ceilings
    for fname in ("AGENTS.md", "STATE.md", "MANIFEST.md"):
        p = root / fname
        if not p.is_file():
            errors.append(f"missing required governance file: {fname}")

    for fname, ceiling in CEILINGS.items():
        p = root / fname
        if p.is_file() and not p.is_symlink():
            sz = p.stat().st_size
            metrics["bytes"][fname] = sz
            if sz > ceiling:
                errors.append(f"ceiling exceeded: {fname} is {sz} B > {ceiling} B")
            elif fname == "STATE.md" and sz > STATE_GRADUATE_TRIGGER:
                warnings.append(
                    f"STATE.md is {sz} B (> {STATE_GRADUATE_TRIGGER} B trigger); run `aidna.py graduate`"
                )
            elif fname == "AGENTS.md" and sz > 8192:
                warnings.append(f"AGENTS.md is {sz} B (recommended target <= 8,192 B)")

    for shim in ("CLAUDE.md", "GEMINI.md"):
        sp = root / shim
        if sp.is_file() and (root / "AGENTS.md").is_file():
            stext = read_text_lf(sp).strip()
            if "@AGENTS.md" not in stext and "AGENTS.md" not in stext:
                warnings.append(f"{shim} exists beside AGENTS.md without referencing @AGENTS.md")

    # Template & skill ceilings
    tpl_dir = root / "how" / "templates"
    if tpl_dir.is_dir():
        for p in sorted(tpl_dir.glob("*.md")):
            if p.is_symlink() or not p.is_file():
                errors.append(f"invalid symlink or unreadable template: {p.relative_to(root)}")
                continue
            sz = p.stat().st_size
            if sz > TEMPLATE_CEILING:
                errors.append(f"template ceiling exceeded: {p.relative_to(root)} is {sz} B > {TEMPLATE_CEILING} B")

    skills_dir = root / ".agents" / "skills"
    if skills_dir.is_dir():
        for p in sorted(skills_dir.glob("*/SKILL.md")):
            if p.is_symlink() or not p.is_file():
                errors.append(f"invalid symlink or unreadable skill: {p.relative_to(root)}")
                continue
            sz = p.stat().st_size
            if sz > SKILL_CEILING:
                errors.append(f"skill ceiling exceeded: {p.relative_to(root)} is {sz} B > {SKILL_CEILING} B")

    # 2. Root shape check (allow .env.* local files if not tracked; tracked check runs in §7)
    allowed = ROOT_ALLOWED | extra_roots
    for entry in sorted(root.iterdir()):
        name = entry.name
        if name == ".DS_Store":
            warnings.append("untracked macOS .DS_Store present at root")
            continue
        if name.startswith(".env."):
            continue
        if name not in allowed:
            errors.append(
                f"root_shape: unexpected root entry `{name}` "
                "(move into what/how/who or register in MANIFEST.md ## Root exceptions)"
            )

    # 3. STATE.md next_prompt check (prevent path traversal / absolute paths / symlinks)
    state_path = root / "STATE.md"
    if state_path.is_file():
        sfm = parse_frontmatter(read_text_lf(state_path))
        next_p = sfm.get("next_prompt", "").strip()
        if not next_p:
            errors.append("STATE.md missing `next_prompt:` in frontmatter")
        elif next_p.lower() != "none" and not next_p.lower().startswith("none:"):
            np_obj = Path(next_p)
            if np_obj.is_absolute() or next_p.startswith(("/", "\\")):
                errors.append(f"STATE.md next_prompt must be relative, not absolute: `{next_p}`")
            else:
                target = root / np_obj
                if target.is_symlink() or not is_within(target, root):
                    errors.append(f"STATE.md next_prompt escapes graph root or is a symlink: `{next_p}`")
                elif not target.is_file():
                    errors.append(f"STATE.md next_prompt target does not exist: `{next_p}`")

    # 4. Single-writer active session lock
    active_dir = root / "how" / "sessions" / "active"
    if active_dir.is_dir():
        active_files = [
            p for p in active_dir.iterdir()
            if p.is_file() and p.name != ".gitkeep" and p.suffix == ".md"
        ]
        metrics["active_sessions"] = len(active_files)
        if len(active_files) > 1:
            names = ", ".join(p.name for p in sorted(active_files))
            errors.append(f"collision lock violated: {len(active_files)} files in how/sessions/active/ ({names})")

    # 5. Frontmatter closed vocabulary, required fields, symlinks & relative links
    valid_types = BASE_TYPES | extra_types
    skip_fm_names = {
        "README.md",
        "QUICKSTART.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "CODE_OF_CONDUCT.md",
        "CHANGELOG.md",
        "CLAUDE.md",
        "GEMINI.md",
    }
    skip_dirs = {".git", "state", ".obsidian", "fixtures", "tests", "__pycache__", ".venv", "node_modules"}

    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        if any(part in skip_dirs for part in rel.parts):
            continue
        rel_str = rel.as_posix()
        if p.is_symlink():
            if not is_within(p, root) or not p.exists():
                errors.append(f"symlink security: `{rel_str}` is dangling or escapes graph root")
            continue
        if not p.is_file():
            continue

        text = read_text_lf(p)
        in_templates = rel.parts[:2] == ("how", "templates")
        in_agent_skills = rel.parts[:2] == (".agents", "skills")
        in_history = rel.parts[:3] == ("how", "sessions", "history") or rel_str == "STATE_history.md"

        if p.name not in skip_fm_names and not in_templates and not in_agent_skills:
            fm = parse_frontmatter(text)
            if not fm:
                errors.append(f"frontmatter missing in `{rel_str}` (required: type and status)")
            else:
                tval = fm.get("type", "").strip()
                sval = fm.get("status", "").strip()
                if not tval:
                    errors.append(f"frontmatter missing required `type:` in `{rel_str}`")
                elif tval not in valid_types:
                    errors.append(f"vocab: invalid type `{tval}` in {rel_str}")
                if not sval:
                    errors.append(f"frontmatter missing required `status:` in `{rel_str}`")
                elif sval not in BASE_STATUSES:
                    errors.append(f"vocab: invalid status `{sval}` in {rel_str}")

        # Relative link check (skip templates and append-only history archives)
        if not in_templates and not in_history:
            in_fence = False
            for lineno, line in enumerate(text.splitlines(), 1):
                if line.strip().startswith(("```", "~~~")):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                stripped_line = INLINE_CODE_RE.sub("", line)
                for m in LINK_RE.finditer(stripped_line):
                    raw_target = m.group(1).strip()
                    if raw_target.startswith("<") and raw_target.endswith(">"):
                        raw_target = raw_target[1:-1].strip()
                    if (
                        not raw_target
                        or raw_target.startswith(("#", "http://", "https://", "mailto:", "obsidian://"))
                    ):
                        continue
                    target_path = unquote(raw_target.split("#", 1)[0].split(" ", 1)[0])
                    if not target_path or "<" in target_path or ">" in target_path:
                        continue
                    tp_obj = Path(target_path)
                    if tp_obj.is_absolute() or target_path.startswith(("/", "\\")):
                        errors.append(f"link security: absolute path in {rel_str}:{lineno} -> `{raw_target}`")
                        continue
                    resolved = (p.parent / tp_obj).resolve()
                    if not is_within(resolved, root):
                        errors.append(f"link security: path escapes graph root in {rel_str}:{lineno} -> `{raw_target}`")
                    elif not resolved.exists():
                        errors.append(f"broken link in {rel_str}:{lineno} -> `{raw_target}`")

    # 6. Obsidian viewer integrity (budget, 0 plugins, bookmarks & canvas file targets)
    obs = root / ".obsidian"
    if obs.is_dir():
        if (obs / "community-plugins.json").exists() or (obs / "plugins").exists():
            errors.append("obsidian hygiene: community plugins are forbidden in the zero-plugin base viewer")
        tracked_obs_bytes = sum(
            p.stat().st_size
            for p in obs.rglob("*")
            if p.is_file()
            and not p.is_symlink()
            and p.name not in ("graph.json", "workspace.json", "workspace-mobile.json")
        )
        metrics["obsidian_bytes"] = tracked_obs_bytes
        if tracked_obs_bytes > OBSIDIAN_BUDGET:
            errors.append(f"obsidian budget exceeded: {tracked_obs_bytes} B > {OBSIDIAN_BUDGET} B")

        bm_path = obs / "bookmarks.json"
        if bm_path.is_file():
            try:
                bm_data = json.loads(read_text_lf(bm_path))
                for item in bm_data.get("items", []):
                    if isinstance(item, dict) and item.get("type") == "file" and item.get("path"):
                        bp = root / item["path"]
                        if not is_within(bp, root) or not bp.exists():
                            errors.append(f"broken obsidian bookmark target: `{item['path']}`")
            except (json.JSONDecodeError, TypeError):
                errors.append("invalid JSON in .obsidian/bookmarks.json")

    for cp in sorted(root.rglob("*.canvas")):
        rel = cp.relative_to(root)
        if any(part in skip_dirs for part in rel.parts) or cp.is_symlink():
            continue
        try:
            cdata = json.loads(read_text_lf(cp))
            for node in cdata.get("nodes", []):
                if isinstance(node, dict) and node.get("type") == "file" and node.get("file"):
                    np = root / node["file"]
                    if not is_within(np, root) or not np.exists():
                        errors.append(f"broken canvas node file in {rel.as_posix()}: `{node['file']}`")
        except (json.JSONDecodeError, TypeError):
            errors.append(f"invalid JSON in canvas file: {rel.as_posix()}")

    # 7. Git hygiene & secret scan (with non-git fallback so secrets are ALWAYS caught)
    tracked_proc = run_git(root, "-c", "core.quotepath=false", "ls-files", "-z")
    if tracked_proc and tracked_proc.returncode == 0:
        tracked = [x for x in tracked_proc.stdout.split("\0") if x]
        for tf in tracked:
            if tf in (
                ".obsidian/graph.json",
                ".obsidian/workspace.json",
                ".obsidian/workspace-mobile.json",
                ".obsidian/cache",
                ".obsidian/community-plugins.json",
            ) or tf.startswith(".obsidian/plugins/"):
                errors.append(f"git hygiene: volatile/disallowed Obsidian file `{tf}` must not be tracked in git")
            if tf.startswith("state/") or tf.startswith(".venv/"):
                errors.append(f"git hygiene: `{tf}` must not be tracked in git")
            if tf == ".env" or (tf.startswith(".env.") and tf != ".env.example"):
                errors.append(f"git hygiene: secret env file `{tf}` must not be tracked in git")
            fp = root / tf
            if fp.is_symlink() and not is_within(fp, root):
                errors.append(f"symlink security: tracked symlink `{tf}` escapes graph root")
                continue
            _scan_file_for_secrets(fp, tf, errors)
    else:
        for fp in sorted(root.rglob("*")):
            rel = fp.relative_to(root)
            if any(part in skip_dirs for part in rel.parts):
                continue
            _scan_file_for_secrets(fp, rel.as_posix(), errors)

    metrics["errors"] = errors
    metrics["warnings"] = warnings
    metrics["ok"] = len(errors) == 0 and (not args.strict or len(warnings) == 0)

    if args.json:
        print(json.dumps(metrics, indent=2))
    else:
        status_word = "PASS" if metrics["ok"] else "FAIL"
        print(f"aidna check [{status_word}] root={root}")
        for k, v in metrics["bytes"].items():
            print(f"  bytes  {k}: {v} / {CEILINGS[k]}")
        for w in warnings:
            print(f"  WARN   {w}")
        for e in errors:
            print(f"  ERROR  {e}")
        if metrics["ok"]:
            print(f"  OK     0 errors, {len(warnings)} warnings")

    return 0 if metrics["ok"] else 1


def _linkify_table_paths(root: Path, table_md: str) -> str:
    """Turn backticked paths in column 1 into clickable relative Markdown links when the file exists."""
    out_lines: list[str] = []
    for ln in table_md.splitlines():
        s = ln.strip()
        if not s.startswith("|") or s.startswith("|---") or s.startswith("| ---"):
            out_lines.append(ln)
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if cells and cells[0].startswith("`") and cells[0].endswith("`") and cells[0].count("`") == 2:
            raw_path = cells[0][1:-1].strip()
            candidate = root / raw_path
            if candidate.is_file() and is_within(candidate, root):
                cells[0] = f"[{raw_path}]({raw_path})"
                out_lines.append("| " + " | ".join(cells) + " |")
                continue
        out_lines.append(ln)
    return "\n".join(out_lines)


def compute_home_markdown(root: Path) -> str:
    manifest_p = root / "MANIFEST.md"
    state_p = root / "STATE.md"
    agents_p = root / "AGENTS.md"
    changelog_p = root / "CHANGELOG.md"

    m_text = read_text_lf(manifest_p) if manifest_p.is_file() else ""
    s_text = read_text_lf(state_p) if state_p.is_file() else ""
    m_fm = parse_frontmatter(m_text)
    s_fm = parse_frontmatter(s_text)

    title = sanitize_single_line(m_fm.get("title", root.name))
    lic = m_fm.get("license", "unset")
    profile = m_fm.get("aidna_conformance", "aidna_v3")
    next_prompt = s_fm.get("next_prompt", "none")

    if next_prompt.lower() != "none" and not next_prompt.lower().startswith("none:") and (root / next_prompt).is_file():
        next_prompt_md = f"[{next_prompt}]({next_prompt})"
    else:
        next_prompt_md = f"`{next_prompt}`"

    purpose_line = ""
    for line in m_text.splitlines():
        if line.startswith("**Purpose.**") or line.startswith("**Purpose:**"):
            purpose_line = line.strip()
            break
    if not purpose_line:
        purpose_line = f"**Purpose.** {title}"

    entry_points = _linkify_table_paths(root, extract_section(m_text, "Entry points"))
    now_sec = extract_section(s_text, "Now") or "(empty)"
    blockers_sec = extract_section(s_text, "Blockers") or "None."

    def lf_size(p: Path) -> int:
        if not p.is_file():
            return 0
        return len(read_text_lf(p).replace("\r\n", "\n").encode("utf-8"))

    agents_b = lf_size(agents_p)
    state_b = lf_size(state_p)
    manifest_b = lf_size(manifest_p)
    changelog_b = lf_size(changelog_p)
    cold_b = agents_b + state_b
    cold_tok = (cold_b + 3) // 4

    hasher = hashlib.sha256()
    leg_sections: list[str] = []
    for p in (manifest_p, state_p, agents_p):
        if p.is_file():
            hasher.update(read_text_lf(p).replace("\r\n", "\n").encode("utf-8"))
    for leg in ("what", "how", "who"):
        lp = root / leg / "AGENTS.md"
        if lp.is_file():
            raw = read_text_lf(lp).replace("\r\n", "\n")
            hasher.update(raw.encode("utf-8"))
            blocks: list[list[str]] = []
            cur: list[str] = []
            for ln in raw.splitlines():
                if ln.strip().startswith("|"):
                    cur.append(ln)
                elif cur:
                    blocks.append(cur)
                    cur = []
            if cur:
                blocks.append(cur)
            if blocks:
                rendered_blocks = "\n\n".join(_linkify_table_paths(root, "\n".join(b)) for b in blocks)
                leg_sections.append(f"### [{leg}/AGENTS.md]({leg}/AGENTS.md)\n\n{rendered_blocks}")

    input_sha = hasher.hexdigest()

    out = [
        "---",
        "type: governance",
        f"title: {yaml_quote(f'HOME — {title}')}",
        "status: active",
        "generated: true",
        "last_edited_by: aidna.py",
        "---",
        f"<!-- generated by how/tools/aidna.py home; inputs sha256 {input_sha} -->",
        "",
        f"# HOME — {title}",
        "",
        "## Purpose",
        "",
        purpose_line,
        "",
        f"- **Profile:** `{profile}`",
        f"- **License:** `{lic}`",
        f"- **Next prompt:** {next_prompt_md}",
        "",
        "## Live State",
        "",
        "### Now",
        "",
        now_sec,
        "",
        "### Blockers",
        "",
        blockers_sec,
        "",
        "## Context Budget (Measured)",
        "",
        f"- [AGENTS.md](AGENTS.md): `{agents_b}` B (ceiling `12,288` B)",
        f"- [STATE.md](STATE.md): `{state_b}` B (ceiling `8,192` B · graduate trigger `6,144` B)",
        f"- [MANIFEST.md](MANIFEST.md): `{manifest_b}` B (ceiling `6,144` B)",
        f"- [CHANGELOG.md](CHANGELOG.md): `{changelog_b}` B",
        f"- Cold-start load (`AGENTS.md` + `STATE.md`): `{cold_b}` B (~`{cold_tok}` tokens)",
        "",
    ]

    if entry_points:
        out.extend(["## Entry Points", "", entry_points, ""])

    if leg_sections:
        out.extend(["## Triad Indexes", ""])
        for sec in leg_sections:
            out.extend([sec, ""])

    canvas_p = root / "what" / "canvas" / "graph_map.canvas"
    base_p = root / "what" / "views" / "graph_index.base"
    if canvas_p.is_file() or base_p.is_file():
        out.extend(["## Visual Views (Obsidian)", ""])
        if canvas_p.is_file():
            out.append("- Visual topology map: [what/canvas/graph_map.canvas](what/canvas/graph_map.canvas)")
        if base_p.is_file():
            out.append("- Live structured index: [what/views/graph_index.base](what/views/graph_index.base)")
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def cmd_home(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    rendered = compute_home_markdown(root)
    home_p = root / "HOME.md"
    if args.check:
        if not home_p.is_file():
            print("HOME.md is missing; run `python3 how/tools/aidna.py home`")
            return 1
        current = read_text_lf(home_p).replace("\r\n", "\n")
        if current != rendered:
            print("HOME.md is out of date; run `python3 how/tools/aidna.py home`")
            return 1
        print(f"HOME.md is up to date ({home_p.stat().st_size} B)")
        return 0
    write_lf(home_p, rendered)
    print(f"Generated HOME.md ({home_p.stat().st_size} B)")
    return 0


def cmd_obsidian_sync(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    obs_dir = root / ".obsidian"
    cg_path = obs_dir / "graph-colorgroups.json"
    graph_path = obs_dir / "graph.json"

    if not cg_path.is_file():
        print(f"No {cg_path.relative_to(root)} found; nothing to sync.")
        return 0

    cg_data = json.loads(read_text_lf(cg_path))
    desired_groups = cg_data.get("colorGroups", [])
    defaults = cg_data.get("defaults", {"showArrow": True, "hideUnresolved": True, "showOrphans": True})

    existing: dict[str, Any] = {}
    if graph_path.is_file():
        try:
            loaded = json.loads(read_text_lf(graph_path))
            if isinstance(loaded, dict):
                existing = loaded
        except json.JSONDecodeError:
            existing = {}

    merged = dict(defaults)
    merged.update(existing)
    merged["colorGroups"] = desired_groups

    if args.check:
        ok = existing.get("colorGroups") == desired_groups
        print("obsidian-sync: OK" if ok else "obsidian-sync: DRIFT (run `aidna.py obsidian-sync`)")
        return 0 if ok else 1

    write_lf(graph_path, json.dumps(merged, indent=2) + "\n")
    print(f"Synced {len(desired_groups)} graph colorGroups -> {graph_path.relative_to(root)} (gitignored)")
    return 0


def _split_top_level_bullets(section_lines: list[str]) -> tuple[list[str], list[list[str]]]:
    """Split section into leading prose lines and top-level bullet items (keeping indented sub-bullets attached)."""
    preamble: list[str] = []
    items: list[list[str]] = []
    current: list[str] | None = None
    for ln in section_lines:
        if re.match(r"^[-*] ", ln):
            if current is not None:
                items.append(current)
            current = [ln]
        elif current is not None:
            if ln.strip() == "":
                current.append(ln)
            elif ln.startswith((" ", "\t")):
                current.append(ln)
            else:
                items.append(current)
                current = None
                preamble.append(ln)
        else:
            preamble.append(ln)
    if current is not None:
        items.append(current)
    # Trim trailing blank lines inside each item
    cleaned_items: list[list[str]] = []
    for it in items:
        while it and it[-1].strip() == "":
            it.pop()
        if it:
            cleaned_items.append(it)
    return preamble, cleaned_items


def _detect_bullet_order(items: list[list[str]], requested: str) -> str:
    if requested != "auto":
        return requested
    dates: list[str] = []
    for it in items:
        m = DATE_RE.search(it[0])
        if m:
            dates.append(m.group(1))
    if len(dates) >= 2:
        if dates[0] < dates[-1]:
            return "oldest-first"
        if dates[0] > dates[-1]:
            return "newest-first"
    return "newest-first"


def cmd_graduate(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    state_p = root / "STATE.md"
    hist_p = root / "STATE_history.md"
    if not state_p.is_file():
        print("ERROR: STATE.md not found", file=sys.stderr)
        return 1

    text = read_text_lf(state_p)
    sz = state_p.stat().st_size
    if sz <= STATE_GRADUATE_TRIGGER and not args.force:
        print(
            f"STATE.md is {sz} B (<= {STATE_GRADUATE_TRIGGER} B trigger); "
            "graduation not needed (use --force to archive older bullets)."
        )
        return 0

    lines = text.splitlines()
    now_idx = next((i for i, ln in enumerate(lines) if ln.strip().lower() == "## now"), None)
    if now_idx is None:
        print("ERROR: STATE.md has no `## Now` section", file=sys.stderr)
        return 1

    end_idx = len(lines)
    for i in range(now_idx + 1, len(lines)):
        if lines[i].startswith("## "):
            end_idx = i
            break

    section_lines = lines[now_idx + 1 : end_idx]
    preamble, items = _split_top_level_bullets(section_lines)
    keep_recent = max(1, args.keep)
    if len(items) <= keep_recent:
        print(f"Only {len(items)} top-level bullet(s) in ## Now; nothing to graduate (keep={keep_recent}).")
        return 0

    order = _detect_bullet_order(items, args.order)
    if order == "oldest-first":
        grad_items = items[:-keep_recent]
        kept_items = items[-keep_recent:]
    else:
        kept_items = items[:keep_recent]
        grad_items = items[keep_recent:]

    grad_block_lines = [ln for it in grad_items for ln in it]
    kept_block_lines = [ln for it in kept_items for ln in it]

    if not args.apply:
        print(
            f"DRY RUN ({order}): would graduate {len(grad_items)} item(s) "
            f"({len(grad_block_lines)} line(s)) from STATE.md ({sz} B) -> STATE_history.md"
        )
        for it in grad_items[:5]:
            print(f"  > {it[0][:100]}")
        if len(grad_items) > 5:
            print(f"  ... (+{len(grad_items) - 5} more)")
        print("Re-run with --apply to write the graduation.")
        return 0

    today = dt.date.today().isoformat()
    hist_existing = read_text_lf(hist_p) if hist_p.is_file() else (
        "---\ntype: state_history\ntitle: \"STATE History\"\nstatus: active\n---\n\n# STATE History\n"
    )
    payload = "\n".join(grad_block_lines)
    block = f"\n## Graduated {today}\n\n{payload}\n"
    new_hist = hist_existing.rstrip() + "\n" + block
    write_lf(hist_p, new_hist)

    # Strict tail-block verbatim loss-gate before modifying STATE.md
    written_hist = read_text_lf(hist_p)
    if not written_hist.endswith(block):
        print("LOSS GATE FAILED: exact graduated block not verified at tail of STATE_history.md", file=sys.stderr)
        return 1

    rebuilt_now: list[str] = []
    if preamble:
        while preamble and preamble[-1].strip() == "":
            preamble.pop()
        if preamble:
            rebuilt_now.extend(preamble)
    rebuilt_now.append("")
    rebuilt_now.extend(kept_block_lines)
    rebuilt_now.append("")

    new_lines = lines[: now_idx + 1] + rebuilt_now + lines[end_idx:]
    write_lf(state_p, "\n".join(new_lines).rstrip() + "\n")
    print(
        f"Graduated {len(grad_items)} item(s) ({order}) -> STATE_history.md; "
        f"STATE.md now {state_p.stat().st_size} B (loss-gate PASS)"
    )
    return 0


def cmd_pin(args: argparse.Namespace) -> int:
    peer_root = Path(args.peer).resolve()
    if not peer_root.is_dir():
        print(f"ERROR: peer directory does not exist: {peer_root}", file=sys.stderr)
        return 1
    rel_target = Path(args.path)
    full_target = (peer_root / rel_target).resolve()
    if not is_within(full_target, peer_root) or not full_target.exists():
        print(f"ERROR: target path not found inside peer: {args.path}", file=sys.stderr)
        return 1
    proc = run_git(peer_root, "rev-parse", "--short=7", "HEAD")
    sha = proc.stdout.strip() if proc and proc.returncode == 0 else "uncommitted"
    peer_name = peer_root.name
    print(f"{peer_name}/{rel_target.as_posix()} @ {sha}")
    return 0


def _prompt_choice(prompt: str, choices: tuple[str, ...], default: str) -> str:
    while True:
        val = input(prompt).strip().lower() or default
        if val in choices:
            return val
        print(f"  Please enter one of: {', '.join(choices)} (default: {default})")


def cmd_init(args: argparse.Namespace) -> int:
    base_root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    template_root = Path(__file__).resolve().parents[2]

    name = args.name
    summary = args.summary
    profile = args.profile
    mode = args.mode
    persona = args.persona
    lic = args.license

    if not name:
        if args.non_interactive or not sys.stdin.isatty():
            print("ERROR: --name is required in non-interactive mode", file=sys.stderr)
            return 2
        print("=== aiDNA Graph Setup (4 quick questions) ===")
        name = input("1. Graph name (e.g. MyResearch or AcmePlatform): ").strip() or base_root.name
        summary = input("2. One-sentence purpose & what agents should never do: ").strip() or f"{name} context graph."
        mode = _prompt_choice("3. Deployment mode [bare/embedded] (default bare): ", ("bare", "embedded"), "bare")
        profile = _prompt_choice("4. Profile [full/min] (default full): ", ("full", "min"), "full")
        persona = input("   Optional persona name (Enter for none): ").strip()
        lic = input("   License [Apache-2.0/MIT/CC-BY-4.0] (default Apache-2.0): ").strip() or "Apache-2.0"

    name = sanitize_single_line(name)
    summary = sanitize_single_line(summary or f"{name} — structured context graph for human-agent collaboration.")
    persona = sanitize_single_line(persona)
    lic = sanitize_single_line(lic or "Apache-2.0")
    today = dt.date.today().isoformat()
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", name).strip("-") or "graph"
    graph_root = base_root / ".agentic" if mode == "embedded" else base_root

    # Overwrite protection for already-initialized graphs
    existing_state = graph_root / "STATE.md"
    if existing_state.is_file() and not args.force:
        st = parse_frontmatter(read_text_lf(existing_state)).get("status", "")
        if st and st != "uninitialized":
            print(
                f"ERROR: graph at {graph_root} is already initialized (status: {st}). "
                "Pass --force to re-initialize.",
                file=sys.stderr,
            )
            return 1

    ignore_pat = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "state", "graph.json", "workspace*.json")

    # Copy starter skeleton from template_root when bootstrapping into a new dir or embedded .agentic/
    if template_root != graph_root:
        graph_root.mkdir(parents=True, exist_ok=True)
        copy_dirs = ["what", "how", "who"]
        if profile == "full":
            copy_dirs.extend([".obsidian", ".agents"])
        for sub in copy_dirs:
            src = template_root / sub
            dst = graph_root / sub
            if src.is_dir() and not dst.exists():
                shutil.copytree(src, dst, ignore=ignore_pat)
        copy_files = ["STATE_history.md", ".gitignore"]
        if profile == "full":
            copy_files.append(".obsidianignore")
        for fname in copy_files:
            src = template_root / fname
            dst = graph_root / fname
            if src.is_file() and not dst.exists():
                shutil.copy2(src, dst)

    # In --profile min, prune full-only optional viewer/canvas/base files if present
    if profile == "min":
        for opt_dir in (graph_root / ".obsidian", graph_root / "what" / "canvas", graph_root / "what" / "views"):
            if opt_dir.is_dir():
                shutil.rmtree(opt_dir)
        obs_ign = graph_root / ".obsidianignore"
        if obs_ign.is_file():
            obs_ign.unlink()

    cli_cmd = ".agentic/how/tools/aidna.py" if mode == "embedded" else "how/tools/aidna.py"
    persona_line = f"persona: {yaml_quote(persona)}\n" if persona else ""
    persona_prose = f"You operate as **{persona}** within **{name}**. " if persona else ""
    conformance = f"standard+aidna_v3.{profile}"

    agents_md = f"""---
type: governance
title: {yaml_quote(name)}
{persona_line}created: {today}
updated: {today}
status: active
last_edited_by: aidna-init
---

# {name} — Agent Router

## Identity

{persona_prose}{summary}

- **Deployment mode:** `{mode}`
- **Profile:** `{conformance}` (declared in [MANIFEST.md](MANIFEST.md))
- **License:** `{lic}`

## Cold-Start Reading Order

1. Read this file (`AGENTS.md`) and [STATE.md](STATE.md).
2. Open the single launch stub named by `STATE.md` `next_prompt:`.
3. Load deeper files from `what/`, `how/`, or `who/` only on demand via their directory `AGENTS.md` indexes.

## Standing Rules

1. **Current truth only.** Live files state what is true now; history goes to git, `CHANGELOG.md`, `STATE_history.md`, and ADRs (`superseded_by:`).
2. **Closed vocabularies.** `type` and `status` use only the values in [what/ontology.md](what/ontology.md); register extensions in `MANIFEST.md ## Extensions`.
3. **Pointers, not copies.** Reference external or sibling graphs as `<graph>/<path> @ <sha7>` (using `python3 {cli_cmd} pin`) rather than copying files.
4. **Measured, never guessed.** Run `python3 {cli_cmd} check` to verify ceilings, links, and hygiene before closing any sitting.
5. **Two acts, never one.** Separate structural path moves from external interface/wire renames, each with an explicit rollback.
6. **Rulings belong to the human operator.** When a consequential un-briefed decision arises, present <= 4 options (recommended first, strongest counter-case beside it) and wait.
7. **Credentials are wires.** Never commit, print, or store raw secrets, API keys, tokens, or personal PII in tracked files; name secret store items only.

## Ceilings

Enforced by `python3 {cli_cmd} check`:
- `AGENTS.md` <= 12,288 B (target <= 8,192 B)
- `STATE.md` <= 8,192 B (graduate verbatim to `STATE_history.md` above 6,144 B)
- `MANIFEST.md` <= 6,144 B
- `HOME.md` <= 12,288 B

## Safety

- Never commit anything under `state/` (ignored scratch/runtime data).
- Never run destructive git commands (`reset --hard`, `push --force`) or push externally without explicit operator approval.
- Working habits: [what/context/agent_protocol.md](what/context/agent_protocol.md).
"""

    entry_rows = [
        "| `AGENTS.md` | Canonical harness-neutral agent router (`CLAUDE.md` & `GEMINI.md` import `@AGENTS.md`) |",
        "| `STATE.md` | Live working state and single `next_prompt:` handoff pointer |",
        "| `HOME.md` | Auto-generated status dashboard (`python3 " + cli_cmd + " home`) |",
        "| `what/context/identity.md` | Domain scope, boundaries, and non-goals |",
        "| `what/ontology.md` | Closed `type:` and `status:` vocabularies |",
        "| `what/docs/aidna_standard_v3.md` | Self-contained aiDNA Public Standard v3.3.0 |",
    ]
    if profile == "full":
        entry_rows.extend([
            "| `what/canvas/graph_map.canvas` | Clickable JSON Canvas visual architecture map |",
            "| `what/views/graph_index.base` | Zero-plugin Obsidian Base live index |",
            "| `.agents/skills/` | Cross-harness Agent Skills (`aidna-init`, `aidna-session`, `aidna-close`, `aidna-audit`, `aidna-graduate`) |",
        ])
    entry_rows.extend([
        "| `how/tools/aidna.py` | Zero-dependency conformance, home, graduation, pin, and Obsidian sync CLI |",
        "| `who/governance/rulings.md` | Human operator decision log |",
        "| `who/federation/peers.md` | Registered sibling and peer graphs |",
    ])

    manifest_md = f"""---
type: manifest
title: {yaml_quote(name)}
created: {today}
updated: {today}
status: active
mode: {mode}
visibility: public
license: {yaml_quote(lic)}
aidna_conformance: {yaml_quote(conformance)}
aidna_profile_version: {yaml_quote(VERSION)}
last_edited_by: aidna-init
---

# MANIFEST — {name}

**Purpose.** {summary}

## Entry points

| Path | Role |
|---|---|
{chr(10).join(entry_rows)}

## Root exceptions

| Entry | Class | Rule |
|---|---|---|
| `CHANGELOG.md`, `STATE_history.md` | 1 governance-adjacent | append-only history |
| `README.md`, `QUICKSTART.md`, `LICENSE`, `NOTICE`, `CONTRIBUTING.md`, `SECURITY.md` | 3 open-source convention | human-facing repository docs |
| `.gitignore`, `.gitattributes`, `.git/`, `.github/`, `.agents/`, `.obsidian/`, `.obsidianignore` | 3 tool convention | multi-harness & Obsidian viewer support |
| `state/` | 4 ignored runtime | never tracked in git |
| `HOME.md` | 5 generated | generated by `how/tools/aidna.py home` |

## Extensions

| Extension | Kind | Where | Check |
|---|---|---|---|
| *(none yet)* | - | - | Register domain `type:` values here before use |
"""

    state_md = f"""---
type: state
title: {yaml_quote(f'STATE — {name}')}
created: {today}
updated: {today}
status: active
next_prompt: how/missions/LAUNCH_s1.md
state_history: STATE_history.md
last_edited_by: aidna-init
---

# STATE — {name}

## Now

<!-- Keep newest entries at the top so `aidna.py graduate` archives older bullets cleanly. -->

- **{today}:** Initialized `{name}` (`{conformance}`, mode `{mode}`, license `{lic}`) via `{cli_cmd} init`.
- Next sitting starts at [how/missions/LAUNCH_s1.md](how/missions/LAUNCH_s1.md).

## Findings

- Findings: 0 open.

## Blockers

- None.
"""

    launch_s1 = f"""---
type: mission
title: {yaml_quote(f'Session 1 — First Working Sitting ({name})')}
created: {today}
updated: {today}
status: planned
capability_tier: builder
---

# Launch Stub — Session 1 (`{name}`)

## Goal

Define the first concrete milestone for **{name}**, capture initial domain facts in `what/context/identity.md`, and complete one clean sitting cycle using `aidna-session` and `aidna-close`.

## Read First

1. [AGENTS.md](../../AGENTS.md)
2. [STATE.md](../../STATE.md)
3. [what/context/identity.md](../../what/context/identity.md)

## Exit Gate

- Updated domain scope in `what/context/identity.md`.
- Session record archived in `how/sessions/history/{today[:7]}/`.
- `python3 {cli_cmd} home` and `python3 {cli_cmd} close` return exit code `0`.
"""

    identity_md = f"""---
type: context
title: {yaml_quote(f'{name} — Identity & Scope')}
created: {today}
updated: {today}
status: active
---

# {name} — Identity & Scope

## Purpose

{summary}

## In Scope

- Core domain knowledge and architecture decisions (`what/`).
- Repeatable workflows, missions, and session logs (`how/`).
- Governance rulings and cross-graph links (`who/`).

## Out of Scope / Guardrails

- Raw credentials, API keys, private tokens, or unredacted personal data.
- Unverified external pushes or destructive operations without operator confirmation.
"""

    viewer_line = (
        "- **Viewer:** Zero-plugin Restricted-Mode Obsidian viewer (`.obsidian/` + `graph_map.canvas` + `graph_index.base`)."
        if profile == "full"
        else "- **Viewer:** Minimal profile (optional Obsidian viewer omitted)."
    )

    adr_001 = f"""---
type: decision
title: {yaml_quote(f'ADR-001: Genesis of {name}')}
created: {today}
updated: {today}
status: accepted
---

# ADR-001: Genesis of {name}

> [!decision] Accepted Architecture
> Initialized `{name}` under `{conformance}` (`{mode}` mode, `{lic}`).

## Context

`{name}` was initialized from the `aiDNA-Network/aidna-base` template (`v{VERSION}`) to establish a durable, bounded-context knowledge and operations graph shared cleanly between human operators and AI agents.

## Decision

- **Mode:** `{mode}`
- **Profile:** `{conformance}`
- **License:** `{lic}`
- **Root router:** Canonical `AGENTS.md` with `@AGENTS.md` imports in `CLAUDE.md` and `GEMINI.md`.
{viewer_line}

## Consequences

- Cold-start context remains strictly bounded (`AGENTS.md` + `STATE.md`).
- Every session closes with `python3 {cli_cmd} close` passing with exit code `0`.
"""

    write_lf(graph_root / "AGENTS.md", agents_md)
    write_lf(graph_root / "CLAUDE.md", "@AGENTS.md\n")
    write_lf(graph_root / "GEMINI.md", "@AGENTS.md\n")
    write_lf(graph_root / "MANIFEST.md", manifest_md)
    write_lf(graph_root / "STATE.md", state_md)
    write_lf(graph_root / "what" / "context" / "identity.md", identity_md)
    write_lf(graph_root / "what" / "decisions" / "adr_001_genesis.md", adr_001)
    write_lf(graph_root / "how" / "missions" / "LAUNCH_s1.md", launch_s1)
    (graph_root / "how" / "sessions" / "active").mkdir(parents=True, exist_ok=True)
    (graph_root / "how" / "sessions" / "history").mkdir(parents=True, exist_ok=True)
    (graph_root / "who" / "governance").mkdir(parents=True, exist_ok=True)

    # Archive onboarding stub as status: done and update canvas + how/AGENTS.md references
    onboard_p = graph_root / "how" / "missions" / "LAUNCH_onboarding.md"
    if onboard_p.is_file() and not args.keep_onboarding:
        hist_sub = graph_root / "how" / "sessions" / "history" / today[:7]
        hist_sub.mkdir(parents=True, exist_ok=True)
        ob_text = read_text_lf(onboard_p)
        ob_text = re.sub(r"(?m)^status:\s*planned\s*$", "status: done", ob_text, count=1)
        write_lf(hist_sub / f"archived_LAUNCH_onboarding_{today}.md", ob_text)
        onboard_p.unlink()

        canvas_p = graph_root / "what" / "canvas" / "graph_map.canvas"
        if canvas_p.is_file():
            ctext = read_text_lf(canvas_p).replace(
                "how/missions/LAUNCH_onboarding.md", "how/missions/LAUNCH_s1.md"
            )
            if mode == "embedded":
                ctext = ctext.replace("python3 how/tools/aidna.py", f"python3 {cli_cmd}")
            write_lf(canvas_p, ctext)

        how_idx = graph_root / "how" / "AGENTS.md"
        if how_idx.is_file():
            htext = read_text_lf(how_idx).replace(
                "| `how/missions/LAUNCH_onboarding.md` | Interactive 4-question first-run onboarding stub | active `next_prompt:` |",
                "| `how/missions/LAUNCH_s1.md` | Session 1 launch stub | active `next_prompt:` |",
            )
            write_lf(how_idx, htext)

    # Clean template changelog header on fresh template init
    ch_p = graph_root / "CHANGELOG.md"
    ch_line = f"- {today} — Initialized `{name}` (`{conformance}`, `{mode}`, `{lic}`) via `{cli_cmd} init`.\n"
    if ch_p.is_file() and "# CHANGELOG — aiDNA Base Template" not in read_text_lf(ch_p):
        write_lf(ch_p, read_text_lf(ch_p).rstrip() + "\n" + ch_line)
    else:
        write_lf(ch_p, f"# CHANGELOG — {name}\n\n{ch_line}")

    # In embedded mode, ensure root AGENTS.md / CLAUDE.md / GEMINI.md point cleanly into .agentic/
    if mode == "embedded":
        outer_agents = base_root / "AGENTS.md"
        ptr_line = f"Read `.agentic/AGENTS.md` and `.agentic/STATE.md` before starting work on **{name}**."
        if not outer_agents.is_file():
            write_lf(outer_agents, f"# {name} — Agent Entrypoint\n\n{ptr_line}\n")
        elif ".agentic/AGENTS.md" not in read_text_lf(outer_agents):
            if "# aiDNA Base — Agent Router" in read_text_lf(outer_agents):
                write_lf(outer_agents, f"# {name} — Agent Entrypoint\n\n{ptr_line}\n")
            else:
                write_lf(outer_agents, read_text_lf(outer_agents).rstrip() + f"\n\n## aiDNA Context Graph\n\n{ptr_line}\n")
        for shim in ("CLAUDE.md", "GEMINI.md"):
            sp = base_root / shim
            if not sp.is_file():
                write_lf(sp, "@AGENTS.md\n")
        if (base_root / "MANIFEST.md").is_file() and "aiDNA Base Template" in read_text_lf(base_root / "MANIFEST.md"):
            print(
                "NOTE: Outer template root files still exist beside `.agentic/`. "
                "Remove outer template stubs if converting a cloned template to embedded mode."
            )

    if profile == "full":
        cmd_obsidian_sync(argparse.Namespace(root=str(graph_root), check=False))
    cmd_home(argparse.Namespace(root=str(graph_root), check=False))

    if lic != "Apache-2.0":
        print(f"NOTE: License set to `{lic}` in governance files — remember to update root `LICENSE` and `NOTICE` to match.")

    print(f"Initialized aiDNA graph `{name}` ({slug}) at {graph_root}")
    return cmd_check(argparse.Namespace(root=str(graph_root), strict=False, json=False))


def cmd_close(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    active_dir = root / "how" / "sessions" / "active"
    active_files = (
        [p for p in active_dir.iterdir() if p.is_file() and p.name != ".gitkeep" and p.suffix == ".md"]
        if active_dir.is_dir()
        else []
    )
    rc_lock = 0
    if active_files and not args.allow_active:
        names = ", ".join(p.name for p in sorted(active_files))
        print(f"ERROR: active session lock not released in how/sessions/active/ ({names}). Archive to how/sessions/history/ before closing.")
        rc_lock = 1

    rc_home = cmd_home(argparse.Namespace(root=str(root), check=True))
    rc_check = cmd_check(argparse.Namespace(root=str(root), strict=args.strict, json=False))
    git_st = run_git(root, "status", "-sb")
    if git_st and git_st.returncode == 0:
        print("--- git status ---")
        print(git_st.stdout.strip())
    return 0 if (rc_lock == 0 and rc_home == 0 and rc_check == 0) else 1


def cmd_doctor(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    print(f"aiDNA Doctor v{VERSION} — root: {root}")
    print(f"  Python:   {sys.version.split()[0]} ({sys.executable})")
    print(f"  git:      {shutil.which('git') or 'MISSING'}")
    print(f"  gitleaks: {shutil.which('gitleaks') or 'not installed (recommended for pre-push secret scan)'}")

    has_agents = (root / "AGENTS.md").is_file()
    has_claude = (root / "CLAUDE.md").is_file()
    has_gemini = (root / "GEMINI.md").is_file()
    skills = list((root / ".agents" / "skills").glob("*/SKILL.md")) if (root / ".agents" / "skills").is_dir() else []
    print(
        f"  Routers:  AGENTS.md={'ok' if has_agents else 'MISSING'}, "
        f"CLAUDE.md={'ok' if has_claude else 'missing'}, "
        f"GEMINI.md={'ok' if has_gemini else 'missing'}, "
        f"Agent Skills={len(skills)}"
    )

    obs = root / ".obsidian"
    if obs.is_dir():
        tracked_obs_bytes = sum(
            p.stat().st_size
            for p in obs.rglob("*")
            if p.is_file()
            and not p.is_symlink()
            and p.name not in ("graph.json", "workspace.json", "workspace-mobile.json")
        )
        comm_plugins = (obs / "community-plugins.json").exists() or (obs / "plugins").exists()
        print(
            f"  Obsidian: tracked config {tracked_obs_bytes} B (budget <= {OBSIDIAN_BUDGET} B), "
            f"community_plugins={'YES (FORBIDDEN IN BASE)' if comm_plugins else '0 (Restricted-Mode safe)'}"
        )
    else:
        print("  Obsidian: .obsidian/ not present")

    top = run_git(root, "rev-parse", "--show-toplevel")
    if top and top.returncode == 0:
        rel_hooks = (root / "how" / "tools" / "hooks").relative_to(Path(top.stdout.strip()).resolve()).as_posix()
    else:
        rel_hooks = "how/tools/hooks"
    hook_path = run_git(root, "config", "--get", "core.hooksPath")
    hp_val = hook_path.stdout.strip() if hook_path and hook_path.returncode == 0 else "(default .git/hooks)"
    print(f"  Hooks:    core.hooksPath={hp_val} (enable bundled hook: git config core.hooksPath {rel_hooks})")

    return cmd_check(argparse.Namespace(root=str(root), strict=False, json=False))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aidna.py", description="Portable CLI for aiDNA context graphs.")
    p.add_argument("--version", action="version", version=f"aidna {VERSION}")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize a template repo into a concrete aiDNA graph")
    p_init.add_argument("--root", help="Target directory (default: cwd)")
    p_init.add_argument("--name", help="Graph name")
    p_init.add_argument("--summary", help="One-sentence purpose and guardrails")
    p_init.add_argument("--profile", choices=("min", "full"), default="full")
    p_init.add_argument("--mode", choices=("bare", "embedded"), default="bare")
    p_init.add_argument("--persona", default="", help="Optional agent persona")
    p_init.add_argument("--license", default="Apache-2.0")
    p_init.add_argument("--non-interactive", action="store_true")
    p_init.add_argument("--keep-onboarding", action="store_true")
    p_init.add_argument("--force", action="store_true", help="Overwrite an already-initialized graph")
    p_init.set_defaults(func=cmd_init)

    p_chk = sub.add_parser("check", help="Validate graph conformance, ceilings, links, canvas, and hygiene")
    p_chk.add_argument("--root", help="Graph root (default: cwd)")
    p_chk.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    p_chk.add_argument("--json", action="store_true", help="Output JSON report")
    p_chk.set_defaults(func=cmd_check)

    p_home = sub.add_parser("home", help="Deterministically generate HOME.md")
    p_home.add_argument("--root", help="Graph root (default: cwd)")
    p_home.add_argument("--check", action="store_true", help="Exit 1 if HOME.md is stale")
    p_home.set_defaults(func=cmd_home)

    p_grad = sub.add_parser("graduate", help="Verbatim-graduate older STATE.md bullets to STATE_history.md")
    p_grad.add_argument("--root", help="Graph root (default: cwd)")
    p_grad.add_argument("--keep", type=int, default=3, help="Recent top-level bullets to keep in STATE.md")
    p_grad.add_argument("--order", choices=("auto", "newest-first", "oldest-first"), default="auto")
    p_grad.add_argument("--apply", action="store_true", help="Write changes (default: dry-run)")
    p_grad.add_argument("--force", action="store_true", help="Run even if STATE.md <= 6,144 B")
    p_grad.set_defaults(func=cmd_graduate)

    p_obs = sub.add_parser("obsidian-sync", help="Merge graph-colorgroups.json into gitignored graph.json")
    p_obs.add_argument("--root", help="Graph root (default: cwd)")
    p_obs.add_argument("--check", action="store_true", help="Check without writing")
    p_obs.set_defaults(func=cmd_obsidian_sync)

    p_pin = sub.add_parser("pin", help="Generate an immutable `<peer>/<path> @ <sha7>` federation pointer")
    p_pin.add_argument("peer", help="Path to peer graph directory")
    p_pin.add_argument("path", help="Relative path inside peer graph")
    p_pin.set_defaults(func=cmd_pin)

    p_close = sub.add_parser("close", help="Run sitting-close conformance gate")
    p_close.add_argument("--root", help="Graph root (default: cwd)")
    p_close.add_argument("--strict", action="store_true")
    p_close.add_argument("--allow-active", action="store_true", help="Allow an open file in how/sessions/active/")
    p_close.set_defaults(func=cmd_close)

    p_doc = sub.add_parser("doctor", help="Check environment, harness setup, hooks, and Obsidian health")
    p_doc.add_argument("--root", help="Graph root (default: cwd)")
    p_doc.set_defaults(func=cmd_doctor)

    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
