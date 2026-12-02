use crate::model::{Finding, Key, Result};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
pub type Counts = BTreeMap<Key, u64>;
pub const STATUS: [&str; 4] = ["new", "worsened", "unchanged", "resolved"];
pub type Delta = BTreeMap<&'static str, Vec<Value>>;

pub fn load(data: Value) -> Result<Counts> {
    if !matches!(data["schema_version"].as_str(), Some("2.0" | "2.1")) {
        return Err("expected baseline schema_version 2.0 or 2.1".into());
    }
    let mut counts = Counts::new();
    for row in data["entries"]
        .as_array()
        .ok_or("expected baseline entries")?
    {
        if let Some(intent) = row.get("intent") {
            let map = intent.as_object().ok_or("invalid baseline intent")?;
            if !map
                .iter()
                .all(|(k, v)| matches!(k.as_str(), "ceiling" | "trigger" | "gate") && v.is_string())
            {
                return Err("invalid baseline intent".into());
            }
        }
        let key = serde_json::from_value(row.clone())?;
        let count = row["count"]
            .as_u64()
            .filter(|&n| n > 0)
            .ok_or("invalid baseline count")?;
        if counts.insert(key, count).is_some() {
            return Err("duplicate baseline count".into());
        }
    }
    Ok(counts)
}
pub fn counts(items: &[Finding]) -> Counts {
    let mut map = Counts::new();
    for f in items {
        *map.entry(f.key.clone()).or_default() += 1;
    }
    map
}
pub fn baseline(counts: &Counts) -> Value {
    let entries: Vec<_> = counts
        .iter()
        .map(|(key, n)| {
            let mut row = json!(key);
            row["count"] = json!(n);
            row
        })
        .collect();
    json!({"schema_version":"2.0","entries":entries})
}
pub fn compare(old: Option<&Counts>, now: &Counts) -> Delta {
    let mut diff: Delta = STATUS.into_iter().map(|s| (s, vec![])).collect();
    if let Some(old) = old {
        for k in old.keys().chain(now.keys()).collect::<BTreeSet<_>>() {
            let before = *old.get(k).unwrap_or(&0);
            let after = *now.get(k).unwrap_or(&0);
            let s = if before == 0 {
                "new"
            } else if after > before {
                "worsened"
            } else if after == before {
                "unchanged"
            } else {
                "resolved"
            };
            let mut row = json!(k);
            row["before"] = before.into();
            row["after"] = after.into();
            diff.entry(s).or_default().push(row);
        }
    }
    diff
}
