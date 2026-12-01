use crate::{
    evidence,
    gates::Gates,
    inspect::Inspection,
    inventory::{manifest, Inventory},
    model::{capability, check, Result, Score, Trace},
};
use serde_json::Value;
use std::collections::BTreeSet;

pub fn score(
    inv: &Inventory,
    g: &Gates,
    scan: &Inspection,
    regressed: bool,
    data: &Value,
) -> Result<Score> {
    let proof = |key: &'static str| {
        if let Some(ok) = data[key].as_bool() {
            let rev = data["revision"].as_str().unwrap_or("");
            let yes = format!(
                "Run at {}: {}",
                &rev[..rev.len().min(12)],
                evidence::inline(&data["artifacts"])
            );
            check(key, ok, &yes, "Revision-matched run failed")
        } else {
            check(key, None, "", "No revision-matched proof")
        }
    };
    let files: Vec<_> = inv.files.iter().filter(|f| f.role == "prod").collect();
    let names: BTreeSet<_> = files.iter().map(|f| f.name()).collect();
    let mut active: Vec<_> = inv
        .spaces
        .values()
        .filter(|s| {
            s.stacks
                .iter()
                .any(|s| !matches!(s.as_str(), "other" | "css"))
        })
        .map(|s| s.path.as_str())
        .collect();
    if active.is_empty() {
        active.push(".");
    }
    let rules: BTreeSet<_> = scan.findings.iter().map(|f| f.key.rule.as_str()).collect();
    let has = |r: &str| rules.contains(r);
    let paper = has("gate.paper-linter");
    let coverage = |test: &dyn Fn(&Trace) -> bool| {
        active
            .iter()
            .all(|&w| g.traces.iter().any(|t| w == t.workspace && test(t)))
    };
    let enforced = coverage(&|t| t.kind == "static" && t.status == "reachable_blocking")
        && g.traces
            .iter()
            .filter(|t| t.kind == "static")
            .all(|t| t.status == "reachable_blocking");
    let tested = coverage(&|t| {
        t.kind == "test" && !t.shared_entry.is_empty() && t.status == "reachable_blocking"
    });
    let lint = if !enforced
        && !paper
        && g.traces
            .iter()
            .any(|t| t.kind == "static" && t.status == "unknown")
    {
        None
    } else {
        Some(enforced)
    };
    let entries: BTreeSet<_> = g
        .traces
        .iter()
        .filter(|t| t.status == "reachable_blocking" && !t.shared_entry.is_empty())
        .map(|t| t.shared_entry.as_str())
        .collect();
    let unified = entries
        .first()
        .copied()
        .filter(|s| entries.len() == 1 && g.shared.contains(*s))
        .unwrap_or("");
    let mut stdlib = true;
    let mut ready = true;
    for &w in &active {
        let wn: BTreeSet<_> = files
            .iter()
            .filter(|f| f.workspace == w)
            .map(|f| f.name())
            .collect();
        let standard = scan.stdlib.contains(w)
            && !wn
                .iter()
                .any(|&n| manifest(n).is_some() && n != "pyproject.toml");
        stdlib &= standard;
        ready &= standard
            || wn.iter().any(|n| manifest(n).is_some())
                && wn.iter().any(|&n| {
                    matches!(
                        n,
                        "package-lock.json"
                            | "pnpm-lock.yaml"
                            | "yarn.lock"
                            | "bun.lock"
                            | "Cargo.lock"
                            | "go.sum"
                            | "poetry.lock"
                            | "uv.lock"
                            | "Pipfile.lock"
                            | "Package.resolved"
                            | "requirements.txt"
                            | "pom.xml"
                            | "go.mod"
                    )
                });
    }
    let agents: Vec<_> = files
        .iter()
        .filter(|f| f.name() == "AGENTS.md")
        .map(|f| f.rel.as_str())
        .collect();
    let mut guard = inv
        .files
        .iter()
        .find(|f| {
            matches!(f.role, "test" | "prod")
                && re!(r"(?i)(archguard|lint-arch|dependency-cruiser|importlinter|archunit)")
                    .is_match(&f.rel)
        })
        .map_or("", |f| f.rel.as_str());
    if guard.is_empty()
        && agents.contains(&"AGENTS.md")
        && re!(r"(?im)^#+\s+architecture boundaries\s*$").is_match(&inv.text("AGENTS.md")?)
    {
        guard = "AGENTS.md: Architecture Boundaries";
    }
    let mut strict = BTreeSet::new();
    for f in &files {
        let ok = match f.name() {
            "go.mod" => true,
            "tsconfig.json" => re!(r#""strict"\s*:\s*true\b"#).is_match(&inv.text(&f.rel)?),
            "pyproject.toml" | "mypy.ini" | ".mypy.ini" | "Cargo.toml" => {
                re!(r#"(?m)^\s*(?:strict\s*=\s*(?:true|True)|warnings\s*=\s*"deny")\s*(?:#.*)?$"#)
                    .is_match(&inv.text(&f.rel)?)
            }
            _ => false,
        };
        if ok {
            strict.insert(f.workspace.as_str());
        }
    }
    let sources = active.iter().all(|&w| {
        inv.files.iter().any(|f| {
            f.workspace == w
                && f.role == "test"
                && matches!(
                    f.ext(),
                    "py" | "go" | "js" | "ts" | "tsx" | "jsx" | "rs" | "swift" | "java"
                )
        })
    });
    let budget = g.budgets
        || names.iter().any(|&n| {
            matches!(
                n,
                ".size-limit.json" | "budget.json" | "budgets.json" | "lighthouserc.json"
            )
        });
    let harness = g.harness
        || inv.files.iter().any(|f| {
            matches!(f.role, "prod" | "test")
                && (f.rel.split('/').any(|p| p == "e2e")
                    || f.name().starts_with("playwright.config")
                    || f.name().starts_with("fuzz_"))
        });
    let caps = vec![
        capability(
            "boundaries",
            [
                check(
                    "single rule entry",
                    agents == ["AGENTS.md"]
                        && !has("repo.duplicate-rules")
                        && !has("repo.bloated-agents"),
                    "AGENTS.md",
                    "Consolidate rules in a root AGENTS.md (≤200 lines)",
                ),
                check(
                    "file and directory sizes",
                    !has("repo.oversized") && !has("repo.flat-directory"),
                    "Within size limits",
                    "Split oversized files or flat directories",
                ),
                check(
                    "architecture guard",
                    !guard.is_empty(),
                    guard,
                    "Declare an architecture guard",
                ),
                check(
                    "repository hygiene",
                    !has("repo.tracked-secret") && !has("repo.debt-marker"),
                    "No tracked secret names or debt markers",
                    "Inspect repository hygiene findings",
                ),
            ],
        ),
        capability(
            "setup",
            [
                check(
                    "dependency setup",
                    ready,
                    "Locked manifest or standard library",
                    "Declare reproducible dependencies",
                ),
                check(
                    "unified command",
                    !unified.is_empty(),
                    unified,
                    "Call a local verify entrypoint from CI",
                ),
                check(
                    "environment hygiene",
                    !has("repo.tracked-secret")
                        && (!names.contains(".env") || names.contains(".env.example")),
                    "Environment clean",
                    "Untrack secrets and provide .env.example",
                ),
                proof("build_ok"),
            ],
        ),
        capability(
            "static",
            [
                check(
                    "configured linter",
                    coverage(&|t| t.kind == "static" && !t.config.is_empty()),
                    "Stack configs inventoried",
                    "Configure a workspace linter",
                ),
                check(
                    "strict compiler",
                    active.iter().all(|w| strict.contains(w)),
                    "Strict settings present",
                    "Enable strict compiler or type checks",
                ),
                check(
                    "blocking lint",
                    lint,
                    "Blocking CI lint paths",
                    "Wire configured linters to blocking CI",
                ),
                check(
                    "escape hatches and regressions",
                    !regressed && !scan.findings.iter().any(|f| f.severity == "high"),
                    "No high-severity escapes or regressions",
                    "Repair escape hatches and baseline regressions",
                ),
            ],
        ),
        capability(
            "verification",
            [
                check(
                    "test sources",
                    sources,
                    "Test sources present",
                    "Add automated tests",
                ),
                check(
                    "shared blocking tests",
                    tested,
                    "CI invokes local test gate",
                    "Run tests through a shared blocking gate",
                ),
                proof("tests_ok"),
                proof("negative_control_ok"),
            ],
        ),
        capability(
            "runtime",
            [
                check(
                    "performance budget",
                    budget,
                    "Budget check found",
                    "Declare a performance budget",
                ),
                check(
                    "runtime harness",
                    harness,
                    "Runtime harness found",
                    "Add runtime, e2e, race or fuzz coverage",
                ),
                check(
                    "hot paths",
                    !scan.findings.iter().any(|f| f.severity == "hot-path"),
                    "No flagged hot paths",
                    "Inspect hot-path findings",
                ),
                proof("runtime_perf_ok"),
            ],
        ),
    ];
    let total = caps.iter().map(|c| c.verified).sum();
    let unknown = caps.iter().map(|c| c.unknown_potential).sum();
    let level = [
        (20, stdlib || data["build_ok"] == true),
        (40, enforced && tested && !paper),
        (
            60,
            data["tests_ok"] == true && data["negative_control_ok"] == true,
        ),
        (80, data["runtime_perf_ok"] == true),
    ]
    .into_iter()
    .take_while(|&(threshold, ok)| total >= threshold && ok)
    .count();
    Ok(Score {
        caps,
        total,
        unknown,
        maturity: [
            "L1 Inventoried",
            "L2 Runnable",
            "L3 Enforced",
            "L4 Verified",
            "L5 Measured",
        ][level],
    })
}
