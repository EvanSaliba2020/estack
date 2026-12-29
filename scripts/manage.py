"""Manage only estack's links, instruction blocks and hook commands."""

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from roster import sync
from wiring import (ANTIGRAVITY_SKILL_TREES, EVENTS, hook_configs, linked,
                    links, managed_commands, read_json, registrations,
                    rule_body, rule_targets, skill_path, skill_variants)


def write(path, content, backup=True):
    if path.is_file() and path.read_bytes() == content:
        return
    dest = path.resolve() if path.is_symlink() else path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if backup and dest.exists():
        shutil.copy2(dest, str(dest) + ".bak." + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as file:
        temp = Path(file.name)
        file.write(content)
    try:
        if dest.exists():
            shutil.copymode(dest, temp)
        os.replace(temp, dest)
    finally:
        temp.unlink(missing_ok=True)


def write_json(path, data, backup=True):
    write(path, (json.dumps(data, indent=2) + "\n").encode(), backup)


def merge_hooks(root, provider, data, remove):
    for key, event, matcher, hook, flat in registrations(root, provider):
        known = managed_commands(root, EVENTS[event])
        group = data.setdefault(key, {})
        if not isinstance(group, dict):
            raise ValueError(f"Expected an object for {key}")
        entries = group.get(event, [])
        if not isinstance(entries, list):
            raise ValueError(f"Expected a list for {key}.{event}")
        kept = []
        registered = False
        if flat:
            for item in entries:
                cmd_val = item.get("command") if isinstance(item, dict) else None
                if not isinstance(cmd_val, str) or cmd_val not in known:
                    kept.append(item)
                elif not remove and not registered:
                    kept.append({**hook, **item, "type": hook["type"], "command": hook["command"]})
                    registered = True
            if not remove and not registered:
                kept.append(hook)
        else:
            for entry in entries:
                if not isinstance(entry, dict) or not isinstance(entry.get("hooks"), list):
                    kept.append(entry)
                    continue
                other = []
                entry_matches = (entry.get("matcher") in (None, "") if matcher is None
                                 else entry.get("matcher") == matcher)
                for item in entry["hooks"]:
                    cmd_val = item.get("command") if isinstance(item, dict) else None
                    if not isinstance(cmd_val, str) or cmd_val not in known:
                        other.append(item)
                    elif not remove and not registered and entry_matches:
                        other.append({**hook, **item, "type": hook["type"], "command": hook["command"]})
                        registered = True
                if not entry["hooks"]:
                    kept.append(entry)
                if other:
                    kept.append({**entry, "hooks": other})
            if not remove and not registered:
                new_group = {"hooks": [hook]} if matcher is None else {"matcher": matcher, "hooks": [hook]}
                kept.append(new_group)
        if kept:
            group[event] = kept
        elif entries:
            group.pop(event)
        if not group:
            data.pop(key, None)


def manage_json(root, home, remove):
    for provider, name in hook_configs(home):
        path = home / name
        data = read_json(path)
        before = json.dumps(data)
        merge_hooks(root, provider, data, remove)
        if json.dumps(data) != before:
            write_json(path, data)
    path = home / ".gemini/config/skills.json"
    data = read_json(path)
    entries = data.get("entries", [])
    if not isinstance(entries, list):
        raise ValueError(f"Expected a list for entries in {path}")
    if remove:
        all_variants = set().union(*(skill_variants(root, sub) for _, sub in ANTIGRAVITY_SKILL_TREES))
        keep = [e for e in entries if not (isinstance(e, dict) and isinstance(e.get("path"), str)
                                           and e.get("path") in all_variants)]
    else:
        keep = list(entries)
        for _, sub in ANTIGRAVITY_SKILL_TREES:
            variants = skill_variants(root, sub)
            if not any(isinstance(e, dict) and isinstance(e.get("path"), str)
                       and e.get("path") in variants for e in keep):
                keep.append({"path": skill_path(root, sub)})
    if keep != entries:
        data["entries"] = keep
        write_json(path, data)


LEGACY_RULE_DIGESTS = {
    27: "f6f7951826a5ad3e6d5e8b959c5baddc43c4fbdec72193643b1b4306412dada8",
    28: "6f612a341b128dc3704366423886c42c9962988dfb46a273a17f7e9c17adf9c7",
    29: "2e7155284fac3410d7d30519a73d78c35f6a0d10c62c973f903560429e649c19",
}


def legacy_tail(data, current):
    """Remove only an exact current or known historical rules block from the old unmarked format."""
    lines = data.splitlines(keepends=True)
    for size in (len(current.splitlines()), *LEGACY_RULE_DIGESTS):
        chunk = b"".join(lines[:size]).replace(b"\r\n", b"\n").rstrip()
        if chunk == current or hashlib.sha256(chunk).hexdigest() == LEGACY_RULE_DIGESTS.get(size):
            return b"".join(lines[size:])
    raise ValueError("Unrecognized legacy rules. Original text left in place.")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Bindings:
    def __init__(self, root, home):
        self.home = home
        self.root = root
        self.state = home / ".agents/estack-links.json"
        data = read_json(self.state)
        if data and data.get("root") != str(root):
            raise ValueError("Another estack directory is registered. Uninstall it before switching.")
        self.records = data.get("links", {})
        self.copied_skills = data.get("copiedSkills", [])

    def save(self):
        if self.records:
            data = {"root": str(self.root), "links": self.records}
            if self.copied_skills:
                data["copiedSkills"] = self.copied_skills
            write_json(self.state, data, backup=False)
        else:
            self.state.unlink(missing_ok=True)

    def apply(self, name, source, remove):
        path = self.home / name
        prev = self.records.get(name, {})
        old = self.root / prev["source"] if prev else source
        copy = prev.get("copy")
        owned = linked(path, old) or (copy and path.is_file() and digest(path) == copy)
        exists = os.path.lexists(path)
        backup = path.with_name(path.name + ".bak.estack")
        if prev and exists and not owned:
            print(f"Preserved modified file or link: {path}", file=sys.stderr)
            return
        if remove:
            if owned:
                if os.name == "nt" and path.is_dir() and not path.is_symlink():
                    path.rmdir()
                else:
                    path.unlink()
            if prev.get("backup") and os.path.lexists(backup) and not os.path.lexists(path):
                backup.rename(path)
            self.records.pop(name, None)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {"source": source.relative_to(self.root).as_posix(), "backup": prev.get("backup", False)}
        if exists and not owned:
            if os.path.lexists(backup):
                raise ValueError(f"Cannot replace existing backup at {backup}")
            path.rename(backup)
            record["backup"] = True
        try:
            if owned and copy:
                write(path, source.read_bytes(), backup=False)
                record["copy"] = digest(path)
            elif not owned:
                try:
                    path.symlink_to(source, target_is_directory=source.is_dir())
                except OSError:
                    if os.name != "nt":
                        raise
                    if source.is_dir():
                        subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(path), str(source)],
                                       check=True, capture_output=True)
                    else:
                        shutil.copy2(source, path)
                        record["copy"] = digest(path)
            self.records[name] = record
        except Exception:
            if record["backup"] and not os.path.lexists(path):
                backup.rename(path)
            raise

    def retire_skills(self, source):
        current = sorted(skill.parent.name for skill in (source / "skills").glob("*/SKILL.md"))
        for name in set(self.copied_skills) - set(current):
            path = self.root / "skills" / name
            if path.name != name or name in ("", ".", "..") or not path.is_dir():
                continue
            for tool in (".claude", ".codex"):
                key = f"{tool}/skills/{name}"
                if self.records.get(key, {}).get("source") == f"skills/{name}":
                    self.apply(key, path, True)
            backup = self.root / ".agents" / datetime.now().strftime("skills.bak.%Y%m%d-%H%M%S-%f")
            backup.mkdir(parents=True)
            path.rename(backup / name)
            print(f"Retired skill moved to {backup / name}")
        self.copied_skills = current

    def rules(self, provider, name, remove):
        path = self.home / name
        source = self.root / "RULES.md"
        if name in self.records or linked(path, source) or (not path.exists() and provider != "claudeAgent"):
            self.apply(name, source, remove)
            return
        body = rule_body(self.root, provider).encode()
        data = path.read_bytes() if path.is_file() else b""
        prior = data
        start = f"<!-- estack:begin {provider} -->".encode()
        end = f"<!-- estack:end {provider} -->".encode()
        nl = b"\r\n" if b"\r\n" in data else b"\n"
        block = b"" if remove else nl.join([b"", start, body.replace(b"\n", nl), end, b""])
        if start in data or end in data:
            pattern = rb"\r?\n" + start + rb"\r?\n.*?\r?\n" + end + rb"\r?\n"
            match = re.search(pattern, data, re.DOTALL)
            if not match or data.count(start) != 1 or data.count(end) != 1:
                raise ValueError(f"Check incomplete or duplicate estack markers in {path}")
            result = data[:match.start()] + block + data[match.end():]
        else:
            if provider == "codex":
                legacy = [f"<!-- Also see global agent-stack rules at {source} -->",
                          f"<!-- Global estack rules from {source} -->"]
                for marker in legacy:
                    if marker.encode() in data:
                        prefix, suffix = data.split(marker.encode(), 1)
                        original = suffix.lstrip(b"\r\n")
                        clean_prefix = prefix[:-2] if prefix.endswith(b"\r\n") else prefix.removesuffix(b"\n")
                        data = clean_prefix + legacy_tail(original, body)
                        break
            else:
                imports = {body, body.replace(source.as_posix().encode(), b"~/.agent-stack/RULES.md")}
                lines = data.splitlines(keepends=True)
                if any(line.strip() in imports for line in lines):
                    if not remove:
                        return
                    data = b"".join(line for line in lines if line.strip() not in imports)
            result = data + block
        if result:
            write(path, result)
        elif prior and path.exists() and not path.is_symlink():
            path.unlink()


def prepare(root, bindings):
    source = Path(__file__).resolve().parents[1]
    if source != root:
        root.mkdir(parents=True, exist_ok=True)
        for name in ("scripts", "skills", "hooks", "assets", ".github", "tests"):
            if not (source / name).is_dir():
                continue
            shutil.copytree(source / name, root / name, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__"))
        for pattern in ("*.md", "*.sh", "*.ps1", "models.json", "LICENSE", ".gitignore"):
            for path in source.glob(pattern):
                shutil.copy2(path, root / path.name)
        if not (root / "upstream-pstack").exists() and (source / "upstream-pstack").is_dir():
            shutil.copytree(source / "upstream-pstack", root / "upstream-pstack", symlinks=True)
    if not (root / "upstream-pstack/skills").is_dir():
        raise ValueError("Missing upstream-pstack/skills. Run update-pstack first.")
    sync(root)
    if source != root:
        bindings.retire_skills(source)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "uninstall"])
    args = parser.parse_args()
    home = Path.home().resolve()
    root = Path(os.environ.get("AGENT_STACK_DIR") or home / ".agent-stack").expanduser().resolve()
    remove = args.action == "uninstall"
    bindings = Bindings(root, home)
    try:
        if not remove:
            prepare(root, bindings)
        expected = dict(links(root, home))
        rule_items = list(rule_targets(home))
        for provider, name in rule_items:
            bindings.rules(provider, name, remove)
        for name, source in expected.items():
            bindings.apply(name, source, remove)
        rule_names = {name for _, name in rule_items}
        for name in set(bindings.records) - set(expected) - rule_names:
            bindings.apply(name, root / bindings.records[name]["source"], True)
        manage_json(root, home, remove)
    finally:
        bindings.save()
    print(f"estack {args.action} finished at {root}")


if __name__ == "__main__":
    main()
