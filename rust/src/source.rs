use std::collections::BTreeMap;

pub struct Source<'a> {
    pub text: &'a str,
    pub code: String,
    pub comments: Vec<(usize, &'a str)>,
    starts: Vec<usize>,
}

fn quoted(text: &[u8], start: usize, delimiter: &[u8], escapes: bool, single_line: bool) -> usize {
    let mut i = start + delimiter.len();
    while i < text.len() {
        if text[i..].starts_with(delimiter) {
            return i + delimiter.len();
        }
        if single_line && text[i] == b'\n' {
            break;
        }
        if escapes && text[i] == b'\\' {
            i += 1;
        }
        i += 1;
    }
    i.min(text.len())
}

impl<'a> Source<'a> {
    pub fn new(text: &'a str, ext: &str) -> Self {
        let starts = std::iter::once(0)
            .chain(text.match_indices('\n').map(|(i, _)| i + 1))
            .collect();
        let bytes = text.as_bytes();
        let mut masked = bytes.to_vec();
        let mut comments = Vec::new();
        let mut i = 0;
        let js = matches!(ext, "js" | "ts" | "jsx" | "tsx" | "mjs" | "cjs" | "vue");
        if ext == "py" {
            use rustpython_parser::{lexer, Mode, Tok};
            for token in lexer::lex(text, Mode::Module) {
                let Ok((tok, range)) = token else { break };
                let start = range.start().to_usize();
                let end = range.end().to_usize();
                match tok {
                    Tok::Comment(_) => comments.push((start, &text[start..end])),
                    Tok::String { .. } => {}
                    _ => continue,
                }
                for b in &mut masked[start..end] {
                    if *b != b'\n' {
                        *b = b' ';
                    }
                }
            }
            return Self {
                text,
                code: String::from_utf8_lossy(&masked).into_owned(),
                comments,
                starts,
            };
        }
        while i < bytes.len() {
            let c = bytes[i];
            let tail = &bytes[i..];
            let mut comment = false;
            let end = if tail.starts_with(b"//") {
                comment = true;
                i + tail.iter().position(|&b| b == b'\n').unwrap_or(tail.len())
            } else if tail.starts_with(b"/*") || tail.starts_with(b"<!--") {
                comment = true;
                let close = if c == b'/' { "*/" } else { "-->" };
                text[i + if c == b'/' { 2 } else { 4 }..]
                    .find(close)
                    .map_or(bytes.len(), |n| {
                        i + n + close.len() + if c == b'/' { 2 } else { 4 }
                    })
            } else if ext == "rs"
                && (c == b'r' || tail.starts_with(b"br"))
                && (i == 0 || !bytes[i - 1].is_ascii_alphanumeric() && bytes[i - 1] != b'_')
            {
                let prefix = if c == b'r' { 1 } else { 2 };
                let hashes = tail[prefix..].iter().take_while(|&&b| b == b'#').count();
                let open = i + prefix + hashes;
                if bytes.get(open) != Some(&b'"') {
                    i += 1;
                    continue;
                }
                let closing = format!("\"{}", "#".repeat(hashes));
                text[open + 1..]
                    .find(&closing)
                    .map_or(bytes.len(), |n| open + 1 + n + closing.len())
            } else if ext == "rs"
                && c == b'\''
                && tail
                    .get(1)
                    .is_some_and(|b| b.is_ascii_alphabetic() || *b == b'_')
                && tail.get(2) != Some(&b'\'')
            {
                i += 1;
                continue;
            } else if tail.starts_with(b"\"\"\"") {
                quoted(bytes, i, &tail[..3], false, false)
            } else if matches!(c, b'\'' | b'"' | b'`') {
                quoted(bytes, i, &tail[..1], ext != "go" || c != b'`', c == b'\'')
            } else if js && c == b'/' && regex_context(&text[..i]) {
                if let Some(m) =
                    re!(r"^/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n])+/[a-z]*").find(&text[i..])
                {
                    i + m.end()
                } else {
                    i += 1;
                    continue;
                }
            } else {
                i += 1;
                continue;
            };
            if comment {
                comments.push((i, &text[i..end]));
            }
            for b in &mut masked[i..end] {
                if *b != b'\n' {
                    *b = b' ';
                }
            }
            i = end;
        }
        Self {
            text,
            code: String::from_utf8_lossy(&masked).into_owned(),
            comments,
            starts,
        }
    }
    pub fn line(&self, pos: usize) -> usize {
        self.starts.partition_point(|&i| i <= pos)
    }
}

fn regex_context(prefix: &str) -> bool {
    let prefix = prefix.trim_end();
    prefix.ends_with(['=', '(', ',', ':', ';', '!']) || re!(r"\breturn$").is_match(prefix)
}

pub fn pairs(code: &str) -> BTreeMap<usize, usize> {
    let mut stack = Vec::new();
    let mut ends = BTreeMap::new();
    for (i, c) in code.bytes().enumerate() {
        match c {
            b'(' | b'{' => stack.push((i, c)),
            b')' | b'}'
                if stack
                    .last()
                    .is_some_and(|&(_, b)| matches!((b, c), (b'(', b')') | (b'{', b'}'))) =>
            {
                if let Some((open, _)) = stack.pop() {
                    ends.insert(open, i);
                }
            }
            _ => {}
        }
    }
    ends
}

pub fn body_end(code: &str, start: usize, ends: &BTreeMap<usize, usize>) -> usize {
    let Some(n) = code[start..].find([';', '{', '\n']) else {
        return code.len();
    };
    let mut pos = start + n;
    if code.as_bytes()[pos] == b'\n' && code[pos..].trim_start().starts_with('{') {
        pos += code[pos..].find('{').unwrap_or(0);
    }
    ends.get(&pos).copied().unwrap_or(pos)
}
