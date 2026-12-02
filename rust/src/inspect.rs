use crate::{
    foreign,
    inventory::{language, parent, File, Inventory},
    model::{Finding, Result},
    python::{self, Imports},
    runtime::{parse_shortcut, ShortcutRecord},
    source::Source,
};
use rayon::prelude::*;
use std::collections::{BTreeMap, BTreeSet};

pub struct Inspection {
    pub findings: Vec<Finding>,
    pub shortcuts: Vec<ShortcutRecord>,
    pub stdlib: BTreeSet<String>,
}

fn is_doc_comment(comment: &str) -> bool {
    (comment.starts_with("///") && !comment.starts_with("////"))
        || comment.starts_with("//!")
        || (comment.starts_with("/**") && !comment.starts_with("/***") && comment != "/**/")
}

fn file(
    inv: &Inventory,
    f: &File,
    agents: bool,
    limit: usize,
) -> Result<(Vec<Finding>, Vec<ShortcutRecord>, Option<Imports>)> {
    let mut found = vec![];
    let mut shortcuts = vec![];
    let mut emit = |rule: &str, line: usize, symbol: &str, token: &str, severity: &str| {
        found.push(Finding::new(
            rule,
            &f.workspace,
            &f.rel,
            symbol,
            token,
            line,
            severity,
        ))
    };
    let name = f.name();
    let ext = f.ext();
    if inv.tracked.contains(&f.rel) && (name == ".env" || matches!(ext, "key" | "pem")) {
        emit("repo.tracked-secret", 1, "<file>", name, "high");
    }
    if f.role != "prod" {
        return Ok((found, shortcuts, None));
    }
    if agents
        && (matches!(name, "CLAUDE.md" | ".cursorrules")
            || format!("/{}", f.rel).contains("/.cursor/rules/"))
    {
        emit("repo.duplicate-rules", 1, "<file>", name, "warning");
    }
    if name == "AGENTS.md" && inv.text(&f.rel)?.lines().count() > 200 {
        emit("repo.bloated-agents", 1, "<file>", name, "warning");
    }
    if language(ext).is_none() {
        return Ok((found, shortcuts, None));
    }
    let text = inv.text(&f.rel)?;
    if text.lines().count() > limit {
        emit("repo.oversized", 1, "<file>", "lines", "warning");
    }
    let src = Source::new(&text, ext);
    let (scopes, imports) = if ext == "py" {
        let (s, i) = python::inspect(&src, &mut emit)?;
        (s, Some(i))
    } else {
        (foreign::inspect(f, &src, &mut emit), None)
    };
    let mut lines = BTreeSet::new();
    for &(pos, comment) in &src.comments {
        let start = src.line(pos);
        let sym = foreign::symbol(&scopes, pos);
        if let Some((ceiling, trigger)) = parse_shortcut(comment) {
            shortcuts.push(ShortcutRecord {
                workspace: f.workspace.clone(),
                rel_path: f.rel.clone(),
                line: start,
                symbol: sym.to_owned(),
                ceiling: ceiling.clone(),
                trigger: trigger.clone(),
            });
            if trigger.is_empty() {
                let raw_tok = if ceiling.is_empty() {
                    "shortcut"
                } else {
                    ceiling.as_str()
                };
                let tok: String = raw_tok.chars().take(80).collect();
                emit("ledger.no-trigger", start, sym, &tok, "high");
            }
        } else if (start != 1 || !comment.starts_with("#!")) && !is_doc_comment(comment) {
            lines.extend(start..start + comment.lines().count());
        }
        let ts_ignore = re!(
            r"^(?://|/\*)\s*(?:@ts-(?:ignore|expect-error)|eslint-disable(?:-next-line|-line)?)(?:\s*\*/)?\s*$"
        );
        let rule = match ext {
            "py" if re!(r"^#\s*type:\s*ignore\b")
                .find(comment)
                .is_some_and(|m| !comment[m.end()..].trim_start().starts_with('[')) =>
            {
                Some("python.type-ignore")
            }
            "go" if re!(r"^//\s*nolint\b")
                .find(comment)
                .is_some_and(|m| !comment[m.end()..].starts_with(':')) =>
            {
                Some("go.bare-nolint")
            }
            "js" | "mjs" | "cjs" | "ts" | "tsx" | "jsx" | "vue" if ts_ignore.is_match(comment) => {
                Some("js.unscoped-suppression")
            }
            _ => None,
        };
        if let Some(rule) = rule {
            emit(rule, start, sym, comment.trim(), "high");
        }
        if name != "audit-slop.py" && !f.rel.split('/').any(|p| p == "garden_audit") {
            for m in re!(r"\b(?:TO[D]O|FIX[M]E|HACK)\b").find_iter(comment) {
                emit(
                    "repo.debt-marker",
                    src.line(pos + m.start()),
                    sym,
                    m.as_str(),
                    "warning",
                );
            }
        }
    }
    if lines.len() * 20 > text.lines().filter(|l| !l.trim().is_empty()).count() {
        emit(
            "repo.comment-ratio",
            1,
            "<file>",
            "comment lines",
            "warning",
        );
    }
    Ok((found, shortcuts, imports))
}

impl Inspection {
    pub fn run(inv: &Inventory, limit: usize) -> Result<Self> {
        let agents = inv
            .files
            .iter()
            .any(|f| f.name() == "AGENTS.md" && f.role == "prod");
        let results = inv
            .files
            .par_iter()
            .map(|f| file(inv, f, agents, limit))
            .collect::<Result<Vec<_>>>()?;
        let mut findings = Vec::new();
        let mut shortcuts = Vec::new();
        let mut dirs = BTreeMap::new();
        let mut local: BTreeMap<&str, BTreeSet<&str>> = BTreeMap::new();
        let mut imports = Vec::new();
        for (f, (hits, scs, modules)) in inv.files.iter().zip(results) {
            findings.extend(hits);
            shortcuts.extend(scs);
            if f.role == "prod" && language(f.ext()).is_some() {
                *dirs.entry((&f.workspace, parent(&f.rel))).or_insert(0) += 1;
            }
            if let Some(m) = modules {
                let names = local.entry(&f.workspace).or_default();
                names.extend(parent(&f.rel).split('/'));
                names.insert(f.name().strip_suffix(".py").unwrap_or(f.name()));
                imports.push((&f.workspace, m));
            }
        }
        for ((w, dir), count) in dirs {
            if count >= 20 {
                findings.push(Finding::new(
                    "repo.flat-directory",
                    w,
                    dir,
                    "<directory>",
                    "files",
                    1,
                    "warning",
                ));
            }
        }
        let known: BTreeSet<_> = include_str!("stdlib.txt").split_whitespace().collect();
        let mut stdlib: BTreeSet<String> = local.keys().map(|w| w.to_string()).collect();
        for (w, m) in imports {
            if !m.valid
                || !m
                    .modules
                    .iter()
                    .all(|s| known.contains(s.as_str()) || local[w.as_str()].contains(s.as_str()))
            {
                stdlib.remove(w);
            }
        }
        shortcuts.sort();
        Ok(Self {
            findings,
            shortcuts,
            stdlib,
        })
    }
}
