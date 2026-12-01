use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Sync + Send>>;

#[derive(Serialize)]
pub struct Check {
    pub name: &'static str,
    pub status: &'static str,
    pub points: u8,
    pub evidence: String,
}
#[derive(Serialize)]
pub struct Capability {
    pub name: &'static str,
    pub checks: [Check; 4],
    pub verified: u8,
    pub unknown_potential: u8,
}
pub struct Score {
    pub caps: Vec<Capability>,
    pub total: u8,
    pub unknown: u8,
    pub maturity: &'static str,
}

pub fn check(name: &'static str, condition: impl Into<Option<bool>>, yes: &str, no: &str) -> Check {
    let (status, points, evidence) = match condition.into() {
        Some(true) => ("pass", 5, yes),
        Some(false) => ("fail", 0, no),
        None => ("unknown", 0, no),
    };
    Check {
        name,
        status,
        points,
        evidence: evidence.into(),
    }
}
pub fn capability(name: &'static str, checks: [Check; 4]) -> Capability {
    let verified = checks.iter().map(|c| c.points).sum();
    let unknown_potential = checks.iter().filter(|c| c.status == "unknown").count() as u8 * 5;
    Capability {
        name,
        checks,
        verified,
        unknown_potential,
    }
}

macro_rules! re {
    ($pattern:literal) => {{
        static PATTERN: std::sync::LazyLock<regex::Regex> = std::sync::LazyLock::new(|| {
            regex::Regex::new($pattern).unwrap_or_else(|err| {
                eprintln!("invalid built-in pattern: {err}");
                std::process::exit(2)
            })
        });
        &*PATTERN
    }};
}

#[derive(Clone, Debug, Eq, Ord, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Key {
    pub rule: String,
    pub workspace: String,
    pub rel_path: String,
    pub symbol: String,
    pub normalized_token: String,
}

#[derive(Clone, Debug, Eq, Ord, PartialEq, PartialOrd, Serialize)]
pub struct Finding {
    #[serde(flatten)]
    pub key: Key,
    pub line: usize,
    pub severity: String,
}

impl Finding {
    pub fn new(
        rule: &str,
        workspace: &str,
        rel: &str,
        symbol: &str,
        token: &str,
        line: usize,
        severity: &str,
    ) -> Self {
        Self {
            key: Key {
                rule: rule.into(),
                workspace: workspace.into(),
                rel_path: rel.into(),
                symbol: symbol.into(),
                normalized_token: token.into(),
            },
            line,
            severity: severity.into(),
        }
    }
}

#[derive(Default, Serialize)]
pub struct Workspace {
    pub path: String,
    pub stacks: BTreeSet<String>,
    pub files: BTreeMap<String, usize>,
}

#[derive(Serialize)]
pub struct Trace {
    pub workspace: String,
    pub tool: String,
    pub kind: &'static str,
    pub config: String,
    pub status: &'static str,
    pub chain: Vec<String>,
    pub shared_entry: String,
}
