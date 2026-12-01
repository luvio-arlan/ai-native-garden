use std::collections::BTreeMap;

fn scalar(value: &str) -> &str {
    let mut value = value.trim();
    if value.starts_with('#') {
        return "";
    }
    for m in re!(r#""(?:\\.|[^"\\])*"|'(?:''|[^'])*'|\s+#"#).find_iter(value) {
        if m.as_str().trim_start().starts_with('#') {
            value = value[..m.start()].trim_end();
            break;
        }
    }
    if value.len() >= 2
        && value.starts_with(['\'', '"'])
        && value.as_bytes().first() == value.as_bytes().last()
    {
        &value[1..value.len() - 1]
    } else {
        value
    }
}

pub fn steps(text: &str) -> Vec<(String, String, bool)> {
    let lines: Vec<_> = text.lines().collect();
    let mut ancestors: Vec<(usize, &str)> = Vec::new();
    let mut steps = Vec::new();
    let mut settings = BTreeMap::new();
    let mut skip = 0;
    for (i, line) in lines.iter().enumerate() {
        let stripped = line.trim_start();
        let indent = line.len() - stripped.len();
        if i < skip || stripped.is_empty() || stripped.starts_with('#') {
            continue;
        }
        ancestors.retain(|&(n, _)| n < indent || n == indent && stripped.starts_with('-'));
        let path: Vec<_> = ancestors.iter().map(|a| a.1).collect();
        if stripped.starts_with("- ")
            && path.first() == Some(&"jobs")
            && path.last() == Some(&"steps")
        {
            let mut block = vec![&stripped[2..]];
            for &row in &lines[i + 1..] {
                if !row.trim().is_empty()
                    && !row.trim_start().starts_with('#')
                    && row.len() - row.trim_start().len() <= indent
                {
                    break;
                }
                block.push(row.get(indent + 2..).unwrap_or(""));
            }
            skip = i + block.len();
            steps.push((path[..2].join("/"), block));
        } else if let Some((key, value)) = stripped.split_once(':') {
            let mut path = path;
            path.push(key);
            settings.insert(path.join("/"), scalar(value));
            if scalar(value).is_empty() {
                ancestors.push((indent, key));
            }
        }
    }
    let mut out = Vec::new();
    for (job, block) in steps {
        let mut fields = BTreeMap::new();
        for (i, row) in block.iter().enumerate() {
            if let Some(c) = re!(r"^([\w-]+):\s*(.*)$").captures(row) {
                let raw = &c[2];
                let value = if raw.starts_with(['|', '>']) {
                    block[i + 1..]
                        .iter()
                        .take_while(|s| s.is_empty() || s.starts_with(char::is_whitespace))
                        .map(|s| s.trim())
                        .collect::<Vec<_>>()
                        .join(if raw.starts_with('>') { " " } else { "\n" })
                } else {
                    scalar(raw).into()
                };
                fields.insert(c[1].to_owned(), value);
            }
        }
        if let Some(run) = fields.remove("run") {
            if fields
                .get("if")
                .is_some_and(|s| matches!(s.to_lowercase().as_str(), "false" | "${{ false }}"))
            {
                continue;
            }
            let key = "defaults/run/working-directory";
            let cwd = fields
                .get("working-directory")
                .map(String::as_str)
                .or_else(|| settings.get(&format!("{job}/{key}")).copied())
                .or_else(|| settings.get(key).copied())
                .unwrap_or(".");
            let soft = fields
                .get("continue-on-error")
                .is_some_and(|s| s.eq_ignore_ascii_case("true"))
                || settings.get(&format!("{job}/continue-on-error")) == Some(&"true");
            out.push((run, cwd.into(), soft));
        }
    }
    out
}
