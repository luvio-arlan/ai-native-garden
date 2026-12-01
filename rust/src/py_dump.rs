use rustpython_ast::{Arg, ArgWithDefault, Arguments, Comprehension, Constant, Expr};

fn quoted(s: &str) -> String {
    let quote = if s.contains('\'') && !s.contains('"') {
        '"'
    } else {
        '\''
    };
    let mut out = String::from(quote);
    for c in s.chars() {
        match c {
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if c == quote || c == '\\' => {
                out.push('\\');
                out.push(c);
            }
            c if c.is_control() || c != ' ' && c.is_whitespace() => {
                let n = c as u32;
                if n <= 255 {
                    out.push_str(&format!("\\x{n:02x}"));
                } else {
                    out.push_str(&format!("\\u{n:04x}"));
                }
            }
            c => out.push(c),
        }
    }
    out.push(quote);
    out
}

fn constant(value: &Constant) -> String {
    match value {
        Constant::None => "None".into(),
        Constant::Bool(b) => if *b { "True" } else { "False" }.into(),
        Constant::Int(i) => i.to_string(),
        Constant::Str(s) => quoted(s),
        Constant::Ellipsis => "Ellipsis".into(),
        Constant::Bytes(b) => {
            let q = if b.contains(&b'\'') && !b.contains(&b'"') {
                b'"'
            } else {
                b'\''
            };
            let mut out = format!("b{}", q as char);
            for &c in b {
                match c {
                    b'\n' => out.push_str("\\n"),
                    b'\r' => out.push_str("\\r"),
                    b'\t' => out.push_str("\\t"),
                    c if c == q || c == b'\\' => {
                        out.push('\\');
                        out.push(c as char);
                    }
                    32..=126 => out.push(c as char),
                    _ => out.push_str(&format!("\\x{c:02x}")),
                }
            }
            out.push(q as char);
            out
        }
        Constant::Float(f) => float(*f),
        Constant::Complex { imag, .. } => format!("{}j", float(*imag).trim_end_matches(".0")),
        Constant::Tuple(values) => format!(
            "({}{})",
            values.iter().map(constant).collect::<Vec<_>>().join(", "),
            if values.len() == 1 { "," } else { "" }
        ),
    }
}

fn float(n: f64) -> String {
    let raw = format!("{n:?}");
    if let Some((mantissa, exp)) = raw.split_once('e') {
        if let Ok(e) = exp.parse::<i32>() {
            return format!("{mantissa}e{e:+03}");
        }
    }
    raw
}

fn args(args: &Arguments) -> String {
    let arg = |a: &Arg| {
        format!(
            "arg(arg='{}'{})",
            a.arg,
            a.annotation
                .as_ref()
                .map(|e| format!(", annotation={}", expr(e)))
                .unwrap_or_default()
        )
    };
    let fields = |items: &[ArgWithDefault]| {
        items
            .iter()
            .map(|a| arg(&a.def))
            .collect::<Vec<_>>()
            .join(", ")
    };
    let defaults = args
        .posonlyargs
        .iter()
        .chain(&args.args)
        .filter_map(|a| a.default.as_ref())
        .map(|e| expr(e))
        .collect::<Vec<_>>()
        .join(", ");
    let kw_defaults = args
        .kwonlyargs
        .iter()
        .map(|a| {
            a.default
                .as_ref()
                .map_or_else(|| "None".into(), |e| expr(e))
        })
        .collect::<Vec<_>>()
        .join(", ");
    let var = args
        .vararg
        .as_ref()
        .map(|a| format!(", vararg={}", arg(a)))
        .unwrap_or_default();
    let kw = args
        .kwarg
        .as_ref()
        .map(|a| format!(", kwarg={}", arg(a)))
        .unwrap_or_default();
    format!("arguments(posonlyargs=[{}], args=[{}]{var}, kwonlyargs=[{}], kw_defaults=[{kw_defaults}]{kw}, defaults=[{defaults}])",fields(&args.posonlyargs),fields(&args.args),fields(&args.kwonlyargs))
}

pub fn expr(e: &Expr) -> String {
    let list = |es: &[Expr]| es.iter().map(expr).collect::<Vec<_>>().join(", ");
    let generators = |gs: &[Comprehension]| {
        gs.iter()
            .map(|g| {
                format!(
                    "comprehension(target={}, iter={}, ifs=[{}], is_async={})",
                    expr(&g.target),
                    expr(&g.iter),
                    list(&g.ifs),
                    u8::from(g.is_async)
                )
            })
            .collect::<Vec<_>>()
            .join(", ")
    };
    match e {
        Expr::Name(n) => format!("Name(id='{}', ctx={:?}())", n.id, n.ctx),
        Expr::Attribute(n) => format!(
            "Attribute(value={}, attr='{}', ctx={:?}())",
            expr(&n.value),
            n.attr,
            n.ctx
        ),
        Expr::Call(n) => {
            let kw = n
                .keywords
                .iter()
                .map(|k| {
                    let arg = k
                        .arg
                        .as_ref()
                        .map(|s| format!("arg='{s}', "))
                        .unwrap_or_default();
                    format!("keyword({arg}value={})", expr(&k.value))
                })
                .collect::<Vec<_>>()
                .join(", ");
            format!(
                "Call(func={}, args=[{}], keywords=[{kw}])",
                expr(&n.func),
                list(&n.args)
            )
        }
        Expr::Subscript(n) => format!(
            "Subscript(value={}, slice={}, ctx={:?}())",
            expr(&n.value),
            expr(&n.slice),
            n.ctx
        ),
        Expr::Constant(n) => {
            let value = constant(&n.value);
            let kind = n
                .kind
                .as_ref()
                .map(|s| format!(", kind={}", quoted(s)))
                .unwrap_or_default();
            format!("Constant(value={value}{kind})")
        }
        Expr::Tuple(n) => format!("Tuple(elts=[{}], ctx={:?}())", list(&n.elts), n.ctx),
        Expr::List(n) => format!("List(elts=[{}], ctx={:?}())", list(&n.elts), n.ctx),
        Expr::BinOp(n) => format!(
            "BinOp(left={}, op={:?}(), right={})",
            expr(&n.left),
            n.op,
            expr(&n.right)
        ),
        Expr::Slice(n) => {
            let fields = [("lower", &n.lower), ("upper", &n.upper), ("step", &n.step)]
                .into_iter()
                .filter_map(|(k, e)| e.as_ref().map(|e| format!("{k}={}", expr(e))))
                .collect::<Vec<_>>();
            format!("Slice({})", fields.join(", "))
        }
        Expr::BoolOp(n) => format!("BoolOp(op={:?}(), values=[{}])", n.op, list(&n.values)),
        Expr::UnaryOp(n) => format!("UnaryOp(op={:?}(), operand={})", n.op, expr(&n.operand)),
        Expr::IfExp(n) => format!(
            "IfExp(test={}, body={}, orelse={})",
            expr(&n.test),
            expr(&n.body),
            expr(&n.orelse)
        ),
        Expr::NamedExpr(n) => format!(
            "NamedExpr(target={}, value={})",
            expr(&n.target),
            expr(&n.value)
        ),
        Expr::Lambda(n) => format!("Lambda(args={}, body={})", args(&n.args), expr(&n.body)),
        Expr::Set(n) => format!("Set(elts=[{}])", list(&n.elts)),
        Expr::Dict(n) => format!(
            "Dict(keys=[{}], values=[{}])",
            n.keys
                .iter()
                .map(|e| e.as_ref().map_or_else(|| "None".into(), expr))
                .collect::<Vec<_>>()
                .join(", "),
            list(&n.values)
        ),
        Expr::SetComp(n) => format!(
            "SetComp(elt={}, generators=[{}])",
            expr(&n.elt),
            generators(&n.generators)
        ),
        Expr::ListComp(n) => format!(
            "ListComp(elt={}, generators=[{}])",
            expr(&n.elt),
            generators(&n.generators)
        ),
        Expr::GeneratorExp(n) => format!(
            "GeneratorExp(elt={}, generators=[{}])",
            expr(&n.elt),
            generators(&n.generators)
        ),
        Expr::DictComp(n) => format!(
            "DictComp(key={}, value={}, generators=[{}])",
            expr(&n.key),
            expr(&n.value),
            generators(&n.generators)
        ),
        Expr::Compare(n) => format!(
            "Compare(left={}, ops=[{}], comparators=[{}])",
            expr(&n.left),
            n.ops
                .iter()
                .map(|o| format!("{o:?}()"))
                .collect::<Vec<_>>()
                .join(", "),
            list(&n.comparators)
        ),
        Expr::Await(n) => format!("Await(value={})", expr(&n.value)),
        Expr::Yield(n) => format!(
            "Yield({})",
            n.value
                .as_ref()
                .map(|e| format!("value={}", expr(e)))
                .unwrap_or_default()
        ),
        Expr::YieldFrom(n) => format!("YieldFrom(value={})", expr(&n.value)),
        Expr::Starred(n) => format!("Starred(value={}, ctx={:?}())", expr(&n.value), n.ctx),
        Expr::JoinedStr(n) => format!("JoinedStr(values=[{}])", list(&n.values)),
        Expr::FormattedValue(n) => format!(
            "FormattedValue(value={}, conversion={}{})",
            expr(&n.value),
            n.conversion as i8,
            n.format_spec
                .as_ref()
                .map(|e| format!(", format_spec={}", expr(e)))
                .unwrap_or_default()
        ),
    }
}
