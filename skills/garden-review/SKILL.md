---
name: garden-review
description: >-
  Machine-grounded code review for diffs, commits, and PRs. Runs deterministic caller/test
  impact analysis first, then ranks concrete bugs, security/load risks, missing T0-T2 tests,
  and cuttable bloat using stable cross-session #NNN finding IDs. Read-only.
  中英通用：基于确定性调用面事实的 PR / Diff 审查，输出稳定 #NNN 编号的四段式高信噪比报告。
license: MIT
---

# garden-review

Follow core invariants in `ai-native-garden` (`SKILL.md`). Read-only: report findings, edit nothing.

## 1. Ground in Machine Facts First

Run the deterministic diff impact engine before reading files manually:

```sh
garden-audit "<repo>" --diff --format md
# Or with explicit range / Python fallback:
python3 "<skill-dir>/../ai-native-garden/scripts/audit-slop.py" "<repo>" --diff --base <SHA> --head HEAD --format md
```

Trace every changed symbol's **callers**, **related tests**, and **blocking gates** reported above. Judge concurrency and scale against the repository's real expected load.

## 2. Check Order (No Fact, No Finding)

1. **Bug, Callers & Implicit Invariants**: wrong edge-case result, broken hidden invariant (provide failing counterexample), mismatched caller contract, or patch in one caller instead of shared root cause.
2. **Four Uncuttables**: trust-boundary validation, data loss, security holes, accessibility/semantic token violations.
3. **Load & Speed**: races, N+1 queries, unbounded memory/retries/timeouts, O(N²) loops.
4. **Missing Proof (`T0`/`T1`/`T2`)**: risky logic without a failing-when-broken test, or recurring/domain bug missing a property-based test.
5. **Trim / Lean & Dead Prose**: dead code, duplicate helper (name the existing path), unrequested wrapper/dependency, or prose restating code/enforceable rules.

Every finding must cite a **concrete failing input or deterministic engine fact** (`rule`, `file:line`, `symbol`). Unverified suspicions go under `Not checked:`, never as findings.

## 3. Output Format (Stable `#NNN` Cards)

Start with `What this change does:` (2 sentences) and assumed load. Group into **Must fix** / **Should fix** / **Nice to have** (skip empty groups), preserving stable `#NNN` IDs:

- **`#NNN` · Title (`path:L10-20`, `rule`)**
  - **What / Fact:** what this code does + machine fact (gate/caller/ratchet).
  - **Problem:** concrete input or caller that breaks.
  - **Fix:** smallest complete fix (prefer deletion/reuse).
  - **If skipped:** concrete user or production impact.

End with `Verdict: Ship.` or `Verdict: Fix #NNN first.`, optional `Lean: -N lines possible.`, and `Not checked:` (including dynamic dispatch/unrun tests).
