use crate::{
    commands::{commands, executable, join},
    config::{recognized, test, Definitions},
    inventory::{parent, Inventory},
    model::{Finding, Result, Trace},
    workflow,
};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Default)]
pub struct Gates {
    pub traces: Vec<Trace>,
    pub findings: BTreeSet<Finding>,
    pub shared: BTreeSet<String>,
    pub harness: bool,
    pub budgets: bool,
}
struct Route {
    weak: bool,
    shared: String,
    chain: Vec<String>,
    config: String,
}
struct Walker<'a> {
    inv: &'a Inventory,
    defs: Definitions,
    out: Gates,
    paths: BTreeMap<(String, String), Vec<Route>>,
    dynamic: BTreeSet<String>,
    race: BTreeSet<String>,
    seen: BTreeSet<(String, String, bool, String)>,
}

impl Gates {
    fn issue(&mut self, rule: &str, w: &str, rel: &str, token: &str) {
        self.findings
            .insert(Finding::new(rule, w, rel, "<gate>", token, 1, "warning"));
    }
    pub fn build(inv: &Inventory) -> Result<Self> {
        let mut walk = Walker {
            inv,
            defs: Definitions::build(inv)?,
            out: Self::default(),
            paths: BTreeMap::new(),
            dynamic: BTreeSet::new(),
            race: BTreeSet::new(),
            seen: BTreeSet::new(),
        };
        for f in &inv.files {
            if parent(&f.rel) == ".github/workflows" && matches!(f.ext(), "yml" | "yaml") {
                for (body, cwd, soft) in workflow::steps(&inv.text(&f.rel)?) {
                    walk.walk(&body, cwd, soft, &mut vec![f.rel.clone()], "")?;
                }
            }
        }
        Ok(walk.finish())
    }
}
impl Walker<'_> {
    fn workspace(&self, cwd: &str) -> String {
        let mut w = cwd;
        while !self.inv.spaces.contains_key(w) {
            let next = parent(w);
            if next == w {
                return ".".into();
            }
            w = next;
        }
        w.into()
    }
    fn follow(
        &mut self,
        node: &str,
        base: &str,
        soft: bool,
        chain: &mut Vec<String>,
        shared: &str,
    ) -> Result<()> {
        let script = self.defs.scripts.get(node);
        if script.is_none() || chain.iter().any(|s| s == node) {
            if node.contains('$') {
                self.dynamic.insert(self.workspace(base));
            }
            return Ok(());
        }
        let Some((cwd, body)) = script else {
            return Ok(());
        };
        let cwd = cwd.as_deref().unwrap_or(base).to_string();
        let shared = if shared.is_empty() { node } else { shared };
        if !self
            .seen
            .insert((node.into(), cwd.clone(), soft, shared.into()))
        {
            return Ok(());
        }
        if !soft && self.defs.local.contains(node) {
            self.out.shared.insert(shared.into());
        }
        let body = body.clone();
        chain.push(node.into());
        self.walk(&body, cwd, soft, chain, shared)?;
        chain.pop();
        Ok(())
    }
    fn walk(
        &mut self,
        body: &str,
        mut cwd: String,
        soft: bool,
        chain: &mut Vec<String>,
        shared: &str,
    ) -> Result<()> {
        if chain.len() > 128 {
            return Err("gate traversal exceeds 128 calls".into());
        }
        let last = chain.last().cloned().unwrap_or_default();
        let script = last.ends_with(".sh") || last.contains("package.json:");
        for (argv, masked) in commands(body, script) {
            if argv.len() == 2 && argv[0] == "cd" {
                cwd = if matches!(argv[1].as_str(), "$ROOT" | "${ROOT}")
                    && re!(r"(?m)^ROOT=.*dirname.*\$0.*/\.\.").is_match(body)
                {
                    parent(parent(&last)).into()
                } else {
                    join(&cwd, &argv[1])
                };
                continue;
            }
            if !masked && matches!(argv[0].as_str(), "exit" | "return") {
                break;
            }
            let (cmd, args, base) = executable(&argv, &cwd);
            let weak = soft || masked;
            let w = self.workspace(&base);
            let file = last.split(':').next().unwrap_or("");
            let local = format!("{file}:{cmd}");
            if cmd == "shell-command" && !args.is_empty() && !chain.contains(&args[0]) {
                chain.push(args[0].clone());
                self.walk(&args[0], base, weak, chain, shared)?;
                chain.pop();
            } else if cmd == "make-targets" {
                for target in args {
                    self.follow(
                        &format!("{}:{target}", join(&base, "Makefile")),
                        &base,
                        weak,
                        chain,
                        shared,
                    )?;
                }
            } else if self.defs.scripts.contains_key(&cmd) {
                self.follow(&cmd, &base, weak, chain, shared)?;
            } else if file.ends_with(".sh") && self.defs.scripts.contains_key(&local) {
                self.follow(&local, &base, weak, chain, shared)?;
            } else if cmd.contains('$')
                || base.contains('$')
                || matches!(cmd.as_str(), "eval" | "source" | ".")
            {
                self.dynamic.insert(w);
            } else if recognized(&cmd) {
                let has = |flags: &[&str]| args.iter().any(|a| flags.contains(&a.as_str()));
                let first = args.first().map(String::as_str).unwrap_or("");
                if has(&[
                    "--help",
                    "-h",
                    "--version",
                    "--list-tests",
                    "--collect-only",
                ]) || cmd == "ruff" && first != "check"
                    || cmd == "biome" && !matches!(first, "ci" | "lint" | "check")
                    || cmd == "golangci-lint" && first != "run"
                {
                    continue;
                }
                let weak = weak || has(&["--exit-zero", "--passWithNoTests"]);
                if test(&cmd) && (weak || has(&["-short", "--skip", "--passWithNoTests"])) {
                    self.out.issue("gate.test-skip", &w, &last, &cmd);
                }
                if cmd == "go test" {
                    if args.iter().any(|s| s.starts_with("./")) && !has(&["./..."]) {
                        self.out
                            .issue("gate.test-skip", &w, &last, "partial go test package list");
                    }
                    if !weak && has(&["-race"]) {
                        self.out.harness = true;
                        if has(&["./..."]) {
                            self.race.insert(w.clone());
                        }
                    }
                }
                let config = args
                    .windows(2)
                    .find(|p| {
                        matches!(
                            p[0].as_str(),
                            "--config" | "--config-file" | "-c" | "--project" | "-p"
                        )
                    })
                    .map(|p| join(&base, &p[1]))
                    .unwrap_or_default();
                let mut route = chain.clone();
                route.push(cmd.clone());
                self.paths.entry((w, cmd)).or_default().push(Route {
                    weak,
                    shared: shared.into(),
                    chain: route,
                    config,
                });
            } else if matches!(cmd.as_str(), "size-limit" | "bundlesize" | "lhci") {
                self.out.budgets = true;
            } else if matches!(cmd.as_str(), "playwright" | "cypress") {
                self.out.harness = true;
            }
        }
        Ok(())
    }
    fn finish(mut self) -> Gates {
        let mut configs = self.defs.configs;
        let configured: BTreeSet<_> = configs
            .iter()
            .map(|(w, t, _)| (w.clone(), t.clone()))
            .collect();
        for key in self.paths.keys() {
            if !configured.contains(key) {
                configs.insert((key.0.clone(), key.1.clone(), String::new()));
            }
        }
        for (w, tool, config) in configs {
            let best = self
                .paths
                .get(&(w.clone(), tool.clone()))
                .into_iter()
                .flatten()
                .filter(|r| config.is_empty() || r.config.is_empty() || r.config == config)
                .min_by_key(|r| (r.weak, r.shared.is_empty(), r.chain.len(), &r.chain));
            let (status, chain, shared_entry) = if let Some(r) = best {
                (
                    if r.weak {
                        "reachable_nonblocking"
                    } else {
                        "reachable_blocking"
                    },
                    r.chain.clone(),
                    r.shared.clone(),
                )
            } else {
                (
                    if self.dynamic.contains(&w) {
                        "unknown"
                    } else {
                        "unreachable"
                    },
                    vec![],
                    String::new(),
                )
            };
            let kind = if test(&tool) { "test" } else { "static" };
            if kind == "static" && status == "unreachable" {
                self.out.issue("gate.paper-linter", &w, &config, &tool);
            }
            self.out.traces.push(Trace {
                workspace: w,
                tool,
                kind,
                config,
                status,
                chain,
                shared_entry,
            });
        }
        for (w, s) in &self.inv.spaces {
            if s.stacks.contains("go") && !self.race.contains(w) {
                self.out.issue("gate.race-gap", w, w, "go test -race ./...");
            }
        }
        self.out
    }
}
