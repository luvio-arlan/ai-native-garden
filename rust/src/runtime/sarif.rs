use crate::{
    model::Finding,
    runtime::{stable_fingerprint, stable_id},
};
use serde_json::{json, Value};
use std::collections::BTreeSet;

const SARIF_SCHEMA: &str = "https://json.schemastore.org/sarif-2.1.0.json";
const REPO_URI: &str = "https://github.com/luvio-arlan/ai-native-garden";

fn encode_uri(rel_path: &str) -> String {
    let mut out = String::with_capacity(rel_path.len());
    for &b in rel_path.as_bytes() {
        if b.is_ascii_alphanumeric() || matches!(b, b'-' | b'.' | b'_' | b'~' | b'/') {
            out.push(char::from(b));
        } else {
            out.push_str(&format!("%{b:02X}"));
        }
    }
    out
}

pub fn build(findings: &[Finding]) -> Value {
    let rules: Vec<Value> = findings
        .iter()
        .map(|f| f.key.rule.as_str())
        .collect::<BTreeSet<_>>()
        .into_iter()
        .map(|r| json!({"id": r}))
        .collect();
    let results: Vec<Value> = findings
        .iter()
        .map(|f| {
            let level = if f.severity == "high" || f.key.rule == "gate.paper-linter" {
                "error"
            } else {
                "warning"
            };
            json!({
                "level": level,
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {"uri": encode_uri(&f.key.rel_path)},
                        "region": {"startLine": f.line.max(1)},
                    }
                }],
                "message": {"text": format!("{}: {} ({})", f.key.rule, f.key.symbol, f.key.normalized_token)},
                "partialFingerprints": {
                    "gardenFingerprint": stable_fingerprint(&f.key.rule, &f.key.workspace, &f.key.rel_path, &f.key.symbol, &f.key.normalized_token),
                    "gardenId": stable_id(&f.key.rule, &f.key.workspace, &f.key.symbol),
                },
                "ruleId": f.key.rule,
            })
        })
        .collect();
    json!({
        "$schema": SARIF_SCHEMA,
        "runs": [{
            "results": results,
            "tool": {
                "driver": {
                    "informationUri": REPO_URI,
                    "name": "ai-native-garden",
                    "rules": rules,
                    "version": "4.0.0",
                }
            },
        }],
        "version": "2.1.0",
    })
}
