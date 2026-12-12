#![cfg_attr(test, allow(clippy::unwrap_used, clippy::expect_used, clippy::panic))]
#[macro_use]
mod model;
mod commands;
mod config;
mod evidence;
mod foreign;
mod gates;
mod inspect;
mod inventory;
mod output;
mod py_dump;
mod python;
mod python_bounds;
mod ratchet;
mod runtime;
mod score;
mod source;
mod workflow;
use inventory::Inventory;
use model::Result;
use serde_json::{json, Value};
use std::{
    io::Write,
    path::{Path, PathBuf},
    process::ExitCode,
};

const HELP:&str="Usage: garden-audit [ROOT] [--limit N] [--format md|json|sarif]\n                    [--brief|--snapshot|--diff|--debt|--prose|--capture-evidence]\n                    [--from SNAP] [--budget-bytes N] [--prose-budget-bytes N]\n                    [--base SHA] [--head SHA] [--changed-files0 FILE]\n                    [--as-of YYYY-MM-DD] [--receipt FILE]\n                    [--baseline FILE] [--write-baseline FILE] [--evidence FILE] [--check]\n\nAudit repository guardrails and readiness.\n\n  ROOT                   Repository directory (default: .)\n  --limit N              Maximum source lines (default: 800)\n  --format md|json|sarif Output format (default: md; sarif for audit mode)\n  --brief                Emit compact SessionStart brief\n  --snapshot             Emit <=16 KiB hot snapshot JSON for fast --brief --from\n  --from SNAP            Fast-path --brief from a saved snapshot (zero repo walk)\n  --diff                 Emit symbol caller/test impact for changed files\n  --debt                 Emit unified ratchet + shortcut debt ledger\n  --prose                Inventory agent-facing prose files and UTF-8 byte sizes\n  --capture-evidence     Convert trusted runner --receipt FILE to evidence JSON\n  --budget-bytes N       UTF-8 byte budget for --brief (default: 2048, min: 256)\n  --prose-budget-bytes N Optional max total UTF-8 bytes for --prose --check\n  --base SHA             Git base revision for --diff\n  --head SHA             Git head revision for --diff (default: HEAD)\n  --changed-files0 FILE  NUL-delimited changed relative paths for --diff\n  --as-of YYYY-MM-DD     Deterministic date for shortcut trigger evaluation\n  --receipt FILE         Trusted step receipt JSON for --capture-evidence\n  --baseline FILE        Compare finding counts\n  --write-baseline FILE  Atomically save current counts\n  --evidence FILE        Load revision-matched run evidence\n  --check                Fail on a regression\n  --version              Print version\n  -h, --help             Print help";
#[derive(Default)]
struct Args {
    path: Option<PathBuf>,
    limit: usize,
    format: u8,
    brief: bool,
    snapshot: bool,
    diff: bool,
    debt: bool,
    prose: bool,
    capture_evidence: bool,
    from_snap: Option<PathBuf>,
    budget_bytes: usize,
    prose_budget_bytes: Option<usize>,
    base: Option<String>,
    head: Option<String>,
    changed_files0: Option<PathBuf>,
    as_of: Option<String>,
    receipt: Option<PathBuf>,
    baseline: Option<PathBuf>,
    write: Option<PathBuf>,
    evidence: Option<PathBuf>,
    check: bool,
}
impl Args {
    fn parse() -> Result<Option<Self>> {
        let mut args = Self {
            limit: 800,
            budget_bytes: 2048,
            ..Self::default()
        };
        let mut it = std::env::args().skip(1);
        let mut positional = false;
        while let Some(arg) = it.next() {
            if !positional && arg == "--" {
                positional = true;
                continue;
            }
            if positional || !arg.starts_with('-') || arg == "-" {
                if args.path.replace(arg.into()).is_some() {
                    return Err("unexpected extra path".into());
                }
                continue;
            }
            match arg.as_str() {
                "--version" => {
                    println!("garden-audit 4.1.0 (rust)");
                    return Ok(None);
                }
                "-h" | "--help" => {
                    println!("{HELP}");
                    return Ok(None);
                }
                "--check" => {
                    args.check = true;
                    continue;
                }
                "--brief" => {
                    args.brief = true;
                    continue;
                }
                "--snapshot" => {
                    args.snapshot = true;
                    continue;
                }
                "--diff" => {
                    args.diff = true;
                    continue;
                }
                "--debt" => {
                    args.debt = true;
                    continue;
                }
                "--prose" => {
                    args.prose = true;
                    continue;
                }
                "--capture-evidence" => {
                    args.capture_evidence = true;
                    continue;
                }
                _ => {}
            }
            let (flag, inline) = arg
                .split_once('=')
                .map_or((arg.as_str(), None), |(k, v)| (k, Some(v)));
            if !matches!(
                flag,
                "--limit"
                    | "--format"
                    | "--from"
                    | "--budget-bytes"
                    | "--prose-budget-bytes"
                    | "--base"
                    | "--head"
                    | "--changed-files0"
                    | "--as-of"
                    | "--receipt"
                    | "--baseline"
                    | "--write-baseline"
                    | "--evidence"
            ) {
                return Err(format!("unknown option: {flag}").into());
            }
            let val = inline
                .map(str::to_owned)
                .or_else(|| it.next().filter(|v| !v.starts_with('-') || v == "-"))
                .ok_or_else(|| format!("expected value for {flag}"))?;
            match flag {
                "--limit" => {
                    args.limit = val.parse()?;
                    if args.limit == 0 {
                        return Err("expected a positive line limit".into());
                    }
                }
                "--budget-bytes" => {
                    args.budget_bytes = val.parse()?;
                    if args.budget_bytes < 256 {
                        return Err("expected --budget-bytes >= 256".into());
                    }
                }
                "--prose-budget-bytes" => {
                    let n: usize = val.parse()?;
                    if n == 0 {
                        return Err("expected --prose-budget-bytes >= 1".into());
                    }
                    args.prose_budget_bytes = Some(n);
                }
                "--format" => {
                    args.format = match val.as_str() {
                        "md" => 0,
                        "json" => 1,
                        "sarif" => 2,
                        _ => return Err("expected format md, json, or sarif".into()),
                    }
                }
                "--from" => args.from_snap = Some(val.into()),
                "--base" => args.base = Some(val),
                "--head" => args.head = Some(val),
                "--changed-files0" => args.changed_files0 = Some(val.into()),
                "--as-of" => args.as_of = Some(val),
                "--receipt" => args.receipt = Some(val.into()),
                "--baseline" => args.baseline = Some(val.into()),
                "--write-baseline" => args.write = Some(val.into()),
                _ => args.evidence = Some(val.into()),
            }
        }
        Ok(Some(args))
    }
}
fn read_json(path: &Path) -> Result<Value> {
    Ok(serde_json::from_slice(&inventory::bounded_bytes(path)?)?)
}
fn run() -> Result<u8> {
    let Some(args) = Args::parse()? else {
        return Ok(0);
    };
    let modes = u8::from(args.brief)
        + u8::from(args.snapshot)
        + u8::from(args.diff)
        + u8::from(args.debt)
        + u8::from(args.prose)
        + u8::from(args.capture_evidence);
    if modes > 1 {
        return Err("mutually exclusive mode flags: --brief, --snapshot, --diff, --debt, --prose, --capture-evidence".into());
    }
    if args.format == 2 && modes > 0 {
        return Err("--format sarif is only supported in audit mode".into());
    }
    if args.prose_budget_bytes.is_some() && !args.prose {
        return Err("--prose-budget-bytes requires --prose".into());
    }
    if let Some(snap_path) = args.from_snap.as_deref() {
        if !args.brief {
            return Err("--from FILE requires --brief".into());
        }
        let (summary, snap_failed) = runtime::brief::load_snapshot(&read_json(snap_path)?)?;
        if args.check && snap_failed.is_none() {
            return Err("snapshot missing check_failed semantic flag for --check".into());
        }
        let text = if args.format == 1 {
            runtime::brief::render_json(&summary, args.budget_bytes)?
        } else {
            runtime::brief::render_md(&summary, args.budget_bytes)?
        };
        std::io::stdout().lock().write_all(text.as_bytes())?;
        return Ok(u8::from(args.check && snap_failed.unwrap_or(false)));
    }
    let root = args
        .path
        .as_deref()
        .unwrap_or(Path::new("."))
        .canonicalize()?;
    if args.capture_evidence {
        let receipt_path = args
            .receipt
            .as_deref()
            .ok_or("--capture-evidence requires --receipt FILE")?;
        let out = runtime::debt::capture_evidence(&root, read_json(receipt_path)?)?;
        let text = output::canonical(&out)?;
        std::io::stdout().lock().write_all(text.as_bytes())?;
        return Ok(0);
    }
    let previous = args
        .baseline
        .as_deref()
        .map(|p| ratchet::load(read_json(p)?))
        .transpose()?;
    let inv = Inventory::scan(root)?;
    let data = evidence::validate(
        args.evidence
            .as_deref()
            .map(read_json)
            .transpose()?
            .unwrap_or(json!({})),
        inv.revision.as_deref(),
    )?;
    let graph = gates::Gates::build(&inv)?;
    let mut scan = inspect::Inspection::run(&inv, args.limit)?;
    scan.findings.extend(graph.findings.iter().cloned());
    scan.findings.sort();
    let current = ratchet::counts(&scan.findings);
    let diff = ratchet::compare(previous.as_ref(), &current);
    let regressed = !diff["new"].is_empty() || !diff["worsened"].is_empty();
    if args.debt {
        let ledger = runtime::debt::build(
            &inv.root,
            &inv,
            &scan.shortcuts,
            &scan.findings,
            &diff,
            args.as_of.as_deref(),
        )?;
        let text = if args.format == 1 {
            output::canonical(&ledger)?
        } else {
            runtime::debt::render_md(&ledger)
        };
        std::io::stdout().lock().write_all(text.as_bytes())?;
        let s = &ledger["summary"];
        let failed = s["no_trigger"].as_u64().unwrap_or(0) > 0
            || s["trigger_met"].as_u64().unwrap_or(0) > 0
            || (previous.is_some() && regressed);
        return Ok(u8::from(args.check && failed));
    }
    if args.prose {
        let report_prose =
            runtime::prose::build(&inv.root, &inv, &scan.findings, args.prose_budget_bytes)?;
        let text = if args.format == 1 {
            output::canonical(&report_prose)?
        } else {
            runtime::prose::render_md(&report_prose)
        };
        std::io::stdout().lock().write_all(text.as_bytes())?;
        let s = &report_prose["summary"];
        let failed = s["duplicate_rules"].as_u64().unwrap_or(0) > 0
            || s["bloated_agents"].as_u64().unwrap_or(0) > 0
            || s["budget_exceeded"].as_bool().unwrap_or(false);
        return Ok(u8::from(args.check && failed));
    }
    if args.diff {
        let diff_data = runtime::impact::build(
            &inv.root,
            &inv,
            &graph,
            &scan.findings,
            &diff,
            runtime::impact::DiffSpec {
                base: args.base.as_deref(),
                head: args.head.as_deref(),
                changed_files0: args.changed_files0.as_deref(),
            },
        )?;
        let text = if args.format == 1 {
            output::canonical(&diff_data)?
        } else {
            runtime::impact::render_md(&diff_data)
        };
        std::io::stdout().lock().write_all(text.as_bytes())?;
        let failed = if previous.is_some() {
            regressed
        } else {
            diff_data["findings"].as_array().is_some_and(|arr| {
                arr.iter().any(|f| {
                    f["severity"] == "high"
                        || matches!(
                            f["rule"].as_str(),
                            Some("gate.paper-linter" | "ledger.no-trigger")
                        )
                })
            })
        };
        return Ok(u8::from(args.check && failed));
    }
    let score = score::score(&inv, &graph, &scan, regressed, &data)?;
    let failed = if previous.is_some() {
        regressed
    } else {
        scan.findings
            .iter()
            .any(|f| matches!(f.key.rule.as_str(), "gate.paper-linter" | "ledger.no-trigger"))
    };
    if args.snapshot {
        let summary = runtime::brief::build(
            &inv.root,
            &inv,
            &graph,
            &scan.findings,
            &scan.shortcuts,
            &diff,
            &score,
        )?;
        let text = runtime::brief::render_snapshot(&summary, failed)?;
        std::io::stdout().lock().write_all(text.as_bytes())?;
        return Ok(0);
    }
    if args.brief {
        let summary = runtime::brief::build(
            &inv.root,
            &inv,
            &graph,
            &scan.findings,
            &scan.shortcuts,
            &diff,
            &score,
        )?;
        let text = if args.format == 1 {
            runtime::brief::render_json(&summary, args.budget_bytes)?
        } else {
            runtime::brief::render_md(&summary, args.budget_bytes)?
        };
        std::io::stdout().lock().write_all(text.as_bytes())?;
        return Ok(u8::from(args.check && failed));
    }
    if let Some(path) = args.write {
        output::save(&path, &ratchet::baseline(&current))?;
    }
    let text = match args.format {
        2 => output::canonical(&runtime::sarif::build(&scan.findings))?,
        1 => output::canonical(&json!({
            "schema_version": "2.0",
            "revision": inv.revision,
            "workspaces": inv.spaces.values().collect::<Vec<_>>(),
            "gates": graph.traces,
            "findings": scan.findings,
            "ratchet": diff,
            "capabilities": score.caps,
            "verified_score": score.total,
            "unknown_potential": score.unknown,
            "maturity": score.maturity,
        }))?,
        _ => output::markdown(&inv.root, &score, &graph, &scan.findings, &diff),
    };
    std::io::stdout().lock().write_all(text.as_bytes())?;
    Ok(u8::from(args.check && failed))
}
fn main() -> ExitCode {
    match run() {
        Ok(n) => ExitCode::from(n),
        Err(e) => {
            eprintln!("audit-slop: {e}");
            ExitCode::from(2)
        }
    }
}
