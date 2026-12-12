use crate::{
    inventory::Inventory,
    model::{Finding, Result},
};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

pub fn is_secondary_rule(rel_path: &str, name: &str) -> bool {
    if matches!(
        name,
        "CLAUDE.md"
            | "GEMINI.md"
            | "COPILOT.md"
            | ".cursorrules"
            | ".windsurfrules"
            | ".clinerules"
            | ".roorules"
    ) || rel_path == ".github/copilot-instructions.md"
    {
        return true;
    }
    let padded = format!("/{rel_path}");
    [
        "/.cursor/rules/",
        "/.windsurf/rules/",
        "/.clinerules/",
        "/.roo/rules/",
        "/.kiro/steering/",
        "/.github/instructions/",
    ]
    .iter()
    .any(|seg| padded.contains(seg))
}

pub fn classify_prose(rel_path: &str, name: &str) -> Option<&'static str> {
    if name == "AGENTS.md" || is_secondary_rule(rel_path, name) {
        return Some("rule");
    }
    let padded = format!("/{rel_path}");
    if name == "SKILL.md"
        || (rel_path.ends_with(".md")
            && [
                "/skills/",
                "/.claude/skills/",
                "/.agents/skills/",
                "/.codex/skills/",
                "/.cursor/skills/",
                "/.gemini/skills/",
                "/.opencode/skills/",
            ]
            .iter()
            .any(|seg| padded.contains(seg)))
    {
        return Some("skill");
    }
    if matches!(name, "ARCHITECTURE.md" | "CONVENTIONS.md" | "CONTRIBUTING.md")
        || ((rel_path.ends_with(".md") || rel_path.ends_with(".txt"))
            && [
                "/docs/",
                "/specs/",
                "/spec/",
                "/adr/",
                "/rfcs/",
                "/references/",
            ]
            .iter()
            .any(|seg| padded.contains(seg)))
    {
        return Some("spec");
    }
    None
}

struct ProseRow {
    bytes: usize,
    category: &'static str,
    flags: Vec<&'static str>,
    lines: usize,
    rel_path: String,
    workspace: String,
}

pub fn build(
    root: &Path,
    inv: &Inventory,
    findings: &[Finding],
    budget_bytes: Option<usize>,
) -> Result<Value> {
    if let Some(0) = budget_bytes {
        return Err("expected --prose-budget-bytes >= 1".into());
    }
    let mut per_file_flags: BTreeMap<&str, BTreeSet<&'static str>> = BTreeMap::new();
    let mut duplicate_rules = 0usize;
    let mut bloated_agents = 0usize;
    for f in findings {
        match f.key.rule.as_str() {
            "repo.duplicate-rules" => {
                duplicate_rules += 1;
                per_file_flags
                    .entry(&f.key.rel_path)
                    .or_default()
                    .insert("duplicate-rule");
            }
            "repo.bloated-agents" => {
                bloated_agents += 1;
                per_file_flags
                    .entry(&f.key.rel_path)
                    .or_default()
                    .insert("bloated-agents");
            }
            _ => {}
        }
    }
    let mut rows = Vec::new();
    let mut rule_files = 0usize;
    let mut rule_bytes = 0usize;
    let mut skill_files = 0usize;
    let mut skill_bytes = 0usize;
    let mut spec_files = 0usize;
    let mut spec_bytes = 0usize;
    let mut total_bytes = 0usize;
    let mut total_lines = 0usize;
    for item in &inv.files {
        if item.role != "prod" {
            continue;
        }
        let Some(cat) = classify_prose(&item.rel, item.name()) else {
            continue;
        };
        let text = inv.text(&item.rel)?;
        let nbytes = text.len();
        let nlines = text.lines().count();
        total_bytes += nbytes;
        total_lines += nlines;
        match cat {
            "rule" => {
                rule_files += 1;
                rule_bytes += nbytes;
            }
            "skill" => {
                skill_files += 1;
                skill_bytes += nbytes;
            }
            _ => {
                spec_files += 1;
                spec_bytes += nbytes;
            }
        }
        let flags = per_file_flags
            .get(item.rel.as_str())
            .map(|s| s.iter().copied().collect())
            .unwrap_or_default();
        rows.push(ProseRow {
            bytes: nbytes,
            category: cat,
            flags,
            lines: nlines,
            rel_path: item.rel.clone(),
            workspace: item.workspace.clone(),
        });
    }
    rows.sort_by(|a, b| b.bytes.cmp(&a.bytes).then_with(|| a.rel_path.cmp(&b.rel_path)));
    let files_total = rows.len();
    let files_json: Vec<Value> = rows
        .into_iter()
        .map(|r| {
            json!({
                "bytes": r.bytes,
                "category": r.category,
                "flags": r.flags,
                "lines": r.lines,
                "rel_path": r.rel_path,
                "workspace": r.workspace,
            })
        })
        .collect();
    let budget_exceeded = budget_bytes.is_some_and(|b| total_bytes > b);
    Ok(json!({
        "schema_version": "1.0",
        "repo": root.file_name().unwrap_or_default().to_string_lossy(),
        "revision": inv.revision,
        "budget_bytes": budget_bytes,
        "files": files_json,
        "summary": {
            "bloated_agents": bloated_agents,
            "budget_exceeded": budget_exceeded,
            "duplicate_rules": duplicate_rules,
            "files_total": files_total,
            "rule_bytes": rule_bytes,
            "rule_files": rule_files,
            "skill_bytes": skill_bytes,
            "skill_files": skill_files,
            "spec_bytes": spec_bytes,
            "spec_files": spec_files,
            "total_bytes": total_bytes,
            "total_lines": total_lines,
        },
    }))
}

pub fn render_md(data: &Value) -> String {
    let s = &data["summary"];
    let repo = data["repo"].as_str().unwrap_or("");
    let total_bytes = s["total_bytes"].as_u64().unwrap_or(0);
    let budget_str = match data["budget_bytes"].as_u64() {
        None => "none".to_owned(),
        Some(b) => {
            let status = if s["budget_exceeded"].as_bool().unwrap_or(false) {
                "EXCEEDED"
            } else {
                "OK"
            };
            format!("{total_bytes} / {b} B ({status})")
        }
    };
    let mut lines = vec![
        format!("# Garden Prose Inventory: `{repo}`"),
        String::new(),
        format!(
            "Files: **{}** · Total: **{} B** ({} lines) · Rules: {} B ({}) · Skills: {} B ({}) · Specs: {} B ({}) · Budget: {}",
            s["files_total"].as_u64().unwrap_or(0),
            total_bytes,
            s["total_lines"].as_u64().unwrap_or(0),
            s["rule_bytes"].as_u64().unwrap_or(0),
            s["rule_files"].as_u64().unwrap_or(0),
            s["skill_bytes"].as_u64().unwrap_or(0),
            s["skill_files"].as_u64().unwrap_or(0),
            s["spec_bytes"].as_u64().unwrap_or(0),
            s["spec_files"].as_u64().unwrap_or(0),
            budget_str,
        ),
        String::new(),
    ];
    let files = data["files"].as_array();
    if let Some(arr) = files.filter(|a| !a.is_empty()) {
        lines.push("| Category | Path | Bytes | Lines | Flags |".to_owned());
        lines.push("|---|---|---:|---:|---|".to_owned());
        for row in arr {
            let flags = row["flags"]
                .as_array()
                .map(|fs| {
                    fs.iter()
                        .filter_map(Value::as_str)
                        .collect::<Vec<_>>()
                        .join(", ")
                })
                .filter(|s| !s.is_empty())
                .unwrap_or_else(|| "-".to_owned());
            lines.push(format!(
                "| {} | `{}` | {} | {} | {} |",
                row["category"].as_str().unwrap_or(""),
                row["rel_path"].as_str().unwrap_or(""),
                row["bytes"].as_u64().unwrap_or(0),
                row["lines"].as_u64().unwrap_or(0),
                flags,
            ));
        }
    } else {
        lines.push("No agent-facing prose files discovered.".to_owned());
    }
    lines.push(String::new());
    lines.push("Triage: Restates code (delete) | Mechanically enforceable (compile to L1-L3, delete) | Judgment call (keep only after blinded ablation beats pre-registered prune threshold).".to_owned());
    lines.join("\n") + "\n"
}
