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

DEFAULT_DATA_DIR = r"C:\Users\Andrei\.gemini\antigravity\scratch\rare-diseases\data"
AML_IDS = {"MONDO:0018874"}
APL_IDS = {"MONDO:0012883"}

# Curated mitochondrial, glutamine, TCA/mSLP, OXPHOS/CV/ANT, redox, and apoptotic regulators
# Mapping: entity_id -> (symbol, pathway_group, ode_twin_axis)
MITO_GLUTAMINE_GENES: dict[str, tuple[str, str, str]] = {
    "UNIPROT:P48735": ("IDH2", "glutamine_mslp_tca", "Mitochondrial NADP+ IDH2 <-> alpha-KG / SUCL mSLP"),
    "UNIPROT:O75874": ("IDH1", "glutamine_mslp_tca", "Cytosolic IDH1 <-> alpha-KG / 2-HG redox pool"),
    "UNIPROT:O94925": ("GLS", "glutamine_mslp_tca", "Glutaminase (CB-839 target -> Gln->Glu->alpha-KG)"),
    "UNIPROT:P00367": ("GLUD1", "glutamine_mslp_tca", "Glutamate dehydrogenase -> alpha-KG entry"),
    "UNIPROT:P53597": ("SUCLG1", "glutamine_mslp_tca", "SUCL alpha subunit (matrix SLP ATP)"),
    "UNIPROT:Q96I99": ("SUCLG2", "glutamine_mslp_tca", "SUCL GTP beta subunit (matrix SLP)"),
    "UNIPROT:Q9P2R7": ("SUCLA2", "glutamine_mslp_tca", "SUCL ATP beta subunit (matrix SLP)"),
    "UNIPROT:Q02218": ("OGDH", "glutamine_mslp_tca", "alpha-KGDH (feeds SUCL mSLP, consumes NAD+)"),
    "UNIPROT:Q15758": ("SLC1A5", "glutamine_mslp_tca", "ASCT2 glutamine importer"),
    "UNIPROT:P31040": ("SDHA", "etc_oxphos_cv_ant", "Complex II flavoprotein (fwd/rev fumarate reduction)"),
    "UNIPROT:P21912": ("SDHB", "etc_oxphos_cv_ant", "Complex II Fe-S subunit"),
    "UNIPROT:Q99643": ("SDHC", "etc_oxphos_cv_ant", "Complex II membrane anchor"),
    "UNIPROT:O14521": ("SDHD", "etc_oxphos_cv_ant", "Complex II membrane anchor"),
    "UNIPROT:Q9UII2": ("ATP5IF1", "etc_oxphos_cv_ant", "IF1 endogenous blocker of reverse CV hydrolysis"),
    "UNIPROT:P12235": ("SLC25A4", "etc_oxphos_cv_ant", "ANT1 mitochondrial ATP/ADP translocase"),
    "UNIPROT:P05141": ("SLC25A5", "etc_oxphos_cv_ant", "ANT2 glycolytic ATP importer -> reverse CV"),
    "UNIPROT:P12236": ("SLC25A6", "etc_oxphos_cv_ant", "ANT3 mitochondrial ATP/ADP translocase"),
    "UNIPROT:P99999": ("CYCS", "etc_oxphos_cv_ant", "Cytochrome c (Complex III->IV & apoptosome)"),
    "UNIPROT:P25874": ("UCP1", "etc_oxphos_cv_ant", "Mitochondrial uncoupling protein 1 (dPsi relief)"),
    "UNIPROT:P49675": ("STAR", "etc_oxphos_cv_ant", "StAR mitochondrial cholesterol transporter -> pregnenolone"),
    "UNIPROT:P08559": ("PDHA1", "etc_oxphos_cv_ant", "PDH E1 alpha (glucose->acetyl-CoA OXPHOS entry)"),
    "UNIPROT:P10415": ("BCL2", "mito_apoptosis_bcl2", "BCL-2 (Venetoclax target; OXPHOS/LSC survival)"),
    "UNIPROT:Q07820": ("MCL1", "mito_apoptosis_bcl2", "MCL-1 (Venetoclax resistance / mito outer membrane)"),
    "UNIPROT:Q07817": ("BCL2L1", "mito_apoptosis_bcl2", "BCL-XL (mito anti-apoptotic buffer)"),
    "UNIPROT:Q16548": ("BCL2A1", "mito_apoptosis_bcl2", "BCL2A1/BFL1 (AML Venetoclax resistance)"),
    "UNIPROT:P04637": ("TP53", "mito_apoptosis_bcl2", "p53 (TIGAR/SCO2/BAX mitochondrial apoptosis)"),
    "UNIPROT:P42345": ("MTOR", "nutrient_sensing_metabolic", "mTOR (Gln anaplerosis, OXPHOS, glycolysis hub)"),
    "UNIPROT:P54646": ("PRKAA2", "nutrient_sensing_metabolic", "AMPK alpha-2 (metformin/OXPHOS stress sensor)"),
    "UNIPROT:Q9UNQ0": ("ABCG2", "nutrient_sensing_metabolic", "BCRP efflux pump (drug & porphyrin/heme transport)"),
    "UNIPROT:P31749": ("AKT1", "nutrient_sensing_metabolic", "AKT1 (Warburg/HK2 glycolytic survival drive)"),
    "UNIPROT:Q14145": ("KEAP1", "redox_gsh_ros", "KEAP1/NRF2 redox sensor -> GSH/SLC7A11/Gln demand"),
    "UNIPROT:P10768": ("ESD", "redox_gsh_ros", "S-formylglutathione hydrolase (GSH redox detox)"),
    "UNIPROT:P36969": ("GPX4", "redox_gsh_ros", "Glutathione peroxidase 4 (ferroptosis/lipid ROS)"),
    "UNIPROT:P48506": ("GCLC", "redox_gsh_ros", "Glutamate-cysteine ligase (GSH synthesis from Glu)"),
    "UNIPROT:Q16881": ("TXNRD1", "redox_gsh_ros", "Thioredoxin reductase 1 (auranofin ROS target)"),
    "UNIPROT:Q9UPY5": ("SLC7A11", "redox_gsh_ros", "xCT cystine/glutamate antiporter (Gln->Glu drain)"),
    "UNIPROT:P09601": ("HMOX1", "redox_gsh_ros", "Heme oxygenase 1 (oxidative stress / Fe-heme)"),
    "UNIPROT:Q12778": ("FOXO1", "nutrient_sensing_metabolic", "FOXO1 (metabolic/OXPHOS transcriptional switch)"),
}

# Metabolic / mitochondrial / bioenergetic drugs or metabolites relevant to AML/APL/leukemia
MITO_GLUTAMINE_DRUGS: dict[str, tuple[str, str, str]] = {
    "CHEMBL:CHEMBL3137309": ("venetoclax", "mito_apoptosis_bcl2", "BCL-2 inhibitor -> collapses LSC OXPHOS / ETC"),
    "CHEMBL:CHEMBL5483015": ("arsenic trioxide", "redox_gsh_ros", "Mitochondrial ROS/GSH/PML-RARA + Complex/thioredoxin stress"),
    "CHEMBL:CHEMBL165": ("resveratrol", "nutrient_sensing_metabolic", "SIRT1/AMPK/PGC-1a + HMOX1/FOXO1/KCNMA1 modulator"),
    "CHEMBL:CHEMBL112570": ("cholesterol", "etc_oxphos_cv_ant", "StAR mitochondrial substrate -> pregnenolone/progesterone"),
    "CHEMBL:CHEMBL550348": ("deferasirox", "redox_gsh_ros", "Iron chelator (Fe-S ETC cluster & Fenton ROS depletion)"),
    "CHEMBL:CHEMBL109": ("valproic acid", "etc_oxphos_cv_ant", "Branched-chain FA / HDACi (modulates beta-ox & CoA)"),
    "CHEMBL:CHEMBL1431": ("metformin", "etc_oxphos_cv_ant", "Complex I mild inhibitor / AMPK / mTOR suppressor"),
    "CHEMBL:CHEMBL288441": ("gallic acid", "redox_gsh_ros", "Polyphenol redox / ABCG2 modulator"),
    "CHEMBL:CHEMBL27": ("propranolol", "nutrient_sensing_metabolic", "Beta-blocker / mTOR & lipolysis suppressor"),
    "CHEMBL:CHEMBL140": ("curcumin", "redox_gsh_ros", "TP53/NF-kB/ROS bioenergetic modulator"),
    "CHEMBL:CHEMBL50": ("quercetin", "redox_gsh_ros", "Flavonoid TP53 / mitochondrial redox modulator"),
    "CHEMBL:CHEMBL413": ("sirolimus", "nutrient_sensing_metabolic", "mTORC1 inhibitor (suppresses Warburg/anabolic flux)"),
    "CHEMBL:CHEMBL1908360": ("everolimus", "nutrient_sensing_metabolic", "mTORC1 inhibitor"),
}

# Chemical/pathway relatives of COMPOUND_CATALOG (distinct from exact catalog ID matches!)
RAY_PEAT_RELATED_FAMILIES: dict[str, tuple[str, str]] = {
    "CHEMBL:CHEMBL38": ("Retinol (Vit A) / Retinoid family", "tretinoin (ATRA) — active retinoic acid metabolite"),
    "UNIPROT:P10276": ("Retinol (Vit A) / Retinoid receptor axis", "RARA nuclear receptor"),
    "UNIPROT:P13631": ("Retinol (Vit A) / Retinoid receptor axis", "RARG nuclear receptor"),
    "CHEMBL:CHEMBL112570": ("Pregnenolone / Progesterone / DHEA precursor", "cholesterol (StAR mito steroid precursor)"),
}

CANCER_KW = (
    "cancer", "carcinoma", "leukemia", "leukaemia", "lymphoma", "melanoma",
    "sarcoma", "glioma", "glioblastoma", "myeloma", "tumor", "tumour",
    "neoplasm", "blastoma", "mesothelioma", "adenocarcinoma", "osteosarcoma",
)
LEUKEMIA_KW = ("leukemia", "leukaemia", "myelodysplastic")

ID_TO_COMP = {eid: c for c in COMPOUND_CATALOG for eid in c["ids"]}


def load_release_labels(data_dir: str | None) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Load canonical labels and synonyms from pinned release.*.jsonl if available (0 LLM tokens)."""
    labels: dict[str, str] = {}
    syns: dict[str, list[str]] = {}
    if not data_dir or not os.path.isdir(data_dir):
        return labels, syns
    for fn in sorted(os.listdir(data_dir)):
        if not (fn.startswith("release.") and fn.endswith(".jsonl")):
            continue
        path = os.path.join(data_dir, fn)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                for raw_ln in f:
                    if not raw_ln.strip():
                        continue
                    row = json.loads(raw_ln)
                    eid = row.get("id")
                    if eid:
                        labels[eid] = row.get("label") or ""
                        syns[eid] = row.get("synonyms") or []
        except Exception:
            continue
    return labels, syns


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


def _edge_nodes(e: dict, labels: dict[str, str] | None = None) -> tuple[str, str, str, str, str]:
    """Normalize (subject_id, subject_name, pred, object_id, object_name) from an edges.json record."""
    lbl_map = labels or {}
    sid_raw = e.get("subject") or ""
    oid_raw = e.get("object") or ""
    if isinstance(sid_raw, dict):
        sid = sid_raw.get("id", "")
        sname = sid_raw.get("label") or sid_raw.get("name") or lbl_map.get(sid, "") or sid
    else:
        sid = sid_raw
        sname = e.get("subject_name") or e.get("subject_label") or lbl_map.get(sid, "") or sid
    if isinstance(oid_raw, dict):
        oid = oid_raw.get("id", "")
        oname = oid_raw.get("label") or oid_raw.get("name") or lbl_map.get(oid, "") or oid
    else:
        oid = oid_raw
        oname = e.get("object_name") or e.get("object_label") or lbl_map.get(oid, "") or oid
    pred = (e.get("predicate") or e.get("relation") or "").replace("biolink:", "")
    return sid, sname, pred, oid, oname


def mine_leukemia_subgraph(edges: list[dict], data_dir: str | None = None) -> dict:
    """Mine AML, APL, and all leukemia edges against Ray Peat compounds and mitochondrial/glutamine targets."""
    labels, _ = load_release_labels(data_dir)
    disease_counts: dict[tuple[str, str], int] = defaultdict(int)
    aml_apl_drugs: dict[tuple[str, str], dict] = {}
    aml_apl_genes: dict[tuple[str, str], dict] = {}
    all_leuk_drugs: dict[tuple[str, str], int] = defaultdict(int)
    all_leuk_genes: dict[tuple[str, str], int] = defaultdict(int)
    gene_to_leuk: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    drug_to_target: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    target_to_drug: dict[str, list[tuple[str, str, str]]] = defaultdict(list)

    rp_direct_leuk: list[dict] = []
    rp_family_hits: dict[tuple[str, str, str], dict] = {}

    for e in edges:
        sid, sname, pred, oid, oname = _edge_nodes(e, labels)
        is_target = oid.startswith(("UNIPROT:", "HGNC:", "ENSEMBL:"))
        is_gene_subj = sid.startswith(("UNIPROT:", "HGNC:", "ENSEMBL:"))

        if is_target and not sid.startswith(("MONDO:", "ORPHA:")):
            drug_to_target[sid].append((oid, oname, pred))
            target_to_drug[oid].append((sid, sname, pred))

        if not (oid.startswith(("MONDO:", "ORPHA:")) and is_leukemia_name(oname)):
            continue

        disease_counts[(oid, oname)] += 1
        if is_gene_subj:
            all_leuk_genes[(sid, sname)] += 1
            gene_to_leuk[sid].append((oid, oname, pred))
        else:
            all_leuk_drugs[(sid, sname)] += 1

        comp = ID_TO_COMP.get(sid)
        if comp:
            rp_direct_leuk.append({
                "compound": comp["label"],
                "subject": sid,
                "predicate": pred,
                "disease_id": oid,
                "disease": oname,
            })

        if oid in AML_IDS or oid in APL_IDS:
            cohort = "AML" if oid in AML_IDS else "APL"
            if sid in RAY_PEAT_RELATED_FAMILIES:
                fam, desc = RAY_PEAT_RELATED_FAMILIES[sid]
                fkey = (sid, fam, oid)
                rec = rp_family_hits.setdefault(fkey, {
                    "id": sid, "name": sname, "family": fam, "note": desc,
                    "disease_id": oid, "disease": oname, "edges": 0, "predicates": [],
                })
                rec["edges"] += 1
                if pred not in rec["predicates"]:
                    rec["predicates"].append(pred)

            bucket = aml_apl_genes if is_gene_subj else aml_apl_drugs
            entry = bucket.setdefault((sid, sname), {
                "id": sid, "name": sname, "aml_edges": 0, "apl_edges": 0, "predicates": [],
            })
            if cohort == "AML":
                entry["aml_edges"] += 1
            else:
                entry["apl_edges"] += 1
            if pred not in entry["predicates"]:
                entry["predicates"].append(pred)

    # Exact Ray Peat 2-hop -> any leukemia
    rp_hop2_leuk: list[dict] = []
    seen_rp2: set[tuple[str, str, str]] = set()
    for c in COMPOUND_CATALOG:
        for cid in c["ids"]:
            for tid, tname, qp in drug_to_target.get(cid, []):
                for did, dname, qg in gene_to_leuk.get(tid, []):
                    k2 = (c["key"], tid, did)
                    if k2 not in seen_rp2:
                        seen_rp2.add(k2)
                        rp_hop2_leuk.append({
                            "compound": c["label"],
                            "drug_id": cid,
                            "target_id": tid,
                            "target": tname,
                            "drug_pred": qp,
                            "disease_id": did,
                            "disease": dname,
                            "gene_pred": qg,
                        })

    # Mitochondrial/Glutamine gene hits in AML/APL + incoming drugs across whole map
    mito_gene_hits: list[dict] = []
    mito_gene_other_leuk: list[dict] = []
    for gid, (sym, cat, axis) in MITO_GLUTAMINE_GENES.items():
        leuk_links = gene_to_leuk.get(gid, [])
        aml_n = sum(1 for did, _, _ in leuk_links if did in AML_IDS)
        apl_n = sum(1 for did, _, _ in leuk_links if did in APL_IDS)
        other_leuk_n = len(leuk_links) - aml_n - apl_n
        drugs_all = sorted({f"{snm or sid} ({p})" for sid, snm, p in target_to_drug.get(gid, [])})
        rec = {
            "id": gid,
            "symbol": sym,
            "category": cat,
            "ode_twin_axis": axis,
            "aml_edges": aml_n,
            "apl_edges": apl_n,
            "other_leuk_edges": other_leuk_n,
            "incoming_modulators_count": len(target_to_drug.get(gid, [])),
            "incoming_modulators": drugs_all[:12],
        }
        if aml_n + apl_n > 0:
            mito_gene_hits.append(rec)
        elif other_leuk_n > 0 or target_to_drug.get(gid):
            mito_gene_other_leuk.append(rec)

    mito_gene_hits.sort(key=lambda r: (-(r["aml_edges"] + r["apl_edges"]), -r["incoming_modulators_count"], r["symbol"]))
    mito_gene_other_leuk.sort(key=lambda r: (-r["other_leuk_edges"], -r["incoming_modulators_count"], r["symbol"]))

    # Mitochondrial/bioenergetic drug hits directly on AML/APL OR 2-hop via gene -> AML/APL
    aml_apl_target_ids = {k[0] for k in aml_apl_genes}
    mito_drug_hits: list[dict] = []
    for did, (dlabel, cat, mech) in MITO_GLUTAMINE_DRUGS.items():
        direct_aml = sum(1 for (eid, _), info in aml_apl_drugs.items() if eid == did and info["aml_edges"] > 0 for _ in range(info["aml_edges"]))
        direct_apl = sum(1 for (eid, _), info in aml_apl_drugs.items() if eid == did and info["apl_edges"] > 0 for _ in range(info["apl_edges"]))
        bridges = sorted({
            f"{tname} ({tid}) -> {'AML/APL'}"
            for tid, tname, _ in drug_to_target.get(did, [])
            if tid in aml_apl_target_ids
        })
        all_targets = sorted({f"{tname}" for _, tname, _ in drug_to_target.get(did, [])})
        if direct_aml + direct_apl > 0 or bridges:
            mito_drug_hits.append({
                "id": did,
                "name": dlabel,
                "category": cat,
                "ode_mechanism": mech,
                "aml_edges": direct_aml,
                "apl_edges": direct_apl,
                "hop2_aml_apl_bridges": bridges,
                "all_targets_in_map": all_targets[:8],
            })
    mito_drug_hits.sort(key=lambda r: (-(r["aml_edges"] + r["apl_edges"]), -len(r["hop2_aml_apl_bridges"]), r["name"]))

    # Twin coverage gaps: ODE axes with 0 AML/APL edges
    twin_gaps = [
        {"id": gid, "symbol": sym, "category": cat, "ode_twin_axis": axis}
        for gid, (sym, cat, axis) in MITO_GLUTAMINE_GENES.items()
        if not any(d in AML_IDS or d in APL_IDS for d, _, _ in gene_to_leuk.get(gid, []))
    ]

    aml_total = sum(cnt for (did, _), cnt in disease_counts.items() if did in AML_IDS)
    apl_total = sum(cnt for (did, _), cnt in disease_counts.items() if did in APL_IDS)
    return {
        "total_edges": len(edges),
        "leukemia_total_edges": sum(disease_counts.values()),
        "aml_edges": aml_total,
        "apl_edges": apl_total,
        "aml_apl_combined_edges": aml_total + apl_total,
        "unique_aml_apl_drugs": len(aml_apl_drugs),
        "unique_aml_apl_genes": len(aml_apl_genes),
        "unique_leukemia_diseases": len(disease_counts),
        "top_diseases": sorted(((cnt, did, dnm) for (did, dnm), cnt in disease_counts.items()), reverse=True),
        "rp_direct_leukemia": rp_direct_leuk,
        "rp_hop2_leukemia": rp_hop2_leuk,
        "rp_related_family_hits": sorted(rp_family_hits.values(), key=lambda r: -r["edges"]),
        "mito_gene_aml_apl_hits": mito_gene_hits,
        "mito_gene_other_leuk_or_map": mito_gene_other_leuk,
        "mito_drug_aml_apl_hits": mito_drug_hits,
        "twin_zero_edge_gaps": twin_gaps,
    }


def render_leukemia_markdown(res: dict) -> str:
    """Render concise markdown report of the AML/APL & leukemia mitochondrial/Ray Peat mining run."""
    lines = [
        "# Leukemia Subgraph Mining: Ray Peat & Mitochondrial/Glutamine Twin Filter",
        "> Research & knowledge-graph analysis only. Not medical advice.",
        "",
        f"- **Live `edges.json` scanned:** {res['total_edges']} total agreed edges",
        f"- **All Leukemia / MDS edges:** {res['leukemia_total_edges']} across {res['unique_leukemia_diseases']} disease entities",
        f"- **AML (`MONDO:0018874`) + APL (`MONDO:0012883`):** {res['aml_edges']} AML + {res['apl_edges']} APL = **{res['aml_apl_combined_edges']} edges** ({res['unique_aml_apl_drugs']} drugs, {res['unique_aml_apl_genes']} genes/targets)",
        f"- **Exact `COMPOUND_CATALOG` Ray Peat -> Leukemia:** {len(res['rp_direct_leukemia'])} direct / {len(res['rp_hop2_leukemia'])} 2-hop paths",
        f"- **Ray Peat Related Bioenergetic Families in AML/APL:** {len(res['rp_related_family_hits'])} entries",
        "",
        "## 1. Ray Peat Bioenergetic Relatives in AML / APL",
        "| Entity | ID | AML/APL Disease | Edges | Family Link |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for r in res["rp_related_family_hits"]:
        lines.append(f"| {r['name']} | `{r['id']}` | {r['disease']} | {r['edges']} | {r['family']} ({r['note']}) |")

    lines.extend([
        "",
        "## 2. Mitochondrial / Glutamine / Redox Targets Direct in AML & APL",
        "| Gene | ID | Category | AML | APL | Incoming Map Modulators | ODE Twin Axis |",
        "| --- | --- | --- | ---: | ---: | --- | --- |",
    ])
    for g in res["mito_gene_aml_apl_hits"]:
        mods = ", ".join(g["incoming_modulators"][:4]) or "0 in map"
        lines.append(
            f"| {g['symbol']} | `{g['id']}` | {g['category']} | {g['aml_edges']} | {g['apl_edges']} | {mods} ({g['incoming_modulators_count']}) | {g['ode_twin_axis']} |"
        )

    lines.extend([
        "",
        "## 3. Mitochondrial / Metabolic Drug Hits (Direct AML/APL or 2-Hop Bridge)",
        "| Compound | ID | Category | AML | APL | 2-Hop AML/APL Bridges | ODE Mechanism |",
        "| --- | --- | --- | ---: | ---: | --- | --- |",
    ])
    for d in res["mito_drug_aml_apl_hits"]:
        br = ", ".join(d["hop2_aml_apl_bridges"]) or "-"
        lines.append(
            f"| {d['name']} | `{d['id']}` | {d['category']} | {d['aml_edges']} | {d['apl_edges']} | {br} | {d['ode_mechanism']} |"
        )

    lines.extend([
        "",
        "## 4. Other Leukemia / Whole-Map Mito Genes (`0` direct AML/APL edges yet)",
    ])
    for g in res["mito_gene_other_leuk_or_map"]:
        mods = ", ".join(g["incoming_modulators"][:3]) or "-"
        lines.append(f"- **{g['symbol']}** (`{g['id']}`): other_leuk={g['other_leuk_edges']}, whole_map_modulators={g['incoming_modulators_count']} [{mods}] — {g['ode_twin_axis']}")

    gaps = ", ".join(f"{g['symbol']} (`{g['id']}`)" for g in res["twin_zero_edge_gaps"])
    lines.extend([
        "",
        f"## 5. AML ODE Twin Coverage Gaps ({len(res['twin_zero_edge_gaps'])} unmapped nodes in AML/APL)",
        gaps,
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

    synth_aml = synth + [
        {"subject": "UNIPROT:P48735", "subject_name": "IDH2", "predicate": "biolink:associated_with", "object": "MONDO:0018874", "object_name": "acute myeloid leukemia"},
        {"subject": "UNIPROT:P42345", "subject_name": "MTOR", "predicate": "biolink:associated_with", "object": "MONDO:0018874", "object_name": "acute myeloid leukemia"},
        {"subject": "CHEMBL:CHEMBL1431", "subject_name": "metformin", "predicate": "biolink:affects", "object": "UNIPROT:P42345", "object_name": "MTOR"},
        {"subject": "CHEMBL:CHEMBL38", "subject_name": "tretinoin", "predicate": "biolink:treats_or_applied_or_studied_to_treat", "object": "MONDO:0012883", "object_name": "acute promyelocytic leukemia"},
        {"subject": "CHEMBL:CHEMBL3137309", "subject_name": "venetoclax", "predicate": "biolink:treats_or_applied_or_studied_to_treat", "object": "MONDO:0018874", "object_name": "acute myeloid leukemia"},
    ]
    mres = mine_leukemia_subgraph(synth_aml, data_dir=None)
    assert mres["aml_edges"] == 3 and mres["apl_edges"] == 1
    assert any(g["symbol"] == "IDH2" for g in mres["mito_gene_aml_apl_hits"])
    assert any(d["name"] == "metformin" and d["hop2_aml_apl_bridges"] for d in mres["mito_drug_aml_apl_hits"])
    assert any(f["id"] == "CHEMBL:CHEMBL38" for f in mres["rp_related_family_hits"])
    mmd = render_leukemia_markdown(mres)
    assert "# Leukemia Subgraph Mining" in mmd and "IDH2" in mmd and "metformin" in mmd
    print("ALL SELF-TESTS PASSED")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Map Ray Peat compounds against pequalnp.com edges.json")
    p.add_argument("--edges", default=None, help="Path to local edges.json")
    p.add_argument("--fetch", action="store_true", help="Fetch live edges.json from data.pequalnp.com")
    p.add_argument("--leukemia-mine", action="store_true", help="Mine AML/APL & leukemia against Ray Peat & mito/glutamine targets")
    p.add_argument("--data-dir", default=DEFAULT_DATA_DIR, help="Path to rare-diseases/data directory for release.*.jsonl labels")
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
    if args.leukemia_mine:
        res = mine_leukemia_subgraph(edges, data_dir=args.data_dir)
        md = render_leukemia_markdown(res)
    else:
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
