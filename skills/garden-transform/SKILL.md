---
name: garden-transform
description: >-
  Execute the scale-aware 6-Phase Harness Transformation (Survey -> Triage -> Unify -> Harden
  -> Prove -> Prune) to turn recurring AI bugs and prose rules into L1-L3 blocking gates with
  Negative-Control proof and zero legacy regressions.
  中英通用：执行 6 阶段仓库门禁硬化与大仓单切片多 PR 演进改造，带负样本红灯验收。
license: MIT
---

# garden-transform

Follow `ai-native-garden` (`SKILL.md`), `references/playbook.md`, `references/prose-ablation.md`, and `references/large-repos.md` (mandatory when `> 1` workspace or `≥ 50k LOC`).

## 1. Classify Before Editing

- **Small / Greenfield**: execute Phases 1–6 end to end; retire ratchets to `{}`.
- **Large Legacy / Monorepo**: run `--write-baseline .garden-baseline.json` **before any edit**, scope to **1 pilot workspace/slice per PR**, never mix refactors with behavior changes (`Tidy First`), and use tiered `--affected` / `--full` on a single shared gate entry.

## 2. Six-Phase Gate Loop

1. **Survey**: run `audit-slop.py "<repo>" --format md` + `--write-baseline .garden-baseline.json`.
2. **Triage**: pick smallest high-ROI P0 slice (`limiting capability → Law → L1→L4`).
3. **Unify**: wire one shared blocking gate (`scripts/verify.sh`); eliminate Paper Linters, `continue-on-error`, and silent skips.
4. **Harden**: load matching stack adapter (`references/stacks/*`); encode L1/L2 guards with Error-Driven messages (`Why / What / Where`); **Negative-Control Proof** (deliberately break rule → verify exact rejection → revert).
5. **Prove**: add `T1`/`T2` Golden Parity, DTO drift, concurrency/property, and budget tests; capture revision-matched evidence via `--capture-evidence`.
6. **Prune**: run `audit-slop.py "<repo>" --prose`, triage every doc/rule/skill claim (`Restates → delete`, `Enforceable → compile to L1–L3 & delete`, `Judgment → keep only if blinded ablation beats pre-registered prune threshold`), report never-opened docs, shrink touched ratchets, and verify `--prose --check` + `--baseline .garden-baseline.json --check` (`new = 0`, `worsened = 0`).

## 3. Delivery Proof (Mandatory)

Report: (1) Negative-Control rejection evidence, (2) unified gate command & green result, (3) Before/After Readiness & Ratchet delta, and (4) 1-line Honest Footer.
