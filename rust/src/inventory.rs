use crate::model::{Result, Workspace};
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::Command;

const SKIP: &str = ".git .hg .svn node_modules dist build target coverage .venv venv __pycache__ .next .nuxt .turbo .nx .svelte-kit .astro .cache storybook-static bazel-out bazel-bin bazel-testlogs .tox .nox .pytest_cache .ruff_cache .mypy_cache .gradle .build outputs tmp test-results playwright-report .gocache";

pub fn manifest(name: &str) -> Option<&'static str> {
    Some(match name {
        "package.json" => "js",
        "pyproject.toml" => "python",
        "go.mod" => "go",
        "Cargo.toml" => "rust",
        "pom.xml" | "build.gradle" | "build.gradle.kts" => "java",
        "Package.swift" => "swift",
        _ => return None,
    })
}

pub fn language(ext: &str) -> Option<&'static str> {
    Some(match ext {
        "py" => "python",
        "rs" => "rust",
        "go" => "go",
        "java" => "java",
        "swift" => "swift",
        "jsx" | "tsx" => "react",
        "vue" => "vue",
        "ts" => "ts",
        "js" | "mjs" | "cjs" => "js",
        "css" => "css",
        _ => return None,
    })
}

pub fn parent(rel: &str) -> &str {
    rel.rsplit_once('/')
        .map_or(".", |(p, _)| if p.is_empty() { "/" } else { p })
}

pub struct File {
    pub rel: String,
    pub role: &'static str,
    pub workspace: String,
}

impl File {
    pub fn name(&self) -> &str {
        self.rel.rsplit('/').next().unwrap_or(&self.rel)
    }
    pub fn ext(&self) -> &str {
        Path::new(&self.rel)
            .extension()
            .and_then(|s| s.to_str())
            .unwrap_or("")
    }
}

fn classify(rel: &str, name: &str) -> &'static str {
    let parts = parent(rel).split('/');
    if parts
        .clone()
        .any(|p| matches!(p, "vendor" | "third_party" | "Pods"))
    {
        "vendor"
    } else if parts.clone().any(|p| p == "generated")
        || re!(r"\.(generated|gen|pb|min)\.").is_match(name)
    {
        "generated"
    } else if parts.clone().any(|p| {
        matches!(
            p,
            "fixtures" | "fixture" | "__fixtures__" | "test-data" | "testdata"
        )
    }) {
        "fixture"
    } else if parts.clone().any(|p| {
        matches!(
            p.to_ascii_lowercase().as_str(),
            "test" | "tests" | "__tests__" | "e2e"
        )
    }) || re!(r"(^test_|_test\.|\.(test|spec)\.|Tests?\.(java|swift)$)").is_match(name)
    {
        "test"
    } else {
        "prod"
    }
}

pub fn bounded_bytes(path: &Path) -> Result<Vec<u8>> {
    const LIMIT: u64 = 16 * 1024 * 1024;
    let file = fs::File::open(path)?;
    let metadata = file.metadata()?;
    if !metadata.is_file() {
        return Err(format!("not a regular file: {}", path.display()).into());
    }
    if metadata.len() > LIMIT {
        return Err(format!("file exceeds 16 MiB: {}", path.display()).into());
    }
    let mut bytes = Vec::new();
    file.take(LIMIT + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > LIMIT {
        return Err(format!("file exceeds 16 MiB: {}", path.display()).into());
    }
    Ok(bytes)
}

pub struct Inventory {
    pub root: PathBuf,
    pub files: Vec<File>,
    pub spaces: BTreeMap<String, Workspace>,
    pub revision: Option<String>,
    pub tracked: BTreeSet<String>,
}

impl Inventory {
    pub fn scan(root: PathBuf) -> Result<Self> {
        let mut files = Vec::new();
        let mut spaces = BTreeMap::new();
        spaces.insert(".".to_string(), Workspace::default());
        let mut dirs = vec![root.clone()];
        while let Some(dir) = dirs.pop() {
            let mut children = Vec::new();
            let mut entries = fs::read_dir(&dir)?.collect::<std::io::Result<Vec<_>>>()?;
            entries.sort_by_key(|entry| entry.file_name());
            for entry in entries {
                let path = entry.path();
                let kind = entry.file_type()?;
                let name = entry.file_name();
                let name = name.to_string_lossy();
                if kind.is_dir() && !SKIP.split_whitespace().any(|s| s == name) {
                    children.push(path);
                    continue;
                }
                if !kind.is_file() {
                    continue;
                }
                let rel = path.strip_prefix(&root)?.to_string_lossy().into_owned();
                let role = classify(&rel, &name);
                if role == "prod" && manifest(&name).is_some() {
                    spaces.entry(parent(&rel).into()).or_default();
                }
                files.push(File {
                    rel,
                    role,
                    workspace: String::new(),
                });
            }
            dirs.extend(children.into_iter().rev());
        }
        for file in &mut files {
            let mut w = parent(&file.rel);
            while !spaces.contains_key(w) {
                w = parent(w);
            }
            let space = spaces.get_mut(w).ok_or("workspace missing")?;
            file.workspace = w.into();
            *space.files.entry(file.role.into()).or_default() += 1;
            if matches!(file.role, "prod" | "test") {
                if let Some(stack) = manifest(file.name()).or(language(file.ext())) {
                    space.stacks.insert(stack.into());
                }
                if file.ext() == "tsx" {
                    space.stacks.insert("ts".into());
                }
            }
        }
        for (path, w) in &mut spaces {
            w.path = path.clone();
            if w.stacks.is_empty() {
                w.stacks.insert("other".into());
            }
        }
        let git = |args: &[&str]| {
            Command::new("git")
                .current_dir(&root)
                .args(args)
                .output()
                .ok()
                .filter(|o| o.status.success())
                .map(|o| String::from_utf8_lossy(&o.stdout).into_owned())
                .unwrap_or_default()
        };
        let revision = git(&["rev-parse", "--verify", "HEAD"]).trim().to_owned();
        let tracked = git(&["ls-files", "-z"])
            .split('\0')
            .map(str::to_owned)
            .collect();
        Ok(Self {
            root,
            files,
            spaces,
            tracked,
            revision: (!revision.is_empty()).then_some(revision),
        })
    }
    pub fn text(&self, rel: &str) -> Result<String> {
        let path = self.root.join(rel);
        if path.canonicalize()? != path {
            return Err(format!("path changed during inventory: {rel}").into());
        }
        let bytes = bounded_bytes(&path)?;
        let text = String::from_utf8_lossy(&bytes);
        Ok(if text.contains('\r') {
            text.replace("\r\n", "\n").replace('\r', "\n")
        } else {
            text.into_owned()
        })
    }
}
