#!/usr/bin/env python3
"""aidna.py — Portable, zero-dependency CLI for aiDNA context graphs.

Subcommands:
  status         Show compact graph dashboard (cold-start budget, lock, counts, freshness)
  init           Initialize a template repo into a concrete aiDNA graph (bare or embedded)
  session        Manage single-writer work sessions (start | finish | list)
  new            Scaffold numbered ADRs, missions, coordination memos, ideas, campaigns, rulings
  check          Validate ceilings, vocab, root shape, links/embeds, canvas, .base, lock, hygiene
  home           Deterministically generate HOME.md from governance files (no external deps)
  graduate       Verbatim-graduate older STATE.md entries into STATE_history.md with loss-gate
  obsidian-sync  Merge tracked .obsidian/graph-colorgroups.json into gitignored graph.json
  pin            Print an immutable `<peer>/<path> @ <sha7>` federation pointer (path or alias)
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

VERSION = "3.3.1"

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
IMG_LINK_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
HTML_SRC_RE = re.compile(r"""(?:src|srcset)\s*=\s*["']([^"']+)["']""")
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


def slugify(val: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", val.strip().lower()).strip("_")
    return s or "item"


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


def update_frontmatter_key(text: str, key: str, value: str) -> str:
    """Replace or insert a single scalar frontmatter key cleanly (safe against backslashes/newlines)."""
    clean = text.lstrip("\ufeff")
    m = FM_RE.match(clean)
    if not m:
        return text
    clean_val = sanitize_single_line(value)
    fm_body = m.group(1)
    pat = re.compile(rf"(?m)^{re.escape(key)}:[ \t]*.*$")
    if pat.search(fm_body):
        new_fm = pat.sub(lambda _match: f"{key}: {clean_val}", fm_body, count=1)
    else:
        new_fm = fm_body.rstrip("\n") + f"\n{key}: {clean_val}"
    return f"---\n{new_fm}\n---\n" + clean[m.end() :]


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


def _validate_bookmark_items(items: Any, root: Path, errors: list[str]) -> None:
    if not isinstance(items, list):
        return
    for item in items:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "file" and item.get("path"):
            bp = root / item["path"]
            if not is_within(bp, root) or not bp.is_file():
                errors.append(f"broken obsidian bookmark target: `{item['path']}`")
        if "items" in item:
            _validate_bookmark_items(item["items"], root, errors)


def _validate_base_file(bp: Path, rel_str: str, errors: list[str]) -> None:
    try:
        text = read_text_lf(bp)
    except OSError:
        errors.append(f"unreadable Obsidian Base file: `{rel_str}`")
        return
    lines = text.splitlines()
    has_views = False
    has_view_type = False
    for lineno, ln in enumerate(lines, 1):
        if "\t" in ln:
            errors.append(f"invalid tab indentation in `{rel_str}:{lineno}` (YAML requires spaces)")
        stripped = ln.strip()
        if ln.startswith("views:"):
            has_views = True
        if has_views and re.match(r"^\s*-\s*type:\s*\S+", ln):
            has_view_type = True
        # Check quote balance on filter expressions
        if stripped.startswith("- ") and not stripped.startswith("- type:"):
            val = stripped[2:].strip()
            if val.startswith("'") and not val.endswith("'"):
                errors.append(f"unbalanced single quote in `{rel_str}:{lineno}`")
            elif val.startswith('"') and not val.endswith('"'):
                errors.append(f"unbalanced double quote in `{rel_str}:{lineno}`")
    if not has_views or not has_view_type:
        errors.append(f"invalid Obsidian Base `{rel_str}`: must declare top-level `views:` with at least one `- type:` entry")


def _validate_local_target(
    raw_target: str,
    source_file: Path,
    root: Path,
    rel_str: str,
    lineno: int,
    kind: str,
    errors: list[str],
) -> None:
    if raw_target.startswith("<") and raw_target.endswith(">"):
        raw_target = raw_target[1:-1].strip()
    if (
        not raw_target
        or raw_target.startswith(("#", "http://", "https://", "mailto:", "obsidian://", "data:"))
    ):
        return
    target_path = unquote(raw_target.split("#", 1)[0].split(" ", 1)[0])
    if not target_path or "<" in target_path or ">" in target_path:
        return
    tp_obj = Path(target_path)
    if tp_obj.is_absolute() or target_path.startswith(("/", "\\")):
        errors.append(f"{kind} security: absolute path in {rel_str}:{lineno} -> `{raw_target}`")
        return
    resolved = (source_file.parent / tp_obj).resolve()
    if not is_within(resolved, root):
        errors.append(f"{kind} security: path escapes graph root in {rel_str}:{lineno} -> `{raw_target}`")
    elif not resolved.exists():
        errors.append(f"broken {kind} in {rel_str}:{lineno} -> `{raw_target}`")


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

    # 2. Root shape check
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

    # 3. STATE.md next_prompt check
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

    # 5. Frontmatter closed vocabulary, lifecycle guards, symlinks & relative links/embeds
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
                # Lifecycle & unfilled placeholder guards (warn; fail under --strict)
                for dk in ("created", "updated", "lapses", "opened", "closed"):
                    if "YYYY-MM-DD" in fm.get(dk, ""):
                        warnings.append(f"placeholder date `YYYY-MM-DD` left in `{rel_str}` ({dk})")
                if tval == "decision" and sval == "superseded" and not fm.get("superseded_by", "").strip():
                    warnings.append(f"superseded decision `{rel_str}` missing `superseded_by:` pointer")

        # Relative link & image/SVG embed check (skip templates and append-only history archives)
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
                    _validate_local_target(m.group(1).strip(), p, root, rel_str, lineno, "link", errors)
                for m in IMG_LINK_RE.finditer(stripped_line):
                    _validate_local_target(m.group(1).strip(), p, root, rel_str, lineno, "embed", errors)
                for m in HTML_SRC_RE.finditer(stripped_line):
                    _validate_local_target(m.group(1).strip(), p, root, rel_str, lineno, "embed", errors)

    # 6. Obsidian viewer integrity (budget, 0 plugins, recursive bookmarks, canvas edges & .base YAML)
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
                if not isinstance(bm_data, dict):
                    errors.append("invalid JSON object in .obsidian/bookmarks.json")
                else:
                    _validate_bookmark_items(bm_data.get("items", []), root, errors)
            except (json.JSONDecodeError, TypeError):
                errors.append("invalid JSON in .obsidian/bookmarks.json")

    for cp in sorted(root.rglob("*.canvas")):
        rel = cp.relative_to(root)
        if any(part in skip_dirs for part in rel.parts) or cp.is_symlink():
            continue
        try:
            cdata = json.loads(read_text_lf(cp))
            if not isinstance(cdata, dict):
                errors.append(f"invalid JSON object in canvas file: {rel.as_posix()}")
                continue
            node_ids: set[str] = set()
            for node in cdata.get("nodes", []):
                if not isinstance(node, dict):
                    continue
                nid = node.get("id")
                if nid:
                    if nid in node_ids:
                        errors.append(f"duplicate canvas node id `{nid}` in {rel.as_posix()}")
                    node_ids.add(nid)
                if node.get("type") == "file" and node.get("file"):
                    np = root / node["file"]
                    if not is_within(np, root) or not np.is_file():
                        errors.append(f"broken canvas node file in {rel.as_posix()}: `{node['file']}`")
            for edge in cdata.get("edges", []):
                if not isinstance(edge, dict):
                    continue
                for end in ("fromNode", "toNode"):
                    ref = edge.get(end)
                    if ref and ref not in node_ids:
                        errors.append(f"dangling canvas edge `{end}={ref}` in {rel.as_posix()}")
        except (json.JSONDecodeError, TypeError):
            errors.append(f"invalid JSON in canvas file: {rel.as_posix()}")

    for bp in sorted(root.rglob("*.base")):
        rel = bp.relative_to(root)
        if any(part in skip_dirs for part in rel.parts) or bp.is_symlink():
            continue
        _validate_base_file(bp, rel.as_posix(), errors)

    # 7. Git hygiene & secret scan (scans BOTH tracked and untracked non-ignored files)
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
        # Also scan untracked non-ignored working files so secrets are caught before `git add`
        untracked_proc = run_git(root, "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard", "-z")
        if untracked_proc and untracked_proc.returncode == 0:
            for uf in [x for x in untracked_proc.stdout.split("\0") if x]:
                if any(part in skip_dirs for part in Path(uf).parts):
                    continue
                _scan_file_for_secrets(root / uf, uf, errors)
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
    mode = m_fm.get("mode", "bare")
    profile = m_fm.get("aidna_conformance", "aidna_v3")
    state_status = s_fm.get("status", "unknown")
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
    state_gate = "GRADUATE" if state_b > STATE_GRADUATE_TRIGGER else "OK"

    hasher = hashlib.sha256()
    leg_sections: list[str] = []
    for p in (manifest_p, state_p, agents_p, changelog_p):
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
        f"> [!status] Live Graph Control Plane (`{state_status}`)",
        f"> **Profile:** `{profile}` · **Mode:** `{mode}` · **License:** `{lic}`",
        f"> **Next prompt:** {next_prompt_md}",
        "",
        "## Purpose",
        "",
        purpose_line,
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
        f"> [!gate] Cold-Start Ceiling Gate (`{cold_b}` B / ~`{cold_tok}` tokens · STATE `{state_gate}`)",
        "> | File | Bytes | Ceiling | Status |",
        "> |---|---:|---:|---|",
        f"> | [AGENTS.md](AGENTS.md) | `{agents_b}` | `12,288` | `{'OK' if agents_b <= 12288 else 'OVER'}` |",
        f"> | [STATE.md](STATE.md) | `{state_b}` | `8,192` (`6,144` grad) | `{state_gate}` |",
        f"> | [MANIFEST.md](MANIFEST.md) | `{manifest_b}` | `6,144` | `{'OK' if manifest_b <= 6144 else 'OVER'}` |",
        f"> | [CHANGELOG.md](CHANGELOG.md) | `{changelog_b}` | append-only | `OK` |",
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
    if not root.is_dir():
        print(f"ERROR: root does not exist: {root}", file=sys.stderr)
        return 1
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


def cmd_status(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    if not root.is_dir():
        print(f"ERROR: root does not exist: {root}", file=sys.stderr)
        return 1

    m_fm = parse_frontmatter(read_text_lf(root / "MANIFEST.md")) if (root / "MANIFEST.md").is_file() else {}
    s_fm = parse_frontmatter(read_text_lf(root / "STATE.md")) if (root / "STATE.md").is_file() else {}
    title = m_fm.get("title", root.name)
    profile = m_fm.get("aidna_conformance", "unknown")
    mode = m_fm.get("mode", "bare")
    st = s_fm.get("status", "unknown")
    next_p = s_fm.get("next_prompt", "none").strip()
    if next_p.lower() == "none" or next_p.lower().startswith("none:"):
        next_ok = True
    elif not next_p or Path(next_p).is_absolute() or next_p.startswith(("/", "\\")):
        next_ok = False
    else:
        cand_next = root / next_p
        next_ok = not cand_next.is_symlink() and is_within(cand_next, root) and cand_next.is_file()

    agents_b = (root / "AGENTS.md").stat().st_size if (root / "AGENTS.md").is_file() else 0
    state_b = (root / "STATE.md").stat().st_size if (root / "STATE.md").is_file() else 0
    cold_b = agents_b + state_b
    cold_tok = (cold_b + 3) // 4

    active_dir = root / "how" / "sessions" / "active"
    active_sessions = (
        sorted(p.name for p in active_dir.iterdir() if p.is_file() and p.name != ".gitkeep" and p.suffix == ".md")
        if active_dir.is_dir()
        else []
    )
    active_fence = ""
    if len(active_sessions) == 1:
        active_fence = parse_frontmatter(read_text_lf(active_dir / active_sessions[0])).get("write_fence", "")

    home_p = root / "HOME.md"
    home_fresh = home_p.is_file() and read_text_lf(home_p).replace("\r\n", "\n") == compute_home_markdown(root)

    counts = {"adrs": 0, "missions": 0, "memos": 0, "ideas": 0, "sessions_archived": 0}
    if (root / "what" / "decisions").is_dir():
        counts["adrs"] = len(list((root / "what" / "decisions").glob("*.md")))
    if (root / "how" / "missions").is_dir():
        counts["missions"] = len(list((root / "how" / "missions").glob("*.md")))
    if (root / "who" / "coordination").is_dir():
        counts["memos"] = len(list((root / "who" / "coordination").glob("*.md")))
    if (root / "how" / "backlog").is_dir():
        counts["ideas"] = len(list((root / "how" / "backlog").glob("*.md")))
    if (root / "how" / "sessions" / "history").is_dir():
        counts["sessions_archived"] = len(list((root / "how" / "sessions" / "history").rglob("*.md")))

    git_porcelain = run_git(root, "status", "--porcelain")
    dirty_n = len([ln for ln in git_porcelain.stdout.splitlines() if ln.strip()]) if git_porcelain and git_porcelain.returncode == 0 else None

    payload = {
        "title": title,
        "root": str(root),
        "profile": profile,
        "mode": mode,
        "status": st,
        "cold_start_bytes": cold_b,
        "cold_start_tokens_est": cold_tok,
        "state_bytes": state_b,
        "state_graduate_trigger": STATE_GRADUATE_TRIGGER,
        "next_prompt": next_p,
        "next_prompt_ok": next_ok,
        "active_sessions": active_sessions,
        "active_write_fence": active_fence,
        "home_fresh": home_fresh,
        "counts": counts,
        "git_dirty_files": dirty_n,
    }

    if args.json:
        print(json.dumps(payload, indent=2))
    elif args.oneline:
        home_s = "OK" if home_fresh else "STALE"
        print(
            f"{title} [{st}] | cold={cold_b}B (~{cold_tok}t) | "
            f"state={state_b}/{STATE_GRADUATE_TRIGGER}B | lock={len(active_sessions)} | "
            f"home={home_s} | next={next_p}"
        )
    else:
        print(f"{title} ({profile}, {mode}) — status: {st}")
        print(f"  Cold start: {cold_b} B (~{cold_tok} tok) · STATE: {state_b}/{STATE_GRADUATE_TRIGGER} B trigger")
        print(f"  Next:       {next_p} [{'OK' if next_ok else 'MISSING'}]")
        if len(active_sessions) > 1:
            lock_s = f"COLLISION ({len(active_sessions)}): " + ", ".join(active_sessions)
        elif len(active_sessions) == 1:
            lock_s = active_sessions[0] + (f" (fence: {active_fence})" if active_fence else "")
        else:
            lock_s = "none"
        print(f"  Lock:       {lock_s}")
        print(
            f"  Counts:     ADRs={counts['adrs']} · Missions={counts['missions']} · "
            f"Memos={counts['memos']} · Ideas={counts['ideas']} · Archived={counts['sessions_archived']}"
        )
        dirty_s = f"{dirty_n} dirty" if dirty_n is not None else "no git"
        print(f"  Hygiene:    HOME.md={'fresh' if home_fresh else 'STALE'} · git={dirty_s}")
    return 0


def _cli_cmd_for_root(root: Path) -> str:
    return ".agentic/how/tools/aidna.py" if root.name == ".agentic" else "how/tools/aidna.py"


def cmd_session(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    if not root.is_dir():
        print(f"ERROR: root does not exist: {root}", file=sys.stderr)
        return 1
    active_dir = root / "how" / "sessions" / "active"
    hist_dir = root / "how" / "sessions" / "history"
    cli_cmd = _cli_cmd_for_root(root)

    active_files = (
        sorted(p for p in active_dir.iterdir() if p.is_file() and p.name != ".gitkeep" and p.suffix == ".md")
        if active_dir.is_dir()
        else []
    )

    if args.session_cmd == "list":
        print(f"Active ({len(active_files)}):")
        for p in active_files:
            print(f"  [active]  {p.relative_to(root).as_posix()}")
        archived = sorted(hist_dir.rglob("*.md"), reverse=True)[: args.limit] if hist_dir.is_dir() else []
        print(f"Recent history (showing {len(archived)}):")
        for p in archived:
            print(f"  [history] {p.relative_to(root).as_posix()}")
        return 0

    active_dir.mkdir(parents=True, exist_ok=True)
    hist_dir.mkdir(parents=True, exist_ok=True)

    if args.session_cmd == "start":
        if active_files:
            names = ", ".join(p.name for p in active_files)
            print(f"ERROR: active session lock held by {names}. Run `aidna.py session finish` first.", file=sys.stderr)
            return 1
        now = dt.datetime.now().astimezone()
        today = now.date().isoformat()
        slug = slugify(args.label)
        fname = f"session_{today.replace('-', '_')}_{slug}.md"
        hist_month = hist_dir / today[:7]
        if (active_dir / fname).exists() or (hist_month / fname).exists():
            fname = f"session_{today.replace('-', '_')}_{slug}_{now.strftime('%H%M')}.md"
        mission = args.mission
        if not mission and (root / "STATE.md").is_file():
            mission = parse_frontmatter(read_text_lf(root / "STATE.md")).get("next_prompt", "none")
        fence = sanitize_single_line(args.fence or "(declare paths before first write)")
        content = f"""---
type: session
title: {yaml_quote(f'Session {today} — {args.label}')}
created: {today}
updated: {today}
opened: {yaml_quote(now.isoformat(timespec='seconds'))}
status: active
capability_tier: {args.tier}
write_fence: {yaml_quote(fence)}
---

# Session Record — `{today}` (`{slug}`)

## Objective & Write Fence

- **Mission / Prompt:** `{mission or 'none'}`
- **Allowed Write Fence:** `{fence}`

## What Changed

- *(record verified edits here)*

## Verification (Measured)

- `python3 {cli_cmd} check` -> *(pending)*

> [!status] SITREP
> - **Done:** *(fill before close)*
> - **In progress:** *(none)*
> - **Next:** *(next stub or none)*
> - **Blockers:** *(none)*
> - **Files touched:** *(list)*

## After-Action Review (AAR)

- **One-line AAR:** *(what worked, what surprised us, what to tune)*
"""
        dest = active_dir / fname
        write_lf(dest, content)
        print(f"Opened active session: {dest.relative_to(root).as_posix()}")
        return 0

    if args.session_cmd == "finish":
        if len(active_files) != 1:
            print(
                f"ERROR: expected exactly 1 active session in how/sessions/active/, found {len(active_files)}.",
                file=sys.stderr,
            )
            return 1
        src = active_files[0]
        now = dt.datetime.now().astimezone()
        today = now.date().isoformat()

        # Validate & normalize --next BEFORE mutating or unlinking anything
        normalized_next: str | None = None
        if args.next_prompt is not None:
            np_raw = sanitize_single_line(args.next_prompt)
            if np_raw.lower() == "none" or np_raw.lower().startswith("none:"):
                normalized_next = yaml_quote(np_raw) if (":" in np_raw or " " in np_raw) else np_raw
            else:
                np_posix = np_raw.replace("\\", "/")
                if Path(np_posix).is_absolute() or np_raw.startswith(("/", "\\")):
                    print(f"ERROR: --next target must be relative inside graph root: `{np_raw}`", file=sys.stderr)
                    return 1
                cand = root / np_posix
                if cand.is_symlink() or not is_within(cand, root) or not cand.is_file():
                    print(f"ERROR: --next target does not exist or is a symlink inside graph root: `{np_raw}`", file=sys.stderr)
                    return 1
                rel_posix = cand.resolve().relative_to(root.resolve()).as_posix()
                normalized_next = yaml_quote(rel_posix) if (":" in rel_posix or " " in rel_posix) else rel_posix

        # Archive active session with status: done
        text = read_text_lf(src)
        text = update_frontmatter_key(text, "status", "done")
        text = update_frontmatter_key(text, "updated", today)
        text = update_frontmatter_key(text, "closed", yaml_quote(now.isoformat(timespec="seconds")))
        dest = hist_dir / today[:7] / src.name
        if dest.exists():
            dest = hist_dir / today[:7] / f"{src.stem}_{now.strftime('%H%M%S')}{src.suffix}"
        write_lf(dest, text)
        src.unlink()
        print(f"Archived session -> {dest.relative_to(root).as_posix()}")

        if normalized_next is not None and (root / "STATE.md").is_file():
            st_txt = read_text_lf(root / "STATE.md")
            st_txt = update_frontmatter_key(st_txt, "next_prompt", normalized_next)
            st_txt = update_frontmatter_key(st_txt, "updated", today)
            write_lf(root / "STATE.md", st_txt)

        if args.summary:
            ch_p = root / "CHANGELOG.md"
            line = f"- {today} — {sanitize_single_line(args.summary)}\n"
            if ch_p.is_file():
                write_lf(ch_p, read_text_lf(ch_p).rstrip() + "\n" + line)
            else:
                write_lf(ch_p, f"# CHANGELOG\n\n{line}")

        if not args.no_home:
            cmd_home(argparse.Namespace(root=str(root), check=False))

        return cmd_close(argparse.Namespace(root=str(root), strict=args.strict, allow_active=False, refresh_home=False))

    return 2


def cmd_new(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    if not root.is_dir():
        print(f"ERROR: root does not exist: {root}", file=sys.stderr)
        return 1
    cli_cmd = _cli_cmd_for_root(root)
    today = dt.date.today().isoformat()
    title = sanitize_single_line(args.title)
    slug = slugify(title)
    kind = args.kind

    if kind == "adr":
        dec_dir = root / "what" / "decisions"
        dec_dir.mkdir(parents=True, exist_ok=True)
        nums = []
        for p in dec_dir.glob("adr_*.md"):
            m = re.match(r"adr_(\d+)", p.name)
            if m:
                nums.append(int(m.group(1)))
        nxt = max(nums, default=0) + 1
        dest = dec_dir / f"adr_{nxt:03d}_{slug}.md"
        content = f"""---
type: decision
title: {yaml_quote(f'ADR-{nxt:03d}: {title}')}
created: {today}
updated: {today}
status: proposed
---

# ADR-{nxt:03d}: {title}

> [!decision] Proposed Decision
> *(One-sentence statement of the proposed architecture or policy.)*

## Context

*(What concrete problem, constraint, or measured finding forces a choice now?)*

## Decision

*(State the chosen architecture or policy in clear, testable terms.)*

## Alternatives Considered

- **Strongest counter-case:** *(Why it was not chosen and when to revisit it.)*

## Consequences

- **Positive:**
- **Tradeoffs / Risks:**
- **Rollback:**

## Ratification

- **Ratifier:** *(named human operator — filled only on human sign-off)*
- **Gate:** *(ruling ID or PR/review link)*
- **Date:** *(YYYY-MM-DD on acceptance)*
- **Scope:** *(paths or policies bound by this decision)*
"""
    elif kind == "mission":
        m_dir = root / "how" / "missions"
        m_dir.mkdir(parents=True, exist_ok=True)
        prefix = "LAUNCH_" if args.launch else "mission_"
        dest = m_dir / f"{prefix}{slug}.md"
        content = f"""---
type: mission
title: {yaml_quote(title)}
created: {today}
updated: {today}
status: planned
capability_tier: {args.tier}
---

# {title}

## Goal

*(Define what "done" looks like and what is explicitly out of scope.)*

## Read First

1. [AGENTS.md](../../AGENTS.md)
2. [STATE.md](../../STATE.md)

## Write Fence

- *(declare allowed edit paths before first write)*

> [!gate] Acceptance Gate (RED -> GREEN)
> - Check demonstrated failing (RED) before fix, then passing (GREEN).
> - `python3 {cli_cmd} home` and `python3 {cli_cmd} close` exit `0`.
"""
    elif kind == "memo":
        if args.lapses and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.lapses.strip()):
            print(f"ERROR: --lapses must be ISO-8601 YYYY-MM-DD, got: `{args.lapses}`", file=sys.stderr)
            return 2
        c_dir = root / "who" / "coordination"
        c_dir.mkdir(parents=True, exist_ok=True)
        default_from = root.parent.name if root.name == ".agentic" else root.name
        src_name = slugify(args.from_graph or default_from)
        to_name = slugify(args.to_graph)
        dest = c_dir / f"coord_{today.replace('-', '_')}_{src_name}_to_{to_name}_{slug}.md"
        lapses_line = f"lapses: {args.lapses.strip()}\n" if args.lapses else ""
        content = f"""---
type: coordination
title: {yaml_quote(f'{title} ({src_name} -> {to_name})')}
created: {today}
updated: {today}
status: proposed
from_graph: {yaml_quote(src_name)}
to_graph: {yaml_quote(to_name)}
urgency: {args.urgency}
{lapses_line}---

# Coordination Memo — {title}

**Rollback:** Delete this staged memo; `{to_name}` is untouched until delivered and accepted.

## Summary & Evidence

- **Pointer(s):** *(run `python3 {cli_cmd} pin <peer> <path>`)*
- **Verified facts:**

## Requested Action or Decision (<= 4 Options)

1. **Recommended:** *(option)* — **Counter-case:** *(strongest objection)*
"""
    elif kind == "idea":
        b_dir = root / "how" / "backlog"
        b_dir.mkdir(parents=True, exist_ok=True)
        dest = b_dir / f"idea_{slug}.md"
        content = f"""---
type: idea
title: {yaml_quote(title)}
created: {today}
updated: {today}
status: open
priority: {args.priority}
---

# Idea — {title}

## Motivation

*(What friction, opportunity, or finding prompted this idea?)*

## Sketch & Smallest Proof

- *(Smallest reversible experiment or acceptance check.)*
"""
    elif kind == "campaign":
        camp_dir = root / "how" / "campaigns"
        camp_dir.mkdir(parents=True, exist_ok=True)
        dest = camp_dir / f"campaign_{slug}.md"
        content = f"""---
type: campaign
title: {yaml_quote(title)}
created: {today}
updated: {today}
status: proposed
owner: {yaml_quote(sanitize_single_line(args.owner or 'operator'))}
---

# Campaign — {title}

## Intent & Exit Criteria

*(What multi-session outcome this campaign delivers and the objective check that closes it.)*

## Guardrails

- No secret leakage, no destructive git, no unapproved external pushes or spend.

## Missions

| ID | Mission | Depends On | Gate (RED -> GREEN) | Tier | Status |
|---|---|---|---|---|---|
| M1 | *(scope)* | - | *(verifiable check)* | builder | planned |

## Rollback

*(How to revert cleanly if a gate fails.)*
"""
    elif kind == "ruling":
        g_dir = root / "who" / "governance"
        g_dir.mkdir(parents=True, exist_ok=True)
        dest = g_dir / f"ruling_proposal_{today.replace('-', '_')}_{slug}.md"
        content = f"""---
type: governance
title: {yaml_quote(f'Ruling Proposal — {title}')}
created: {today}
updated: {today}
status: proposed
---

# Ruling Proposal — {title}

> [!gate] Human Operator Decision Required (<= 4 Options)
> Agents propose; only a named human operator records an accepted row in [rulings.md](rulings.md).

1. **Question 1:** **Recommended option** / Strongest counter-case.
"""
    else:
        print(f"ERROR: unknown artifact kind: {kind}", file=sys.stderr)
        return 2

    if dest.exists():
        print(f"ERROR: destination already exists: {dest.relative_to(root).as_posix()}", file=sys.stderr)
        return 1

    write_lf(dest, content)
    rel_out = dest.relative_to(root).as_posix()
    print(f"Created {kind}: {rel_out}")

    if kind == "mission" and args.set_next and (root / "STATE.md").is_file():
        st_txt = read_text_lf(root / "STATE.md")
        st_txt = update_frontmatter_key(st_txt, "next_prompt", rel_out)
        st_txt = update_frontmatter_key(st_txt, "updated", today)
        write_lf(root / "STATE.md", st_txt)
        print(f"Updated STATE.md next_prompt -> {rel_out}")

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


def _lookup_peer_alias(root: Path, alias: str) -> tuple[str, str] | None:
    peers_p = root / "who" / "federation" / "peers.md"
    if not peers_p.is_file():
        return None
    for ln in read_text_lf(peers_p).splitlines():
        s = ln.strip()
        if not s.startswith("|") or s.startswith("|---") or s.startswith("| ---"):
            continue
        cells = [c.strip().strip("`") for c in s.strip("|").split("|")]
        if len(cells) < 4 or cells[0].lower() == "peer":
            continue
        if cells[0] == alias:
            return cells[1], cells[3]
    return None


def _validate_pin_relpath(raw_path: str) -> str | None:
    if not raw_path or "\\" in raw_path or raw_path.startswith(("/", "~")):
        return None
    p = Path(raw_path)
    if p.is_absolute() or ".." in p.parts:
        return None
    return p.as_posix().lstrip("./")


def cmd_pin(args: argparse.Namespace) -> int:
    root = resolve_graph_root(args.root)
    peer_arg = args.peer
    has_sep = "/" in peer_arg or "\\" in peer_arg or peer_arg in (".", "..")

    # Prefer registered peer alias in who/federation/peers.md when peer_arg is a bare alias name
    found = _lookup_peer_alias(root, peer_arg) if not has_sep else None
    peer_root: Path | None = None

    if found:
        loc, pinned_ref = found
        if loc.startswith(("http://", "https://")):
            clean_rel = _validate_pin_relpath(args.path)
            if not clean_rel:
                print(f"ERROR: target path must be relative with no `..` or backslashes: `{args.path}`", file=sys.stderr)
                return 1
            base_url = loc.rstrip("/").removesuffix(".git")
            host = base_url.split("://", 1)[1].split("/", 1)[0].lower()
            if host == "github.com":
                print(f"{base_url}/blob/{pinned_ref}/{clean_rel}")
            elif "gitlab" in host:
                print(f"{base_url}/-/blob/{pinned_ref}/{clean_rel}")
            else:
                print(f"{peer_arg}/{clean_rel} @ {pinned_ref} ({base_url})")
            return 0
        peer_root = (root / loc).resolve()
        if not peer_root.is_dir():
            print(f"ERROR: peer alias `{peer_arg}` path does not exist: {loc}", file=sys.stderr)
            return 1
    else:
        cand_root = Path(peer_arg).resolve()
        if not cand_root.is_dir():
            print(f"ERROR: peer directory or `who/federation/peers.md` alias not found: {peer_arg}", file=sys.stderr)
            return 1
        peer_root = cand_root

    rel_target = Path(args.path)
    if rel_target.is_absolute() or args.path.startswith(("/", "\\")):
        print(f"ERROR: target path must be relative inside peer: `{args.path}`", file=sys.stderr)
        return 1
    full_target = (peer_root / rel_target).resolve()
    if not is_within(full_target, peer_root) or not full_target.exists():
        print(f"ERROR: target path not found inside peer: {args.path}", file=sys.stderr)
        return 1
    proc = run_git(peer_root, "rev-parse", "--short=7", "HEAD")
    sha = proc.stdout.strip() if proc and proc.returncode == 0 else "uncommitted"
    peer_name = peer_root.name
    norm_rel = full_target.relative_to(peer_root.resolve()).as_posix()
    print(f"{peer_name}/{norm_rel} @ {sha}")
    return 0


def _prompt_choice(prompt: str, choices: tuple[str, ...], default: str) -> str:
    while True:
        val = input(prompt).strip().lower() or default
        if val in choices:
            return val
        print(f"  Please enter one of: {', '.join(choices)} (default: {default})")


def cmd_init(args: argparse.Namespace) -> int:
    base_root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    script_path = Path(__file__).resolve()
    template_root = script_path.parents[2] if len(script_path.parents) > 2 else script_path.parent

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

    ignore_pat = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "state", "graph.json", "workspace*.json", "aidna-*.svg")

    if template_root != graph_root:
        if not (template_root / "what" / "ontology.md").is_file():
            print(
                f"ERROR: template files not found beside aidna.py ({template_root}). "
                "Clone the full `aiDNA-Network/aidna-base` repository before running `init`.",
                file=sys.stderr,
            )
            return 1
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

    if profile == "min":
        for opt_dir in (
            graph_root / ".obsidian",
            graph_root / ".agents",
            graph_root / "what" / "canvas",
            graph_root / "what" / "views",
        ):
            if opt_dir.is_dir():
                shutil.rmtree(opt_dir)
        for opt_file in (graph_root / ".obsidianignore", graph_root / "what" / "docs" / "obsidian_guide.md"):
            if opt_file.is_file():
                opt_file.unlink()
        what_idx = graph_root / "what" / "AGENTS.md"
        if what_idx.is_file():
            kept_lines = [
                ln for ln in read_text_lf(what_idx).splitlines()
                if "what/canvas/graph_map.canvas" not in ln
                and "what/views/graph_index.base" not in ln
                and "what/docs/obsidian_guide.md" not in ln
            ]
            write_lf(what_idx, "\n".join(kept_lines).rstrip() + "\n")
        qs_p = graph_root / "QUICKSTART.md"
        if qs_p.is_file():
            qs_txt = read_text_lf(qs_p).replace(
                ", and the [Obsidian Viewer Guide](what/docs/obsidian_guide.md)", ""
            )
            write_lf(qs_p, qs_txt)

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

- **Deployment mode:** `{mode}` · **Profile:** `{conformance}` ([MANIFEST.md](MANIFEST.md)) · **License:** `{lic}`

## Cold-Start Reading Order

1. Read this file (`AGENTS.md`) and [STATE.md](STATE.md).
2. Open the single stub named by `STATE.md` `next_prompt:`.
3. Load deeper files on demand via `what/AGENTS.md`, `how/AGENTS.md`, and `who/AGENTS.md`.

## Standing Rules

1. **Current truth only.** Live files state what is true now; history goes to git, `CHANGELOG.md`, `STATE_history.md`, and ADRs (`superseded_by:`).
2. **Closed vocabularies.** `type` and `status` use only [what/ontology.md](what/ontology.md); register extensions in `MANIFEST.md ## Extensions`.
3. **Pointers, not copies.** Cite peers as `<graph>/<path> @ <sha7>` (`python3 {cli_cmd} pin`), never copy bodies.
4. **Measured, never guessed.** Verify with `python3 {cli_cmd} close` before committing.
5. **Two acts, never one.** Separate path moves from interface/wire renames, each with a rollback.
6. **Agents draft. Named humans ratify.** Present <= 4 options (recommended first + strongest counter-case) and wait for human sign-off.
7. **Credentials are wires.** Never commit, print, or paste raw secrets, tokens, or PII; name secret-store items only.

## Ceilings & Safety

- Enforced by `python3 {cli_cmd} check`: `AGENTS.md` <= 12,288 B · `STATE.md` <= 8,192 B (graduate > 6,144 B) · `MANIFEST.md` <= 6,144 B · `HOME.md` <= 12,288 B.
- Never track `state/` or volatile Obsidian files; never force-push or push externally without explicit operator approval.
- Working habits: [what/context/agent_protocol.md](what/context/agent_protocol.md).
"""

    entry_rows = [
        "| `AGENTS.md` | Canonical harness-neutral agent router (`CLAUDE.md` & `GEMINI.md` import `@AGENTS.md`) |",
        "| `STATE.md` | Live working state and single `next_prompt:` handoff pointer |",
        "| `HOME.md` | Auto-generated status dashboard (`python3 " + cli_cmd + " home`) |",
        "| `what/context/identity.md` | Domain scope, boundaries, and non-goals |",
        "| `what/ontology.md` | Closed `type:` and `status:` vocabularies |",
        "| `what/docs/aidna_standard_v3.md` | Self-contained aiDNA Public Standard v3.3.1 |",
        "| `what/docs/examples.md` | Worked session, ADR, memo, and federation examples |",
    ]
    if profile == "full":
        entry_rows.extend([
            "| `what/docs/obsidian_guide.md` | Restricted-Mode Obsidian viewer tour & opt-in guide |",
            "| `what/canvas/graph_map.canvas` | Clickable JSON Canvas visual architecture map |",
            "| `what/views/graph_index.base` | Zero-plugin Obsidian Base live index (8 views) |",
            "| `.agents/skills/` | Cross-harness Agent Skills (`aidna-init`, `aidna-session`, `aidna-close`, `aidna-audit`, `aidna-graduate`) |",
        ])
    entry_rows.extend([
        "| `how/tools/aidna.py` | Zero-dependency CLI (`status`, `init`, `session`, `new`, `check`, `home`, `graduate`, `obsidian-sync`, `pin`, `close`, `doctor`) |",
        "| `who/governance/rulings.md` | Human operator decision log |",
        "| `who/federation/peers.md` | Registered sibling and peer graphs |",
    ])

    tool_exc_row = (
        "| `.gitignore`, `.gitattributes`, `.git/`, `.github/`, `.agents/`, `.obsidian/`, `.obsidianignore` | 3 tool convention | multi-harness & Obsidian viewer support |"
        if profile == "full"
        else "| `.gitignore`, `.gitattributes`, `.git/`, `.github/` | 3 tool convention | git & CI configuration |"
    )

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
| `CLAUDE.md`, `GEMINI.md` | 2 harness shim | 1-line `@AGENTS.md` import |
| `README.md`, `QUICKSTART.md`, `LICENSE`, `NOTICE`, `CONTRIBUTING.md`, `SECURITY.md` | 3 open-source convention | human-facing repository docs |
{tool_exc_row}
| `state/` | 4 ignored runtime | never tracked in git |
| `HOME.md` | 5 generated | generated by `{cli_cmd} home` |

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

> [!status] Active Handoff
> Start the next sitting at [how/missions/LAUNCH_s1.md](how/missions/LAUNCH_s1.md) (`python3 {cli_cmd} session start s1`).

## Now

<!-- Keep newest entries at the top so `aidna.py graduate` archives older bullets cleanly. -->

- **{today}:** Initialized `{name}` (`{conformance}`, mode `{mode}`, license `{lic}`) via `{cli_cmd} init`.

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

Define the first concrete milestone for **{name}**, capture initial domain facts in `what/context/identity.md`, and complete one clean sitting cycle using `python3 {cli_cmd} session start` and `session finish`.

## Read First

1. [AGENTS.md](../../AGENTS.md)
2. [STATE.md](../../STATE.md)
3. [what/context/identity.md](../../what/context/identity.md)

> [!gate] Exit Gate
> - Updated domain scope in `what/context/identity.md`.
> - Session archived cleanly via `python3 {cli_cmd} session finish --next none --summary "Complete Session 1"`.
> - `python3 {cli_cmd} check` returns exit code `0`.
"""

    identity_md = f"""---
type: context
title: {yaml_quote(f'{name} — Identity & Scope')}
created: {today}
updated: {today}
status: active
---

# {name} — Identity & Scope

> [!context] Scope Summary
> {summary}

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

## Ratification

- **Ratifier:** Operator (`aidna.py init`)
- **Gate:** Genesis initialization (`R-001`)
- **Date:** {today}
- **Scope:** Graph root & conformance profile `{conformance}`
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

    # Personalize R-001 in rulings.md (safe lambda replacement against backslashes)
    rulings_p = graph_root / "who" / "governance" / "rulings.md"
    if rulings_p.is_file():
        r_txt = read_text_lf(rulings_p)
        if "Template baseline" in r_txt:
            r_row = (
                f"| R-001 | {today} | Graph genesis | "
                f"Initialized `{name}` (`{conformance}`, `{mode}`, `{lic}`) from `aiDNA-Network/aidna-base` v{VERSION} "
                f"| Ad-hoc unstructured repo | `aidna.py init` |"
            )
            r_txt = re.sub(r"(?m)^\| R-001 \|.*$", lambda _m: r_row, r_txt, count=1)
            r_txt = update_frontmatter_key(r_txt, "updated", today)
            write_lf(rulings_p, r_txt)

    # Personalize template README.md when initializing in place & prune template-only SVGs
    readme_p = graph_root / "README.md"
    if readme_p.is_file() and read_text_lf(readme_p).lstrip().startswith("# aiDNA Base"):
        obs_bullet = (
            "- **Visual Viewer:** Open this folder in Obsidian (Restricted Mode — 0 plugins): "
            "[HOME.md](HOME.md), [what/canvas/graph_map.canvas](what/canvas/graph_map.canvas), "
            "[what/views/graph_index.base](what/views/graph_index.base), and [what/docs/obsidian_guide.md](what/docs/obsidian_guide.md).\n"
            if profile == "full"
            else ""
        )
        proj_readme = (
            f"# {name}\n\n"
            f"{summary}\n\n"
            f"Built on the [aiDNA Public Standard v3.3.1](what/docs/aidna_standard_v3.md) (`{conformance}`, `{mode}` mode, `{lic}`).\n\n"
            f"## Start Here\n\n"
            f"- **Agent Router:** [AGENTS.md](AGENTS.md) (`CLAUDE.md` & `GEMINI.md` import `@AGENTS.md`)\n"
            f"- **Live State:** [STATE.md](STATE.md) · **Dashboard:** [HOME.md](HOME.md) · **Manifest:** [MANIFEST.md](MANIFEST.md)\n"
            f"- **Next Mission:** [how/missions/LAUNCH_s1.md](how/missions/LAUNCH_s1.md)\n"
            f"{obs_bullet}\n"
            f"## Everyday CLI\n\n"
            f"```bash\n"
            f"python3 {cli_cmd} status --oneline\n"
            f"python3 {cli_cmd} session start <label> --fence \"what/context/\"\n"
            f"python3 {cli_cmd} new adr \"Short Decision Title\"\n"
            f"python3 {cli_cmd} session finish --next none --summary \"Milestone\"\n"
            f"```\n"
        )
        write_lf(readme_p, proj_readme)
        assets_dir = graph_root / "what" / "assets"
        if assets_dir.is_dir():
            for svg_p in assets_dir.glob("aidna-*.svg"):
                svg_p.unlink()
            if not any(assets_dir.iterdir()):
                assets_dir.rmdir()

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
            write_lf(canvas_p, ctext)

        how_idx = graph_root / "how" / "AGENTS.md"
        if how_idx.is_file():
            htext = read_text_lf(how_idx).replace(
                "| `how/missions/LAUNCH_onboarding.md` | Interactive 4-question first-run onboarding stub | active `next_prompt:` |",
                "| `how/missions/LAUNCH_s1.md` | Session 1 launch stub | active `next_prompt:` |",
            )
            write_lf(how_idx, htext)

    ch_p = graph_root / "CHANGELOG.md"
    ch_line = f"- {today} — Initialized `{name}` (`{conformance}`, `{mode}`, `{lic}`) via `{cli_cmd} init`.\n"
    if ch_p.is_file() and "# CHANGELOG — aiDNA Base Template" not in read_text_lf(ch_p):
        write_lf(ch_p, read_text_lf(ch_p).rstrip() + "\n" + ch_line)
    else:
        write_lf(ch_p, f"# CHANGELOG — {name}\n\n{ch_line}")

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
    if getattr(args, "refresh_home", False):
        cmd_home(argparse.Namespace(root=str(root), check=False))

    active_dir = root / "how" / "sessions" / "active"
    active_files = (
        [p for p in active_dir.iterdir() if p.is_file() and p.name != ".gitkeep" and p.suffix == ".md"]
        if active_dir.is_dir()
        else []
    )
    rc_lock = 0
    if active_files and not args.allow_active:
        names = ", ".join(p.name for p in sorted(active_files))
        print(f"ERROR: active session lock not released in how/sessions/active/ ({names}). Run `aidna.py session finish` or archive before closing.")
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
        try:
            rel_hooks = (root / "how" / "tools" / "hooks").relative_to(Path(top.stdout.strip()).resolve()).as_posix()
        except ValueError:
            rel_hooks = "how/tools/hooks"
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

    p_st = sub.add_parser("status", help="Show compact graph status dashboard")
    p_st.add_argument("--root", help="Graph root (default: cwd)")
    p_st.add_argument("--oneline", action="store_true", help="Compact single-line status")
    p_st.add_argument("--json", action="store_true", help="Output JSON summary")
    p_st.set_defaults(func=cmd_status)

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

    p_sess = sub.add_parser("session", help="Manage single-writer sessions (start | finish | list)")
    p_sess.add_argument("--root", default=None, help="Graph root (default: cwd)")
    sess_sub = p_sess.add_subparsers(dest="session_cmd", required=True)

    ps_start = sess_sub.add_parser("start", help="Open a new active session under single-writer lock")
    ps_start.add_argument("label", help="Short label for the sitting")
    ps_start.add_argument("--fence", default="", help="Declared allowed write paths")
    ps_start.add_argument("--mission", default="", help="Mission/stub path (defaults to STATE.md next_prompt)")
    ps_start.add_argument("--tier", choices=("architect", "builder", "fast"), default="builder")
    ps_start.add_argument("--root", default=argparse.SUPPRESS, help="Graph root (default: cwd)")
    ps_start.set_defaults(func=cmd_session)

    ps_fin = sess_sub.add_parser("finish", help="Archive active session as done and run close gate")
    ps_fin.add_argument("--next", dest="next_prompt", help="Update STATE.md next_prompt (path or none)")
    ps_fin.add_argument("--summary", default="", help="Append one line to CHANGELOG.md")
    ps_fin.add_argument("--no-home", action="store_true", help="Skip regenerating HOME.md")
    ps_fin.add_argument("--strict", action="store_true")
    ps_fin.add_argument("--root", default=argparse.SUPPRESS, help="Graph root (default: cwd)")
    ps_fin.set_defaults(func=cmd_session)

    ps_list = sess_sub.add_parser("list", help="List active and recent archived sessions")
    ps_list.add_argument("--limit", type=int, default=10)
    ps_list.add_argument("--root", default=argparse.SUPPRESS, help="Graph root (default: cwd)")
    ps_list.set_defaults(func=cmd_session)

    p_new = sub.add_parser("new", help="Create a numbered ADR, mission, memo, idea, campaign, or ruling proposal")
    p_new.add_argument("kind", choices=("adr", "mission", "memo", "idea", "campaign", "ruling"))
    p_new.add_argument("title", help="Human-readable title")
    p_new.add_argument("--root", help="Graph root (default: cwd)")
    p_new.add_argument("--tier", choices=("architect", "builder", "fast"), default="builder")
    p_new.add_argument("--launch", action="store_true", help="For mission: use LAUNCH_<slug>.md filename")
    p_new.add_argument("--set-next", action="store_true", help="For mission: update STATE.md next_prompt")
    p_new.add_argument("--to", dest="to_graph", default="peer", help="For memo: target peer graph name")
    p_new.add_argument("--from", dest="from_graph", default="", help="For memo: source graph name")
    p_new.add_argument("--urgency", choices=("urgent", "info", "fyi"), default="info")
    p_new.add_argument("--lapses", default="", help="For memo: optional YYYY-MM-DD expiry date")
    p_new.add_argument("--priority", type=int, default=2, choices=(0, 1, 2, 3))
    p_new.add_argument("--owner", default="operator", help="For campaign: owner name")
    p_new.set_defaults(func=cmd_new)

    p_chk = sub.add_parser("check", help="Validate graph conformance, ceilings, links, canvas, .base, and hygiene")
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
    p_pin.add_argument("peer", help="Peer graph directory path or alias in who/federation/peers.md")
    p_pin.add_argument("path", help="Relative path inside peer graph")
    p_pin.add_argument("--root", help="Graph root for alias lookup (default: cwd)")
    p_pin.set_defaults(func=cmd_pin)

    p_close = sub.add_parser("close", help="Run sitting-close conformance gate")
    p_close.add_argument("--root", help="Graph root (default: cwd)")
    p_close.add_argument("--strict", action="store_true")
    p_close.add_argument("--allow-active", action="store_true", help="Allow an open file in how/sessions/active/")
    p_close.add_argument("--refresh-home", action="store_true", help="Regenerate HOME.md before running gate")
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
