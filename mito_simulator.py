#!/usr/bin/env python3
"""Mechanistic steady-state Mitochondrial Bioenergetics & Warburg-Shift Simulator for Ray Peat compounds.

Unproven research/educational bioenergetic simulation model only. Not medical advice.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import sys

SCENARIOS = {
    "healthy_baseline": {
        "desc": "Normal oxidative phosphorylation (high PDH, robust Complex I-IV, high CO2/lactate)",
        "pdh_base": 1.00,
        "etc_base": 1.00,
        "ros_base": 0.25,
        "inflam_base": 0.20,
        "glycolytic_drive": 0.30,
    },
    "warburg_cancer": {
        "desc": "Warburg aerobic glycolysis (suppressed PDH, impaired ETC/CCO, high lactate & PGE2/ROS)",
        "pdh_base": 0.32,
        "etc_base": 0.45,
        "ros_base": 0.85,
        "inflam_base": 0.90,
        "glycolytic_drive": 1.00,
    },
    "neurodegeneration": {
        "desc": "Mitochondrial complex I/IV deficit + elevated lipid peroxidation ROS + neuroinflammation",
        "pdh_base": 0.50,
        "etc_base": 0.38,
        "ros_base": 1.05,
        "inflam_base": 0.75,
        "glycolytic_drive": 0.65,
    },
}


@dataclass(frozen=True)
class CompoundMod:
    key: str
    label: str
    chembl: str
    pdh_boost: float = 0.0
    etc_boost: float = 0.0
    nad_boost: float = 0.0
    ros_drop: float = 0.0
    inflam_drop: float = 0.0
    lactate_drop: float = 0.0
    mechanism: str = ""


COMPOUNDS: dict[str, CompoundMod] = {
    "aspirin": CompoundMod(
        "aspirin", "Aspirin", "CHEMBL:CHEMBL25",
        pdh_boost=0.22, etc_boost=0.14, nad_boost=0.08, ros_drop=0.18, inflam_drop=0.45, lactate_drop=0.20,
        mechanism="COX/PGE2 inhibition + AMPK/mild uncoupling + PDH reactivation",
    ),
    "thiamine_b1": CompoundMod(
        "thiamine_b1", "Thiamine (B1)", "CHEMBL:CHEMBL1200941",
        pdh_boost=0.42, etc_boost=0.12, nad_boost=0.10, ros_drop=0.10, lactate_drop=0.35,
        mechanism="Essential TPP cofactor for PDH & alpha-KGDH (blocks lactate shunt)",
    ),
    "riboflavin_b2": CompoundMod(
        "riboflavin_b2", "Riboflavin (B2)", "CHEMBL:CHEMBL1534",
        pdh_boost=0.10, etc_boost=0.28, nad_boost=0.12, ros_drop=0.12, lactate_drop=0.12,
        mechanism="FAD/FMN cofactor for Complex I, Complex II (SDH), and glutathione reductase",
    ),
    "niacinamide_b3": CompoundMod(
        "niacinamide_b3", "Niacinamide (B3)", "CHEMBL:CHEMBL1140",
        pdh_boost=0.18, etc_boost=0.22, nad_boost=0.45, ros_drop=0.18, inflam_drop=0.18, lactate_drop=0.20,
        mechanism="NAD+/NADH precursor; inhibits free fatty acid lipolysis (Randle shift to glucose)",
    ),
    "pantothenate_b5": CompoundMod(
        "pantothenate_b5", "Pantothenate (B5)", "CHEMBL:CHEMBL1901349",
        pdh_boost=0.22, etc_boost=0.14, nad_boost=0.06, lactate_drop=0.12,
        mechanism="Coenzyme A precursor required for Acetyl-CoA & TCA entry",
    ),
    "pyridoxine_b6": CompoundMod(
        "pyridoxine_b6", "Pyridoxine (B6)", "CHEMBL:CHEMBL1364",
        pdh_boost=0.08, etc_boost=0.10, ros_drop=0.10, inflam_drop=0.12,
        mechanism="PLP cofactor for heme synthesis (cytochromes) & transamination",
    ),
    "biotin_b7": CompoundMod(
        "biotin_b7", "Biotin (B7)", "CHEMBL:CHEMBL857",
        pdh_boost=0.14, etc_boost=0.08, lactate_drop=0.10,
        mechanism="Pyruvate carboxylase cofactor (TCA anaplerosis)",
    ),
    "folate_b9": CompoundMod(
        "folate_b9", "Folic Acid (B9)", "CHEMBL:CHEMBL1622",
        etc_boost=0.08, nad_boost=0.05, ros_drop=0.08,
        mechanism="One-carbon donor for mitochondrial purine/thymidylate & BH4 support",
    ),
    "cobalamin_b12": CompoundMod(
        "cobalamin_b12", "Cobalamin (B12)", "CHEMBL:CHEMBL1697757",
        pdh_boost=0.08, etc_boost=0.12, ros_drop=0.10,
        mechanism="Methylmalonyl-CoA mutase -> Succinyl-CoA TCA replenishment + NO scavenging",
    ),
    "vitamin_k2": CompoundMod(
        "vitamin_k2", "Vitamin K2 (MK-4)", "CHEMBL:CHEMBL259223",
        pdh_boost=0.10, etc_boost=0.38, nad_boost=0.22, ros_drop=0.22, lactate_drop=0.15,
        mechanism="Mitochondrial electron carrier bypass supporting Complex III/IV & ATP",
    ),
    "vitamin_e": CompoundMod(
        "vitamin_e", "Vitamin E (alpha-tocopherol)", "CHEMBL:CHEMBL47",
        etc_boost=0.12, ros_drop=0.40, inflam_drop=0.18,
        mechanism="Lipid-phase radical chain-breaker against PUFA peroxidation & ferroptosis",
    ),
    "coq10": CompoundMod(
        "coq10", "CoQ10 (Ubidecarenone)", "CHEMBL:CHEMBL454801",
        etc_boost=0.35, nad_boost=0.15, ros_drop=0.25, lactate_drop=0.12,
        mechanism="Mobile Q-cycle electron shuttle (Complex I/II -> Complex III)",
    ),
    "methylene_blue": CompoundMod(
        "methylene_blue", "Methylene Blue", "CHEMBL:CHEMBL405110",
        pdh_boost=0.16, etc_boost=0.45, nad_boost=0.38, ros_drop=0.25, lactate_drop=0.25,
        mechanism="Redox cycler bypassing impaired Complex I/III -> Cytochrome c -> Complex IV",
    ),
    "t3_liothyronine": CompoundMod(
        "t3_liothyronine", "Liothyronine (T3)", "CHEMBL:CHEMBL1201119",
        pdh_boost=0.30, etc_boost=0.36, nad_boost=0.15, ros_drop=0.10, inflam_drop=0.10, lactate_drop=0.22,
        mechanism="Upregulates Cytochrome c Oxidase (COX), mitochondrial biogenesis & UCPs",
    ),
    "progesterone": CompoundMod(
        "progesterone", "Progesterone", "CHEMBL:CHEMBL103",
        pdh_boost=0.16, etc_boost=0.24, ros_drop=0.22, inflam_drop=0.32, lactate_drop=0.14,
        mechanism="Opposes estrogenic/cortisol suppression of respiration; neurosteroid membrane stabilizer",
    ),
    "pregnenolone": CompoundMod(
        "pregnenolone", "Pregnenolone", "CHEMBL:CHEMBL253363",
        pdh_boost=0.10, etc_boost=0.15, ros_drop=0.18, inflam_drop=0.20,
        mechanism="Upstream mitochondrial steroidogenesis stabilizer",
    ),
    "caffeine": CompoundMod(
        "caffeine", "Caffeine", "CHEMBL:CHEMBL113",
        pdh_boost=0.18, etc_boost=0.20, nad_boost=0.12, ros_drop=0.12, inflam_drop=0.12, lactate_drop=0.14,
        mechanism="cAMP/PDE inhibition + PGC-1alpha/mitochondrial respiration stimulus",
    ),
    "glycine": CompoundMod(
        "glycine", "Glycine", "CHEMBL:CHEMBL773",
        etc_boost=0.08, ros_drop=0.20, inflam_drop=0.25,
        mechanism="Glutathione synthesis + inhibitory Cl- channel stabilization against endotoxin",
    ),
    "taurine": CompoundMod(
        "taurine", "Taurine", "CHEMBL:CHEMBL239243",
        etc_boost=0.16, ros_drop=0.24, inflam_drop=0.15,
        mechanism="tRNA-taurine modification for Complex I/IV subunits & Ca2+ buffering",
    ),
    "acetazolamide": CompoundMod(
        "acetazolamide", "Acetazolamide", "CHEMBL:CHEMBL20",
        pdh_boost=0.18, etc_boost=0.16, ros_drop=0.14, inflam_drop=0.15, lactate_drop=0.22,
        mechanism="Carbonic anhydrase inhibition -> CO2 retention & Bohr-effect O2 unloading",
    ),
    "cyproheptadine": CompoundMod(
        "cyproheptadine", "Cyproheptadine", "CHEMBL:CHEMBL516",
        pdh_boost=0.12, etc_boost=0.10, inflam_drop=0.34, lactate_drop=0.14,
        mechanism="Antiserotonergic/antihistaminergic blocker (reduces 5-HT-driven glycolysis)",
    ),
    "control_complex1_inhib": CompoundMod(
        "control_complex1_inhib", "Control: Complex-I Inhibitor", "CONTROL:CI_INHIB",
        pdh_boost=-0.05, etc_boost=-0.30, nad_boost=-0.25, ros_drop=-0.05, lactate_drop=-0.25,
        mechanism="Negative bioenergetic contrast: Complex I blockade raises NADH & lactate",
    ),
}

STACKS: dict[str, list[str]] = {
    "Stack: Aspirin + B1 + B3": ["aspirin", "thiamine_b1", "niacinamide_b3"],
    "Stack: B-Complex (B1+B2+B3+B6+B12)": ["thiamine_b1", "riboflavin_b2", "niacinamide_b3", "pyridoxine_b6", "cobalamin_b12"],
    "Stack: Redox/ETC (MB + K2 + CoQ10 + VitE)": ["methylene_blue", "vitamin_k2", "coq10", "vitamin_e"],
    "Stack: Ray Peat Core (Aspirin+B1+B3+K2+Prog+Caff)": ["aspirin", "thiamine_b1", "niacinamide_b3", "vitamin_k2", "progesterone", "caffeine"],
}


def simulate_state(scenario_name: str, mods: list[CompoundMod]) -> dict:
    sc = SCENARIOS[scenario_name]
    # Diminishing-returns saturation for stacked pathways (1 - exp(-sum)) for positive boosts.
    def combine_pos(vals: list[float], cap: float = 1.15) -> float:
        pos = sum(v for v in vals if v > 0)
        neg = sum(v for v in vals if v < 0)
        import math
        return (cap * (1.0 - math.exp(-pos / 0.65))) + neg

    pdh_delta = combine_pos([m.pdh_boost for m in mods], cap=0.95)
    etc_delta = combine_pos([m.etc_boost for m in mods], cap=0.95)
    nad_delta = combine_pos([m.nad_boost for m in mods], cap=0.90)
    ros_drop = combine_pos([m.ros_drop for m in mods], cap=0.80)
    inf_drop = combine_pos([m.inflam_drop for m in mods], cap=0.82)
    lac_drop = combine_pos([m.lactate_drop for m in mods], cap=0.75)

    inflam = max(0.05, sc["inflam_base"] * (1.0 - inf_drop))
    ros = max(0.05, sc["ros_base"] * (1.0 - ros_drop))
    # Inflammatory cytokines/PGE2 and high ROS inhibit PDH and ETC
    pdh_flux = max(0.08, min(1.35, (sc["pdh_base"] + pdh_delta) * (1.0 - 0.18 * inflam)))
    nad_ratio = max(0.15, min(1.50, 0.55 + 0.45 * sc["etc_base"] + nad_delta - 0.15 * ros))
    etc_flow = max(0.10, min(1.35, (sc["etc_base"] + etc_delta) * (0.65 + 0.35 * min(1.2, nad_ratio)) * (1.0 - 0.15 * ros)))

    tca_co2 = round(min(pdh_flux, etc_flow) * 0.72 + 0.28 * pdh_flux, 4)
    atp_oxphos = round(3.2 * (0.55 * etc_flow + 0.45 * tca_co2), 4)
    glycolysis_lactate = round(max(0.12, sc["glycolytic_drive"] * (1.0 - lac_drop) * (1.15 - 0.45 * pdh_flux) * (1.0 + 0.15 * inflam)), 4)

    oxphos_fraction = round(atp_oxphos / (atp_oxphos + glycolysis_lactate), 4)
    bio_eff = round((atp_oxphos * tca_co2) / (glycolysis_lactate * (1.0 + ros)), 4)
    co2_lactate_ratio = round(tca_co2 / glycolysis_lactate, 4)

    return {
        "pdh_flux": round(pdh_flux, 4),
        "tca_co2": tca_co2,
        "etc_flow": round(etc_flow, 4),
        "nad_ratio": round(nad_ratio, 4),
        "atp_oxphos": atp_oxphos,
        "glycolysis_lactate": glycolysis_lactate,
        "ros_stress": round(ros, 4),
        "inflam_pge2": round(inflam, 4),
        "oxphos_fraction": oxphos_fraction,
        "co2_lactate_ratio": co2_lactate_ratio,
        "bioenergetic_efficiency": bio_eff,
    }


def run_benchmark(scenario_name: str, edges_json_path: str | None = None) -> dict:
    healthy = simulate_state("healthy_baseline", [])
    base = simulate_state(scenario_name, [])
    denom = max(1e-6, healthy["oxphos_fraction"] - base["oxphos_fraction"])

    edge_counts: dict[str, int] = {}
    if edges_json_path:
        try:
            with open(edges_json_path, "r", encoding="utf-8") as f:
                ed = json.load(f)
            edges = ed.get("edges", []) if isinstance(ed, dict) else ed
            for e in edges:
                s = e.get("subject") or ""
                if isinstance(s, dict):
                    s = s.get("id", "")
                edge_counts[s] = edge_counts.get(s, 0) + 1
        except Exception:
            pass

    rows = []
    for k, m in COMPOUNDS.items():
        st = simulate_state(scenario_name, [m])
        wri = round(100.0 * (st["oxphos_fraction"] - base["oxphos_fraction"]) / denom, 1)
        rows.append({
            "name": m.label,
            "kind": "control" if k.startswith("control_") else "compound",
            "chembl": m.chembl,
            "live_edges": edge_counts.get(m.chembl, 0),
            "warburg_shift_pct": wri,
            **st,
        })
    for sname, keys in STACKS.items():
        st = simulate_state(scenario_name, [COMPOUNDS[k] for k in keys])
        wri = round(100.0 * (st["oxphos_fraction"] - base["oxphos_fraction"]) / denom, 1)
        rows.append({
            "name": sname,
            "kind": "stack",
            "chembl": "+",
            "live_edges": sum(edge_counts.get(COMPOUNDS[k].chembl, 0) for k in keys),
            "warburg_shift_pct": wri,
            **st,
        })
    rows.sort(key=lambda r: -r["warburg_shift_pct"])
    return {"scenario": scenario_name, "healthy": healthy, "baseline": base, "ranked": rows}


def run_self_tests() -> int:
    healthy = simulate_state("healthy_baseline", [])
    warburg = simulate_state("warburg_cancer", [])
    assert healthy["oxphos_fraction"] > warburg["oxphos_fraction"]
    assert healthy["co2_lactate_ratio"] > warburg["co2_lactate_ratio"]
    combo = simulate_state("warburg_cancer", [COMPOUNDS["aspirin"], COMPOUNDS["thiamine_b1"], COMPOUNDS["niacinamide_b3"], COMPOUNDS["vitamin_k2"]])
    assert combo["oxphos_fraction"] > warburg["oxphos_fraction"]
    assert combo["ros_stress"] < warburg["ros_stress"]
    assert combo["glycolysis_lactate"] < warburg["glycolysis_lactate"]
    ctrl = simulate_state("warburg_cancer", [COMPOUNDS["control_complex1_inhib"]])
    assert ctrl["etc_flow"] < warburg["etc_flow"]
    print("ALL SELF-TESTS PASSED")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Mitochondrial Bioenergetics & Warburg-Shift Simulator")
    p.add_argument("--scenario", default="warburg_cancer", choices=list(SCENARIOS.keys()))
    p.add_argument("--edges-json", default=None, help="Optional live edges.json to annotate mapped edge counts")
    p.add_argument("--out-json", default=None)
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return run_self_tests()

    res = run_benchmark(args.scenario, args.edges_json)
    print("# Mitochondrial Bioenergetics Simulator (Research/Educational Model Only — NOT Medical Advice)")
    print(f"Scenario: `{args.scenario}` — {SCENARIOS[args.scenario]['desc']}")
    b, h = res["baseline"], res["healthy"]
    print(f"- **Baseline:** OXPHOS frac={b['oxphos_fraction']:.3f} | CO2/Lac={b['co2_lactate_ratio']:.2f} | ATP={b['atp_oxphos']:.2f} | ROS={b['ros_stress']:.2f} | BioEff={b['bioenergetic_efficiency']:.2f}")
    print(f"- **Healthy Ref:** OXPHOS frac={h['oxphos_fraction']:.3f} | CO2/Lac={h['co2_lactate_ratio']:.2f} | ATP={h['atp_oxphos']:.2f} | ROS={h['ros_stress']:.2f} | BioEff={h['bioenergetic_efficiency']:.2f}\n")
    print("| Rank | Compound / Stack | Warburg Shift % | OXPHOS Frac | CO2/Lac | ATP | ROS | BioEff | Live Map Edges |")
    print("| -: | --- | ---: | ---: | ---: | ---: | ---: | ---: | -: |")
    for idx, r in enumerate(res["ranked"][:15], 1):
        print(f"| {idx} | {r['name']} | {r['warburg_shift_pct']:+.1f}% | {r['oxphos_fraction']:.3f} | {r['co2_lactate_ratio']:.2f} | {r['atp_oxphos']:.2f} | {r['ros_stress']:.2f} | {r['bioenergetic_efficiency']:.2f} | {r['live_edges']} |")
    ctrl = [r for r in res["ranked"] if r["kind"] == "control"][0]
    print(f"\nContrast control: `{ctrl['name']}` -> {ctrl['warburg_shift_pct']:+.1f}% (OXPHOS frac={ctrl['oxphos_fraction']:.3f}, ETC={ctrl['etc_flow']:.3f})")
    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
