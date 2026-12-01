use crate::inventory::File;
use crate::source::{body_end, pairs, Source};
use regex::Regex;

pub type Scopes = Vec<(usize, usize, String)>;
pub type Emit<'a> = dyn FnMut(&str, usize, &str, &str, &str) + 'a;
pub fn symbol(scopes: &Scopes, pos: usize) -> &str {
    scopes
        .iter()
        .rev()
        .find(|(a, b, _)| *a <= pos && pos <= *b)
        .map_or("<module>", |s| s.2.as_str())
}

pub fn inspect(file: &File, src: &Source, emit: &mut Emit) -> Scopes {
    let code = &src.code;
    let ext = file.ext();
    let ends = pairs(code);
    let mut scopes = Vec::new();
    let mut excluded = Vec::new();
    let mut loops = Vec::new();
    let functions = match ext {
        "rs" => Some(re!(r"\bfn\s+(\w+)")),
        "go" => Some(re!(r"\bfunc\s+(?:\([^)]*\)\s*)?(\w+)\s*\(")),
        "java" => Some(re!(
            r"\b(?:void|[\w<>\[\].]+)\s+(\w+)\s*\([^;{}]*\)\s*(?:throws\s+[\w., ]+)?\{"
        )),
        "js" | "jsx" | "ts" | "tsx" | "vue" | "mjs" | "cjs" => Some(re!(
            r"\bfunction\s+(\w+)|\b(?:const|let)\s+(\w+)\s*=\s*(?:async\s+)?(?:function\b|\([^)]*\)\s*(?::[^=;{}]+)?=>|\w+\s*=>)|(?:^|[;{}\n])\s*(?:async\s+)?(\w+)\s*\([^()]*\)\s*\{"
        )),
        _ => None,
    };
    if let Some(pattern) = functions {
        for cap in pattern.captures_iter(code) {
            let Some(m) = cap.get(0) else { continue };
            if let Some(name) = cap.iter().skip(1).flatten().next() {
                if cap.get(3).is_none() || !matches!(name.as_str(), "if" | "for" | "while") {
                    scopes.push((
                        m.start(),
                        body_end(
                            code,
                            m.end() - usize::from(m.as_str().ends_with('{')),
                            &ends,
                        ),
                        name.as_str().into(),
                    ));
                }
            }
        }
    }
    if ext == "rs" {
        for m in re!(r"#\s*\[\s*cfg\s*\(\s*test\s*\)\s*\]").find_iter(code) {
            if let Some(n) = code[m.end()..].find([';', '{']) {
                let pos = m.end() + n;
                excluded.push((m.start(), *ends.get(&pos).unwrap_or(&pos)));
            }
        }
    }
    for m in re!(r"\b(?:for|while|loop)\b|\.(?:forEach|map|reduce)\s*\(").find_iter(code) {
        if m.as_str().starts_with('.') {
            loops.push((m.start(), *ends.get(&(m.end() - 1)).unwrap_or(&m.end())));
        } else {
            let rest = &code[m.end()..];
            let mut header = m.end();
            if rest.trim_start().starts_with('(') {
                let pos = m.end() + rest.find('(').unwrap_or(0);
                header = (*ends.get(&pos).unwrap_or(&m.end()) + 1).min(code.len());
            }
            loops.push((header, body_end(code, header, &ends)));
        }
    }
    let mut hit = |rule: &str, pos: usize, token: &str, severity: &str| {
        if !excluded.iter().any(|&(a, b)| a <= pos && pos <= b) {
            emit(
                rule,
                src.line(pos),
                symbol(&scopes, pos),
                &token.split_whitespace().collect::<Vec<_>>().join(" "),
                severity,
            );
        }
    };
    let mut patterns: Vec<(&str, &Regex, &str, bool)> = Vec::new();
    match ext {
        "js" | "jsx" | "ts" | "tsx" | "vue" | "mjs" | "cjs" => {
            for m in re!(r"(?:\b[\w$.]+[ \t]+)?\bas\s+(?:any\b|never\b|unknown\s+as\s+[\w$.]+)")
                .find_iter(code)
            {
                let prefix = code[..m.start()].rsplit('\n').next().unwrap_or("");
                let token = re!(r"\b(?:const|let|var)\s+(\w+)\s*=\s*$")
                    .captures(prefix)
                    .map_or_else(
                        || m.as_str().into(),
                        |c| format!("{} = {}", &c[1], m.as_str()),
                    );
                hit("js.unsafe-cast", m.start(), &token, "high");
            }
            patterns.push((
                "js.loop-scan",
                re!(r"(?:\.filter|\bfetch)\s*\("),
                "hot-path",
                true,
            ));
            for m in re!(r"\b(?:watch|watchEffect|useEffect)\s*\(")
                .find_iter(code)
                .skip(4)
            {
                hit("js.effect-hotspot", m.start(), m.as_str(), "hot-path");
            }
        }
        "go" => {
            patterns.extend([
                (
                    "go.discard-error",
                    re!(
                        r"\b_\s*(?::=|=)\s*[\w.]*\b(?:Unmarshal|Decode|Scan|Exec|Commit|Close)\s*\("
                    ),
                    "high",
                    false,
                ),
                (
                    "go.loop-query",
                    re!(r"\.QueryContext\s*\("),
                    "hot-path",
                    true,
                ),
                (
                    "go.loop-goroutine",
                    re!(r"\bgo\s+func\s*\("),
                    "hot-path",
                    true,
                ),
            ]);
            if file
                .rel
                .split('/')
                .any(|p| matches!(p.to_lowercase().as_str(), "api" | "handler" | "handlers"))
            {
                patterns.push((
                    "go.handler-sql",
                    re!(r"\.(?:Query(?:Row)?|Exec)(?:Context)?\s*\("),
                    "warning",
                    false,
                ));
            }
        }
        "rs" => patterns.extend([
            (
                "rust.crate-allow",
                re!(r"#!\s*\[\s*allow\s*\([^)]*\)"),
                "high",
                false,
            ),
            ("rust.unwrap", re!(r"\.unwrap\s*\(\s*\)"), "high", false),
            ("rust.loop-clone", re!(r"\.clone\s*\("), "hot-path", true),
        ]),
        "java" => {
            for m in re!(r"@SuppressWarnings\s*\(").find_iter(code) {
                let args = &src.text[m.end()..*ends.get(&(m.end() - 1)).unwrap_or(&m.end())];
                if re!(r#"\"(?:all|unchecked|rawtypes)\""#).is_match(args) {
                    hit("java.broad-suppression", m.start(), args.trim(), "high");
                }
            }
            patterns.extend([
                (
                    "java.empty-catch",
                    re!(r"\bcatch\s*\([^)]*\)\s*\{\s*\}"),
                    "high",
                    false,
                ),
                (
                    "java.loop-jdbc",
                    re!(r"\.execute(?:Query|Update|Batch)?\s*\("),
                    "hot-path",
                    true,
                ),
            ]);
        }
        _ => {}
    }
    if matches!(ext, "css" | "vue") && file.name() != "tokens.css" {
        for c in re!(r"\{([^{}]+)\}").captures_iter(code) {
            let ink = re!(r"\bbackground(?:-color)?\s*:\s*var\(--ink\)");
            let light = re!(
                r"(?i)(?:^|[^-\w])color\s*:\s*(?:#fff(?:fff)?\b|white\b|var\(--(?:bg|text-on-accent)\))"
            );
            if ink.is_match(&c[1]) && light.is_match(&c[1]) {
                if let Some(m) = c.get(0) {
                    hit("css.dark-ink", m.start(), "--ink", "warning");
                }
            }
        }
        patterns.push((
            "css.raw-z-index",
            re!(r"\bz-index\s*:\s*(?:[5-9]\d|[1-9]\d{2,})\b"),
            "warning",
            false,
        ));
        for c in re!(r#":z-index\s*=\s*(?:"(\d+)"|'(\d+)')"#).captures_iter(src.text) {
            if let (Some(m), Some(n)) = (c.get(0), c.get(1).or(c.get(2))) {
                if code[m.start()..].starts_with(":z-index")
                    && n.as_str().parse::<u64>().unwrap_or(u64::MAX) >= 50
                {
                    hit("css.raw-z-index", m.start(), n.as_str(), "warning");
                }
            }
        }
        for m in re!(r"(?i)(?:\.dark\b|prefers-color-scheme\s*:\s*dark)[^{]*\{").find_iter(code) {
            let body = &code[m.end()..*ends.get(&(m.end() - 1)).unwrap_or(&m.end())];
            let light_text = re!(
                r"(?i)(?:^|[^-\w])color\s*:\s*(?:white|#fff(?:fff)?|#[ef][0-9a-f][ef][0-9a-f][ef][0-9a-f])\b"
            );
            let light_background = re!(
                r"(?i)background(?:-color)?\s*:\s*(?:white|#fff(?:fff)?|#[ef][0-9a-f][ef][0-9a-f][ef][0-9a-f])\b"
            );
            if light_text.is_match(body) && light_background.is_match(body) {
                hit("css.dark-ink", m.start(), "light on light", "warning");
            }
        }
    }
    for (rule, pattern, severity, local) in patterns {
        for m in pattern.find_iter(code) {
            if !local || loops.iter().any(|&(a, b)| a < m.start() && m.start() < b) {
                hit(rule, m.start(), m.as_str(), severity);
            }
        }
    }
    scopes
}
