use crate::model::Result;

pub fn validate(code: &str) -> Result<()> {
    let mut brackets = 0usize;
    let mut continued = false;
    let mut operators = 0usize;
    let mut indents = Vec::new();
    let mut elif_chains = Vec::new();
    for line in code.lines().filter(|line| !line.trim().is_empty()) {
        if brackets == 0 && !continued {
            operators = 0;
            let indent = line.len() - line.trim_start().len();
            indents.truncate(indents.partition_point(|&i| i < indent));
            indents.push(indent);
            elif_chains.retain(|&(i, _)| {
                i < indent || i == indent && line.trim_start().starts_with("elif ")
            });
            if line.trim_start().starts_with("elif ") {
                match elif_chains.last_mut() {
                    Some((i, count)) if *i == indent => *count += 1,
                    _ => elif_chains.push((indent, 1usize)),
                }
            }
            if indents.len() > 100
                || elif_chains.iter().map(|(_, count)| count).sum::<usize>() > 128
            {
                return Err("Python suite exceeds traversal bound".into());
            }
        }
        operators += re!(r"\b(?:not|if|lambda|await)\b|[.+*/~|&^%-]")
            .find_iter(line)
            .count();
        for b in line.bytes() {
            match b {
                b'(' | b'[' | b'{' => brackets += 1,
                b')' | b']' | b'}' => brackets = brackets.saturating_sub(1),
                _ => {}
            }
            if brackets > 200 || operators > 256 {
                return Err("Python expression exceeds traversal bound".into());
            }
        }
        continued = line.trim_end().ends_with('\\');
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn limits_include_multiline_and_unary_expressions() {
        assert!(validate(&format!("x = {}True", "not ".repeat(300))).is_err());
        assert!(validate(&format!("x = 0 {}", "+ 1 \\\n".repeat(300))).is_err());
        assert!(validate(&"x = x + 1\n".repeat(300)).is_ok());
    }
}
