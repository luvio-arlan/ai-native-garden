use crate::model::Result;
use serde_json::{json, Value};

pub fn validate(data: Value, revision: Option<&str>) -> Result<Value> {
    if !data.is_object() || data.get("revision").is_some_and(|r| !r.is_string()) {
        return Err("invalid evidence revision".into());
    }
    if data
        .get("artifacts")
        .is_some_and(|v| !v.is_array() && !v.is_object())
        || [
            "build_ok",
            "tests_ok",
            "negative_control_ok",
            "runtime_perf_ok",
        ]
        .iter()
        .any(|k| data.get(k).is_some_and(|v| !v.is_boolean()))
    {
        return Err("invalid evidence artifacts or run results".into());
    }
    let r = data["revision"].as_str().unwrap_or("");
    if r.len() >= 7 && revision.is_some_and(|s| s.starts_with(r)) {
        let mut data = data;
        if data.get("artifacts").is_none() {
            data["artifacts"] = json!([]);
        }
        Ok(data)
    } else {
        Ok(json!({}))
    }
}

pub fn inline(value: &Value) -> String {
    match value {
        Value::Array(a) => format!("[{}]", a.iter().map(inline).collect::<Vec<_>>().join(", ")),
        Value::Object(o) => format!(
            "{{{}}}",
            o.iter()
                .map(|(k, v)| format!("{}: {}", inline(&json!(k)), inline(v)))
                .collect::<Vec<_>>()
                .join(", ")
        ),
        _ => {
            let mut out = String::new();
            for c in value.to_string().chars() {
                if (' '..='~').contains(&c) {
                    out.push(c);
                } else {
                    for unit in c.encode_utf16(&mut [0; 2]) {
                        out.push_str(&format!("\\u{unit:04x}"));
                    }
                }
            }
            out
        }
    }
}
