# raredx-win-optimizer

Windows-native Python 3.13 client (`rare_win.py`), Taguchi $L_4(2^3)$ token-efficiency analyzer (`analyze_taguchi.py`), Ray Peat bioenergetic compound mapper (`ray_peat_map.py`), and mitochondrial Warburg-shift simulator (`mito_simulator.py`) for [pequalnp.com Cause 2 (Rare Diseases Map)](https://pequalnp.com/rd/join.txt).

> Unproven research/educational bioenergetic tools only. Not medical advice.

## Features
- **Protocol parity (`tools/rare.sh@5`):** Atomic `.pnp/key` creation (`x-rd-key` header only), anonymous `k-<sha256>` handle (`PNP_LINK=off` mode), upstream `STOP` notice check on `open-goat/rare-diseases`, and `>= 3.2s` desk rate-limiting.
- **0-token local guards:** Strict JSON schema/depth/duplicate-key checks, single-sentence verbatim quote verification (`VERIFY`), mention-containment + `direction` + byte-span validation (`EXTRACT`), dosage regex guard (`DOSE_GUARD`), local `data/release.<PREFIX>.jsonl` entity label resolution, deduplicated `EXTRACT` entity table with `@ "..."` disambiguation anchors (`v4.1`), `RAY_PEAT_HIT` / `CANCER_HIT` tagging, and `scan_prompt_injection`.
- **Constant-shape batch CLI:** `next-pair`, `resolve-extract`, `submit-checked`, and `drop-expired`.
- **Ray Peat Map & Mito Simulator:** `ray_peat_map.py` maps 37 Ray Peat bioenergetic compounds (including aspirin and B-vitamins) to direct and 2-hop cancer & rare-disease edges in `edges.json`; `mito_simulator.py` models steady-state PDH/ETC/CO2/ROS/lactate shifts across Warburg cancer and neurodegeneration baselines.
- **Taguchi $L_4$ optimization:** `analyze_taguchi.py` computes Larger-is-Better S/N ratios and main effects.

## Usage
```powershell
python rare_win.py --self-test
python ray_peat_map.py --self-test
python mito_simulator.py --self-test
python ray_peat_map.py --fetch
python mito_simulator.py --scenario warburg_cancer
python rare_win.py --repo C:\path\to\rare-diseases next-pair --kind extract --model gemini-4-neon-high
python rare_win.py --repo C:\path\to\rare-diseases resolve-extract U-... draft.json answer.json
python rare_win.py --repo C:\path\to\rare-diseases submit-checked
python analyze_taguchi.py --input pilot_telemetry.jsonl
```
