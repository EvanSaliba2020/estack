#!/usr/bin/env python3
"""Generate an interactive, animated estack live status HTML dashboard for T3 Code."""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path


def get_telemetry_summary(stack_dir: Path) -> dict:
    tel_script = stack_dir / "scripts" / "telemetry.py"
    ledger = stack_dir / "telemetry.jsonl"
    empty = {
        "totalEvents": 0,
        "counts": {"failover": 0, "review_catch": 0, "unstick": 0, "arena_win": 0, "task_complete": 0},
        "severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
        "models": [],
        "signals": [],
        "recent": [],
    }
    if not tel_script.is_file():
        return empty
    try:
        spec = importlib.util.spec_from_file_location("estack_telemetry", str(tel_script))
        if spec is None or spec.loader is None:
            return empty
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        events = mod.load_events(ledger, days=30)
        return mod.summarize_events(events)
    except Exception:
        return empty


def run_git(workspace: Path, *args: str) -> str:
    try:
        p = subprocess.run(
            ["git", "-C", str(workspace), *args],
            capture_output=True,
            text=True,
            timeout=3,
        )
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def parse_handoff(workspace: Path) -> dict:
    path = workspace / ".agents" / "handoff.md"
    if not path.is_file():
        return {"exists": False, "path": str(path), "sections": [], "raw": ""}
    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    sections = []
    cur_title = "Summary"
    cur_lines: list[str] = []
    for line in raw.splitlines():
        if line.startswith("## "):
            if cur_lines:
                sections.append({"title": cur_title, "body": "\n".join(cur_lines).strip()})
            cur_title = line[3:].strip()
            cur_lines = []
        elif not line.startswith("# "):
            cur_lines.append(line)
    if cur_lines:
        sections.append({"title": cur_title, "body": "\n".join(cur_lines).strip()})
    return {"exists": True, "path": str(path), "sections": sections, "raw": raw}


def parse_evolution(stack_dir: Path) -> list[dict]:
    evo_path = stack_dir / "EVOLUTION.md"
    if not evo_path.is_file():
        return []
    entries = []
    cur: dict | None = None
    bucket = "adopted"
    for line in evo_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("## "):
            if cur:
                entries.append(cur)
            cur = {"heading": line[3:].strip(), "adopted": [], "passed": []}
            bucket = "adopted"
        elif cur is not None:
            low = line.strip().lower()
            if low.startswith("### adopted"):
                bucket = "adopted"
            elif low.startswith("### passed"):
                bucket = "passed"
            elif line.startswith("- "):
                item = re.sub(r"\*\*(.+?)\*\*", r"\1", line[2:].strip())
                cur[bucket].append(item)
    if cur:
        entries.append(cur)
    return entries[:6]


def get_doctor_summary(stack_dir: Path) -> dict:
    home = Path.home()
    checks = [
        (stack_dir / "models.json").is_file(),
        (stack_dir / "ACTIVE-ROLES.md").is_file(),
        (stack_dir / "pstack-models.md").is_file(),
        (stack_dir / "upstream-pstack" / "skills").is_dir(),
        (home / ".gemini" / "config" / "hooks.json").is_file(),
        (home / ".claude" / "settings.json").is_file(),
        (home / ".codex" / "hooks.json").is_file(),
    ]
    passed = sum(1 for c in checks if c)
    overlay_count = len(list((stack_dir / "skills").glob("*/SKILL.md")))
    pstack_count = len(list((stack_dir / "upstream-pstack" / "skills").glob("*/SKILL.md")))
    return {
        "passed": passed,
        "total": len(checks),
        "overlaySkills": overlay_count,
        "pstackSkills": pstack_count,
    }


def build_html(
    cfg: dict,
    providers: list[dict],
    handoff: dict,
    git_info: dict,
    evolution: list[dict],
    doctor: dict,
    telemetry: dict,
) -> str:
    payload = {
        "lastEvaluated": cfg.get("lastEvaluated", "unknown"),
        "roles": cfg.get("roles", {}),
        "providers": providers,
        "handoff": handoff,
        "git": git_info,
        "evolution": evolution,
        "doctor": doctor,
        "telemetry": telemetry,
    }
    data_json = json.dumps(payload).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif);
    color: var(--foreground);
    line-height: 1.45;
    -webkit-font-smoothing: antialiased;
  }}

  /* Hero topology card with subtle animated sheen */
  .hero {{
    position: relative;
    overflow: hidden;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 10px);
    padding: 14px 16px 12px;
    margin-bottom: 12px;
  }}
  .hero::before {{
    content: "";
    position: absolute;
    inset: -1px;
    background: linear-gradient(110deg, transparent 25%, rgba(99, 102, 241, 0.10) 48%, rgba(52, 211, 153, 0.12) 52%, transparent 75%);
    background-size: 240% 100%;
    animation: sheen 7s ease-in-out infinite;
    pointer-events: none;
  }}
  @keyframes sheen {{
    0%, 100% {{ background-position: 120% 0; }}
    50% {{ background-position: -40% 0; }}
  }}

  .hero-top {{
    position: relative;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 8px;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .brand-title {{
    font-size: 15px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }}
  .brand-meta {{
    font-size: 11px;
    font-family: var(--font-mono, monospace);
    color: var(--muted-foreground, var(--muted));
  }}
  .prov-strip {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }}
  .prov-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    font-family: var(--font-mono, monospace);
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--secondary, rgba(255,255,255,0.03));
  }}
  .pulse-dot {{
    position: relative;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
  }}
  .pulse-dot.live {{ background: var(--success, #34d399); }}
  .pulse-dot.live::after {{
    content: "";
    position: absolute;
    inset: -3px;
    border-radius: 50%;
    border: 1.5px solid var(--success, #34d399);
    animation: radarPulse 2.2s cubic-bezier(0.22, 1, 0.36, 1) infinite;
  }}
  .pulse-dot.off {{ background: var(--warning, #f59e0b); opacity: 0.75; }}
  @keyframes radarPulse {{
    0% {{ transform: scale(0.8); opacity: 0.9; }}
    100% {{ transform: scale(2.3); opacity: 0; }}
  }}

  /* Topology SVG */
  .topo-wrap {{
    position: relative;
    width: 100%;
    height: 156px;
  }}
  .topo-svg {{
    width: 100%;
    height: 156px;
    display: block;
    overflow: visible;
  }}
  .flow-line {{
    fill: none;
    stroke-width: 1.8;
    stroke-opacity: 0.38;
    transition: stroke-opacity 0.25s ease, stroke-width 0.25s ease;
  }}
  .flow-line.active {{
    stroke-opacity: 0.95;
    stroke-width: 2.5;
  }}
  .flow-dash {{
    fill: none;
    stroke-width: 2.2;
    stroke-dasharray: 6 14;
    stroke-linecap: round;
    animation: dashFlow 1.8s linear infinite;
  }}
  @keyframes dashFlow {{
    from {{ stroke-dashoffset: 40; }}
    to {{ stroke-dashoffset: 0; }}
  }}
  .node-g {{
    cursor: pointer;
    transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
  }}
  .node-rect {{
    transition: stroke-opacity 0.2s ease, filter 0.2s ease;
  }}
  .node-g:hover .node-rect, .node-g.selected .node-rect {{
    filter: drop-shadow(0 0 8px rgba(99, 102, 241, 0.45));
    stroke-opacity: 1;
  }}
  .node-inspect {{
    position: relative;
    margin-top: 6px;
    padding: 7px 11px;
    border-radius: 7px;
    background: var(--code-background, rgba(0,0,0,0.22));
    border: 1px solid var(--border);
    font-size: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
  }}

  /* Animated sliding tabs */
  .tabs-bar {{
    position: relative;
    display: flex;
    gap: 4px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 4px;
    margin-bottom: 12px;
    overflow-x: auto;
  }}
  .tab-btn {{
    position: relative;
    z-index: 1;
    flex: 1 0 auto;
    appearance: none;
    border: none;
    background: transparent;
    color: var(--muted-foreground, var(--muted));
    font-family: var(--font-sans, sans-serif);
    font-size: 12px;
    font-weight: 600;
    padding: 7px 12px;
    border-radius: 6px;
    cursor: pointer;
    transition: color 0.2s ease;
    white-space: nowrap;
  }}
  .tab-btn:hover {{ color: var(--foreground); }}
  .tab-btn.active {{ color: var(--foreground); }}
  .tab-pill {{
    position: absolute;
    top: 4px;
    bottom: 4px;
    left: 4px;
    border-radius: 6px;
    background: var(--accent-surface, rgba(99, 102, 241, 0.2));
    border: 1px solid var(--accent, #6366f1);
    transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1), width 0.28s cubic-bezier(0.16, 1, 0.3, 1);
    pointer-events: none;
  }}

  /* Panels with staggered entrance */
  .panel {{
    display: none;
    animation: panelIn 0.28s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }}
  .panel.active {{ display: block; }}
  @keyframes panelIn {{
    from {{ opacity: 0; transform: translateY(6px); }}
    to {{ opacity: 1; transform: translateY(0); }}
  }}

  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 14px 16px;
    margin-bottom: 10px;
  }}
  .card-h {{
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted-foreground, var(--muted));
    margin-bottom: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }}

  /* Tables & code pills */
  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ text-align: left; padding: 8px 8px; border-bottom: 1px solid var(--border); }}
  tr:last-child td {{ border-bottom: none; }}
  th {{ font-size: 11px; color: var(--muted-foreground, var(--muted)); font-weight: 600; }}
  tbody tr {{
    transition: background 0.16s ease;
  }}
  tbody tr:hover {{
    background: rgba(99, 102, 241, 0.06);
  }}
  code {{
    font-family: var(--font-mono, monospace);
    font-size: 11px;
    background: var(--code-background, rgba(255,255,255,0.06));
    padding: 2px 6px;
    border-radius: 4px;
  }}

  /* Failover simulator */
  .sim-bar {{
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
    padding: 10px 12px;
    border-radius: 8px;
    background: var(--code-background, rgba(0,0,0,0.2));
    border: 1px solid var(--border);
  }}
  .sim-label {{
    font-size: 11.5px;
    font-weight: 600;
    color: var(--muted-foreground, var(--muted));
    margin-right: 4px;
  }}
  .sim-toggle {{
    appearance: none;
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--foreground);
    font-family: var(--font-mono, monospace);
    font-size: 11px;
    font-weight: 600;
    padding: 5px 10px;
    border-radius: 6px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: transform 0.15s ease, border-color 0.2s ease, background 0.2s ease;
  }}
  .sim-toggle:hover {{ transform: translateY(-1px); border-color: var(--accent, #6366f1); }}
  .sim-toggle.capped {{
    border-color: var(--destructive, #ef4444);
    background: var(--destructive-surface, rgba(239, 68, 68, 0.14));
    color: var(--destructive-foreground, #fca5a5);
    text-decoration: line-through;
  }}
  .ladder-row {{
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    padding: 8px 0;
    border-bottom: 1px solid var(--border);
  }}
  .ladder-row:last-child {{ border-bottom: none; }}
  .ladder-role {{
    width: 132px;
    flex-shrink: 0;
    font-family: var(--font-mono, monospace);
    font-size: 11.5px;
    font-weight: 700;
  }}
  .hop {{
    font-family: var(--font-mono, monospace);
    font-size: 11px;
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid var(--border);
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
  }}
  .hop.winner {{
    border-color: var(--success, #34d399);
    background: rgba(52, 211, 153, 0.15);
    color: var(--success, #34d399);
    font-weight: 700;
    box-shadow: 0 0 12px rgba(52, 211, 153, 0.22);
    transform: scale(1.03);
  }}
  .hop.skipped {{
    opacity: 0.42;
    text-decoration: line-through;
    border-style: dashed;
  }}
  .hop-arrow {{
    color: var(--muted-foreground, var(--muted));
    font-size: 11px;
  }}

  /* Handoff & Evolution */
  .kpi-row {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 10px;
  }}
  @media (max-width: 540px) {{ .kpi-row {{ grid-template-columns: 1fr; }} }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 10px 12px;
    transition: transform 0.2s ease, border-color 0.2s ease;
  }}
  .kpi:hover {{ transform: translateY(-2px); border-color: var(--accent, #6366f1); }}
  .kpi-k {{ font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted-foreground, var(--muted)); }}
  .kpi-v {{ font-size: 15px; font-weight: 700; font-family: var(--font-mono, monospace); margin-top: 2px; }}

  .copy-btn {{
    appearance: none;
    border: 1px solid var(--border);
    background: var(--secondary, rgba(255,255,255,0.04));
    color: var(--foreground);
    font-family: var(--font-mono, monospace);
    font-size: 11px;
    font-weight: 600;
    padding: 4px 9px;
    border-radius: 6px;
    cursor: pointer;
    transition: border-color 0.18s ease, background 0.18s ease;
  }}
  .copy-btn:hover {{ border-color: var(--accent, #6366f1); }}
  .copy-btn.copied {{ border-color: var(--success, #34d399); color: var(--success, #34d399); }}

  .timeline {{
    position: relative;
    padding-left: 18px;
  }}
  .timeline::before {{
    content: "";
    position: absolute;
    left: 5px;
    top: 6px;
    bottom: 6px;
    width: 2px;
    background: linear-gradient(180deg, var(--accent, #6366f1), var(--success, #34d399));
    border-radius: 2px;
  }}
  .tl-item {{
    position: relative;
    margin-bottom: 12px;
  }}
  .tl-item:last-child {{ margin-bottom: 0; }}
  .tl-dot {{
    position: absolute;
    left: -17px;
    top: 4px;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--accent, #6366f1);
    box-shadow: 0 0 0 3px var(--card);
  }}
  .tl-head {{ font-size: 13px; font-weight: 700; margin-bottom: 4px; }}
  .tl-list {{ list-style: none; font-size: 12px; color: var(--muted-foreground, var(--muted)); }}
  .tl-list li {{ margin: 3px 0; padding-left: 12px; position: relative; }}
  .tl-list li::before {{ content: "+"; position: absolute; left: 0; color: var(--success, #34d399); font-weight: 700; }}
  .tl-list.passed li::before {{ content: "-"; color: var(--warning, #f59e0b); }}

  .score-bar-track {{
    width: 84px;
    height: 6px;
    border-radius: 999px;
    background: var(--secondary, rgba(255,255,255,0.08));
    overflow: hidden;
    display: inline-block;
    vertical-align: middle;
    margin-right: 6px;
  }}
  .score-bar-fill {{
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--accent, #6366f1), var(--success, #34d399));
    transition: width 0.55s cubic-bezier(0.22, 1, 0.36, 1);
  }}
  .ev-badge {{
    display: inline-block;
    padding: 1px 6px;
    border-radius: 4px;
    font-size: 10.5px;
    font-family: var(--font-mono, monospace);
    font-weight: 600;
    margin-right: 6px;
    background: var(--secondary, rgba(255,255,255,0.06));
    border: 1px solid var(--border);
  }}
  .ev-badge.failover {{ color: var(--warning, #f59e0b); border-color: rgba(245,158,11,0.4); }}
  .ev-badge.review_catch {{ color: var(--success, #34d399); border-color: rgba(52,211,153,0.4); }}
  .ev-badge.unstick {{ color: var(--chart-2, #60a5fa); border-color: rgba(96,165,250,0.4); }}
  .ev-badge.arena_win {{ color: var(--chart-1, #818cf8); border-color: rgba(129,140,248,0.4); }}
  .signal-box {{
    margin-bottom: 10px;
    padding: 8px 10px;
    border-radius: 7px;
    border: 1px solid rgba(99, 102, 241, 0.35);
    background: rgba(99, 102, 241, 0.08);
    font-size: 12px;
  }}

  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{ animation: none !important; transition: none !important; }}
  }}
</style>
</head>
<body>
  <div class="hero">
    <div class="hero-top">
      <div class="brand">
        <span class="brand-title">estack control plane</span>
        <span class="brand-meta" id="hero-meta"></span>
      </div>
      <div class="prov-strip" id="prov-strip"></div>
    </div>

    <div class="topo-wrap">
      <svg class="topo-svg" viewBox="0 0 696 156" role="img" aria-label="Interactive estack control plane and worker plane topology">
        <!-- Static base paths -->
        <path id="path-backend"  class="flow-line active" d="M 348 48 C 348 80, 92 72, 92 104"  stroke="var(--chart-1, #818cf8)" />
        <path id="path-wingman"  class="flow-line active" d="M 348 48 C 348 80, 262 74, 262 104" stroke="var(--chart-2, #60a5fa)" />
        <path id="path-ui"       class="flow-line active" d="M 348 48 C 348 80, 434 74, 434 104" stroke="var(--chart-3, #34d399)" />
        <path id="path-review"   class="flow-line active" d="M 348 48 C 348 80, 604 72, 604 104" stroke="var(--chart-4, #fbbf24)" />

        <!-- Animated streaming dashes -->
        <path class="flow-dash" d="M 348 48 C 348 80, 92 72, 92 104"  stroke="var(--chart-1, #818cf8)" />
        <path class="flow-dash" d="M 348 48 C 348 80, 262 74, 262 104" stroke="var(--chart-2, #60a5fa)" style="animation-delay: -0.45s;" />
        <path class="flow-dash" d="M 348 48 C 348 80, 434 74, 434 104" stroke="var(--chart-3, #34d399)" style="animation-delay: -0.9s;" />
        <path class="flow-dash" d="M 348 48 C 348 80, 604 72, 604 104" stroke="var(--chart-4, #fbbf24)" style="animation-delay: -1.35s;" />

        <!-- Orchestrator node -->
        <g class="node-g selected" data-role="orchestrator" tabindex="0">
          <rect class="node-rect" x="236" y="6" width="224" height="42" rx="10" fill="var(--secondary, #161f35)" stroke="var(--success, #34d399)" stroke-width="1.6" stroke-opacity="0.85" />
          <circle cx="254" cy="27" r="4.5" fill="var(--success, #34d399)" />
          <text x="268" y="24" fill="var(--foreground)" font-family="var(--font-mono, monospace)" font-size="11.5" font-weight="700">orchestrator</text>
          <text x="268" y="38" fill="var(--muted-foreground, #94a3b8)" font-family="var(--font-mono, monospace)" font-size="10" id="lbl-orchestrator"></text>
        </g>

        <!-- Worker nodes -->
        <g class="node-g" data-role="backend_systems" tabindex="0">
          <rect class="node-rect" x="12" y="104" width="160" height="44" rx="9" fill="var(--secondary, #161f35)" stroke="var(--chart-1, #818cf8)" stroke-width="1.4" stroke-opacity="0.7" />
          <text x="92" y="122" text-anchor="middle" fill="var(--foreground)" font-family="var(--font-mono, monospace)" font-size="11" font-weight="700">backend_systems</text>
          <text x="92" y="137" text-anchor="middle" fill="var(--muted-foreground, #94a3b8)" font-family="var(--font-mono, monospace)" font-size="10" id="lbl-backend_systems"></text>
        </g>

        <g class="node-g" data-role="systems_wingman" tabindex="0">
          <rect class="node-rect" x="182" y="104" width="160" height="44" rx="9" fill="var(--secondary, #161f35)" stroke="var(--chart-2, #60a5fa)" stroke-width="1.4" stroke-opacity="0.7" />
          <text x="262" y="122" text-anchor="middle" fill="var(--foreground)" font-family="var(--font-mono, monospace)" font-size="11" font-weight="700">systems_wingman</text>
          <text x="262" y="137" text-anchor="middle" fill="var(--muted-foreground, #94a3b8)" font-family="var(--font-mono, monospace)" font-size="10" id="lbl-systems_wingman"></text>
        </g>

        <g class="node-g" data-role="ui_visual" tabindex="0">
          <rect class="node-rect" x="354" y="104" width="160" height="44" rx="9" fill="var(--secondary, #161f35)" stroke="var(--chart-3, #34d399)" stroke-width="1.4" stroke-opacity="0.7" />
          <text x="434" y="122" text-anchor="middle" fill="var(--foreground)" font-family="var(--font-mono, monospace)" font-size="11" font-weight="700">ui_visual</text>
          <text x="434" y="137" text-anchor="middle" fill="var(--muted-foreground, #94a3b8)" font-family="var(--font-mono, monospace)" font-size="10" id="lbl-ui_visual"></text>
        </g>

        <g class="node-g" data-role="review_audit" tabindex="0">
          <rect class="node-rect" x="524" y="104" width="160" height="44" rx="9" fill="var(--secondary, #161f35)" stroke="var(--chart-4, #fbbf24)" stroke-width="1.4" stroke-opacity="0.7" />
          <text x="604" y="122" text-anchor="middle" fill="var(--foreground)" font-family="var(--font-mono, monospace)" font-size="11" font-weight="700">review_audit</text>
          <text x="604" y="137" text-anchor="middle" fill="var(--muted-foreground, #94a3b8)" font-family="var(--font-mono, monospace)" font-size="10" id="lbl-review_audit"></text>
        </g>
      </svg>
    </div>

    <div class="node-inspect" id="node-inspect"></div>
  </div>

  <div class="tabs-bar" id="tabs-bar" role="tablist">
    <div class="tab-pill" id="tab-pill"></div>
    <button class="tab-btn active" data-tab="overview" role="tab" aria-selected="true">Roster &amp; Health</button>
    <button class="tab-btn" data-tab="failover" role="tab" aria-selected="false">Failover Simulator</button>
    <button class="tab-btn" data-tab="scorecard" role="tab" aria-selected="false">Scorecard</button>
    <button class="tab-btn" data-tab="handoff" role="tab" aria-selected="false">Handoff &amp; Git</button>
    <button class="tab-btn" data-tab="evolution" role="tab" aria-selected="false">Evolution Log</button>
  </div>

  <!-- TAB 1: Overview -->
  <div class="panel active" id="panel-overview">
    <div class="kpi-row" id="kpi-row"></div>
    <div class="card">
      <div class="card-h">
        <span>Active 5-Role Roster</span>
        <span id="roster-date"></span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Role</th>
              <th>Primary</th>
              <th>Effort (Default / Hard)</th>
              <th>First Failover</th>
            </tr>
          </thead>
          <tbody id="roster-tbody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- TAB 2: Failover Simulator -->
  <div class="panel" id="panel-failover">
    <div class="card">
      <div class="card-h">
        <span>Interactive Quota Failover Simulator</span>
        <span>Click any provider to simulate a usage cap</span>
      </div>
      <div class="sim-bar" id="sim-bar"></div>
      <div id="ladder-list"></div>
    </div>
  </div>

  <!-- TAB 2.5: Model Scorecard & Telemetry -->
  <div class="panel" id="panel-scorecard">
    <div class="kpi-row" id="score-kpis"></div>
    <div id="score-signals"></div>
    <div class="card">
      <div class="card-h">
        <span>30-Day Model Scorecard</span>
        <span id="score-meta"></span>
      </div>
      <div id="score-table-wrap"></div>
    </div>
    <div class="card">
      <div class="card-h">
        <span>Recent Failover &amp; Review Events</span>
        <button class="copy-btn" data-copy="python3 ~/.agent-stack/scripts/telemetry.py summary" type="button">Copy CLI summary</button>
      </div>
      <div id="score-recent"></div>
    </div>
  </div>

  <!-- TAB 3: Handoff & Git -->
  <div class="panel" id="panel-handoff">
    <div class="card">
      <div class="card-h">
        <span>Workspace &amp; Checkpoint (.agents/handoff.md)</span>
        <button class="copy-btn" id="copy-resume" type="button">Copy resume prompt</button>
      </div>
      <div id="handoff-body"></div>
    </div>
  </div>

  <!-- TAB 4: Evolution Log -->
  <div class="panel" id="panel-evolution">
    <div class="card">
      <div class="card-h">
        <span>EVOLUTION.md Timeline</span>
        <div style="display:flex;gap:6px;">
          <button class="copy-btn" data-copy="Run model-refresh" type="button">Copy model-refresh</button>
          <button class="copy-btn" data-copy="Run stack-radar" type="button">Copy stack-radar</button>
        </div>
      </div>
      <div class="timeline" id="evo-timeline"></div>
    </div>
  </div>

<script>
const DATA = {data_json};
const ROLE_ORDER = ["orchestrator", "backend_systems", "systems_wingman", "ui_visual", "review_audit"];
const simulatedOut = new Set();

function esc(s) {{
  return String(s || "").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}})[c]);
}}

// Header metadata & provider chips
document.getElementById("hero-meta").textContent = `v2 · ${{DATA.doctor.passed}}/${{DATA.doctor.total}} doctor OK · ${{DATA.doctor.pstackSkills + DATA.doctor.overlaySkills}} skills`;
const provStrip = document.getElementById("prov-strip");
DATA.providers.forEach(p => {{
  const el = document.createElement("span");
  el.className = "prov-chip";
  const dotCls = p.live ? "live" : "off";
  el.innerHTML = `<span class="pulse-dot ${{dotCls}}"></span>${{esc(p.name)}}`;
  provStrip.appendChild(el);
}});

// Populate SVG node subtitles
ROLE_ORDER.forEach(r => {{
  const role = DATA.roles[r];
  if (!role) return;
  const lbl = document.getElementById("lbl-" + r);
  if (lbl) lbl.textContent = `${{role.primary.model}} (${{role.primary.defaultEffort}})`;
}});

// Interactive node inspection
function selectNode(roleKey) {{
  document.querySelectorAll(".node-g").forEach(g => g.classList.toggle("selected", g.dataset.role === roleKey));
  const role = DATA.roles[roleKey];
  if (!role) return;
  const p = role.primary;
  const fb = (role.fallbacks && role.fallbacks[0]) ? `${{role.fallbacks[0].provider}}/${{role.fallbacks[0].model}}` : "none";
  const cap = p.contextSoftCapTokens ? ` · <${{Math.round(p.contextSoftCapTokens/1000)}}K ctx` : "";
  document.getElementById("node-inspect").innerHTML = `
    <div><code>${{esc(roleKey)}}</code> <strong>${{esc(p.provider)}}/${{esc(p.model)}}</strong> · effort <code>${{esc(p.defaultEffort)}}</code> / <code>${{esc(p.hardEffort)}}</code>${{cap}}</div>
    <div style="font-size:11px;color:var(--muted-foreground, var(--muted));">next failover: <code>${{esc(fb)}}</code></div>
  `;
}}
document.querySelectorAll(".node-g").forEach(g => {{
  g.addEventListener("click", () => selectNode(g.dataset.role));
  g.addEventListener("mouseenter", () => selectNode(g.dataset.role));
}});
selectNode("orchestrator");

// Tabs with animated sliding pill
const tabBtns = Array.from(document.querySelectorAll(".tab-btn"));
const tabPill = document.getElementById("tab-pill");
function movePill(btn) {{
  tabPill.style.width = btn.offsetWidth + "px";
  tabPill.style.transform = `translateX(${{btn.offsetLeft - 4}}px)`;
}}
tabBtns.forEach(btn => {{
  btn.addEventListener("click", () => {{
    tabBtns.forEach(b => {{ b.classList.remove("active"); b.setAttribute("aria-selected", "false"); }});
    btn.classList.add("active");
    btn.setAttribute("aria-selected", "true");
    movePill(btn);
    document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
    document.getElementById("panel-" + btn.dataset.tab).classList.add("active");
  }});
}});
requestAnimationFrame(() => movePill(tabBtns[0]));
window.addEventListener("resize", () => {{
  const active = document.querySelector(".tab-btn.active");
  if (active) movePill(active);
}});

// TAB 1: KPIs & Roster
const liveCount = DATA.providers.filter(p => p.live).length;
document.getElementById("kpi-row").innerHTML = `
  <div class="kpi"><div class="kpi-k">Live Providers</div><div class="kpi-v">${{liveCount}} / ${{DATA.providers.length}}</div></div>
  <div class="kpi"><div class="kpi-k">Installed Skills</div><div class="kpi-v">${{DATA.doctor.pstackSkills}} pstack + ${{DATA.doctor.overlaySkills}} estack</div></div>
  <div class="kpi"><div class="kpi-k">Safety Guard</div><div class="kpi-v">3 Harnesses</div></div>
`;
document.getElementById("roster-date").textContent = "evaluated " + DATA.lastEvaluated;
const tbody = document.getElementById("roster-tbody");
ROLE_ORDER.forEach(r => {{
  const role = DATA.roles[r];
  if (!role) return;
  const p = role.primary;
  const fb = (role.fallbacks && role.fallbacks[0]) ? `${{role.fallbacks[0].provider}}/${{role.fallbacks[0].model}}` : "-";
  const cap = p.contextSoftCapTokens ? ` (&lt;${{Math.round(p.contextSoftCapTokens/1000)}}K)` : "";
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td><code>${{esc(r)}}</code></td>
    <td><code>${{esc(p.provider)}}/${{esc(p.model)}}</code></td>
    <td><code>${{esc(p.defaultEffort)}}</code> / <code>${{esc(p.hardEffort)}}</code>${{cap}}</td>
    <td><code>${{esc(fb)}}</code></td>
  `;
  tbody.appendChild(tr);
}});

// TAB 2: Interactive Failover Simulator
const simBar = document.getElementById("sim-bar");
const ladderList = document.getElementById("ladder-list");
const provLiveMap = Object.fromEntries(DATA.providers.map(p => [p.id, p.live]));

function renderFailover() {{
  simBar.innerHTML = `<span class="sim-label">Simulate quota cap:</span>`;
  DATA.providers.forEach(p => {{
    const isOut = simulatedOut.has(p.id) || !p.live;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sim-toggle" + (isOut ? " capped" : "");
    btn.innerHTML = `<span class="pulse-dot ${{isOut ? 'off' : 'live'}}"></span>${{esc(p.name)}}`;
    btn.addEventListener("click", () => {{
      if (simulatedOut.has(p.id)) simulatedOut.delete(p.id);
      else simulatedOut.add(p.id);
      renderFailover();
    }});
    simBar.appendChild(btn);
  }});
  if (simulatedOut.size > 0) {{
    const reset = document.createElement("button");
    reset.type = "button";
    reset.className = "copy-btn";
    reset.textContent = "Reset";
    reset.addEventListener("click", () => {{ simulatedOut.clear(); renderFailover(); }});
    simBar.appendChild(reset);
  }}

  ladderList.innerHTML = "";
  ROLE_ORDER.forEach(r => {{
    const role = DATA.roles[r];
    if (!role) return;
    const chain = [role.primary, ...(role.fallbacks || [])];
    let picked = false;
    const row = document.createElement("div");
    row.className = "ladder-row";
    let htmlStr = `<span class="ladder-role">${{esc(r)}}</span>`;
    chain.forEach((c, idx) => {{
      const avail = provLiveMap[c.provider] !== false && !simulatedOut.has(c.provider);
      let cls = "hop";
      if (!avail) cls += " skipped";
      else if (!picked) {{ cls += " winner"; picked = true; }}
      if (idx > 0) htmlStr += `<span class="hop-arrow">→</span>`;
      htmlStr += `<span class="${{cls}}">${{esc(c.provider)}}/${{esc(c.model)}}</span>`;
    }});
    row.innerHTML = htmlStr;
    ladderList.appendChild(row);
  }});
}}
renderFailover();

// TAB 2.5: Model Scorecard & Telemetry
(function renderScorecard() {{
  const tel = DATA.telemetry || {{ totalEvents: 0, counts: {{}}, models: [], signals: [], recent: [] }};
  const c = tel.counts || {{}};
  document.getElementById("score-kpis").innerHTML = `
    <div class="kpi"><div class="kpi-k">Failovers Caught</div><div class="kpi-v">${{c.failover || 0}}</div></div>
    <div class="kpi"><div class="kpi-k">Review Bugs Caught</div><div class="kpi-v">${{c.review_catch || 0}}</div></div>
    <div class="kpi"><div class="kpi-k">Unsticks + Arena Wins</div><div class="kpi-v">${{(c.unstick || 0) + (c.arena_win || 0)}}</div></div>
  `;
  document.getElementById("score-meta").textContent = `${{tel.totalEvents || 0}} events (30d)`;
  const sigEl = document.getElementById("score-signals");
  if (tel.signals && tel.signals.length) {{
    sigEl.innerHTML = `<div class="signal-box"><strong>model-refresh signals:</strong><ul style="margin:4px 0 0 16px;">${{tel.signals.map(s => `<li>${{esc(s)}}</li>`).join("")}}</ul></div>`;
  }} else {{
    sigEl.innerHTML = "";
  }}

  const tblWrap = document.getElementById("score-table-wrap");
  if (tel.models && tel.models.length) {{
    const rows = tel.models.map(m => {{
      const pct = m.passRate !== null && m.passRate !== undefined ? m.passRate : 0;
      const pctTxt = m.passRate !== null && m.passRate !== undefined ? `${{m.passRate}}%` : "-";
      return `<tr>
        <td><code>${{esc(m.model)}}</code></td>
        <td><span class="score-bar-track"><span class="score-bar-fill" style="width:${{pct}}%;"></span></span><code>${{pctTxt}}</code> (${{m.tasks}})</td>
        <td><code>${{m.failoversOut}}</code> out / <code>${{m.failoversIn}}</code> in</td>
        <td><code>${{m.bugsCaught}}</code> caught / <code>${{m.unstickWins}}</code> unstick / <code>${{m.arenaWins}}</code> arena</td>
      </tr>`;
    }}).join("");
    tblWrap.innerHTML = `<div class="table-wrap"><table>
      <thead><tr><th>Model</th><th>Pass Rate</th><th>Failovers</th><th>Cross-Vendor Value</th></tr></thead>
      <tbody>${{rows}}</tbody>
    </table></div>`;
  }} else {{
    tblWrap.innerHTML = `<div style="font-size:12.5px;color:var(--muted-foreground,var(--muted));">No telemetry events recorded yet. Events log automatically into <code>~/.agent-stack/telemetry.jsonl</code> on worker failovers, review catches, unstick bounces, and <code>/arena</code> wins, or manually via <code>python3 ~/.agent-stack/scripts/telemetry.py record ...</code>.</div>`;
  }}

  const recEl = document.getElementById("score-recent");
  if (tel.recent && tel.recent.length) {{
    recEl.innerHTML = tel.recent.map(ev => {{
      const ts = String(ev.ts || "").replace("T", " ").replace("Z", " UTC");
      let detail = "";
      if (ev.type === "failover") detail = `${{ev.from_model || "?"}} → ${{ev.to_model || "?"}} (${{ev.role || "worker"}}: ${{ev.reason || "limit"}})`;
      else if (ev.type === "review_catch") detail = `${{ev.reviewer || "?"}} caught ${{ev.severity || "medium"}} bug in ${{ev.author || "?"}} (${{ev.category || "code"}})`;
      else if (ev.type === "unstick") detail = `${{ev.to_model || "?"}} unstuck ${{ev.from_model || "?"}} (${{ev.role || "debug"}})`;
      else if (ev.type === "arena_win") detail = `${{ev.model || "?"}} won /arena${{ev.runners ? " vs " + ev.runners : ""}}`;
      else detail = `${{ev.model || "?"}} (${{ev.role || "task"}}: ${{ev.outcome || "pass"}})`;
      if (ev.note) detail += ` — ${{ev.note}}`;
      return `<div style="font-size:12px;padding:5px 0;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
        <div><span class="ev-badge ${{esc(ev.type)}}">${{esc(ev.type)}}</span>${{esc(detail)}}</div>
        <span style="font-size:11px;font-family:var(--font-mono,monospace);color:var(--muted-foreground,var(--muted));">${{esc(ts)}}</span>
      </div>`;
    }}).join("");
  }} else {{
    recEl.innerHTML = `<div style="font-size:12px;color:var(--muted-foreground,var(--muted));">No recent events in the last 30 days.</div>`;
  }}
}})();

// TAB 3: Handoff & Git
const hBody = document.getElementById("handoff-body");
const gitBanner = `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px;font-size:12px;">
  <span>Branch: <code>${{esc(DATA.git.branch || "no git repo")}}</code></span>
  <span>Working tree: <code>${{esc(DATA.git.dirtyCount > 0 ? DATA.git.dirtyCount + " modified" : "clean")}}</code></span>
  ${{DATA.git.lastCommit ? `<span>HEAD: <code>${{esc(DATA.git.lastCommit)}}</code></span>` : ""}}
</div>`;
if (DATA.handoff.exists && DATA.handoff.sections.length) {{
  const secs = DATA.handoff.sections.map(s => `
    <div style="margin-bottom:8px;padding:8px 10px;border-radius:6px;background:var(--code-background,rgba(0,0,0,0.18));border:1px solid var(--border);">
      <div style="font-size:11px;font-weight:700;text-transform:uppercase;color:var(--muted-foreground,var(--muted));margin-bottom:3px;">${{esc(s.title)}}</div>
      <div style="font-size:12px;white-space:pre-wrap;">${{esc(s.body)}}</div>
    </div>
  `).join("");
  hBody.innerHTML = gitBanner + secs;
}} else {{
  hBody.innerHTML = gitBanner + `<div style="font-size:12.5px;color:var(--muted-foreground,var(--muted));">No <code>.agents/handoff.md</code> checkpoint in this folder yet. Your orchestrator creates one automatically after the first completed phase in <code>new-project</code> or <code>/pstack:poteto-mode</code>.</div>`;
}}

// TAB 4: Evolution Log
const evoEl = document.getElementById("evo-timeline");
if (DATA.evolution.length) {{
  evoEl.innerHTML = DATA.evolution.map(e => `
    <div class="tl-item">
      <div class="tl-dot"></div>
      <div class="tl-head">${{esc(e.heading)}}</div>
      ${{e.adopted.length ? `<ul class="tl-list">${{e.adopted.map(a => `<li>${{esc(a)}}</li>`).join("")}}</ul>` : ""}}
      ${{e.passed.length ? `<ul class="tl-list passed" style="margin-top:4px;">${{e.passed.map(a => `<li>Passed: ${{esc(a)}}</li>`).join("")}}</ul>` : ""}}
    </div>
  `).join("");
}} else {{
  evoEl.innerHTML = `<div style="font-size:12px;color:var(--muted-foreground,var(--muted));">No EVOLUTION.md entries found.</div>`;
}}

// Copy buttons
function bindCopy(btn, text) {{
  btn.addEventListener("click", () => {{
    navigator.clipboard?.writeText(text).catch(() => {{}});
    const orig = btn.textContent;
    btn.textContent = "Copied!";
    btn.classList.add("copied");
    setTimeout(() => {{ btn.textContent = orig; btn.classList.remove("copied"); }}, 1400);
  }});
}}
bindCopy(document.getElementById("copy-resume"), "Resume from .agents/handoff.md");
document.querySelectorAll("[data-copy]").forEach(btn => bindCopy(btn, btn.dataset.copy));
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render interactive estack status dashboard HTML.")
    parser.add_argument("--stack-dir", default=str(Path.home() / ".agent-stack"))
    parser.add_argument("--workspace", default=".")
    parser.add_argument(
        "--providers",
        default='[{"id":"antigravity","name":"Antigravity","live":true},{"id":"claudeAgent","name":"Claude Code","live":true},{"id":"codex","name":"Codex","live":true}]',
        help="JSON array of {id, name, live} provider statuses from orchestrator_capabilities",
    )
    parser.add_argument("--out", default="", help="Optional output file path; defaults to stdout")
    args = parser.parse_args()

    stack_dir = Path(args.stack_dir).expanduser().resolve()
    workspace = Path(args.workspace).expanduser().resolve()

    cfg = json.loads((stack_dir / "models.json").read_text(encoding="utf-8"))
    providers = json.loads(args.providers)
    handoff = parse_handoff(workspace)
    branch = run_git(workspace, "rev-parse", "--abbrev-ref", "HEAD")
    dirty = run_git(workspace, "status", "--short")
    last_commit = run_git(workspace, "log", "-1", "--oneline")
    git_info = {
        "branch": branch,
        "dirtyCount": len([l for l in dirty.splitlines() if l.strip()]) if dirty else 0,
        "lastCommit": last_commit,
    }
    evolution = parse_evolution(stack_dir)
    doctor = get_doctor_summary(stack_dir)
    telemetry = get_telemetry_summary(stack_dir)

    out_html = build_html(cfg, providers, handoff, git_info, evolution, doctor, telemetry)
    if args.out:
        Path(args.out).write_text(out_html, encoding="utf-8")
    else:
        sys.stdout.write(out_html)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
