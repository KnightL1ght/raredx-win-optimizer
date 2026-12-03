#!/usr/bin/env python3
"""Taguchi L4(2^3) S/N & main-effects analyzer for raredx VERIFY pilot telemetry."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import defaultdict

DEFAULT_TELEMETRY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pilot_telemetry.jsonl")


def sn_larger_is_better(values: list[float]) -> float | None:
    pos = [v for v in values if v > 0]
    if not pos:
        return None
    inv_sq = sum(1.0 / (v * v) for v in pos) / len(pos)
    return -10.0 * math.log10(inv_sq)


def load_rows(path: str) -> list[dict]:
    rows: list[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                rows.append(json.loads(ln))
    return rows


def analyze(rows: list[dict]) -> dict:
    by_run: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_run[r["run_id"]].append(r)

    run_summaries: list[dict] = []
    for run_id in sorted(by_run):
        rs = by_run[run_id]
        n = len(rs)
        sub = [x for x in rs if x["outcome"] == "submitted"]
        rel = [x for x in rs if x["outcome"] != "submitted"]
        tot_pts = sum(x["points"] for x in sub)
        tot_tok = sum(x["est_total_tokens"] for x in rs)
        u_per_10k = (len(sub) * 10000.0 / tot_tok) if tot_tok > 0 else 0.0
        p_per_10k = (tot_pts * 10000.0 / tot_tok) if tot_tok > 0 else 0.0

        esc = [x for x in rs if x.get("escalated")]
        esc_agreed = [x for x in esc if x.get("flash_pro_agreed") is True]
        unit_yields = [(10000.0 / x["est_total_tokens"]) for x in sub if x["est_total_tokens"] > 0]
        pt_yields = [(x["points"] * 10000.0 / x["est_total_tokens"]) for x in sub if x["est_total_tokens"] > 0]

        run_summaries.append(
            {
                "run_id": run_id,
                "factor_A": rs[0]["factor_A"],
                "factor_B": rs[0]["factor_B"],
                "factor_C": rs[0]["factor_C"],
                "n_units": n,
                "submitted": len(sub),
                "released": len(rel),
                "earned_points": tot_pts,
                "total_tokens": tot_tok,
                "mean_tokens_per_unit": round(tot_tok / n, 1) if n else 0.0,
                "escalation_rate": round(len(esc) / n, 3) if n else 0.0,
                "flash_pro_agreement": round(len(esc_agreed) / len(esc), 3) if esc else None,
                "units_per_10k_tokens": round(u_per_10k, 3),
                "points_per_10k_tokens": round(p_per_10k, 3),
                "sn_run_units_db": round(20.0 * math.log10(u_per_10k), 2) if u_per_10k > 0 else None,
                "sn_run_points_db": round(20.0 * math.log10(p_per_10k), 2) if p_per_10k > 0 else None,
                "sn_unit_yield_db": round(sn_larger_is_better(unit_yields), 2) if unit_yields else None,
                "sn_pt_yield_db": round(sn_larger_is_better(pt_yields), 2) if pt_yields else None,
            }
        )

    factors = {}
    for fkey, l1, l2 in (("factor_A", "A1", "A2"), ("factor_B", "B1", "B2"), ("factor_C", "C1", "C2")):
        g1 = [s for s in run_summaries if s[fkey] == l1]
        g2 = [s for s in run_summaries if s[fkey] == l2]

        def mean_of(grp: list[dict], metric: str) -> float | None:
            vals = [x[metric] for x in grp if x[metric] is not None]
            return round(sum(vals) / len(vals), 3) if vals else None

        u1, u2 = mean_of(g1, "units_per_10k_tokens"), mean_of(g2, "units_per_10k_tokens")
        p1, p2 = mean_of(g1, "points_per_10k_tokens"), mean_of(g2, "points_per_10k_tokens")
        sn1, sn2 = mean_of(g1, "sn_run_points_db"), mean_of(g2, "sn_run_points_db")
        winner = l2 if (sn2 or -999) > (sn1 or -999) else l1
        factors[fkey] = {
            l1: {"units_per_10k": u1, "points_per_10k": p1, "sn_points_db": sn1},
            l2: {"units_per_10k": u2, "points_per_10k": p2, "sn_points_db": sn2},
            "delta_sn_L2_minus_L1": round((sn2 - sn1), 3) if (sn1 is not None and sn2 is not None) else None,
            "winner": winner,
        }

    optimal_combo = "-".join(factors[f]["winner"] for f in ("factor_A", "factor_B", "factor_C"))
    return {"runs": run_summaries, "main_effects": factors, "optimal_combo": optimal_combo}


def main() -> int:
    ap = argparse.ArgumentParser(description="Analyze Taguchi L4 pilot telemetry")
    ap.add_argument("--input", default=DEFAULT_TELEMETRY, help="Path to pilot_telemetry.jsonl")
    ap.add_argument("--json", action="store_true", help="Output raw JSON")
    args = ap.parse_args()

    if not os.path.isfile(args.input):
        print(f"telemetry file not found: {args.input}", file=sys.stderr)
        return 1
    rows = load_rows(args.input)
    report = analyze(rows)

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    print("=== TAGUCHI L4 RUN SUMMARY ===")
    for s in report["runs"]:
        print(
            f"{s['run_id']} ({s['factor_A']},{s['factor_B']},{s['factor_C']}): "
            f"sub={s['submitted']}/{s['n_units']} rel={s['released']} pts={s['earned_points']} "
            f"tok={s['total_tokens']} u/10k={s['units_per_10k_tokens']} pts/10k={s['points_per_10k_tokens']} "
            f"S/N(pts)={s['sn_run_points_db']} dB esc={s['escalation_rate']}"
        )
    print("\n=== FACTOR MAIN EFFECTS (Larger-is-Better S/N on pts/10k tokens) ===")
    for fkey, info in report["main_effects"].items():
        levels = [k for k in info if k.startswith(("A", "B", "C"))]
        l1, l2 = levels[0], levels[1]
        print(
            f"{fkey}: {l1} S/N={info[l1]['sn_points_db']} (u/10k={info[l1]['units_per_10k']}, pts/10k={info[l1]['points_per_10k']}) | "
            f"{l2} S/N={info[l2]['sn_points_db']} (u/10k={info[l2]['units_per_10k']}, pts/10k={info[l2]['points_per_10k']}) | "
            f"delta={info['delta_sn_L2_minus_L1']} -> WINNER: {info['winner']}"
        )
    print(f"\nOPTIMAL COMBINATION: {report['optimal_combo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
