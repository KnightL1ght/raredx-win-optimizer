#!/usr/bin/env python3
"""Map Ray Peat bioenergetic lifestyle compounds (including aspirin & B-vitamins) against pequalnp.com edges.json.

Unproven research/educational mapping tool only. Not medical advice.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import os
import sys
import urllib.request

EDGES_URL = "https://data.pequalnp.com/data/desk/raredx/edges.json"
DEFAULT_CHEMBL = r"C:\Users\Andrei\.gemini\antigravity\scratch\rare-diseases\data\release.CHEMBL.jsonl"

COMPOUND_CATALOG: list[dict] = [
    {"key": "aspirin", "cat": "NSAID/Anti-Inflammatory", "ids": ["CHEMBL:CHEMBL25", "UNII:R16CO5Y76E"], "label": "Aspirin"},
    {"key": "thiamine_b1", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL1200941", "CHEMBL:CHEMBL1547", "CHEMBL:CHEMBL1588"], "label": "Thiamine (B1)"},
    {"key": "riboflavin_b2", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL1534", "UNII:TLM2976OFR"], "label": "Riboflavin (B2)"},
    {"key": "niacinamide_b3", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL1140", "UNII:25X51I8RD4", "CHEMBL:CHEMBL573"], "label": "Niacinamide / Niacin (B3)"},
    {"key": "pantothenate_b5", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL1901349"], "label": "Pantothenate (B5)"},
    {"key": "pyridoxine_b6", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL1364", "UNII:KV2JZ1BI6Z"], "label": "Pyridoxine (B6)"},
    {"key": "biotin_b7", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL857", "UNII:6SO6U10H04"], "label": "Biotin (B7)"},
    {"key": "folic_acid_b9", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL1622", "UNII:935E97BOY8"], "label": "Folic Acid (B9)"},
    {"key": "cobalamin_b12", "cat": "B-Vitamins", "ids": ["CHEMBL:CHEMBL1697757", "CHEMBL:CHEMBL2110563", "CHEMBL:CHEMBL2103737", "UNII:BR1SN1JS2W", "UNII:P6YC3EG204"], "label": "Cobalamin (B12)"},
    {"key": "vitamin_k2", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL259223", "UNII:27Y876D139"], "label": "Menatetrenone (Vit K2)"},
    {"key": "vitamin_k1", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL1550"], "label": "Phytonadione (Vit K1)"},
    {"key": "vitamin_k3", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL590"], "label": "Menadione (Vit K3)"},
    {"key": "vitamin_e", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL47", "CHEMBL:CHEMBL1047"], "label": "Alpha-Tocopherol (Vit E)"},
    {"key": "retinol_a", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL986", "UNII:G2SH0XKK91"], "label": "Retinol (Vit A)"},
    {"key": "vitamin_d", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL1042", "UNII:1C6V77QF41", "CHEMBL:CHEMBL846", "UNII:FXC9231JVH"], "label": "Cholecalciferol / Calcitriol (Vit D)"},
    {"key": "coq10", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL454801", "UNII:EJ27X76M46"], "label": "Ubidecarenone (CoQ10)"},
    {"key": "methylene_blue", "cat": "Fat-Soluble & Quinones", "ids": ["CHEMBL:CHEMBL405110", "UNII:8NAP7826UB"], "label": "Methylene Blue"},
    {"key": "liothyronine_t3", "cat": "Thyroid & Steroids", "ids": ["CHEMBL:CHEMBL1201119"], "label": "Liothyronine (T3)"},
    {"key": "progesterone", "cat": "Thyroid & Steroids", "ids": ["CHEMBL:CHEMBL103", "UNII:4G7DS2Q64Y"], "label": "Progesterone"},
    {"key": "pregnenolone", "cat": "Thyroid & Steroids", "ids": ["CHEMBL:CHEMBL253363", "UNII:73R90F7MQ8"], "label": "Pregnenolone"},
    {"key": "dhea", "cat": "Thyroid & Steroids", "ids": ["CHEMBL:CHEMBL90593", "UNII:459AG36T1B"], "label": "DHEA"},
    {"key": "caffeine", "cat": "Bioenergetic Amines/Sugars", "ids": ["CHEMBL:CHEMBL113", "UNII:3G6A5W338E"], "label": "Caffeine"},
    {"key": "glycine", "cat": "Bioenergetic Amines/Sugars", "ids": ["CHEMBL:CHEMBL773", "UNII:TE7660XO1C"], "label": "Glycine"},
    {"key": "taurine", "cat": "Bioenergetic Amines/Sugars", "ids": ["CHEMBL:CHEMBL239243", "UNII:1EQV5MLY3D"], "label": "Taurine"},
    {"key": "sucrose", "cat": "Bioenergetic Amines/Sugars", "ids": ["CHEMBL:CHEMBL253582"], "label": "Sucrose"},
    {"key": "acetazolamide", "cat": "Anti-Serotonin/CO2/Gut", "ids": ["CHEMBL:CHEMBL20", "UNII:O3FX965V0I"], "label": "Acetazolamide"},
    {"key": "cyproheptadine", "cat": "Anti-Serotonin/CO2/Gut", "ids": ["CHEMBL:CHEMBL516", "UNII:2YHB6175DO"], "label": "Cyproheptadine"},
    {"key": "lisuride", "cat": "Anti-Serotonin/CO2/Gut", "ids": ["CHEMBL:CHEMBL157138", "UNII:E0QN3D755O"], "label": "Lisuride"},
    {"key": "bromocriptine", "cat": "Anti-Serotonin/CO2/Gut", "ids": ["CHEMBL:CHEMBL493", "UNII:3A64E3G5ZO"], "label": "Bromocriptine"},
    {"key": "minocycline", "cat": "Anti-Serotonin/CO2/Gut", "ids": ["CHEMBL:CHEMBL1434", "UNII:FYY3R43WGO"], "label": "Minocycline"},
    {"key": "doxycycline", "cat": "Anti-Serotonin/CO2/Gut", "ids": ["CHEMBL:CHEMBL1433", "UNII:334895S862"], "label": "Doxycycline"},
    {"key": "lithium", "cat": "Minerals", "ids": ["CHEMBL:CHEMBL1200826"], "label": "Lithium Carbonate"},
    {"key": "magnesium", "cat": "Minerals", "ids": ["CHEMBL:CHEMBL1200456"], "label": "Magnesium Sulfate"},
    {"key": "calcium", "cat": "Minerals", "ids": ["CHEMBL:CHEMBL1200539"], "label": "Calcium Carbonate"},
    {"key": "zinc", "cat": "Minerals", "ids": ["CHEMBL:CHEMBL1200679"], "label": "Zinc Chloride"},
    {"key": "copper", "cat": "Minerals", "ids": ["CHEMBL:CHEMBL55643"], "label": "Copper"},
    {"key": "selenium", "cat": "Minerals", "ids": ["CHEMBL:CHEMBL1200680"], "label": "Selenium Disulfide"},
]

CANCER_KW = (
    "cancer", "carcinoma", "leukemia", "leukaemia", "lymphoma", "melanoma",
    "sarcoma", "glioma", "glioblastoma", "myeloma", "tumor", "tumour",
    "neoplasm", "blastoma", "mesothelioma", "adenocarcinoma", "osteosarcoma",
)
LEUKEMIA_KW = ("leukemia", "leukaemia", "myelodysplastic")

ID_TO_COMP = {eid: c for c in COMPOUND_CATALOG for eid in c["ids"]}


def is_cancer_name(name: str) -> bool:
    low = (name or "").lower()
    return any(kw in low for kw in CANCER_KW)


def is_leukemia_name(name: str) -> bool:
    low = (name or "").lower()
    return any(kw in low for kw in LEUKEMIA_KW)


def analyze_edges(edges: list[dict]) -> dict:
    """Map Ray Peat compounds to direct/2-hop cancer & other-disease edges plus leukemia landscape."""
    direct_cancer: dict[tuple[str, str, str, str], int] = defaultdict(int)
    direct_other: dict[tuple[str, str, str, str], int] = defaultdict(int)
    drug_targets: dict[str, set[tuple[str, str, str]]] = defaultdict(set)
    target_diseases: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    leukemia_drugs: dict[tuple[str, str], int] = defaultdict(int)
    leukemia_genes: dict[tuple[str, str], int] = defaultdict(int)
    leukemia_subtypes: dict[tuple[str, str], int] = defaultdict(int)
    rp_leukemia_direct = 0

    for e in edges:
        sid = e.get("subject") or ""
        oid = e.get("object") or ""
        if isinstance(sid, dict):
            sname = sid.get("label") or sid.get("name") or ""
            sid = sid.get("id", "")
        else:
            sname = e.get("subject_name") or e.get("subject_label") or sid
        if isinstance(oid, dict):
            oname = oid.get("label") or oid.get("name") or ""
            oid = oid.get("id", "")
        else:
            oname = e.get("object_name") or e.get("object_label") or ""
        pred = (e.get("predicate") or e.get("relation") or "").replace("biolink:", "")

        if oid.startswith(("MONDO:", "ORPHA:")) and is_leukemia_name(oname):
            leukemia_subtypes[(oid, oname)] += 1
            if sid.startswith(("UNIPROT:", "HGNC:", "ENSEMBL:")):
                leukemia_genes[(sid, sname)] += 1
            else:
                leukemia_drugs[(sid, sname)] += 1

        comp = ID_TO_COMP.get(sid)
        if comp:
            if oid.startswith(("MONDO:", "ORPHA:")):
                row_key = (comp["key"], pred, oid, oname)
                if is_cancer_name(oname):
                    direct_cancer[row_key] += 1
                else:
                    direct_other[row_key] += 1
                if is_leukemia_name(oname):
                    rp_leukemia_direct += 1
            elif oid.startswith(("UNIPROT:", "HGNC:", "ENSEMBL:")):
                drug_targets[comp["key"]].add((oid, oname, pred))

        if sid.startswith(("UNIPROT:", "HGNC:", "ENSEMBL:")) and oid.startswith(("MONDO:", "ORPHA:")):
            target_diseases[sid].append((oid, oname, pred))

    hop2_cancer: dict[tuple[str, str, str, str, str], int] = defaultdict(int)
    hop2_other: dict[tuple[str, str, str, str, str], int] = defaultdict(int)
    rp_leukemia_hop2 = 0
    for ckey, tset in drug_targets.items():
        for tid, tname, dpred in tset:
            for did, dname, gpred in target_diseases.get(tid, []):
                k2 = (ckey, tid, tname, did, dname)
                if is_cancer_name(dname):
                    hop2_cancer[k2] += 1
                else:
                    hop2_other[k2] += 1
                if is_leukemia_name(dname):
                    rp_leukemia_hop2 += 1

    per_compound: dict[str, dict] = {}
    for c in COMPOUND_CATALOG:
        k = c["key"]
        dc = [(p, oid, nm, cnt) for (ck, p, oid, nm), cnt in direct_cancer.items() if ck == k]
        do = [(p, oid, nm, cnt) for (ck, p, oid, nm), cnt in direct_other.items() if ck == k]
        hc = [(tid, tnm, did, dnm, cnt) for (ck, tid, tnm, did, dnm), cnt in hop2_cancer.items() if ck == k]
        ho = [(tid, tnm, did, dnm, cnt) for (ck, tid, tnm, did, dnm), cnt in hop2_other.items() if ck == k]
        per_compound[k] = {
            "label": c["label"],
            "cat": c["cat"],
            "primary_id": c["ids"][0],
            "direct_cancer": sorted(dc, key=lambda x: -x[3]),
            "direct_other": sorted(do, key=lambda x: -x[3]),
            "hop2_cancer": sorted(hc, key=lambda x: -x[4]),
            "hop2_other": sorted(ho, key=lambda x: -x[4]),
            "n_targets": len(drug_targets.get(k, set())),
        }

    return {
        "total_edges": len(edges),
        "direct_cancer_edges": sum(direct_cancer.values()),
        "direct_other_edges": sum(direct_other.values()),
        "hop2_cancer_paths": len(hop2_cancer),
        "hop2_other_paths": len(hop2_other),
        "per_compound": per_compound,
        "leukemia": {
            "direct_drug_edges": sum(leukemia_drugs.values()),
            "direct_gene_edges": sum(leukemia_genes.values()),
            "unique_subtypes": len(leukemia_subtypes),
            "top_drugs": sorted(((cnt, sid, nm) for (sid, nm), cnt in leukemia_drugs.items()), reverse=True)[:10],
            "top_genes": sorted(((cnt, sid, nm) for (sid, nm), cnt in leukemia_genes.items()), reverse=True)[:10],
            "top_subtypes": sorted(((cnt, oid, nm) for (oid, nm), cnt in leukemia_subtypes.items()), reverse=True)[:10],
            "rp_direct_edges": rp_leukemia_direct,
            "rp_hop2_paths": rp_leukemia_hop2,
        },
    }


def render_markdown(res: dict) -> str:
    lines = [
        "# Ray Peat Lifestyle Compounds vs. pequalnp.com Rare Diseases Map",
        "> Unproven research/educational mapping only. Not medical advice.",
        "",
        f"- **Live `edges.json` scanned:** {res['total_edges']} agreed edges",
        f"- **Direct Ray Peat -> Cancer edges:** {res['direct_cancer_edges']} (2-hop Target -> Cancer paths: {res['hop2_cancer_paths']})",
        f"- **Direct Ray Peat -> Other Disease edges:** {res['direct_other_edges']} (2-hop Target -> Other paths: {res['hop2_other_paths']})",
        "",
        "## Mapped Compounds (Active in `edges.json`)",
        "| Compound | Category | Primary ID | Direct Cancer | 2-Hop Cancer | Direct Other | 2-Hop Other | Top Diseases |",
        "| --- | --- | --- | -: | -: | -: | -: | --- |",
    ]
    unmapped = []
    for c in COMPOUND_CATALOG:
        info = res["per_compound"][c["key"]]
        dc_n = sum(x[3] for x in info["direct_cancer"])
        do_n = sum(x[3] for x in info["direct_other"])
        hc_n = len(info["hop2_cancer"])
        ho_n = len(info["hop2_other"])
        if dc_n + do_n + hc_n + ho_n + info["n_targets"] == 0:
            unmapped.append(f"{info['label']} (`{info['primary_id']}`)")
            continue
        top = [f"{x[2]} ({x[3]}x)" for x in info["direct_cancer"][:2]]
        if not top:
            top = [f"{x[3]} (via {x[1]})" for x in info["hop2_cancer"][:2]]
        if not top:
            top = [f"{x[2]} ({x[3]}x)" for x in info["direct_other"][:2]]
        lines.append(
            f"| {info['label']} | {info['cat']} | `{info['primary_id']}` | {dc_n} | {hc_n} | {do_n} | {ho_n} | {', '.join(top) or '-'} |"
        )
    leuk = res.get("leukemia") or {}
    top_drugs = ", ".join(f"{nm or sid} (`{sid}`, {cnt}x)" for cnt, sid, nm in leuk.get("top_drugs", [])[:5]) or "None"
    top_genes = ", ".join(f"{nm or sid} (`{sid}`, {cnt}x)" for cnt, sid, nm in leuk.get("top_genes", [])[:5]) or "None"
    top_subs = ", ".join(f"{nm} (`{oid}`, {cnt}x)" for cnt, oid, nm in leuk.get("top_subtypes", [])[:5]) or "None"
    lines.extend([
        "",
        "## Leukemia Landscape",
        f"- **Direct drug -> leukemia edges:** {leuk.get('direct_drug_edges', 0)}",
        f"- **Direct gene -> leukemia edges:** {leuk.get('direct_gene_edges', 0)}",
        f"- **Distinct leukemia / MDS entities:** {leuk.get('unique_subtypes', 0)}",
        f"- **Ray Peat <-> leukemia direct / 2-hop links:** {leuk.get('rp_direct_edges', 0)} / {leuk.get('rp_hop2_paths', 0)}",
        f"- **Top leukemia drugs:** {top_drugs}",
        f"- **Top leukemia targets/genes:** {top_genes}",
        f"- **Top subtypes:** {top_subs}",
        "",
        f"## Unmapped Ray Peat Panel in Pinned ChEMBL ({len(unmapped)} gaps)",
        ", ".join(unmapped) if unmapped else "None",
    ])
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    synth = [
        {"subject": "CHEMBL:CHEMBL25", "predicate": "biolink:treats_or_applied_or_studied_to_treat", "object": "MONDO:0005575", "object_name": "colorectal cancer"},
        {"subject": "CHEMBL:CHEMBL20", "predicate": "biolink:treats_or_applied_or_studied_to_treat", "object": "MONDO:0007432", "object_name": "CADASIL"},
        {"subject": "CHEMBL:CHEMBL516", "predicate": "biolink:affects", "object": "UNIPROT:P05231", "object_name": "IL6"},
        {"subject": "UNIPROT:P05231", "predicate": "biolink:associated_with", "object": "MONDO:0005086", "object_name": "renal cell carcinoma"},
        {"subject": "UNIPROT:P05231", "predicate": "biolink:associated_with", "object": "MONDO:0011429", "object_name": "juvenile idiopathic arthritis"},
        {"subject": "CHEMBL:CHEMBL941", "subject_name": "imatinib", "predicate": "biolink:treats_or_applied_or_studied_to_treat", "object": "MONDO:0011996", "object_name": "chronic myeloid leukemia"},
    ]
    res = analyze_edges(synth)
    assert res["direct_cancer_edges"] == 1
    assert res["direct_other_edges"] == 1
    assert res["hop2_cancer_paths"] == 1
    assert res["hop2_other_paths"] == 1
    assert res["leukemia"]["direct_drug_edges"] == 1
    md = render_markdown(res)
    assert "Aspirin" in md and "colorectal cancer" in md and "renal cell carcinoma" in md
    assert "## Leukemia Landscape" in md and "imatinib" in md
    print("ALL SELF-TESTS PASSED")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Map Ray Peat compounds against pequalnp.com edges.json")
    p.add_argument("--edges", default=None, help="Path to local edges.json")
    p.add_argument("--fetch", action="store_true", help="Fetch live edges.json from data.pequalnp.com")
    p.add_argument("--out-md", default=None, help="Write markdown report to file")
    p.add_argument("--out-json", default=None, help="Write JSON summary to file")
    p.add_argument("--self-test", action="store_true", help="Run offline unit self-tests")
    args = p.parse_args()

    if args.self_test:
        return run_self_tests()
    if args.edges:
        with open(args.edges, "r", encoding="utf-8") as f:
            edges_data = json.load(f)
    elif args.fetch:
        req = urllib.request.Request(
            EDGES_URL,
            headers={"User-Agent": "raredx-win-optimizer (+https://github.com/KnightL1ght/raredx-win-optimizer)"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            edges_data = json.loads(resp.read().decode("utf-8"))
    else:
        print("Provide --edges <path> or --fetch (or --self-test)", file=sys.stderr)
        return 1

    edges = edges_data.get("edges", []) if isinstance(edges_data, dict) else edges_data
    res = analyze_edges(edges)
    md = render_markdown(res)
    print(md)
    if args.out_md:
        with open(args.out_md, "w", encoding="utf-8") as f:
            f.write(md)
    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
