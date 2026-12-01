use crate::{
    gates::Gates,
    model::Score,
    model::{Finding, Result},
    ratchet::{Delta, STATUS},
};
use serde_json::Value;
use std::{fs, io::Write, path::Path};

pub fn canonical(v: &Value) -> Result<String> {
    Ok(serde_json::to_string_pretty(v)? + "\n")
}
pub fn save(path: &Path, data: &Value) -> Result<()> {
    let contents = canonical(data)?;
    for n in 0..128 {
        let temp = path.with_file_name(format!(".garden-audit-{}-{n}.tmp", std::process::id()));
        if temp == path {
            continue;
        }
        let mut options = fs::OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600);
        }
        let mut file = match options.open(&temp) {
            Ok(f) => f,
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e.into()),
        };
        let write = file.write_all(contents.as_bytes());
        drop(file);
        let result = write.and_then(|()| fs::rename(&temp, path));
        if result.is_err() {
            fs::remove_file(&temp)?;
        }
        return Ok(result?);
    }
    Err("no temporary baseline filename available".into())
}

pub fn markdown(
    root: &Path,
    score: &Score,
    gates: &Gates,
    items: &[Finding],
    delta: &Delta,
) -> String {
    let name = root.file_name().unwrap_or_default().to_string_lossy();
    let mut rows = vec![
        format!("# Codebase Garden Audit: `{name}`"),
        String::new(),
        format!(
            "**{}** · Verified **{}/100** · Unknown potential **{}**",
            score.maturity, score.total, score.unknown
        ),
        String::new(),
        "| Capability | Verified | Unknown potential |".into(),
        "|---|---:|---:|".into(),
    ];
    for c in &score.caps {
        rows.push(format!(
            "| {} | {}/20 | {} |",
            c.name, c.verified, c.unknown_potential
        ));
    }
    if let Some(c) = score.caps.iter().min_by_key(|c| c.verified) {
        if let Some(m) = c.checks.iter().find(|c| c.status != "pass") {
            let evidence = c
                .checks
                .iter()
                .find(|c| c.points > 0)
                .map_or("No passing checks", |c| &c.evidence);
            let repair = if m.status == "fail" {
                m.evidence.clone()
            } else {
                format!("Supply revision-matched {} proof", m.name)
            };
            rows.extend([
                String::new(),
                format!("**Limiting capability:** {}", c.name),
                format!("**Evidence:** {evidence}"),
                format!("**Next repair:** {repair}"),
            ]);
        }
    }
    rows.extend([String::new(), "## Gates".into()]);
    for t in &gates.traces {
        let name = if t.config.is_empty() {
            &t.tool
        } else {
            &t.config
        };
        let chain = if t.chain.is_empty() {
            t.tool.clone()
        } else {
            t.chain.join(" → ")
        };
        rows.push(format!("- `{name}` · {} · {chain}", t.status));
    }
    if gates.traces.is_empty() {
        rows.push("No literal lint or test paths discovered.".into());
    }
    rows.extend([String::new(), format!("## Findings ({})", items.len())]);
    if delta.values().any(|v| !v.is_empty()) {
        let counts = STATUS.map(|s| format!("{} {s}", delta[s].len()));
        rows.push(format!("Baseline keys: {}", counts.join(", ")));
    }
    let mut ordered: Vec<_> = items.iter().collect();
    ordered.sort_by_key(|f| (f.key.rule != "gate.paper-linter", f.severity != "high"));
    for f in ordered.iter().take(12) {
        rows.push(format!(
            "- `{}` · `{}:{}` · {}",
            f.key.rule, f.key.rel_path, f.line, f.key.symbol
        ));
    }
    if items.len() > 12 {
        rows.push("See `--format json` for all findings.".into());
    }
    if items.is_empty() {
        rows.push("None.".into());
    }
    rows.join("\n") + "\n"
}
