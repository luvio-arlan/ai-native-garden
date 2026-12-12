pub mod brief;
pub mod debt;
pub mod impact;
pub mod prose;
pub mod sarif;

#[derive(Clone, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct ShortcutRecord {
    pub workspace: String,
    pub rel_path: String,
    pub line: usize,
    pub symbol: String,
    pub ceiling: String,
    pub trigger: String,
}

pub fn stable_id(rule: &str, workspace: &str, symbol: &str) -> String {
    let mut h: u32 = 2_166_136_261;
    for b in format!("{rule}\0{workspace}\0{symbol}").as_bytes() {
        h = (h ^ u32::from(*b)).wrapping_mul(16_777_619);
    }
    format!("#{:03}", h % 1000)
}

pub fn parse_shortcut(comment: &str) -> Option<(String, String)> {
    let mut raw = comment.trim();
    if raw.starts_with("/*") && raw.ends_with("*/") && raw.len() >= 4 {
        raw = raw[..raw.len() - 2].trim_end();
    }
    let caps = re!(r"(?is)^(?:#|//|/\*+)\s*(?:garden:shortcut|shortcut)\s*:\s*(.*)$").captures(raw)?;
    let body = caps
        .get(1)?
        .as_str()
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ");
    let trig_re = re!(r"(?i)\btrigger\s*=\s*");
    let ceil_re = re!(r"(?i)^ceiling\s*=\s*");
    let (ceiling, trigger) = if let Some(m) = trig_re.find(&body) {
        let before = &body[..m.start()];
        let after = &body[m.end()..];
        (
            ceil_re
                .replace(before, "")
                .trim_matches(|c: char| c.is_whitespace() || matches!(c, ',' | ';'))
                .to_owned(),
            after
                .trim_matches(|c: char| c.is_whitespace() || matches!(c, ',' | ';'))
                .to_owned(),
        )
    } else if ceil_re.is_match(&body) {
        (
            ceil_re
                .replace(&body, "")
                .trim_matches(|c: char| c.is_whitespace() || matches!(c, ',' | ';'))
                .to_owned(),
            String::new(),
        )
    } else if let Some((left, right)) = body.split_once(',') {
        (left.trim().to_owned(), right.trim().to_owned())
    } else {
        (body.trim().to_owned(), String::new())
    };
    Some((ceiling, trigger))
}

pub fn stable_fingerprint(
    rule: &str,
    workspace: &str,
    rel_path: &str,
    symbol: &str,
    token: &str,
) -> String {
    let mut h: u64 = 14_695_981_039_346_656_037;
    for b in format!("{rule}\0{workspace}\0{rel_path}\0{symbol}\0{token}").as_bytes() {
        h = (h ^ u64::from(*b)).wrapping_mul(1_099_511_628_211);
    }
    format!("{h:016x}")
}

pub fn is_valid_iso_date(value: &str) -> bool {
    let b = value.as_bytes();
    if b.len() != 10 || b[4] != b'-' || b[7] != b'-' {
        return false;
    }
    if !b[0..4].iter().all(u8::is_ascii_digit)
        || !b[5..7].iter().all(u8::is_ascii_digit)
        || !b[8..10].iter().all(u8::is_ascii_digit)
    {
        return false;
    }
    let Ok(year) = value[0..4].parse::<u32>() else {
        return false;
    };
    let Ok(month) = value[5..7].parse::<u32>() else {
        return false;
    };
    let Ok(day) = value[8..10].parse::<u32>() else {
        return false;
    };
    if !(1..=12).contains(&month) || day == 0 {
        return false;
    }
    let leap = (year.is_multiple_of(4) && !year.is_multiple_of(100)) || year.is_multiple_of(400);
    let max_day = match month {
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        4 | 6 | 9 | 11 => 30,
        2 if leap => 29,
        2 => 28,
        _ => 0,
    };
    day <= max_day
}

pub fn shortcut_status(trigger: &str, as_of: Option<&str>) -> &'static str {
    if trigger.is_empty() {
        return "no-trigger";
    }
    if let Some(limit) = as_of {
        for m in re!(r"\b([0-9]{4}-[0-9]{2}-[0-9]{2})\b").find_iter(trigger) {
            let cand = m.as_str();
            if is_valid_iso_date(cand) && cand <= limit {
                return "trigger-met";
            }
        }
    }
    "unverified"
}
