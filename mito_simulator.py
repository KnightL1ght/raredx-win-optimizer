#!/usr/bin/env python3
"""Mechanistic steady-state Mitochondrial Bioenergetics & Warburg-Shift Simulator for Ray Peat compounds.

Unproven research/educational bioenergetic simulation model only. Not medical advice.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import sys
import time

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


AML_PROFILES: dict[str, dict] = {
    "normal_hsc": {
        "label": "Normal HSC",
        "oxphos_cap": 1.00,
        "pdh_rate": 0.65,
        "gln_in": 0.35,
        "glyc_in": 0.25,
        "atp5if1": 0.88,
        "cii_rev_cap": 0.10,
        "succ_export_cap": 0.15,
        "bcl2_sens": 0.15,
    },
    "aml_gln_mslp": {
        "label": "AML (Gln mSLP)",
        "oxphos_cap": 0.95,
        "pdh_rate": 0.50,
        "gln_in": 1.45,
        "glyc_in": 0.14,
        "atp5if1": 0.10,
        "cii_rev_cap": 0.55,
        "succ_export_cap": 2.20,
        "bcl2_sens": 0.88,
    },
    "aml_glycolytic": {
        "label": "AML (Glycolytic/ANT)",
        "oxphos_cap": 0.85,
        "pdh_rate": 0.35,
        "gln_in": 0.08,
        "glyc_in": 1.45,
        "atp5if1": 0.12,
        "cii_rev_cap": 0.15,
        "succ_export_cap": 0.20,
        "bcl2_sens": 0.86,
    },
    "aml_hybrid_hypoxic": {
        "label": "AML (Hypoxic CII-Rev)",
        "oxphos_cap": 0.65,
        "pdh_rate": 0.35,
        "gln_in": 0.85,
        "glyc_in": 0.85,
        "atp5if1": 0.11,
        "cii_rev_cap": 1.15,
        "succ_export_cap": 1.20,
        "bcl2_sens": 0.86,
    },
    "aml_idh2_mut": {
        "label": "AML (IDH2-mut 2-HG)",
        "oxphos_cap": 0.78,
        "pdh_rate": 0.42,
        "gln_in": 1.05,
        "glyc_in": 0.28,
        "atp5if1": 0.14,
        "cii_rev_cap": 0.35,
        "succ_export_cap": 0.75,
        "bcl2_sens": 0.94,
        "idh2_2hg_sink": 0.55,
    },
}

AML_PERTURBATIONS: dict[str, dict] = {
    "baseline": {"label": "Baseline", "ven": 0.0, "cb839": 0.0, "twodg": 0.0, "rp_boost": 0.0},
    "venetoclax": {"label": "Venetoclax", "ven": 1.0, "cb839": 0.0, "twodg": 0.0, "rp_boost": 0.0},
    "ven_plus_cb839": {"label": "Ven + CB-839 (GLS1i)", "ven": 1.0, "cb839": 1.0, "twodg": 0.0, "rp_boost": 0.0},
    "ven_plus_2dg": {"label": "Ven + 2-DG (Glyci)", "ven": 1.0, "cb839": 0.0, "twodg": 1.0, "rp_boost": 0.0},
    "ven_plus_cb839_2dg": {"label": "Ven + CB-839 + 2-DG", "ven": 1.0, "cb839": 1.0, "twodg": 1.0, "rp_boost": 0.0},
    "ven_plus_ray_peat_core": {"label": "Ven + Ray Peat Core", "ven": 1.0, "cb839": 0.0, "twodg": 0.0, "rp_boost": 1.0},
    "ven_plus_metformin": {"label": "Ven + Metformin (CI/mTOR)", "ven": 1.0, "cb839": 0.0, "twodg": 0.0, "rp_boost": 0.0, "met": 1.0, "resv": 0.0},
    "ven_plus_resveratrol": {"label": "Ven + Resveratrol (CV-Rev)", "ven": 1.0, "cb839": 0.0, "twodg": 0.0, "rp_boost": 0.0, "met": 0.0, "resv": 1.0},
}


def simulate_aml_ode(
    profile_key: str,
    perturb_key: str,
    steps: int = 240,
    dt: float = 0.05,
) -> dict:
    """3-compartment RK4 ODE simulating SUCL mSLP, reversible CV (ATP5IF1)+ANT, and bidirectional CII."""
    t0 = time.perf_counter()
    prof = AML_PROFILES[profile_key]
    pert = AML_PERTURBATIONS[perturb_key]

    met = pert.get("met", 0.0)
    resv = pert.get("resv", 0.0)
    idh2_sink = prof.get("idh2_2hg_sink", 0.0)

    etc_mult = (1.0 - pert["ven"] * (0.82 * prof["bcl2_sens"])) * (1.0 - 0.32 * met)
    gln_mult = (1.0 - 0.96 * pert["cb839"]) * (1.0 - 0.28 * met)
    glyc_mult = (1.0 - 0.90 * pert["twodg"]) * (1.0 - 0.25 * pert["rp_boost"]) * (1.0 - 0.22 * met) * (1.0 - 0.35 * resv)
    pdh_mult = (1.0 + 0.45 * pert["rp_boost"]) * (1.0 + 0.18 * resv)
    etc_bypass = 0.34 * pert["rp_boost"]
    atp5if1_eff = min(0.95, prof["atp5if1"] + 0.18 * pert["rp_boost"] + 0.42 * resv)
    if1_gate = max(0.05, 1.0 - atp5if1_eff)

    def fluxes(s: tuple[float, ...]) -> tuple[tuple[float, ...], dict]:
        akg, succ, fum, nad, dpsi, atp_m, atp_c = s
        akg = max(0.01, akg)
        succ = max(0.01, succ)
        fum = max(0.01, fum)
        nad = max(0.05, min(1.50, nad))
        atp_m = max(0.02, atp_m)
        atp_c = max(0.05, atp_c)

        j_etc_cap = prof["oxphos_cap"] * etc_mult + etc_bypass
        j_sdh_fwd = 1.15 * prof["oxphos_cap"] * etc_mult * (succ / (succ + 0.30))
        hypoxia_drive = max(0.0, 0.48 - j_etc_cap) / 0.48
        j_cii_rev = prof["cii_rev_cap"] * hypoxia_drive * (0.45 + fum / (fum + 0.25)) * (akg / (akg + 0.25))

        j_succ_efflux = prof["succ_export_cap"] * max(0.0, succ - 0.18)
        prod_inhib = 1.0 - 0.60 * (succ / (succ + 0.90))
        j_sucl = 1.65 * (akg / (akg + 0.25)) * (nad / (nad + 0.20)) * max(0.15, prod_inhib)

        j_pdh = prof["pdh_rate"] * pdh_mult * (nad / (nad + 0.25))
        j_etc = j_etc_cap * (0.60 * (nad / (nad + 0.20)) + 0.40 * min(1.3, j_pdh + j_sdh_fwd))

        j_glyc = prof["glyc_in"] * glyc_mult * (1.0 + 0.45 * max(0.0, 3.0 - atp_c) / 3.0)
        j_lac_ecar = j_glyc * (1.15 - 0.30 * min(1.0, j_etc_cap))

        # Reversible Complex V (ATP5IF1-gated) & reversible ANT
        dpsi_rev = 135.0
        j_cv_fwd = 1.80 * max(0.0, dpsi - dpsi_rev) / 18.0
        j_cv_rev = 1.95 * if1_gate * max(0.0, dpsi_rev - dpsi) / 22.0 * (atp_m / (atp_m + 0.28))

        if dpsi >= 133.0 or atp_m > atp_c * 0.95:
            j_ant_export = 1.25 * (atp_m / (atp_m + 0.45)) * max(0.0, dpsi - 126.0) / 22.0
            j_ant_import = 0.0
        else:
            j_ant_export = 0.0
            j_ant_import = 1.85 * (max(0.0, atp_c - 0.55) / (atp_c + 0.55)) * max(0.0, 134.0 - min(134.0, dpsi)) / 24.0

        gln_supply = prof["gln_in"] * gln_mult
        j_2hg = idh2_sink * (akg / (akg + 0.30))
        d_akg = gln_supply + 0.25 * j_pdh * min(1.0, j_etc_cap) - j_sucl - j_2hg - 0.25 * akg
        d_succ = j_sucl + j_cii_rev - j_sdh_fwd - j_succ_efflux - 0.15 * succ
        d_fum = j_sdh_fwd + 0.50 * gln_supply * hypoxia_drive - j_cii_rev - 0.35 * fum
        d_nad = 1.40 * j_etc + 1.35 * j_cii_rev + 0.40 * gln_supply * hypoxia_drive - 0.85 * j_sucl - 0.55 * j_pdh - 0.25 * nad
        # Target dpsi equilibrium: normoxia ~150 mV; ETC drop pulls toward ~96 mV unless j_cv_rev restores ~125-130 mV
        dpsi_target = 96.0 + 58.0 * min(1.18, j_etc / 0.72) + 46.0 * min(1.15, j_cv_rev) - 18.0 * j_cv_fwd
        d_dpsi = 1.8 * (dpsi_target - dpsi)
        d_atpm = 1.85 * j_sucl + 1.35 * j_cv_fwd + j_ant_import - 1.25 * j_cv_rev - j_ant_export - 0.20 * atp_m
        d_atpc = 1.45 * j_glyc + j_ant_export - j_ant_import - 0.65 * atp_c

        meta = {
            "ocr": 85.0 * j_etc,
            "ecar": 42.0 * j_lac_ecar,
            "sucl_mslp_atp": j_sucl,
            "succinate_efflux": j_succ_efflux,
            "nad_regen_cii": j_cii_rev,
            "j_cv_fwd": j_cv_fwd,
            "j_cv_rev": j_cv_rev,
            "j_sdh_fwd": j_sdh_fwd,
            "j_ant_export": j_ant_export,
            "j_ant_import": j_ant_import,
        }
        return (d_akg, d_succ, d_fum, d_nad, d_dpsi, d_atpm, d_atpc), meta

    state = (0.60, 0.35, 0.25, 0.85, 148.0, 2.20, 3.00)
    last_meta: dict = {}
    for _ in range(steps):
        k1, last_meta = fluxes(state)
        s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(7))
        k2, _ = fluxes(s2)
        s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(7))
        k3, _ = fluxes(s3)
        s4 = tuple(state[i] + dt * k3[i] for i in range(7))
        k4, _ = fluxes(s4)
        state = tuple(
            max(0.01, state[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]))
            for i in range(7)
        )
    _, last_meta = fluxes(state)

    dpsi_mv = round(state[4], 1)
    cv_mode = "reverse_hydrolysis" if last_meta["j_cv_rev"] > last_meta["j_cv_fwd"] + 0.05 else "forward_synth"
    ant_mode = "import" if last_meta["j_ant_import"] > last_meta["j_ant_export"] + 0.05 else "export"
    sdh_mode = (
        "reverse_fumarate_red"
        if last_meta["nad_regen_cii"] > 0.08 and last_meta["nad_regen_cii"] > 0.5 * max(last_meta["j_sdh_fwd"], 0.05)
        else "forward_ox"
    )
    if dpsi_mv < 115.0:
        apoptosis_risk = "HIGH"
    elif dpsi_mv < 123.0:
        apoptosis_risk = "MODERATE"
    else:
        apoptosis_risk = "LOW"

    return {
        "profile": prof["label"],
        "profile_key": profile_key,
        "perturbation": pert["label"],
        "perturb_key": perturb_key,
        "ocr": round(last_meta["ocr"], 1),
        "ecar": round(last_meta["ecar"], 1),
        "dpsi_mv": dpsi_mv,
        "atp_mat": round(state[5], 3),
        "atp_cyt": round(state[6], 3),
        "sucl_mslp_atp": round(last_meta["sucl_mslp_atp"], 3),
        "succinate_efflux": round(last_meta["succinate_efflux"], 3),
        "nad_regen_cii": round(last_meta["nad_regen_cii"], 3),
        "cv_mode": cv_mode,
        "ant_mode": ant_mode,
        "sdh_mode": sdh_mode,
        "apoptosis_risk": apoptosis_risk,
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def run_aml_panel() -> dict:
    """Run full 5x8 AML/HSC vs perturbation 3-compartment RK4 matrix and measure runtime."""
    t0 = time.perf_counter()
    rows = []
    for pkey in AML_PROFILES:
        for tkey in AML_PERTURBATIONS:
            rows.append(simulate_aml_ode(pkey, tkey))
    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {"rows": rows, "total_runtime_ms": total_ms}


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

    # 3-compartment AML/HSC ODE tests
    hsc_base = simulate_aml_ode("normal_hsc", "baseline")
    hsc_ven = simulate_aml_ode("normal_hsc", "venetoclax")
    assert hsc_base["cv_mode"] == "forward_synth"
    assert hsc_ven["cv_mode"] == "forward_synth" and hsc_ven["dpsi_mv"] >= 134.0

    gln_ven = simulate_aml_ode("aml_gln_mslp", "venetoclax")
    gln_cb = simulate_aml_ode("aml_gln_mslp", "ven_plus_cb839")
    gln_2dg = simulate_aml_ode("aml_gln_mslp", "ven_plus_2dg")
    assert gln_ven["cv_mode"] == "reverse_hydrolysis" and gln_ven["dpsi_mv"] >= 120.0
    assert gln_ven["sucl_mslp_atp"] > 0.2 and gln_ven["succinate_efflux"] > 0.1
    assert gln_cb["dpsi_mv"] < 115.0 and gln_cb["apoptosis_risk"] == "HIGH"
    assert gln_2dg["dpsi_mv"] >= 120.0

    gly_ven = simulate_aml_ode("aml_glycolytic", "venetoclax")
    gly_cb = simulate_aml_ode("aml_glycolytic", "ven_plus_cb839")
    gly_2dg = simulate_aml_ode("aml_glycolytic", "ven_plus_2dg")
    assert gly_ven["ant_mode"] == "import" and gly_ven["cv_mode"] == "reverse_hydrolysis"
    assert gly_ven["dpsi_mv"] >= 120.0 and gly_cb["dpsi_mv"] >= 120.0
    assert gly_2dg["dpsi_mv"] < 115.0 and gly_2dg["apoptosis_risk"] == "HIGH"

    hyb_ven = simulate_aml_ode("aml_hybrid_hypoxic", "venetoclax")
    hyb_dual = simulate_aml_ode("aml_hybrid_hypoxic", "ven_plus_cb839_2dg")
    assert hyb_ven["sdh_mode"] == "reverse_fumarate_red" and hyb_ven["nad_regen_cii"] > 0.1
    assert hyb_dual["dpsi_mv"] < 115.0 and hyb_dual["apoptosis_risk"] == "HIGH"

    idh2_ven = simulate_aml_ode("aml_idh2_mut", "venetoclax")
    assert idh2_ven["sucl_mslp_atp"] < gln_ven["sucl_mslp_atp"]
    assert idh2_ven["dpsi_mv"] < gln_ven["dpsi_mv"]

    gln_resv = simulate_aml_ode("aml_gln_mslp", "ven_plus_resveratrol")
    hsc_resv = simulate_aml_ode("normal_hsc", "ven_plus_resveratrol")
    assert gln_resv["dpsi_mv"] < gln_ven["dpsi_mv"]
    assert hsc_resv["cv_mode"] == "forward_synth" and hsc_resv["apoptosis_risk"] == "LOW"

    hyb_met = simulate_aml_ode("aml_hybrid_hypoxic", "ven_plus_metformin")
    hsc_met = simulate_aml_ode("normal_hsc", "ven_plus_metformin")
    assert hyb_met["ocr"] < hyb_ven["ocr"] and hyb_met["dpsi_mv"] < hyb_ven["dpsi_mv"]
    assert hsc_met["apoptosis_risk"] == "LOW"

    panel = run_aml_panel()
    assert len(panel["rows"]) == 40 and panel["total_runtime_ms"] < 1000.0
    print("ALL SELF-TESTS PASSED")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Mitochondrial Bioenergetics & Warburg-Shift Simulator")
    p.add_argument("--scenario", default="warburg_cancer", choices=list(SCENARIOS.keys()))
    p.add_argument("--aml-ode", action="store_true", help="Run 3-compartment AML/HSC RK4 ODE panel (Seahorse + TMRM)")
    p.add_argument("--edges-json", default=None, help="Optional live edges.json to annotate mapped edge counts")
    p.add_argument("--out-json", default=None)
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return run_self_tests()

    if args.aml_ode:
        panel = run_aml_panel()
        print("# 3-Compartment AML vs. Normal HSC Mitochondrial ODE (Research/Educational Only — NOT Medical Advice)")
        print(f"- **Matrix:** {len(panel['rows'])} RK4 trajectories (`240` steps, `dt=0.05`, pure Python stdlib)")
        print(f"- **Total Compute Time:** {panel['total_runtime_ms']:.2f} ms\n")
        print("| Subtype | Perturbation | OCR | ECAR | ΔΨm (mV) | mSLP ATP | Succ Efflux | CII NAD+ | CV Mode | ANT Mode | SDH Mode | Apoptosis |")
        print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |")
        for r in panel["rows"]:
            print(
                f"| {r['profile']} | {r['perturbation']} | {r['ocr']:.1f} | {r['ecar']:.1f} | {r['dpsi_mv']:.1f} | "
                f"{r['sucl_mslp_atp']:.2f} | {r['succinate_efflux']:.2f} | {r['nad_regen_cii']:.2f} | "
                f"{r['cv_mode']} | {r['ant_mode']} | {r['sdh_mode']} | {r['apoptosis_risk']} |"
            )
        if args.out_json:
            with open(args.out_json, "w", encoding="utf-8") as f:
                json.dump(panel, f, indent=2)
        return 0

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
