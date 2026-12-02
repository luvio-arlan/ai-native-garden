use crate::{
    gates::Gates,
    inventory::{parent, Inventory},
    model::{Finding, Result, Score},
    output,
    ratchet::Delta,
    runtime::ShortcutRecord,
};
use serde::Serialize;
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

#[derive(Clone, Serialize)]
pub struct ReuseRow {
    pub dir: String,
    pub symbols: Vec<String>,
}

pub struct BriefData {
    pub repo: String,
    pub mode: String,
    pub revision: Option<String>,
    pub maturity: String,
    pub verified_score: u8,
    pub unknown_potential: u8,
    pub limiting: String,
    pub next_repair: String,
    pub blocking_entries: Vec<String>,
    pub paper_configs: Vec<String>,
    pub findings_total: usize,
    pub high_count: usize,
    pub paper_linters: usize,
    pub debt_markers: usize,
    pub shortcuts_total: usize,
    pub shortcuts_no_trigger: usize,
    pub baseline_new: usize,
    pub baseline_worsened: usize,
    pub reuse: Vec<ReuseRow>,
}

fn export_lang(ext: &str) -> Option<&'static str> {
    Some(match ext {
        "py" => "py",
        "js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "vue" => "js",
        "go" => "go",
        "rs" => "rs",
        "java" => "java",
        "swift" => "swift",
        _ => return None,
    })
}

pub fn extract_exports(ext: &str, text: &str) -> Vec<String> {
    let Some(lang) = export_lang(ext) else {
        return Vec::new();
    };
    let prefix: String = text.chars().take(65536).collect();
    let mut names = Vec::new();
    let mut seen = BTreeSet::new();
    for line in prefix.lines() {
        let matched = match lang {
            "py" => re!(r"^(?:async\s+)?def\s+([A-Za-z][A-Za-z0-9_]*)\s*\(")
                .captures(line)
                .or_else(|| re!(r"^class\s+([A-Za-z][A-Za-z0-9_]*)\b").captures(line)),
            "js" => re!(r"^export\s+(?:default\s+)?(?:async\s+)?(?:function\*?|class|const|let|var|interface|type|enum)\s+([A-Za-z_$][A-Za-z0-9_$]*)").captures(line),
            "go" => re!(r"^func\s+(?:\([^)]*\)\s*)?([A-Z][A-Za-z0-9_]*)\s*\(")
                .captures(line)
                .or_else(|| re!(r"^type\s+([A-Z][A-Za-z0-9_]*)\b").captures(line)),
            "rs" => re!(r"^pub\s+(?:async\s+)?(?:fn|struct|enum|trait|type)\s+([A-Za-z][A-Za-z0-9_]*)").captures(line),
            "java" => re!(r"^\s*(?:public\s+)?(?:static\s+)?(?:final\s+)?(?:class|interface|enum|record)\s+([A-Za-z][A-Za-z0-9_]*)").captures(line),
            "swift" => re!(r"^\s*(?:public|open)\s+(?:final\s+)?(?:func|class|struct|enum|protocol|actor)\s+([A-Za-z][A-Za-z0-9_]*)").captures(line),
            _ => None,
        };
        if let Some(name) = matched.and_then(|c| c.get(1)).map(|m| m.as_str()) {
            if !name.starts_with('_') && seen.insert(name.to_owned()) {
                names.push(name.to_owned());
            }
        }
    }
    names
}

fn reuse_map(inv: &Inventory) -> Result<Vec<ReuseRow>> {
    let mut files: Vec<_> = inv
        .files
        .iter()
        .filter(|f| f.role == "prod" && export_lang(f.ext()).is_some())
        .collect();
    files.sort_by(|a, b| a.rel.cmp(&b.rel));
    let mut grouped: BTreeMap<String, Vec<Vec<String>>> = BTreeMap::new();
    for f in files {
        let names = extract_exports(f.ext(), &inv.text(&f.rel)?);
        if !names.is_empty() {
            grouped
                .entry(parent(&f.rel).to_owned())
                .or_default()
                .push(names);
        }
    }
    let shared_re = re!(
        r"(?i)(?:^|/)(?:util|utils|helper|helpers|lib|common|shared|service|services|component|components|hook|hooks|core|model|models|schema|schemas|api|guard|safe|runtime)(?:/|$)"
    );
    let mut rows: Vec<(u8, isize, String, Vec<String>)> = Vec::new();
    for (dir, per_file) in grouped {
        let cap = if per_file.len() > 8 { 1 } else { 3 };
        let mut symbols = Vec::new();
        let mut seen = BTreeSet::new();
        for names in &per_file {
            for name in names.iter().take(cap) {
                if seen.insert(name.clone()) {
                    symbols.push(name.clone());
                }
            }
        }
        symbols.truncate(12);
        let shared = u8::from(!shared_re.is_match(&dir));
        rows.push((shared, -(per_file.len() as isize), dir, symbols));
    }
    rows.sort();
    Ok(rows
        .into_iter()
        .map(|(_, _, dir, symbols)| ReuseRow { dir, symbols })
        .collect())
}

pub fn build(
    root: &Path,
    inv: &Inventory,
    gates: &Gates,
    findings: &[Finding],
    shortcuts: &[ShortcutRecord],
    delta: &Delta,
    score: &Score,
) -> Result<BriefData> {
    let has_agents = inv
        .files
        .iter()
        .any(|f| f.name() == "AGENTS.md" && f.role == "prod");
    let bloated = findings.iter().any(|f| f.key.rule == "repo.bloated-agents");
    let has_blocking = gates.traces.iter().any(|t| t.status == "reachable_blocking");
    let paper_set: BTreeSet<String> = gates
        .traces
        .iter()
        .filter(|t| t.status == "unreachable" && t.kind == "static")
        .map(|t| {
            if t.config.is_empty() {
                t.tool.clone()
            } else {
                t.config.clone()
            }
        })
        .collect();
    let mode = if has_agents && !bloated && has_blocking && paper_set.is_empty() {
        "drive"
    } else {
        "audit"
    };
    let blocking_set: BTreeSet<String> = gates
        .traces
        .iter()
        .filter(|t| t.status == "reachable_blocking")
        .map(|t| {
            if !t.shared_entry.is_empty() {
                t.shared_entry.clone()
            } else if let Some(first) = t.chain.first() {
                first.clone()
            } else {
                t.tool.clone()
            }
        })
        .collect();
    let (limiting, next_repair) = if let Some(weak) = score.caps.iter().min_by_key(|c| c.verified) {
        let repair = if let Some(m) = weak.checks.iter().find(|c| c.status != "pass") {
            if m.status == "fail" {
                m.evidence.clone()
            } else {
                format!("Supply revision-matched {} proof", m.name)
            }
        } else {
            "All checks passing".into()
        };
        (weak.name, repair)
    } else {
        ("boundaries", "All checks passing".into())
    };
    Ok(BriefData {
        repo: root.file_name().unwrap_or_default().to_string_lossy().into_owned(),
        mode: mode.into(),
        revision: inv.revision.clone(),
        maturity: score.maturity.into(),
        verified_score: score.total,
        unknown_potential: score.unknown,
        limiting: limiting.into(),
        next_repair,
        blocking_entries: blocking_set.into_iter().collect(),
        paper_configs: paper_set.into_iter().collect(),
        findings_total: findings.len(),
        high_count: findings.iter().filter(|f| f.severity == "high").count(),
        paper_linters: findings
            .iter()
            .filter(|f| f.key.rule == "gate.paper-linter")
            .count(),
        debt_markers: findings
            .iter()
            .filter(|f| f.key.rule == "repo.debt-marker")
            .count(),
        shortcuts_total: shortcuts.len(),
        shortcuts_no_trigger: findings
            .iter()
            .filter(|f| f.key.rule == "ledger.no-trigger")
            .count(),
        baseline_new: delta.get("new").map_or(0, Vec::len),
        baseline_worsened: delta.get("worsened").map_or(0, Vec::len),
        reuse: reuse_map(inv)?,
    })
}

const SNAPSHOT_KIND: &str = "garden-hot-v1";
const SNAPSHOT_MAX_BYTES: usize = 16384;

fn fit_reuse_prefix<F>(reuse: &[ReuseRow], budget_bytes: usize, render: F) -> Result<Option<String>>
where
    F: Fn(&[ReuseRow], usize) -> Result<String>,
{
    let n = reuse.len();
    let full = render(reuse, 0)?;
    if full.len() <= budget_bytes {
        return Ok(Some(full));
    }
    let empty = render(&[], n)?;
    if empty.len() > budget_bytes {
        return Ok(None);
    }
    let mut lo = 0usize;
    let mut hi = n.saturating_sub(1);
    while lo < hi {
        let mid = (lo + hi).div_ceil(2);
        if render(&reuse[..mid], n - mid)?.len() <= budget_bytes {
            lo = mid;
        } else {
            hi = mid - 1;
        }
    }
    Ok(Some(render(&reuse[..lo], n - lo)?))
}

pub fn render_snapshot(data: &BriefData, check_failed: bool) -> Result<String> {
    let text = fit_reuse_prefix(&data.reuse, SNAPSHOT_MAX_BYTES, |items, omitted| {
        let val: Value = json!({
            "schema_version": "1.0",
            "snapshot_kind": SNAPSHOT_KIND,
            "check_failed": check_failed,
            "repo": data.repo,
            "mode": data.mode,
            "revision": data.revision,
            "maturity": data.maturity,
            "verified_score": data.verified_score,
            "unknown_potential": data.unknown_potential,
            "limiting": data.limiting,
            "next_repair": data.next_repair,
            "blocking_entries": data.blocking_entries,
            "paper_configs": data.paper_configs,
            "debt": {
                "baseline_new": data.baseline_new,
                "baseline_worsened": data.baseline_worsened,
                "debt_markers": data.debt_markers,
                "findings_total": data.findings_total,
                "high_count": data.high_count,
                "paper_linters": data.paper_linters,
                "shortcuts_no_trigger": data.shortcuts_no_trigger,
                "shortcuts_total": data.shortcuts_total,
            },
            "reuse": items,
            "truncated_reuse_dirs": omitted,
        });
        output::canonical(&val)
    })?;
    text.ok_or_else(|| "snapshot exceeds 16 KiB hot budget".into())
}

pub fn load_snapshot(raw: &Value) -> Result<(BriefData, Option<bool>)> {
    let obj = raw.as_object().ok_or("invalid garden snapshot schema")?;
    if obj.get("schema_version").and_then(Value::as_str) != Some("1.0")
        || obj.get("snapshot_kind").and_then(Value::as_str) != Some(SNAPSHOT_KIND)
    {
        return Err("invalid garden snapshot schema".into());
    }
    let str_field = |k: &str| -> Result<String> {
        obj.get(k)
            .and_then(Value::as_str)
            .map(str::to_owned)
            .ok_or_else(|| "invalid garden snapshot schema".into())
    };
    let revision = match obj.get("revision") {
        None | Some(Value::Null) => None,
        Some(Value::String(s)) => Some(s.clone()),
        _ => return Err("invalid garden snapshot schema".into()),
    };
    let str_vec = |k: &str| -> Result<Vec<String>> {
        obj.get(k)
            .and_then(Value::as_array)
            .ok_or("invalid garden snapshot schema")?
            .iter()
            .map(|v| {
                v.as_str()
                    .map(str::to_owned)
                    .ok_or_else(|| "invalid garden snapshot schema".into())
            })
            .collect()
    };
    let debt = obj
        .get("debt")
        .and_then(Value::as_object)
        .ok_or("invalid garden snapshot schema")?;
    let debt_u = |k: &str| -> Result<usize> {
        debt.get(k)
            .and_then(Value::as_u64)
            .map(|v| v as usize)
            .ok_or_else(|| format!("invalid garden snapshot debt field: {k}").into())
    };
    let score_u8 = |k: &str| -> Result<u8> {
        let v = obj
            .get(k)
            .and_then(Value::as_u64)
            .ok_or("invalid garden snapshot schema")?;
        if v > 100 {
            return Err("invalid garden snapshot schema".into());
        }
        Ok(v as u8)
    };
    let check_failed = match obj.get("check_failed") {
        None | Some(Value::Null) => None,
        Some(Value::Bool(b)) => Some(*b),
        _ => return Err("invalid garden snapshot check_failed flag".into()),
    };
    let reuse: Vec<ReuseRow> = obj
        .get("reuse")
        .and_then(Value::as_array)
        .ok_or("invalid garden snapshot schema")?
        .iter()
        .map(|row| {
            let map = row.as_object().ok_or("invalid garden snapshot schema")?;
            let dir = map
                .get("dir")
                .and_then(Value::as_str)
                .ok_or("invalid garden snapshot schema")?
                .to_owned();
            let symbols = map
                .get("symbols")
                .and_then(Value::as_array)
                .ok_or("invalid garden snapshot schema")?
                .iter()
                .map(|s| {
                    s.as_str()
                        .map(str::to_owned)
                        .ok_or_else(|| "invalid garden snapshot schema".into())
                })
                .collect::<Result<Vec<_>>>()?;
            Ok(ReuseRow { dir, symbols })
        })
        .collect::<Result<Vec<_>>>()?;
    Ok((
        BriefData {
            repo: str_field("repo")?,
            mode: str_field("mode")?,
            revision,
            maturity: str_field("maturity")?,
            verified_score: score_u8("verified_score")?,
            unknown_potential: score_u8("unknown_potential")?,
            limiting: str_field("limiting")?,
            next_repair: str_field("next_repair")?,
            blocking_entries: str_vec("blocking_entries")?,
            paper_configs: str_vec("paper_configs")?,
            findings_total: debt_u("findings_total")?,
            high_count: debt_u("high_count")?,
            paper_linters: debt_u("paper_linters")?,
            debt_markers: debt_u("debt_markers")?,
            shortcuts_total: debt_u("shortcuts_total")?,
            shortcuts_no_trigger: debt_u("shortcuts_no_trigger")?,
            baseline_new: debt_u("baseline_new")?,
            baseline_worsened: debt_u("baseline_worsened")?,
            reuse,
        },
        check_failed,
    ))
}

pub fn render_json(data: &BriefData, budget_bytes: usize) -> Result<String> {
    let text = fit_reuse_prefix(&data.reuse, budget_bytes, |items, omitted| {
        let val: Value = json!({
            "schema_version": "1.0",
            "repo": data.repo,
            "mode": data.mode,
            "revision": data.revision,
            "maturity": data.maturity,
            "verified_score": data.verified_score,
            "unknown_potential": data.unknown_potential,
            "limiting": data.limiting,
            "next_repair": data.next_repair,
            "blocking_entries": data.blocking_entries,
            "paper_configs": data.paper_configs,
            "debt": {
                "baseline_new": data.baseline_new,
                "baseline_worsened": data.baseline_worsened,
                "debt_markers": data.debt_markers,
                "findings_total": data.findings_total,
                "high_count": data.high_count,
                "paper_linters": data.paper_linters,
                "shortcuts_no_trigger": data.shortcuts_no_trigger,
                "shortcuts_total": data.shortcuts_total,
            },
            "reuse": items,
            "truncated_reuse_dirs": omitted,
        });
        output::canonical(&val)
    })?;
    text.ok_or_else(|| "brief exceeds --budget-bytes".into())
}

pub fn render_md(data: &BriefData, budget_bytes: usize) -> Result<String> {
    let rev: String = data
        .revision
        .as_deref()
        .map_or_else(|| "none".into(), |r| r.chars().take(12).collect());
    let header = format!(
        "# Garden Brief: `{}` | mode={} | {} ({}/100) | rev={}",
        data.repo, data.mode, data.maturity, data.verified_score, rev
    );
    let blocking = if data.blocking_entries.is_empty() {
        "unknown".into()
    } else {
        data.blocking_entries.join(", ")
    };
    let paper = if data.paper_configs.is_empty() {
        "none".into()
    } else {
        data.paper_configs.join(", ")
    };
    let gate_line = format!("Gate: blocking={blocking} | paper={paper}");
    let debt_line = format!(
        "Debt: findings={} (high={}, paper={}, markers={}, shortcuts={}, no-trigger={})",
        data.findings_total,
        data.high_count,
        data.paper_linters,
        data.debt_markers,
        data.shortcuts_total,
        data.shortcuts_no_trigger,
    );
    let next_line = format!("Next: {} -> {}", data.limiting, data.next_repair);

    let assemble = |items: &[ReuseRow], omitted: usize, inc_debt: bool, inc_next: bool| {
        let mut lines = vec![header.clone(), gate_line.clone()];
        if inc_debt {
            lines.push(debt_line.clone());
        }
        if inc_next {
            lines.push(next_line.clone());
        }
        if !items.is_empty() {
            lines.push("Reuse:".into());
            for row in items {
                lines.push(format!("- `{}/`: {}", row.dir, row.symbols.join(", ")));
            }
            if omitted > 0 {
                lines.push(format!("(... {omitted} more dirs omitted)"));
            }
        }
        lines.join("\n") + "\n"
    };

    if let Some(text) = fit_reuse_prefix(&data.reuse, budget_bytes, |items, omitted| {
        Ok(assemble(items, omitted, true, true))
    })? {
        return Ok(text);
    }
    for (inc_debt, inc_next) in [(true, false), (false, false)] {
        let text = assemble(&[], data.reuse.len(), inc_debt, inc_next);
        if text.len() <= budget_bytes {
            return Ok(text);
        }
    }
    Err("brief exceeds --budget-bytes".into())
}
