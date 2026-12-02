use crate::{
    gates::Gates,
    inventory::{bounded_bytes, language, Inventory},
    model::{Finding, Result},
    ratchet::Delta,
    runtime::{brief::extract_exports, stable_id},
    source::Source,
};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;
use std::process::Command;

const DYNAMIC_NOTE: &str = "dynamic dispatch, reflection, and runtime-only references";

type ChangedEntry = (String, String, Option<String>);

fn parse_changed_files0(path: &Path) -> Result<Vec<ChangedEntry>> {
    let raw = bounded_bytes(path)?;
    let mut seen = BTreeSet::new();
    let mut out = Vec::new();
    for part in raw.split(|&b| b == 0) {
        if part.is_empty() {
            continue;
        }
        let rel = std::str::from_utf8(part)
            .map_err(|_| "invalid UTF-8 in --changed-files0")?;
        if rel.starts_with('/') || rel.contains('\\') || rel.split('/').any(|s| s == "..") {
            return Err(format!("invalid relative path in --changed-files0: {rel}").into());
        }
        let norm = rel
            .split('/')
            .filter(|s| !s.is_empty() && *s != ".")
            .collect::<Vec<_>>()
            .join("/");
        if !norm.is_empty() && seen.insert(norm.clone()) {
            out.push(("M".into(), norm, None));
        }
    }
    out.sort();
    Ok(out)
}

fn parse_git_name_status(raw: &[u8]) -> Vec<ChangedEntry> {
    let tokens: Vec<String> = raw
        .split(|&b| b == 0)
        .map(|s| String::from_utf8_lossy(s).into_owned())
        .collect();
    let mut entries = Vec::new();
    let mut i = 0;
    while i < tokens.len() {
        let status = &tokens[i];
        i += 1;
        if status.is_empty() {
            continue;
        }
        let code: String = status.chars().take(1).collect();
        if matches!(code.as_str(), "R" | "C") {
            if i + 1 >= tokens.len() {
                break;
            }
            let old_path = tokens[i].clone();
            let new_path = tokens[i + 1].clone();
            i += 2;
            entries.push((code, new_path, Some(old_path)));
        } else {
            if i >= tokens.len() {
                break;
            }
            entries.push((code, tokens[i].clone(), None));
            i += 1;
        }
    }
    entries.sort_by(|a, b| {
        a.1.cmp(&b.1)
            .then_with(|| a.0.cmp(&b.0))
            .then_with(|| a.2.as_deref().unwrap_or("").cmp(b.2.as_deref().unwrap_or("")))
    });
    entries
}

fn resolve_commit(root: &Path, rev: &str) -> Result<String> {
    let out = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(["rev-parse", "--verify", "--end-of-options"])
        .arg(format!("{rev}^{{commit}}"))
        .output()?;
    if !out.status.success() {
        return Err(format!("invalid git commit revision: {rev}").into());
    }
    Ok(String::from_utf8(out.stdout)?.trim().to_owned())
}

fn git_changed(
    root: &Path,
    base: Option<&str>,
    head: Option<&str>,
) -> Result<(Vec<ChangedEntry>, Vec<String>)> {
    if let Some(b) = base {
        let base_sha = resolve_commit(root, b)?;
        let head_sha = resolve_commit(root, head.unwrap_or("HEAD"))?;
        let cur_head = resolve_commit(root, "HEAD")?;
        if head_sha != cur_head {
            return Err(
                "--head must match current working tree HEAD for accurate symbol inspection".into(),
            );
        }
        let out = Command::new("git")
            .arg("-C")
            .arg(root)
            .args([
                "diff",
                "--relative",
                "--name-status",
                "-z",
                &base_sha,
                &head_sha,
                "--",
                ".",
            ])
            .output()?;
        if !out.status.success() {
            return Err(format!("git diff failed for --base {b}").into());
        }
        return Ok((parse_git_name_status(&out.stdout), Vec::new()));
    }
    let out = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(["diff", "--relative", "--name-status", "-z", "HEAD", "--", "."])
        .output()?;
    if !out.status.success() {
        return Ok((
            Vec::new(),
            vec!["no git diff available; pass --base SHA or --changed-files0".into()],
        ));
    }
    let mut entries = parse_git_name_status(&out.stdout);
    let mut seen: BTreeSet<String> = entries.iter().map(|(_, rel, _)| rel.clone()).collect();
    if let Ok(untracked) = Command::new("git")
        .arg("-C")
        .arg(root)
        .args([
            "ls-files",
            "--others",
            "--exclude-standard",
            "-z",
            "--",
            ".",
        ])
        .output()
    {
        if untracked.status.success() {
            for part in untracked.stdout.split(|&b| b == 0) {
                if part.is_empty() {
                    continue;
                }
                let rel = String::from_utf8_lossy(part).into_owned();
                if seen.insert(rel.clone()) {
                    entries.push(("A".into(), rel, None));
                }
            }
        }
    }
    entries.sort_by(|a, b| {
        a.1.cmp(&b.1)
            .then_with(|| a.0.cmp(&b.0))
            .then_with(|| a.2.as_deref().unwrap_or("").cmp(b.2.as_deref().unwrap_or("")))
    });
    Ok((entries, Vec::new()))
}

fn is_supported_export_ext(ext: &str) -> bool {
    matches!(
        ext,
        "py" | "js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "vue" | "go" | "rs" | "java" | "swift"
    )
}

pub struct DiffSpec<'a> {
    pub base: Option<&'a str>,
    pub head: Option<&'a str>,
    pub changed_files0: Option<&'a Path>,
}

pub fn build(
    root: &Path,
    inv: &Inventory,
    gates: &Gates,
    findings: &[Finding],
    delta: &Delta,
    spec: DiffSpec<'_>,
) -> Result<Value> {
    let (entries, mut notes) = if let Some(path) = spec.changed_files0 {
        (parse_changed_files0(path)?, Vec::new())
    } else {
        git_changed(root, spec.base, spec.head)?
    };
    let file_map: BTreeMap<&str, &crate::inventory::File> =
        inv.files.iter().map(|f| (f.rel.as_str(), f)).collect();
    let mut changed_rows = Vec::new();
    let mut changed_set = BTreeSet::new();
    let mut symbol_defs: Vec<(String, String, String)> = Vec::new();
    let mut target_symbols = BTreeSet::new();
    for (code, rel, old_path) in entries {
        changed_set.insert(rel.clone());
        changed_rows.push(json!({
            "old_path": old_path,
            "rel_path": rel,
            "status": code,
        }));
        let Some(&item) = (code != "D")
            .then(|| file_map.get(rel.as_str()))
            .flatten()
        else {
            notes.push(format!("deleted or absent file: {rel}"));
            continue;
        };
        if item.role != "prod" {
            continue;
        }
        if !is_supported_export_ext(item.ext()) {
            notes.push(format!("unsupported language for symbol impact: {rel}"));
            continue;
        }
        let text = inv.text(&item.rel)?;
        for sym in extract_exports(item.ext(), &text) {
            if sym.chars().count() >= 3 {
                target_symbols.insert(sym.clone());
                symbol_defs.push((item.workspace.clone(), rel.clone(), sym));
            }
        }
    }
    symbol_defs.sort();
    let mut prod_hits: BTreeMap<String, Vec<(String, usize)>> = BTreeMap::new();
    let mut test_hits: BTreeMap<String, BTreeSet<String>> = BTreeMap::new();
    if !target_symbols.is_empty() {
        let ident_re = re!(r"[A-Za-z_$][A-Za-z0-9_$]*");
        for (&rel, &item) in &file_map {
            if !matches!(item.role, "prod" | "test") || language(item.ext()).is_none() {
                continue;
            }
            let text = inv.text(rel)?;
            let src = Source::new(&text, item.ext());
            let mut first_line: BTreeMap<&str, usize> = BTreeMap::new();
            for m in ident_re.find_iter(&src.code) {
                let tok = m.as_str();
                if target_symbols.contains(tok) && !first_line.contains_key(tok) {
                    first_line.insert(tok, src.line(m.start()));
                }
            }
            for (tok, line) in first_line {
                if item.role == "prod" {
                    prod_hits
                        .entry(tok.to_owned())
                        .or_default()
                        .push((rel.to_owned(), line));
                } else {
                    test_hits
                        .entry(tok.to_owned())
                        .or_default()
                        .insert(rel.to_owned());
                }
            }
        }
    }
    let mut impacts = Vec::new();
    for (workspace, rel, sym) in symbol_defs {
        let callers: Vec<Value> = prod_hits
            .get(&sym)
            .into_iter()
            .flatten()
            .filter(|(p, _)| p != &rel)
            .map(|(p, l)| json!({"line": l, "rel_path": p}))
            .collect();
        let tests: Vec<String> = test_hits
            .get(&sym)
            .into_iter()
            .flatten()
            .filter(|p| *p != &rel)
            .cloned()
            .collect();
        let omitted_callers = callers.len().saturating_sub(20);
        let omitted_tests = tests.len().saturating_sub(20);
        impacts.push(json!({
            "callers": callers.into_iter().take(20).collect::<Vec<_>>(),
            "omitted_callers": omitted_callers,
            "omitted_tests": omitted_tests,
            "rel_path": rel,
            "related_tests": tests.into_iter().take(20).collect::<Vec<_>>(),
            "symbol": sym,
            "workspace": workspace,
        }));
    }
    let mut scoped: Vec<&Finding> = findings
        .iter()
        .filter(|f| changed_set.contains(&f.key.rel_path))
        .collect();
    scoped.sort_by_key(|f| (f.key.rule != "gate.paper-linter", f.severity != "high"));
    let finding_rows: Vec<Value> = scoped
        .into_iter()
        .map(|f| {
            json!({
                "id": stable_id(&f.key.rule, &f.key.workspace, &f.key.symbol),
                "line": f.line,
                "rel_path": f.key.rel_path,
                "rule": f.key.rule,
                "severity": f.severity,
                "symbol": f.key.symbol,
                "token": f.key.normalized_token,
                "workspace": f.key.workspace,
            })
        })
        .collect();
    let mut touched_ws: BTreeSet<&str> = changed_set
        .iter()
        .filter_map(|r| file_map.get(r.as_str()).map(|f| f.workspace.as_str()))
        .collect();
    if touched_ws.is_empty() {
        touched_ws.insert(".");
    }
    let gate_rows: Vec<Value> = gates
        .traces
        .iter()
        .filter(|t| touched_ws.contains(t.workspace.as_str()))
        .map(|t| json!(t))
        .collect();
    let mut dedup_notes: Vec<String> = notes
        .into_iter()
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    dedup_notes.push(DYNAMIC_NOTE.into());
    Ok(json!({
        "schema_version": "1.0",
        "repo": root.file_name().unwrap_or_default().to_string_lossy(),
        "revision": inv.revision,
        "changed_files": changed_rows,
        "impacts": impacts,
        "findings": finding_rows,
        "gates": gate_rows,
        "ratchet": delta,
        "not_checked": dedup_notes,
    }))
}

pub fn render_md(data: &Value) -> String {
    let repo = data["repo"].as_str().unwrap_or("");
    let changed = data["changed_files"].as_array().map_or(0, Vec::len);
    let impacts = data["impacts"].as_array().map_or(&[][..], Vec::as_slice);
    let findings = data["findings"].as_array().map_or(&[][..], Vec::as_slice);
    let gates = data["gates"].as_array().map_or(&[][..], Vec::as_slice);
    let not_checked = data["not_checked"]
        .as_array()
        .map_or(&[][..], Vec::as_slice);
    let mut lines = vec![
        format!("# Garden Diff Impact: `{repo}`"),
        String::new(),
        format!(
            "Changed files: **{}** · Exported symbols: **{}** · Findings: **{}**",
            changed,
            impacts.len(),
            findings.len()
        ),
        String::new(),
        "## Findings".into(),
    ];
    for f in findings {
        lines.push(format!(
            "- {} `{}` ({}) · `{}:{}` · {}",
            f["id"].as_str().unwrap_or(""),
            f["rule"].as_str().unwrap_or(""),
            f["severity"].as_str().unwrap_or(""),
            f["rel_path"].as_str().unwrap_or(""),
            f["line"].as_u64().unwrap_or(0),
            f["symbol"].as_str().unwrap_or(""),
        ));
    }
    if findings.is_empty() {
        lines.push("None.".into());
    }
    lines.extend([String::new(), "## Symbol Impact".into()]);
    for row in impacts {
        let callers = row["callers"].as_array().map_or(&[][..], Vec::as_slice);
        let tests = row["related_tests"]
            .as_array()
            .map_or(&[][..], Vec::as_slice);
        let mut c_list = callers
            .iter()
            .take(5)
            .map(|c| {
                format!(
                    "{}:{}",
                    c["rel_path"].as_str().unwrap_or(""),
                    c["line"].as_u64().unwrap_or(0)
                )
            })
            .collect::<Vec<_>>()
            .join(", ");
        if c_list.is_empty() {
            c_list = "none".into();
        }
        let omitted_c = row["omitted_callers"].as_u64().unwrap_or(0) as usize;
        if omitted_c > 0 || callers.len() > 5 {
            let more = omitted_c + callers.len().saturating_sub(5);
            c_list.push_str(&format!(" (+{more} more)"));
        }
        let mut t_list = tests
            .iter()
            .take(5)
            .filter_map(|t| t.as_str())
            .collect::<Vec<_>>()
            .join(", ");
        if t_list.is_empty() {
            t_list = "none".into();
        }
        let omitted_t = row["omitted_tests"].as_u64().unwrap_or(0) as usize;
        if omitted_t > 0 || tests.len() > 5 {
            let more = omitted_t + tests.len().saturating_sub(5);
            t_list.push_str(&format!(" (+{more} more)"));
        }
        lines.push(format!(
            "- `{}` (`{}`) → callers: {c_list} | tests: {t_list}",
            row["symbol"].as_str().unwrap_or(""),
            row["rel_path"].as_str().unwrap_or(""),
        ));
    }
    if impacts.is_empty() {
        lines.push("No exported production symbols in changed files.".into());
    }
    lines.extend([String::new(), "## Gates".into()]);
    for g in gates {
        let cfg = g["config"].as_str().unwrap_or("");
        let tool = g["tool"].as_str().unwrap_or("");
        let label = if cfg.is_empty() { tool } else { cfg };
        let chain_vec: Vec<&str> = g["chain"]
            .as_array()
            .map(|a| a.iter().filter_map(|v| v.as_str()).collect())
            .unwrap_or_default();
        let chain = if chain_vec.is_empty() {
            tool.to_owned()
        } else {
            chain_vec.join(" → ")
        };
        lines.push(format!(
            "- `{label}` · {} · {chain}",
            g["status"].as_str().unwrap_or("")
        ));
    }
    if gates.is_empty() {
        lines.push("No literal lint or test paths discovered for touched workspaces.".into());
    }
    lines.extend([String::new(), "## Not Checked".into()]);
    for note in not_checked {
        lines.push(format!("- {}", note.as_str().unwrap_or("")));
    }
    lines.join("\n") + "\n"
}
