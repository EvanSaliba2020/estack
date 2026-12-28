#Requires -Version 5.1
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$UserHome = if ($env:USERPROFILE) { $env:USERPROFILE } elseif ($env:HOME) { $env:HOME } else { $HOME }
$StackDir = if ($env:AGENT_STACK_DIR) { $env:AGENT_STACK_DIR } else { Join-Path $UserHome ".agent-stack" }
$AgentsSharedDir = Join-Path $UserHome ".agents"
$GeminiConfigDir = Join-Path $UserHome ".gemini\config"
$ClaudeDir = Join-Path $UserHome ".claude"
$CodexDir = Join-Path $UserHome ".codex"

$PythonCmd = $null
$PythonArgsPrefix = @()
foreach ($candidate in @("python", "python3", "py")) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        if ($candidate -eq "py") { $PythonCmd = "py"; $PythonArgsPrefix = @("-3") }
        else { $PythonCmd = $candidate; $PythonArgsPrefix = @() }
        break
    }
}

Write-Host "Uninstalling estack links and hooks pointing to: $StackDir"

function Remove-EstackLink {
    param([string]$Dest, [string]$Label)
    if (-not (Test-Path -LiteralPath $Dest)) { return }
    $item = Get-Item -LiteralPath $Dest -Force
    if ($item.LinkType -and $item.Target) {
        $target = if ($item.Target -is [array]) { $item.Target[0] } else { [string]$item.Target }
        if ($target.StartsWith($StackDir, [System.StringComparison]::OrdinalIgnoreCase)) {
            Remove-Item -LiteralPath $Dest -Force
            Write-Host "  [$Label] Removed link $Dest"
        }
    }
}

function Prune-EstackSkills {
    param([string]$Label, [string]$DestSkillsDir)
    if (-not (Test-Path $DestSkillsDir)) { return }
    $count = 0
    Get-ChildItem -LiteralPath $DestSkillsDir -Force | ForEach-Object {
        if ($_.LinkType -and $_.Target) {
            $target = if ($_.Target -is [array]) { $_.Target[0] } else { [string]$_.Target }
            if ($target.StartsWith($StackDir, [System.StringComparison]::OrdinalIgnoreCase)) {
                Remove-Item -LiteralPath $_.FullName -Force
                $count++
            }
        }
    }
    Write-Host "  [$Label] Removed $count estack skill links from $DestSkillsDir"
}

Remove-EstackLink -Dest (Join-Path $AgentsSharedDir "pstack-models.md") -Label "Shared"
Remove-EstackLink -Dest (Join-Path $GeminiConfigDir "AGENTS.md") -Label "Antigravity"
Remove-EstackLink -Dest (Join-Path $GeminiConfigDir "plugins\pstack") -Label "Antigravity"

Remove-EstackLink -Dest (Join-Path $ClaudeDir "rules\pstack-models.md") -Label "Claude Code"
Prune-EstackSkills -Label "Claude Code" -DestSkillsDir (Join-Path $ClaudeDir "skills")
if (Test-Path (Join-Path $ClaudeDir "agents")) {
    Get-ChildItem -LiteralPath (Join-Path $ClaudeDir "agents") -Filter "*.md" -Force | ForEach-Object {
        Remove-EstackLink -Dest $_.FullName -Label "Claude Code"
    }
}

Remove-EstackLink -Dest (Join-Path $CodexDir "AGENTS.md") -Label "Codex"
Prune-EstackSkills -Label "Codex" -DestSkillsDir (Join-Path $CodexDir "skills")

if ($PythonCmd) {
    $CleanPy = @'
import json, sys
from pathlib import Path

stack_dir, gemini_dir, claude_dir, codex_dir = [Path(p) for p in sys.argv[1:5]]
guard_marker = "safety-guard.py"

skills_json = gemini_dir / "skills.json"
if skills_json.is_file():
    data = json.loads(skills_json.read_text(encoding="utf-8"))
    entries = data.get("entries") or []
    filtered = [
        e for e in entries
        if not (isinstance(e, dict) and str(e.get("path", "")).replace("\\", "/") in ("~/.agent-stack/skills", str(stack_dir / "skills").replace("\\", "/")))
    ]
    if len(filtered) != len(entries):
        data["entries"] = filtered
        skills_json.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"  [Antigravity] Removed estack entry from {skills_json}")

gemini_hooks = gemini_dir / "hooks.json"
if gemini_hooks.is_file():
    data = json.loads(gemini_hooks.read_text(encoding="utf-8"))
    removed_any = False
    for key in ("agent-stack-safety-guard", "agent-stack-verify-fast"):
        if key in data:
            del data[key]
            removed_any = True
    if removed_any:
        gemini_hooks.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"  [Antigravity] Removed estack hooks from {gemini_hooks}")

hook_markers = ("safety-guard.py", "verify-fast.py")
for label, cfg_path in (("Claude Code", claude_dir / "settings.json"), ("Codex", codex_dir / "hooks.json")):
    if not cfg_path.is_file():
        continue
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    hooks_obj = data.get("hooks") or {}
    changed = False
    for ev_name in ("PreToolUse", "PostToolUse"):
        arr = hooks_obj.get(ev_name)
        if isinstance(arr, list):
            filtered = [
                entry for entry in arr
                if not (
                    isinstance(entry, dict)
                    and any(isinstance(h, dict) and any(m in str(h.get("command", "")) for m in hook_markers) for h in (entry.get("hooks") or []))
                )
            ]
            if len(filtered) != len(arr):
                hooks_obj[ev_name] = filtered
                changed = True
    if changed:
        cfg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"  [{label}] Removed estack hooks from {cfg_path}")

for label, md_path in (("Antigravity", gemini_dir / "AGENTS.md"), ("Claude Code", claude_dir / "CLAUDE.md")):
    if md_path.is_file() and not md_path.is_symlink():
        lines = md_path.read_text(encoding="utf-8").splitlines()
        kept = [l for l in lines if "RULES.md" not in l or ".agent-stack" not in l]
        if len(kept) != len(lines):
            content = "\n".join(kept).strip()
            if content:
                md_path.write_text(content + "\n", encoding="utf-8")
                print(f"  [{label}] Removed estack import from {md_path}")
            else:
                md_path.unlink()
                print(f"  [{label}] Removed empty {md_path}")
'@
    & $PythonCmd @($PythonArgsPrefix + @("-c", $CleanPy, $StackDir, $GeminiConfigDir, $ClaudeDir, $CodexDir))
}

Write-Host ""
Write-Host "Done! All estack links and hooks were removed cleanly."
Write-Host "Your repository folder ($StackDir) was kept intact. Delete it manually if you want full removal."
