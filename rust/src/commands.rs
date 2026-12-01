pub fn join(base: &str, path: &str) -> String {
    let combined = if path.starts_with('/') {
        path.to_owned()
    } else {
        format!("{base}/{path}")
    };
    let absolute = combined.starts_with('/');
    let mut parts = Vec::new();
    for p in combined.split('/') {
        match p {
            "" | "." => {}
            ".." if parts.last().is_some_and(|&x| x != "..") => {
                parts.pop();
            }
            ".." if absolute => {}
            _ => parts.push(p),
        }
    }
    if absolute {
        format!("/{}", parts.join("/"))
    } else if parts.is_empty() {
        ".".into()
    } else {
        parts.join("/")
    }
}

fn unquote(token: &str) -> String {
    let mut out = String::new();
    let mut chars = token.chars();
    let mut quote = None;
    while let Some(c) = chars.next() {
        match c {
            '\'' | '"' if quote == Some(c) => quote = None,
            '\'' | '"' if quote.is_none() => quote = Some(c),
            '\\' if quote != Some('\'') => {
                let Some(next) = chars.next() else {
                    return "$unknown".into();
                };
                if quote.is_some() && !matches!(next, '"' | '\\') {
                    out.push(c);
                }
                out.push(next);
            }
            _ => out.push(c),
        }
    }
    if quote.is_some() {
        "$unknown".into()
    } else {
        out
    }
}

pub fn commands(body: &str, script: bool) -> Vec<(Vec<String>, bool)> {
    let text = body.replace("\\\n", " ");
    let lex = re!(r#"(?:"(?:\\.|[^"\\])*"|'[^']*'|\\.|[^\s;|&'"\\])+|&&|\|\||[;|&]|\S"#);
    let mut groups = Vec::new();
    let mut offset = 0;
    let mut heredoc = String::new();
    while offset < text.len() {
        let line_end = |i: usize| text[i..].find('\n').map_or(text.len(), |n| i + n);
        let mut end = line_end(offset);
        if !heredoc.is_empty() {
            if text[offset..end].trim() == heredoc {
                heredoc.clear();
            }
            offset = end + 1;
            continue;
        }
        let mut words = Vec::new();
        let mut line = Vec::new();
        while offset < end {
            let Some(m) = lex.find_at(&text, offset) else {
                break;
            };
            if m.start() >= end || m.as_str().starts_with('#') {
                break;
            }
            offset = m.end();
            if offset > end {
                end = line_end(offset);
            }
            match m.as_str() {
                op @ ("&&" | "||" | ";" | "|" | "&") => line.push((std::mem::take(&mut words), op)),
                token => words.push(unquote(token)),
            }
        }
        line.push((words, ""));
        offset = end + 1;
        for (i, (argv, op)) in line.iter().enumerate() {
            if argv.is_empty() {
                continue;
            }
            if let Some(marker) = argv.iter().find(|s| s.starts_with("<<")) {
                heredoc = marker.trim_start_matches(['<', '-']).into();
                if heredoc.is_empty() {
                    heredoc = argv.last().cloned().unwrap_or_default();
                }
            }
            let soft = matches!(*op, "||" | "|" | "&")
                || *op == ";"
                    && line
                        .get(i + 1)
                        .and_then(|g| g.0.first())
                        .is_some_and(|s| matches!(s.as_str(), "true" | ":"));
            groups.push((argv.clone(), soft, *op));
        }
    }
    let mut errexit = !script || re!(r"^#![^\n]*\s-\w*e").is_match(body);
    let len = groups.len();
    groups
        .into_iter()
        .enumerate()
        .map(|(i, (argv, soft, op))| {
            if argv[0] == "set" {
                for flag in &argv[1..] {
                    if re!(r"^[+-][a-z]*e[a-z]*$").is_match(flag) {
                        errexit = flag.starts_with('-');
                    } else if flag == "errexit" {
                        errexit = argv.iter().any(|a| a == "-o");
                    }
                }
            }
            (argv, soft || !errexit && i + 1 < len && op != "&&")
        })
        .collect()
}

pub fn executable(argv: &[String], cwd: &str) -> (String, Vec<String>, String) {
    let mut args = argv;
    let mut base = cwd.to_string();
    while args.first().is_some_and(|s| {
        matches!(s.as_str(), "env" | "exec" | "command") || re!(r"^\w+=").is_match(s)
    }) {
        args = &args[1..];
    }
    if matches!(args,[a,b,..] if matches!(a.as_str(),"uv"|"poetry"|"pipenv") && b=="run") {
        args = &args[2..];
    }
    let Some((cmd, rest)) = args.split_first() else {
        return (String::new(), vec![], base);
    };
    args = rest;
    let mut cmd = cmd.to_string();
    if matches!(cmd.as_str(), "npm" | "pnpm" | "yarn" | "npx") {
        if matches!(args,[flag,_,..] if matches!(flag.as_str(),"--prefix"|"--dir"|"-C")) {
            base = join(&base, &args[1]);
            args = &args[2..];
        }
        if cmd == "npx" || matches!(args,[a,..] if matches!(a.as_str(),"exec"|"dlx")) {
            if cmd != "npx" {
                args = &args[1..];
            }
            let mut iter = args
                .iter()
                .filter(|s| !matches!(s.as_str(), "--" | "--no-install" | "--yes"));
            return (
                iter.next().cloned().unwrap_or_default(),
                iter.cloned().collect(),
                base,
            );
        }
        if matches!(args,[a,..] if matches!(a.as_str(),"run"|"run-script")) {
            args = &args[1..];
        }
        if let Some(a) = args.first() {
            return (format!("{}:{a}", join(&base, "package.json")), vec![], base);
        }
    }
    match cmd.as_str() {
        "python" | "python3" if matches!(args,[a,_,..] if a=="-m") => {
            cmd = args[1].clone();
            args = &args[2..];
        }
        "bash" | "sh" => {
            if args.first().is_some_and(|a| a == "-c") {
                return (
                    "shell-command".into(),
                    args.iter().skip(1).take(1).cloned().collect(),
                    base,
                );
            }
            if let Some(a) = args.first().filter(|a| !a.starts_with('-')) {
                cmd = join(&base, a);
                args = &args[1..];
            } else {
                return (String::new(), vec![], base);
            }
        }
        "make" => {
            if matches!(args,[a,_,..] if a=="-C") {
                base = join(&base, &args[1]);
                args = &args[2..];
            }
            cmd = "make-targets".into();
        }
        "." | "source" if !args.is_empty() => {
            cmd = join(&base, &args[0]);
            args = &args[1..];
        }
        s if s.ends_with(".sh") => cmd = join(&base, s),
        "go" | "cargo" | "swift" | "mvn" | "gradle" | "./gradlew" | "node" if !args.is_empty() => {
            cmd = format!(
                "{} {}",
                if cmd == "./gradlew" { "gradle" } else { &cmd },
                args[0]
            );
            args = &args[1..];
        }
        _ => {}
    }
    (cmd, args.to_vec(), base)
}
