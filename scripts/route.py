#!/usr/bin/env python3
"""Resolve permitted T3 targets. Selection is local and never dispatches work."""

import argparse
import itertools
import json
from pathlib import Path
import sys

from roster import ROLE_ORDER, validate_config


def identity(entry):
    return f"{entry['provider']}/{entry['model']}"


def chain(role):
    return [role["primary"], *role.get("fallbacks", [])]


def select(cfg, role, providers, *, author="", high_risk=False, hard=False,
           exclude=(), attempted=(), models=None, allow_same_vendor=False):
    rules = cfg["roles"][role]
    reviewing = role == "review_audit"
    count = rules["highRiskReviewers"] if reviewing and high_risk else 1
    available = set(providers)
    blocked = set(exclude) | set(attempted)
    candidates = [e for e in chain(rules)
                  if e["provider"] in available
                  and (models is None or identity(e) in models)
                  and not blocked.intersection({e["provider"], e["vendor"], e["model"], identity(e)})]
    result = {"targets": [], "vendors": [], "status": "unavailable",
              "reason": "No permitted untried target remains."}
    author_vendor = None
    if reviewing:
        by_name = {identity(e): e["vendor"] for r in cfg["roles"].values() for e in chain(r)}
        author_vendor = by_name.get(author)
        if not author_vendor:
            result["reason"] = "Provide the actual author as provider/model."
            return result

    def add(entry):
        key = entry.get("optionKey")
        effort = entry["hardEffort" if hard else "defaultEffort"]
        result["targets"].append({"providerInstanceId": entry["provider"], "model": entry["model"],
                                  "options": {key: effort} if key else {}})
        result["vendors"].append(entry["vendor"])

    for entry in candidates:
        if entry["vendor"] != author_vendor and entry["vendor"] not in result["vendors"]:
            add(entry)
            if len(result["targets"]) == count:
                result.update(status="ready", reason="Selected in configured order after applying restrictions.")
                return result
    if result["targets"]:
        result.update(status="reduced", reason="Only one independent reviewer vendor is available.")
    elif reviewing and candidates:
        if allow_same_vendor:
            add(candidates[0])
            result.update(status="reduced", reason="Same-vendor second pass. No independent reviewer available.")
        else:
            result["reason"] = "No reviewer from another vendor is available."
    return result


def simulations(cfg, providers, exclude=()):
    enabled = {p["id"]: p for p in providers if p["live"] is True}
    authors = sorted({identity(e) for role in cfg["roles"].values() for e in chain(role)})
    matrix = {}
    for n in range(len(enabled) + 1):
        for ids in itertools.combinations(sorted(enabled), n):
            allowed = {name for name in authors if name.split("/")[0] in ids
                       and ("models" not in enabled[name.split("/")[0]]
                            or name.split("/")[1] in enabled[name.split("/")[0]]["models"])}
            choices = {r: select(cfg, r, ids, models=allowed, exclude=exclude)
                       for r in ROLE_ORDER if r != "review_audit"}
            choices["review_audit"] = {
                a: select(cfg, "review_audit", ids, author=a, high_risk=True,
                          models=allowed, exclude=exclude) for a in authors
            }
            matrix[",".join(ids)] = choices
    return matrix


def csv(value):
    return [part.strip() for part in value.split(",") if part.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=ROLE_ORDER)
    parser.add_argument("--providers", required=True, type=csv, help="Allowed and enabled provider IDs, comma separated")
    parser.add_argument("--models", type=csv, help="Available provider/model pairs, comma separated")
    parser.add_argument("--exclude", type=csv, default=[], help="Excluded providers, vendors or models")
    parser.add_argument("--attempted", type=csv, default=[], help="Previously attempted provider/model pairs")
    parser.add_argument("--author", default="", help="Actual author provider/model for review")
    parser.add_argument("--hard", action="store_true")
    parser.add_argument("--high-risk", action="store_true")
    parser.add_argument("--allow-same-vendor", action="store_true")
    parser.add_argument("--partial-work", help="Checkpoint or diff pointer to pass on when retrying")
    args = vars(parser.parse_args())
    partial = args.pop("partial_work")
    cfg = json.loads(Path(__file__).resolve().parents[1].joinpath("models.json").read_text(encoding="utf-8"))
    validate_config(cfg)
    result = select(cfg, **args)
    if partial:
        result["partialWork"] = partial
    print(json.dumps(result, indent=2))
    return 0 if result["targets"] else 1


if __name__ == "__main__":
    sys.exit(main())
