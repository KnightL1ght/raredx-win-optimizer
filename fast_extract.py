#!/usr/bin/env python3
"""Deterministic 0-token EXTRACT pre-solver with permanent 5-consecutive-inaccuracy kill-switch."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from rare_win import DEFAULT_REPO, has_valid_extract_pair, load_unit, state_dirs

DEFAULT_STATE_PATH = os.environ.get(
    "RAREDX_FAST_PATH_STATE",
    os.path.join(os.path.expanduser("~"), ".cache", "raredx-win-optimizer", "fast_path_state.json"),
)

PROTOCOL_RE = re.compile(
    r"\b(?:NCT\d{8}|study protocol|protocol for a (?:randomized|randomised|phase)|clinicaltrials\.gov|"
    r"will be (?:recruited|enrolled|randomized|randomised|assigned|treated)|"
    r"planned (?:enrollment|sample size)|recruitment is ongoing)\b",
    re.IGNORECASE,
)
CORRIGENDUM_RE = re.compile(
    r"^\s*(?:corrigendum|erratum|correction|retraction|retracted|author correction|"
    r"publisher correction|expression of concern)\b",
    re.IGNORECASE,
)
CORRIGENDUM_BODY_RE = re.compile(
    r"(?:\[?this (?:corrects|retracts) the article|doi:\s*10\.|erratum\s+(?:for|to)|corrigendum\s+to)",
    re.IGNORECASE,
)
OUTCOME_RE = re.compile(
    r"\b(?:significant(?:ly)?|p\s*[<≤=]\s*0\.\d+|hazard ratio|odds ratio|confidence interval|95%\s*ci|"
    r"remission|overall survival|progression[- ]free|achieved|observed in \d+|we found|our results|"
    r"were analyzed|patients (?:received|showed|experienced|had)|mice (?:treated|showed|exhibited)|"
    r"cells (?:showed|exhibited|treated))\b",
    re.IGNORECASE,
)


def default_state() -> dict:
    return {
        "consecutive_inaccurate": 0,
        "total_fired": 0,
        "total_accurate": 0,
        "max_consecutive_inaccurate": 5,
        "dropped": False,
    }


def load_state(path: str) -> dict:
    if not os.path.exists(path):
        return default_state()
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    merged = default_state()
    merged.update(data)
    return merged


def save_state(path: str, state: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def evaluate_extract_unit(d: dict, b: bytes, state: dict) -> dict:
    """Evaluate a local EXTRACT unit against strict 0-token deterministic rules."""
    if state.get("dropped"):
        return {
            "fired": False,
            "dropped": True,
            "reason": state.get("dropped_reason") or "kill-switch active",
        }
    g = d.get("gap") or {}
    if g.get("kind") != "extract":
        return {"fired": False, "reason": "not extract unit"}

    ms = g.get("mentions") or []
    if not ms or not has_valid_extract_pair(ms):
        return {
            "fired": True,
            "rule": "NO_VALID_PAIR",
            "needs_shadow": False,
            "answer": {"claims": []},
        }

    txt = b.decode("utf-8", "replace")
    if len(b) <= 450 and CORRIGENDUM_RE.search(txt) and not OUTCOME_RE.search(txt):
        return {
            "fired": True,
            "rule": "CORRIGENDUM_STUB",
            "needs_shadow": not bool(CORRIGENDUM_BODY_RE.search(txt)),
            "answer": {"claims": []},
        }

    if PROTOCOL_RE.search(txt) and not OUTCOME_RE.search(txt):
        return {
            "fired": True,
            "rule": "PURE_PROTOCOL_ABSTRACT",
            "needs_shadow": True,
            "answer": {"claims": []},
        }

    return {"fired": False, "reason": "requires semantic extraction"}


def apply_outcome(state: dict, accurate: bool) -> dict:
    """Update fast-path accuracy counters and trip permanent kill-switch at 5 consecutive inaccuracies."""
    out = dict(state)
    max_bad = int(out.get("max_consecutive_inaccurate") or 5)
    out["total_fired"] = int(out.get("total_fired") or 0) + 1
    if accurate:
        out["total_accurate"] = int(out.get("total_accurate") or 0) + 1
        out["consecutive_inaccurate"] = 0
    else:
        out["consecutive_inaccurate"] = int(out.get("consecutive_inaccurate") or 0) + 1
        if out["consecutive_inaccurate"] >= max_bad:
            out["dropped"] = True
            out["dropped_at"] = datetime.now(timezone.utc).isoformat()
            out["dropped_reason"] = f"{max_bad} consecutive inaccurate fast-path predictions"
    return out


def cmd_check_unit(args: argparse.Namespace) -> int:
    state = load_state(args.state)
    if state.get("dropped"):
        res = {"fired": False, "dropped": True, "reason": state.get("dropped_reason") or "kill-switch active"}
        print(json.dumps(res))
        return 2
    _, raredx = state_dirs(args.repo)
    d, b = load_unit(raredx, args.uid)
    res = evaluate_extract_unit(d, b, state)
    if res.get("fired"):
        if args.out_answer:
            with open(args.out_answer, "w", encoding="utf-8") as f:
                json.dump(res["answer"], f, separators=(",", ":"))
        print(json.dumps(res))
        return 0
    print(json.dumps(res))
    return 1


def cmd_record_outcome(args: argparse.Namespace) -> int:
    state = load_state(args.state)
    acc = args.accurate == "true"
    updated = apply_outcome(state, acc)
    save_state(args.state, updated)
    print(json.dumps(updated))
    return 0


def run_self_tests() -> int:
    s0 = default_state()
    # Rule 1: NO_VALID_PAIR
    u_nopair = {"gap": {"id": "U-1", "kind": "extract", "mentions": [{"kind": "drug", "start": 0, "end": 7, "ids": ["CHEMBL:CHEMBL25"]}]}}
    r1 = evaluate_extract_unit(u_nopair, b"Aspirin alone", s0)
    assert r1["fired"] is True and r1["rule"] == "NO_VALID_PAIR" and r1["needs_shadow"] is False and r1["answer"] == {"claims": []}

    # Rule 2: PURE_PROTOCOL_ABSTRACT
    ms_pair = [
        {"kind": "drug", "start": 0, "end": 7, "ids": ["CHEMBL:CHEMBL25"]},
        {"kind": "disease", "start": 11, "end": 19, "ids": ["MONDO:0005575"]},
    ]
    u_proto = {"gap": {"id": "U-2", "kind": "extract", "mentions": ms_pair}}
    r2 = evaluate_extract_unit(
        u_proto,
        b"Aspirin in leukemia: study protocol for a randomized phase II trial (NCT04123456). Patients will be randomized in 2027.",
        s0,
    )
    assert r2["fired"] is True and r2["rule"] == "PURE_PROTOCOL_ABSTRACT" and r2["needs_shadow"] is True

    # Negative check: measured outcome must NOT fire fast-path
    r3 = evaluate_extract_unit(
        u_proto,
        b"Aspirin in leukemia significantly improved overall survival (hazard ratio 0.68, p < 0.01).",
        s0,
    )
    assert r3["fired"] is False

    # Kill-switch check: 4 false -> true resets; 5 consecutive false -> permanently dropped
    st = default_state()
    for _ in range(4):
        st = apply_outcome(st, False)
    assert st["dropped"] is False and st["consecutive_inaccurate"] == 4
    st = apply_outcome(st, True)
    assert st["dropped"] is False and st["consecutive_inaccurate"] == 0 and st["total_accurate"] == 1
    for _ in range(5):
        st = apply_outcome(st, False)
    assert st["dropped"] is True and st["consecutive_inaccurate"] == 5
    r_dropped = evaluate_extract_unit(u_nopair, b"Aspirin alone", st)
    assert r_dropped["fired"] is False and r_dropped["dropped"] is True

    # Rule 3: CORRIGENDUM_STUB (short stub vs long corrigendum with outcomes)
    corr_stub = b"Corrigendum: Phase 3 trial in renal cell carcinoma.\n[This corrects the article DOI: 10.3389/fonc.2023.1223282.]."
    r_corr = evaluate_extract_unit(u_proto, corr_stub, s0)
    assert r_corr["fired"] is True and r_corr["rule"] == "CORRIGENDUM_STUB" and r_corr["needs_shadow"] is False
    corr_outcome = b"Corrigendum: In this trial, patients received sunitinib and significantly improved overall survival (hazard ratio 0.65, p < 0.01)." + b" x" * 400
    r_corr_long = evaluate_extract_unit(u_proto, corr_outcome, s0)
    assert r_corr_long["fired"] is False

    print("ALL SELF-TESTS PASSED")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="0-token EXTRACT fast-path pre-solver with 5-fail kill-switch")
    p.add_argument("--self-test", action="store_true", help="Run offline self-tests")
    sub = p.add_subparsers(dest="cmd")

    p_cu = sub.add_parser("check-unit")
    p_cu.add_argument("uid")
    p_cu.add_argument("--repo", default=DEFAULT_REPO)
    p_cu.add_argument("--state", default=DEFAULT_STATE_PATH)
    p_cu.add_argument("--out-answer", default=None)

    p_ro = sub.add_parser("record-outcome")
    p_ro.add_argument("--state", default=DEFAULT_STATE_PATH)
    p_ro.add_argument("--accurate", required=True, choices=["true", "false"])
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.self_test:
        return run_self_tests()
    if args.cmd == "check-unit":
        return cmd_check_unit(args)
    if args.cmd == "record-outcome":
        return cmd_record_outcome(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
