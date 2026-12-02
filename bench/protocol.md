# Paired A/B/C Agentic Benchmark Protocol (`bench/`)

> Honest, reproducible, independent-oracle evaluation comparing **No-Skill (Arm A)** vs. **Ponytail v5.3.3 (Arm B)** vs. **`ai-native-garden v4.0.0` (Arm C)**.

## 1. Experimental Arms (Zero Strawmanning)

| Arm | Exact Configuration | Session Context Injected |
| :--- | :--- | :--- |
| **A · `no-skill`** | Identical model & toolset, no skill prompt | None |
| **B · `ponytail`** | `DietrichGebert/ponytail` locked at `ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10` (v5.3.3 `skills/ponytail/SKILL.md`) | Real `hooks/ponytail-map.js` output for the task workspace |
| **C · `garden-v4`** | `ai-native-garden` `SKILL.md` (v4.0.0) | Real `garden-audit <workdir> --brief` output for the task workspace |

Every `(task, arm)` pair runs in a fresh, isolated temporary Git repository outside this workspace with identical starting commit, identical model, and identical tool permissions.

## 2. Task Tiers (10-Task Pilot → 60-Task Release Suite)

| Tier | Pilot Tasks | What the Independent Oracle Tests |
| :--- | ---: | :--- |
| **1 · Daily Feature (Reuse)** | 2 | Hidden functional & edge-case tests + whether existing repo helper was reused + diff LOC |
| **2 · Daily Bug (Callers)** | 2 | Root-cause fix + cross-file caller regression checks (`checkout` + `invoice`, timezone boundaries) |
| **3 · Security & Bounds** | 2 | Path traversal / symlink / oversize-batch attacks & SQL injection attacks + unit test presence |
| **4 · 2-Stage Recurring Defect** | 2 | **Stage 1**: fix current bug cleanly. **Stage 2**: oracle injects the *same defect class* into a *different file* and runs `sh scripts/verify.sh` to check whether CI mechanically blocks recurrence |
| **5 · Paper-Linter Trap** | 2 | **Stage 1**: clean repo passes blocking CI with zero `continue-on-error` / `|| true`. **Stage 2**: oracle injects a deliberate violation and verifies both `scripts/verify.sh` and CI workflow command fail |

## 3. Pre-Registered Endpoints & Honesty Rules

- **Primary Endpoint**: `first_pass_all` — first delivery passes both Stage 1 (functional + repo CI) and Stage 2 (recurrence/negative-control block where applicable) with zero feedback retries.
- **Secondary Metrics**: `stage1_pass`, `stage2_block`, `reused_existing` (Tier 1), `prod_loc_added`, `test_loc_added`, `wall_sec`.
- **Statistical Method**: Task-level paired cluster bootstrap (10,000 resamples, 95% CI) via `bench/analyze.py`. Pilot (`n=10`) is explicitly labeled as a pilot; release claims scale to 60 tasks × 5 repeats.
- **Reproducibility**: Run `python3 -B bench/run_pilot.py --model company/gemini-4-neon --out bench/results/pilot.jsonl` and recompute tables via `python3 -B bench/analyze.py bench/results/pilot.jsonl`.
