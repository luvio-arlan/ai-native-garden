use crate::{
    inventory::Inventory,
    model::{Finding, Result},
    ratchet::Delta,
    runtime::{is_valid_iso_date, shortcut_status, stable_id, ShortcutRecord},
};
use serde_json::{json, Map, Value};
use std::collections::BTreeSet;
use std::path::Path;
use std::process::Command;

fn status_rank(s: &str) -> u8 {
    match s {
        "no-trigger" => 0,
        "trigger-met" => 1,
        _ => 2,
    }
}

pub fn validate_date(value: Option<&str>) -> Result<Option<String>> {
    let Some(s) = value else {
        return Ok(None);
    };
    if !is_valid_iso_date(s) {
        return Err("expected valid calendar date --as-of YYYY-MM-DD".into());
    }
    Ok(Some(s.to_owned()))
}

pub fn build(
    root: &Path,
    inv: &Inventory,
    shortcuts: &[ShortcutRecord],
    findings: &[Finding],
    delta: &Delta,
    as_of: Option<&str>,
) -> Result<Value> {
    let as_of = validate_date(as_of)?;
    let mut rows: Vec<(u8, &ShortcutRecord, &'static str)> = shortcuts
        .iter()
        .map(|rec| {
            let st = shortcut_status(&rec.trigger, as_of.as_deref());
            (status_rank(st), rec, st)
        })
        .collect();
    rows.sort_by(|a, b| a.0.cmp(&b.0).then_with(|| a.1.cmp(b.1)));
    let mut no_trigger = 0usize;
    let mut trigger_met = 0usize;
    let mut unverified = 0usize;
    let sc_items: Vec<Value> = rows
        .into_iter()
        .map(|(_, rec, st)| {
            match st {
                "no-trigger" => no_trigger += 1,
                "trigger-met" => trigger_met += 1,
                _ => unverified += 1,
            }
            json!({
                "ceiling": rec.ceiling,
                "id": stable_id("ledger.shortcut", &rec.workspace, &format!("{}:{}", rec.symbol, rec.rel_path)),
                "line": rec.line,
                "rel_path": rec.rel_path,
                "status": st,
                "symbol": rec.symbol,
                "trigger": rec.trigger,
                "workspace": rec.workspace,
            })
        })
        .collect();
    let markers: Vec<Value> = findings
        .iter()
        .filter(|f| f.key.rule == "repo.debt-marker")
        .map(|f| {
            json!({
                "id": stable_id(&f.key.rule, &f.key.workspace, &f.key.symbol),
                "line": f.line,
                "rel_path": f.key.rel_path,
                "symbol": f.key.symbol,
                "token": f.key.normalized_token,
                "workspace": f.key.workspace,
            })
        })
        .collect();
    let ratchet_new = delta.get("new").map_or(0, Vec::len);
    let ratchet_worsened = delta.get("worsened").map_or(0, Vec::len);
    Ok(json!({
        "schema_version": "1.0",
        "repo": root.file_name().unwrap_or_default().to_string_lossy(),
        "revision": inv.revision,
        "as_of": as_of,
        "shortcuts": sc_items,
        "debt_markers": markers,
        "ratchet": delta,
        "summary": {
            "debt_markers": markers.len(),
            "no_trigger": no_trigger,
            "ratchet_new": ratchet_new,
            "ratchet_worsened": ratchet_worsened,
            "shortcuts_total": sc_items.len(),
            "trigger_met": trigger_met,
            "unverified": unverified,
        },
    }))
}

pub fn render_md(data: &Value) -> String {
    let repo = data["repo"].as_str().unwrap_or("");
    let s = &data["summary"];
    let shortcuts = data["shortcuts"].as_array().map_or(&[][..], Vec::as_slice);
    let markers = data["debt_markers"]
        .as_array()
        .map_or(&[][..], Vec::as_slice);
    let regs = s["ratchet_new"].as_u64().unwrap_or(0) + s["ratchet_worsened"].as_u64().unwrap_or(0);
    let mut lines = vec![
        format!("# Garden Debt Ledger: `{repo}`"),
        String::new(),
        format!(
            "Shortcuts: **{}** (`no-trigger`: {}, `trigger-met`: {}, `unverified`: {}) · Markers: **{}** · Ratchet regressions: **{}**",
            s["shortcuts_total"].as_u64().unwrap_or(0),
            s["no_trigger"].as_u64().unwrap_or(0),
            s["trigger_met"].as_u64().unwrap_or(0),
            s["unverified"].as_u64().unwrap_or(0),
            s["debt_markers"].as_u64().unwrap_or(0),
            regs,
        ),
        String::new(),
        "## Shortcuts".into(),
    ];
    for row in shortcuts {
        let ceil = row["ceiling"].as_str().unwrap_or("");
        let trig = row["trigger"].as_str().unwrap_or("");
        lines.push(format!(
            "- {} [{}] `{}:{}` ({}) · ceiling: {} | trigger: {}",
            row["id"].as_str().unwrap_or(""),
            row["status"].as_str().unwrap_or(""),
            row["rel_path"].as_str().unwrap_or(""),
            row["line"].as_u64().unwrap_or(0),
            row["symbol"].as_str().unwrap_or(""),
            if ceil.is_empty() { "<unspecified>" } else { ceil },
            if trig.is_empty() { "<missing>" } else { trig },
        ));
    }
    if shortcuts.is_empty() {
        lines.push("None.".into());
    }
    lines.extend([String::new(), "## Debt Markers".into()]);
    for m in markers.iter().take(20) {
        lines.push(format!(
            "- {} `{}` · `{}:{}` · {}",
            m["id"].as_str().unwrap_or(""),
            m["token"].as_str().unwrap_or(""),
            m["rel_path"].as_str().unwrap_or(""),
            m["line"].as_u64().unwrap_or(0),
            m["symbol"].as_str().unwrap_or(""),
        ));
    }
    if markers.len() > 20 {
        lines.push("See `--format json` for all debt markers.".into());
    }
    if markers.is_empty() {
        lines.push("None.".into());
    }
    lines.join("\n") + "\n"
}

pub fn capture_evidence(root: &Path, receipt: Value) -> Result<Value> {
    let obj = receipt.as_object().ok_or("invalid receipt object")?;
    let rev = obj
        .get("revision")
        .and_then(Value::as_str)
        .filter(|s| s.chars().count() >= 7)
        .ok_or("invalid receipt revision (min 7 chars)")?;
    let dirty = match obj.get("tree_dirty") {
        None => false,
        Some(v) => v.as_bool().ok_or("invalid receipt tree_dirty flag")?,
    };
    let steps = obj
        .get("steps")
        .and_then(Value::as_array)
        .ok_or("invalid receipt steps list")?;
    let mut statuses: Map<String, Value> = Map::new();
    let mut artifacts = BTreeSet::new();
    for step in steps {
        let map = step.as_object().ok_or("invalid receipt step")?;
        let sid = map
            .get("id")
            .and_then(Value::as_str)
            .ok_or("invalid receipt step fields")?;
        let st = map
            .get("status")
            .and_then(Value::as_str)
            .filter(|s| matches!(*s, "passed" | "failed" | "skipped"))
            .ok_or("invalid receipt step fields")?;
        let art = match map.get("artifact") {
            None => "",
            Some(v) => v.as_str().ok_or("invalid receipt step fields")?,
        };
        if !art.is_empty() {
            artifacts.insert(art.to_owned());
        }
        let key = match sid {
            "build" => Some("build_ok"),
            "tests" => Some("tests_ok"),
            "negative_control" => Some("negative_control_ok"),
            "runtime_perf" => Some("runtime_perf_ok"),
            _ => None,
        };
        if let Some(k) = key {
            if st == "failed" {
                statuses.insert(k.into(), Value::Bool(false));
            } else if st == "passed" && !statuses.contains_key(k) {
                statuses.insert(k.into(), Value::Bool(true));
            }
        }
    }
    let head = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(["rev-parse", "--verify", "HEAD"])
        .output()
        .ok()
        .filter(|o| o.status.success())
        .map(|o| String::from_utf8_lossy(&o.stdout).trim().to_owned())
        .unwrap_or_default();
    let matches_head = !head.is_empty() && head.starts_with(rev);
    let mut out = Map::new();
    out.insert(
        "artifacts".into(),
        Value::Array(artifacts.into_iter().map(Value::String).collect()),
    );
    out.insert("revision".into(), Value::String(rev.into()));
    if matches_head && !dirty {
        for (k, v) in statuses {
            out.insert(k, v);
        }
    }
    Ok(Value::Object(out))
}
