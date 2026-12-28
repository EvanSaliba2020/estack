#Requires -Version 5.1
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$UserHome = if ($env:USERPROFILE) { $env:USERPROFILE } elseif ($env:HOME) { $env:HOME } else { $HOME }
$StackDir = if ($env:AGENT_STACK_DIR) { $env:AGENT_STACK_DIR } else { Join-Path $UserHome ".agent-stack" }
$AgentsSharedDir = Join-Path $UserHome ".agents"
$GeminiConfigDir = Join-Path $UserHome ".gemini\config"
$ClaudeDir = Join-Path $UserHome ".claude"
$CodexDir = Join-Path $UserHome ".codex"
$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"

# Detect Python executable (python, python3, or py)
$PythonCmd = $null
$PythonArgsPrefix = @()
foreach ($candidate in @("python", "python3", "py")) {
    $found = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($found) {
        if ($candidate -eq "py") {
            $PythonCmd = "py"
            $PythonArgsPrefix = @("-3")
        } else {
            $PythonCmd = $candidate
            $PythonArgsPrefix = @()
        }
        break
    }
}
if (-not $PythonCmd) {
    Write-Error "Python 3 is required. Install Python 3 from https://www.python.org/downloads/ (or via winget install Python.Python.3.12) and re-run."
    exit 1
}

function Invoke-Py {
    param([string[]]$PyArgs)
    & $PythonCmd @($PythonArgsPrefix + $PyArgs)
    if ($LASTEXITCODE -ne 0) {
        throw "Python exited with code $LASTEXITCODE"
    }
}

$HookPythonPrefix = if ($PythonArgsPrefix.Count -gt 0) { "$PythonCmd $($PythonArgsPrefix -join ' ')" } else { $PythonCmd }

Write-Host "Installing global agent stack (verbatim pstack + T3 multi-model overlay) into: $StackDir"

# 1. Sync files into ~/.agent-stack (skip copy if running in-place)
New-Item -ItemType Directory -Force -Path (Join-Path $StackDir "skills"), (Join-Path $StackDir "hooks"), (Join-Path $StackDir "scripts"), (Join-Path $StackDir "assets") | Out-Null

$NormScriptDir = (Resolve-Path $ScriptDir).Path.TrimEnd('\', '/')
$NormStackDir = (Resolve-Path $StackDir).Path.TrimEnd('\', '/')

if ($NormScriptDir -ne $NormStackDir) {
    foreach ($f in @(".gitignore", "LICENSE", "EVOLUTION.md", "models.json", "RULES.md", "t3-pstack-adapter.md", "README.md", "install.sh", "update-pstack.sh", "uninstall.sh", "install.ps1", "update-pstack.ps1", "uninstall.ps1")) {
        $src = Join-Path $ScriptDir $f
        if (Test-Path $src) { Copy-Item -Force $src (Join-Path $StackDir $f) }
    }
    Copy-Item -Force (Join-Path $ScriptDir "hooks\safety-guard.py") (Join-Path $StackDir "hooks\safety-guard.py")
    Copy-Item -Force (Join-Path $ScriptDir "hooks\verify-fast.py") (Join-Path $StackDir "hooks\verify-fast.py")
    Copy-Item -Force (Join-Path $ScriptDir "scripts\sync-models.py") (Join-Path $StackDir "scripts\sync-models.py")
    Copy-Item -Force (Join-Path $ScriptDir "scripts\doctor.py") (Join-Path $StackDir "scripts\doctor.py")
    Copy-Item -Force (Join-Path $ScriptDir "scripts\render-status.py") (Join-Path $StackDir "scripts\render-status.py")
    Copy-Item -Force (Join-Path $ScriptDir "scripts\telemetry.py") (Join-Path $StackDir "scripts\telemetry.py")
    Copy-Item -Force (Join-Path $ScriptDir "scripts\setup-verify-hook.py") (Join-Path $StackDir "scripts\setup-verify-hook.py")
    Copy-Item -Force (Join-Path $ScriptDir "scripts\radar-digest.py") (Join-Path $StackDir "scripts\radar-digest.py")
    if (Test-Path (Join-Path $ScriptDir "assets")) {
        Copy-Item -Recurse -Force (Join-Path $ScriptDir "assets\*") (Join-Path $StackDir "assets\")
    }

    $DestSkills = Join-Path $StackDir "skills"
    Remove-Item -Recurse -Force $DestSkills -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force -Path $DestSkills | Out-Null
    Get-ChildItem -Directory (Join-Path $ScriptDir "skills") | ForEach-Object {
        Copy-Item -Recurse -Force $_.FullName (Join-Path $DestSkills $_.Name)
    }

    $SrcUpstream = Join-Path $ScriptDir "upstream-pstack"
    $DestUpstream = Join-Path $StackDir "upstream-pstack"
    if ((Test-Path $SrcUpstream) -and -not (Test-Path $DestUpstream)) {
        Copy-Item -Recurse -Force $SrcUpstream $DestUpstream
    }
}

# Generate pstack-models.md and ACTIVE-ROLES.md from models.json
Invoke-Py @((Join-Path $StackDir "scripts\sync-models.py"), $StackDir)

$UpstreamSkills = Join-Path $StackDir "upstream-pstack\skills"
if (-not (Test-Path $UpstreamSkills)) {
    Write-Error "Missing $UpstreamSkills. Run $StackDir\update-pstack.ps1 first to clone upstream pstack."
    exit 1
}

function Set-SafeLink {
    param(
        [string]$Source,
        [string]$Dest,
        [string]$Label,
        [switch]$IsDirectory
    )
    $parent = Split-Path -Parent $Dest
    New-Item -ItemType Directory -Force -Path $parent | Out-Null

    if (Test-Path -LiteralPath $Dest) {
        $item = Get-Item -LiteralPath $Dest -Force
        if ($item.LinkType) {
            Remove-Item -LiteralPath $Dest -Force
        } else {
            Move-Item -LiteralPath $Dest -Destination "${Dest}.bak.${Timestamp}"
            Write-Host "  [$Label] Backed up existing $Dest"
        }
    }

    if ($IsDirectory) {
        # Directory Junctions work on Windows without Admin or Developer Mode
        try {
            New-Item -ItemType Junction -Path $Dest -Target $Source | Out-Null
            return
        } catch {
            Copy-Item -Recurse -Force $Source $Dest
            return
        }
    }

    try {
        New-Item -ItemType SymbolicLink -Path $Dest -Target $Source -ErrorAction Stop | Out-Null
    } catch {
        # Fallback if Developer Mode / symlink privilege is disabled
        Copy-Item -Force $Source $Dest
    }
}

function Prune-StaleSkillLinks {
    param([string]$Label, [string]$DestSkillsDir)
    if (-not (Test-Path $DestSkillsDir)) { return }
    Get-ChildItem -LiteralPath $DestSkillsDir -Force | ForEach-Object {
        if ($_.LinkType -and $_.Target) {
            $targetPath = if ($_.Target -is [array]) { $_.Target[0] } else { [string]$_.Target }
            if (($targetPath.StartsWith((Join-Path $StackDir "skills")) -or $targetPath.StartsWith($UpstreamSkills)) -and -not (Test-Path $targetPath)) {
                Remove-Item -LiteralPath $_.FullName -Force
                Write-Host "  [$Label] Removed stale skill link $($_.Name)"
            }
        }
    }
}

function Link-SkillTree {
    param([string]$Label, [string]$SrcRoot, [string]$DestSkillsDir)
    New-Item -ItemType Directory -Force -Path $DestSkillsDir | Out-Null
    $count = 0
    Get-ChildItem -Directory $SrcRoot | ForEach-Object {
        if (Test-Path (Join-Path $_.FullName "SKILL.md")) {
            Set-SafeLink -Source $_.FullName -Dest (Join-Path $DestSkillsDir $_.Name) -Label $Label -IsDirectory
            $count++
        }
    }
    Write-Host "  [$Label] Linked $count skills from $SrcRoot"
}

$GuardScript = Join-Path $StackDir "hooks\safety-guard.py"
$GuardCmd = "$HookPythonPrefix `"$GuardScript`""
$VerifyScript = Join-Path $StackDir "hooks\verify-fast.py"
$VerifyCmd = "$HookPythonPrefix `"$VerifyScript`""

# 2. Shared pstack-models.md (~/.agents/pstack-models.md)
Set-SafeLink -Source (Join-Path $StackDir "pstack-models.md") -Dest (Join-Path $AgentsSharedDir "pstack-models.md") -Label "Shared"
Write-Host "  [Shared] Wired $(Join-Path $AgentsSharedDir 'pstack-models.md')"

# 3. Wire Antigravity (~/.gemini/config)
New-Item -ItemType Directory -Force -Path (Join-Path $GeminiConfigDir "plugins") | Out-Null

$GeminiRules = Join-Path $GeminiConfigDir "AGENTS.md"
$RulesPath = Join-Path $StackDir "RULES.md"
if (-not (Test-Path -LiteralPath $GeminiRules)) {
    Set-SafeLink -Source $RulesPath -Dest $GeminiRules -Label "Antigravity"
    Write-Host "  [Antigravity] Wired $GeminiRules -> $RulesPath"
} else {
    $existing = Get-Content -Raw -Path $GeminiRules -ErrorAction SilentlyContinue
    if ($existing -and $existing.Contains($RulesPath)) {
        Write-Host "  [Antigravity] $GeminiRules already references $RulesPath."
    } elseif ((Get-Item -LiteralPath $GeminiRules -Force).LinkType) {
        Set-SafeLink -Source $RulesPath -Dest $GeminiRules -Label "Antigravity"
        Write-Host "  [Antigravity] Updated link $GeminiRules -> $RulesPath"
    } else {
        Copy-Item -Force $GeminiRules "${GeminiRules}.bak.${Timestamp}"
        Add-Content -Path $GeminiRules -Value "`n@[agent-stack-rules]($($RulesPath -replace '\\', '/'))`n"
        Write-Host "  [Antigravity] Backed up and appended include to $GeminiRules"
    }
}

Set-SafeLink -Source (Join-Path $StackDir "upstream-pstack") -Dest (Join-Path $GeminiConfigDir "plugins\pstack") -Label "Antigravity" -IsDirectory
Write-Host "  [Antigravity] Linked pstack plugin at $(Join-Path $GeminiConfigDir 'plugins\pstack')"

# Update skills.json, hooks.json, Claude settings.json, and Codex hooks.json via Python
$MergePy = @'
import json, os, shutil, sys

mode, cfg_path, val, ts = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
data = {}
existed = os.path.exists(cfg_path)
if existed:
    with open(cfg_path, "r", encoding="utf-8") as f:
        data = json.load(f)

changed = False
if mode == "gemini-skills":
    entries = data.setdefault("entries", [])
    norm = val.replace("\\", "/")
    rel_home = "~/.agent-stack/skills"
    existing = {e.get("path") for e in entries if isinstance(e, dict)}
    if val not in existing and norm not in existing and rel_home not in existing:
        entries.append({"path": rel_home})
        changed = True
elif mode == "gemini-hooks":
    desired = {
        "PreToolUse": [
            {
                "matcher": "run_command",
                "hooks": [{"type": "command", "command": val, "timeout": 5}],
            }
        ]
    }
    if data.get("agent-stack-safety-guard") != desired:
        data["agent-stack-safety-guard"] = desired
        changed = True
elif mode == "gemini-verify-hooks":
    desired = {
        "PostToolUse": [
            {
                "matcher": "edit_file|write_file",
                "hooks": [{"type": "command", "command": val, "timeout": 20}],
            }
        ]
    }
    if data.get("agent-stack-verify-fast") != desired:
        data["agent-stack-verify-fast"] = desired
        changed = True
elif mode in ("claude-hooks", "codex-hooks", "claude-verify-hooks", "codex-verify-hooks"):
    event_name = "PostToolUse" if "verify" in mode else "PreToolUse"
    if mode == "claude-hooks":
        matcher = "Bash"
    elif mode == "claude-verify-hooks":
        matcher = "Edit|Write|MultiEdit"
    elif mode == "codex-hooks":
        matcher = "^(?:Bash|shell|exec_command)$"
    else:
        matcher = "^(?:apply_patch|edit_file|write_file)$"
    hooks = data.setdefault("hooks", {})
    arr = hooks.setdefault(event_name, [])
    already = any(
        isinstance(e, dict)
        and any(isinstance(h, dict) and h.get("command") == val for h in (e.get("hooks") or []))
        for e in arr
    )
    if not already:
        entry = {"matcher": matcher, "hooks": [{"type": "command", "command": val}]}
        if mode.startswith("codex"):
            entry["hooks"][0]["timeout"] = 20 if "verify" in mode else 5
        arr.append(entry)
        changed = True

if changed:
    if existed:
        shutil.copy2(cfg_path, f"{cfg_path}.bak.{ts}")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"UPDATED:{cfg_path}")
else:
    print(f"OK:{cfg_path}")
'@

Invoke-Py @("-c", $MergePy, "gemini-skills", (Join-Path $GeminiConfigDir "skills.json"), (Join-Path $StackDir "skills"), $Timestamp) | Out-Null
Write-Host "  [Antigravity] Wired skills.json"
Invoke-Py @("-c", $MergePy, "gemini-hooks", (Join-Path $GeminiConfigDir "hooks.json"), $GuardCmd, $Timestamp) | Out-Null
Invoke-Py @("-c", $MergePy, "gemini-verify-hooks", (Join-Path $GeminiConfigDir "hooks.json"), $VerifyCmd, $Timestamp) | Out-Null
Write-Host "  [Antigravity] Wired safety-guard and verify-fast hooks in hooks.json"

# 4. Wire Claude Code (~/.claude)
New-Item -ItemType Directory -Force -Path (Join-Path $ClaudeDir "rules"), (Join-Path $ClaudeDir "agents") | Out-Null

$ClaudeRules = Join-Path $ClaudeDir "CLAUDE.md"
$ClaudeImport = "@$($RulesPath -replace '\\', '/')"
if (-not (Test-Path -LiteralPath $ClaudeRules)) {
    Set-Content -Path $ClaudeRules -Value $ClaudeImport -Encoding UTF8
    Write-Host "  [Claude Code] Created $ClaudeRules importing $RulesPath"
} else {
    $existing = Get-Content -Raw -Path $ClaudeRules -ErrorAction SilentlyContinue
    if ($existing -and ($existing.Contains(".agent-stack/RULES.md") -or $existing.Contains(".agent-stack\RULES.md"))) {
        Write-Host "  [Claude Code] $ClaudeRules already references RULES.md."
    } else {
        Copy-Item -Force $ClaudeRules "${ClaudeRules}.bak.${Timestamp}"
        Add-Content -Path $ClaudeRules -Value "`n$ClaudeImport"
        Write-Host "  [Claude Code] Backed up and appended import to $ClaudeRules"
    }
}

Set-SafeLink -Source (Join-Path $StackDir "pstack-models.md") -Dest (Join-Path $ClaudeDir "rules\pstack-models.md") -Label "Claude Code"
Prune-StaleSkillLinks -Label "Claude Code" -DestSkillsDir (Join-Path $ClaudeDir "skills")
Link-SkillTree -Label "Claude Code" -SrcRoot $UpstreamSkills -DestSkillsDir (Join-Path $ClaudeDir "skills")
Link-SkillTree -Label "Claude Code" -SrcRoot (Join-Path $StackDir "skills") -DestSkillsDir (Join-Path $ClaudeDir "skills")

Get-ChildItem -File (Join-Path $StackDir "upstream-pstack\agents\*.md") | ForEach-Object {
    Set-SafeLink -Source $_.FullName -Dest (Join-Path $ClaudeDir "agents\$($_.Name)") -Label "Claude Code"
}
Write-Host "  [Claude Code] Linked pstack subagent definitions into $(Join-Path $ClaudeDir 'agents')"

Invoke-Py @("-c", $MergePy, "claude-hooks", (Join-Path $ClaudeDir "settings.json"), $GuardCmd, $Timestamp) | Out-Null
Invoke-Py @("-c", $MergePy, "claude-verify-hooks", (Join-Path $ClaudeDir "settings.json"), $VerifyCmd, $Timestamp) | Out-Null
Write-Host "  [Claude Code] Wired safety-guard and verify-fast hooks in settings.json"

# 5. Wire Codex (~/.codex)
New-Item -ItemType Directory -Force -Path $CodexDir | Out-Null

$CodexRules = Join-Path $CodexDir "AGENTS.md"
if (-not (Test-Path -LiteralPath $CodexRules)) {
    Set-SafeLink -Source $RulesPath -Dest $CodexRules -Label "Codex"
    Write-Host "  [Codex] Wired $CodexRules -> $RulesPath"
} else {
    $existing = Get-Content -Raw -Path $CodexRules -ErrorAction SilentlyContinue
    if ($existing -and ($existing.Contains(".agent-stack/RULES.md") -or $existing.Contains(".agent-stack\RULES.md"))) {
        Write-Host "  [Codex] $CodexRules already references RULES.md."
    } elseif ((Get-Item -LiteralPath $CodexRules -Force).LinkType) {
        Set-SafeLink -Source $RulesPath -Dest $CodexRules -Label "Codex"
        Write-Host "  [Codex] Updated link $CodexRules -> $RulesPath"
    } else {
        Copy-Item -Force $CodexRules "${CodexRules}.bak.${Timestamp}"
        Add-Content -Path $CodexRules -Value "`n<!-- Global estack rules from $RulesPath -->`n$(Get-Content -Raw $RulesPath)"
        Write-Host "  [Codex] Backed up and appended rules to $CodexRules"
    }
}

Prune-StaleSkillLinks -Label "Codex" -DestSkillsDir (Join-Path $CodexDir "skills")
Link-SkillTree -Label "Codex" -SrcRoot $UpstreamSkills -DestSkillsDir (Join-Path $CodexDir "skills")
Link-SkillTree -Label "Codex" -SrcRoot (Join-Path $StackDir "skills") -DestSkillsDir (Join-Path $CodexDir "skills")

Invoke-Py @("-c", $MergePy, "codex-hooks", (Join-Path $CodexDir "hooks.json"), $GuardCmd, $Timestamp) | Out-Null
Invoke-Py @("-c", $MergePy, "codex-verify-hooks", (Join-Path $CodexDir "hooks.json"), $VerifyCmd, $Timestamp) | Out-Null
Write-Host "  [Codex] Wired safety-guard and verify-fast hooks in hooks.json"

Write-Host ""
Write-Host "Done! Global agent stack installed at $StackDir"
Write-Host "  - Model roster SSOT: $StackDir\models.json -> ACTIVE-ROLES.md + pstack-models.md"
Write-Host "  - Verbatim pstack: $StackDir\upstream-pstack"
Write-Host "  - Wired for: Antigravity, Claude Code, and Codex"
Write-Host "  - Update upstream pstack later: $StackDir\update-pstack.ps1"
