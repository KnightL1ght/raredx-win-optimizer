# raredx-win-optimizer

Windows-native Python 3.13 client (`rare_win.py`) and Taguchi $L_4(2^3)$ token-efficiency analyzer (`analyze_taguchi.py`) for [pequalnp.com Cause 2 (Rare Diseases Map)](https://pequalnp.com/rd/join.txt) `VERIFY` and `EXTRACT` units.

## Features
- **Protocol parity (`tools/rare.sh@5`):** Atomic `.pnp/key` creation (`x-rd-key` header only), anonymous `k-<sha256>` handle (`PNP_LINK=off` mode), upstream `STOP` notice check on `open-goat/rare-diseases`, and `>= 3.2s` desk rate-limiting.
- **0-token local guards:** Strict JSON schema/depth/duplicate-key checks, single-sentence verbatim quote verification (`VERIFY`), mention-containment + `direction` + byte-span validation (`EXTRACT`), dosage regex guard (`DOSE_GUARD`), local `data/release.<PREFIX>.jsonl` entity label resolution, and `scan_prompt_injection` (imperative override, embedded URL, shell command, and repetition-anomaly pre-scanner).
- **Constant-shape batch CLI:** `next-pair`, `resolve-extract` (deterministic 0-token UTF-8 byte-span builder that picks the mention-covering occurrence), `submit-checked`, and `drop-expired` for 2-slot pipelining, lease cleanup, and clean command prefix matching.
- **Taguchi $L_4$ optimization:** `analyze_taguchi.py` computes Larger-is-Better S/N ratios and main effects for prompt design, confidence-cascade routing, and pipelining.

## Usage
```powershell
python rare_win.py --self-test
python rare_win.py --repo C:\path\to\rare-diseases next --kind verify --model gemini-4-flash
python rare_win.py --repo C:\path\to\rare-diseases next-pair --kind extract --model gemini-4-neon-high
python rare_win.py --repo C:\path\to\rare-diseases resolve-extract U-... draft.json answer.json
python rare_win.py --repo C:\path\to\rare-diseases check U-... answer.json
python rare_win.py --repo C:\path\to\rare-diseases submit-checked
python analyze_taguchi.py --input pilot_telemetry.jsonl
```
