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

const HELP:&str="Usage: garden-audit [ROOT] [--limit N] [--format md|json] [--baseline FILE]\n                    [--write-baseline FILE] [--evidence FILE] [--check]\n\nAudit repository guardrails and readiness.\n\n  ROOT                   Repository directory (default: .)\n  --limit N              Maximum source lines (default: 800)\n  --format md|json       Output format (default: md)\n  --baseline FILE        Compare finding counts\n  --write-baseline FILE  Atomically save current counts\n  --evidence FILE        Load revision-matched run evidence\n  --check                Fail on a regression\n  --version              Print version\n  -h, --help             Print help";
#[derive(Default)]
struct Args {
    path: Option<PathBuf>,
    limit: usize,
    json: bool,
    baseline: Option<PathBuf>,
    write: Option<PathBuf>,
    evidence: Option<PathBuf>,
    check: bool,
}
impl Args {
    fn parse() -> Result<Option<Self>> {
        let mut args = Self {
            limit: 800,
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
                    println!("garden-audit 3.0.0 (rust)");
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
                _ => {}
            }
            let (flag, inline) = arg
                .split_once('=')
                .map_or((arg.as_str(), None), |(k, v)| (k, Some(v)));
            if !matches!(
                flag,
                "--limit" | "--format" | "--baseline" | "--write-baseline" | "--evidence"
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
                "--format" => {
                    args.json = match val.as_str() {
                        "md" => false,
                        "json" => true,
                        _ => return Err("expected format md or json".into()),
                    }
                }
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
    let root = args
        .path
        .as_deref()
        .unwrap_or(Path::new("."))
        .canonicalize()?;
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
    let score = score::score(&inv, &graph, &scan, regressed, &data)?;
    if let Some(path) = args.write {
        output::save(&path, &ratchet::baseline(&current))?;
    }
    let text = if args.json {
        output::canonical(&json!({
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
        }))?
    } else {
        output::markdown(&inv.root, &score, &graph, &scan.findings, &diff)
    };
    std::io::stdout().lock().write_all(text.as_bytes())?;
    let failed = if previous.is_some() {
        regressed
    } else {
        graph
            .findings
            .iter()
            .any(|f| f.key.rule == "gate.paper-linter")
    };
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
