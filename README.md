# raredx-win-optimizer

Windows-native Python 3.13 client (`rare_win.py`), 0-token `EXTRACT` pre-solver (`fast_extract.py`), Taguchi $L_4(2^3)$ token-efficiency analyzer (`analyze_taguchi.py`), Ray Peat & leukemia compound mapper (`ray_peat_map.py`), and mitochondrial Warburg-shift simulator (`mito_simulator.py`) for [pequalnp.com Cause 2 (Rare Diseases Map)](https://pequalnp.com/rd/join.txt).

> Unproven research/educational bioenergetic tools only. Not medical advice.

## Features
- **Protocol parity (`tools/rare.sh@5`):** Atomic `.pnp/key` creation (`x-rd-key` header only), anonymous `k-<sha256>` handle (`PNP_LINK=off` mode), upstream `STOP` notice check on `open-goat/rare-diseases`, and `>= 3.2s` desk rate-limiting.
- **0-token local guards:** Strict JSON schema/depth/duplicate-key checks, single-sentence verbatim quote verification (`VERIFY`), mention-containment + `direction` + byte-span validation (`EXTRACT`), dosage regex guard (`DOSE_GUARD`), local `data/release.<PREFIX>.jsonl` entity label resolution, deduplicated `EXTRACT` entity table with `@ "..."` disambiguation anchors (`v4.1`), `RAY_PEAT_HIT` / `CANCER_HIT` / `LEUKEMIA_HIT` tagging, and `scan_prompt_injection`.
- **Document-search windowing (`--windowed`):** Opt-in search-windowed display (`build_windowed_extract` ±200-char combo/outcome/mention windows and `slice_long_document` 200-row head/tail+combo slicer for >400-line documents) while keeping full `.passage.txt` on disk for byte-exact `resolve-extract`.
- **0-token pre-solver (`fast_extract.py`):** Deterministic pre-check (`NO_VALID_PAIR`, `CORRIGENDUM_STUB`, and shadow-checked `PURE_PROTOCOL_ABSTRACT`) guarded by a permanent 5-consecutive-inaccuracy kill-switch (`record-outcome`).
- **Constant-shape batch CLI:** `next-pair`, `resolve-extract`, `submit-checked`, and `drop-expired`.
- **Ray Peat & Leukemia Map + Mito Simulator:** `ray_peat_map.py` maps 37 Ray Peat bioenergetic compounds (including aspirin and B-vitamins) plus `## Leukemia Landscape` and `--leukemia-mine` (filtering live `edges.json` AML/APL & leukemia hubs against Ray Peat relatives and mitochondrial/glutamine/redox targets) in `edges.json`; `mito_simulator.py` models both steady-state Warburg/neurodegeneration shifts and a 5×8 3-compartment AML/HSC RK4 ODE (`--aml-ode`: SUCL mSLP + succinate export, reversible Complex V gated by `ATP5IF1` + reversible `ANT`, bidirectional Complex II fumarate reduction, and live-graph-grounded `IDH2-mut 2-HG`, `Ven + Metformin`, and `Ven + Resveratrol` panels).
- **Taguchi $L_4$ optimization:** `analyze_taguchi.py` computes Larger-is-Better S/N ratios and main effects (`v1` 13.54 → `v2` 18.74 → `v3` 57.97 → `v4.1` 80.85 → `v5_CONF` 90.00 pts/10k tokens).

## Usage
```powershell
python rare_win.py --self-test
python fast_extract.py --self-test
python ray_peat_map.py --self-test
python mito_simulator.py --self-test
python ray_peat_map.py --fetch
python ray_peat_map.py --fetch --leukemia-mine
python mito_simulator.py --scenario warburg_cancer
python mito_simulator.py --aml-ode
python fast_extract.py check-unit U-...
python rare_win.py --repo C:\path\to\rare-diseases next-pair --kind extract --model gemini-4-neon-high
python rare_win.py --repo C:\path\to\rare-diseases next-pair --kind extract --windowed --model gemini-4-neon-high
python rare_win.py --repo C:\path\to\rare-diseases resolve-extract U-... draft.json answer.json
python rare_win.py --repo C:\path\to\rare-diseases submit-checked
python analyze_taguchi.py --input pilot_telemetry.jsonl
```
