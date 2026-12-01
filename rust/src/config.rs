use crate::inventory::{parent, Inventory};
use crate::model::Result;
use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};

const PATTERNS: &[(&str, &str)] = &[
    ("eslint", ".eslintrc* eslint.config.*"),
    ("oxlint", ".oxlintrc* oxlint*.json"),
    ("biome", "biome.json*"),
    ("ruff", "ruff.toml .ruff.toml"),
    ("mypy", "mypy.ini .mypy.ini"),
    ("pyright", "pyrightconfig.json"),
    ("lint-imports", ".importlinter"),
    ("golangci-lint", ".golangci.*"),
    ("cargo clippy", "clippy.toml .clippy.toml"),
    ("pytest", "pytest.ini"),
    ("vitest", "vitest.config.*"),
    ("jest", "jest.config.*"),
    ("tsc", "tsconfig.json"),
];
pub fn test(tool: &str) -> bool {
    matches!(
        tool,
        "pytest"
            | "unittest"
            | "go test"
            | "cargo test"
            | "vitest"
            | "jest"
            | "node --test"
            | "swift test"
            | "mvn test"
            | "gradle test"
    )
}
pub fn recognized(tool: &str) -> bool {
    test(tool) || matches!(tool, "go vet" | "swiftlint") || PATTERNS.iter().any(|p| p.0 == tool)
}

#[derive(Default)]
pub struct Definitions {
    pub configs: BTreeSet<(String, String, String)>,
    pub scripts: BTreeMap<String, (Option<String>, String)>,
    pub local: BTreeSet<String>,
}
impl Definitions {
    fn add(&mut self, node: String, base: Option<&str>, body: String, name: &str) {
        if matches!(
            name.to_lowercase().as_str(),
            "verify" | "check" | "ci" | "test" | "lint" | "build" | "validate" | "all"
        ) {
            self.local.insert(node.clone());
        }
        self.scripts.insert(node, (base.map(str::to_owned), body));
    }
    pub fn build(inv: &Inventory) -> Result<Self> {
        let mut defs = Self::default();
        for f in inv.files.iter().filter(|f| f.role == "prod") {
            let name = f.name();
            let rel = &f.rel;
            let base = Some(parent(rel));
            let mut configs = Vec::new();
            for &(tool, patterns) in PATTERNS {
                if patterns.split_whitespace().any(|p| {
                    p.split_once('*').map_or(p == name, |(a, b)| {
                        name.starts_with(a) && name.ends_with(b) && name.len() >= a.len() + b.len()
                    })
                }) {
                    configs.push(tool);
                }
            }
            match name {
                "package.json" => {
                    let data: Value = serde_json::from_str(&inv.text(rel)?)?;
                    let pkg = data.as_object().ok_or("invalid package manifest")?;
                    for (key, tool) in [("eslintConfig", "eslint"), ("jest", "jest")] {
                        if pkg.contains_key(key) {
                            configs.push(tool);
                        }
                    }
                    if let Some(s) = pkg.get("scripts") {
                        for (key, body) in s.as_object().ok_or("invalid scripts")? {
                            defs.add(
                                format!("{rel}:{key}"),
                                base,
                                body.as_str().ok_or("invalid script")?.into(),
                                key,
                            );
                        }
                    }
                }
                "Makefile" => {
                    for c in re!(r"(?m)^([\w.-]+):([^\n]*)\n((?:\t[^\n]*(?:\n|$))*)")
                        .captures_iter(&inv.text(rel)?)
                    {
                        let mut parts: Vec<_> = c[2]
                            .split('#')
                            .next()
                            .unwrap_or("")
                            .split_whitespace()
                            .map(|d| format!("make {d}"))
                            .collect();
                        parts.extend(
                            c[3].lines()
                                .map(|l| l.trim_start_matches(['\t', '@', '+']).into()),
                        );
                        defs.add(format!("{rel}:{}", &c[1]), base, parts.join("\n"), &c[1]);
                    }
                }
                "pyproject.toml" | "Cargo.toml" | "setup.cfg" | "tox.ini" => {
                    let text = inv.text(rel)?;
                    if name == "Cargo.toml" && re!(r"(?m)^\s*\[\[test\]\]\s*$").is_match(&text) {
                        configs.push("cargo test");
                    }
                    for c in re!(r"(?m)^\s*\[([^\]\n]+)\]\s*(?:#.*)?$").captures_iter(&text) {
                        for (prefix, tool) in [
                            ("tool.ruff", "ruff"),
                            ("tool.mypy", "mypy"),
                            ("mypy", "mypy"),
                            ("tool.pyright", "pyright"),
                            ("tool.importlinter", "lint-imports"),
                            ("tool.pytest", "pytest"),
                            ("tool:pytest", "pytest"),
                            ("lints.clippy", "cargo clippy"),
                        ] {
                            if c[1] == *prefix
                                || c[1]
                                    .strip_prefix(prefix)
                                    .is_some_and(|s| s.starts_with('.'))
                            {
                                configs.push(tool);
                            }
                        }
                    }
                }
                _ if f.ext() == "sh" => {
                    let text = inv.text(rel)?;
                    let functions = re!(
                        r"(?ms)^[ \t]*(?:function\s+)?(\w+)\s*\(\)\s*\{[ \t]*\n(.*?)^[ \t]*\}[ \t]*$"
                    );
                    let body = functions.replace_all(&text, |c: &regex::Captures| {
                        defs.scripts
                            .insert(format!("{rel}:{}", &c[1]), (None, c[2].into()));
                        "\n"
                    });
                    defs.add(
                        rel.clone(),
                        None,
                        body.into_owned(),
                        name.strip_suffix(".sh").unwrap_or(name),
                    );
                }
                _ => {}
            }
            defs.configs.extend(
                configs
                    .into_iter()
                    .map(|tool| (f.workspace.clone(), tool.into(), rel.clone())),
            );
        }
        Ok(defs)
    }
}
