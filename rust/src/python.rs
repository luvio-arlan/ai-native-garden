use crate::{
    foreign::{Emit, Scopes},
    model::Result,
    source::Source,
};
use rustpython_ast::{self as ast, Expr, Ranged, Stmt, Visitor};
use rustpython_parser::Parse;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Default)]
pub struct Imports {
    pub modules: BTreeSet<String>,
    aliases: BTreeMap<String, String>,
    pub valid: bool,
}
impl Imports {
    fn alias(&mut self, item: ast::Alias, prefix: &str) {
        let value = if prefix.is_empty() {
            item.name.to_string()
        } else {
            format!("{prefix}.{}", item.name)
        };
        self.aliases
            .insert(item.asname.unwrap_or(item.name).to_string(), value);
    }
}
impl Visitor for Imports {
    fn visit_stmt_import(&mut self, n: ast::StmtImport) {
        for a in n.names {
            self.modules
                .insert(a.name.split('.').next().unwrap_or("").into());
            self.alias(a, "");
        }
    }
    fn visit_stmt_import_from(&mut self, n: ast::StmtImportFrom) {
        let module = n.module.as_ref().map_or("", |s| s.as_str());
        if n.level.is_none_or(|i| i.to_u32() == 0) {
            self.modules
                .insert(module.split('.').next().unwrap_or("").into());
        }
        for a in n.names {
            self.alias(a, module);
        }
    }
    fn visit_match_case(&mut self, n: ast::MatchCase) {
        for s in n.body {
            self.visit_stmt(s);
        }
    }
}

#[derive(Default)]
struct Frame {
    name: String,
    asynchronous: bool,
    branches: usize,
    level: usize,
    depth: usize,
    loops: Vec<String>,
}
struct Analysis<'a, 'b> {
    src: &'a Source<'a>,
    imports: &'a Imports,
    emit: &'b mut Emit<'b>,
    frame: Frame,
    scopes: Scopes,
}

fn call_name(e: &Expr) -> String {
    match e {
        Expr::Name(n) => n.id.to_string(),
        Expr::Attribute(n) => format!("{}.{}", call_name(&n.value), n.attr)
            .trim_start_matches('.')
            .into(),
        Expr::Call(n) => format!("{}()", call_name(&n.func)),
        _ => String::new(),
    }
}

impl Analysis<'_, '_> {
    fn scope(
        &mut self,
        name: &str,
        range: ast::text_size::TextRange,
        asynchronous: bool,
        function: bool,
        visit: impl FnOnce(&mut Self),
    ) {
        let name = if self.frame.name == "<module>" {
            name.into()
        } else {
            format!("{}.{name}", self.frame.name)
        };
        let start = range.start().to_usize();
        let end = range.end().to_usize();
        let line = self.src.line(start);
        self.scopes.push((
            self.src.text[..start].rfind('\n').map_or(0, |p| p + 1),
            self.src.text[end..]
                .find('\n')
                .map_or(self.src.text.len(), |p| end + p),
            name.clone(),
        ));
        let outer = std::mem::replace(
            &mut self.frame,
            Frame {
                name,
                asynchronous,
                branches: 1,
                ..Frame::default()
            },
        );
        visit(self);
        if function {
            for (token, value, limit) in [
                ("complexity", self.frame.branches, 10),
                ("nesting", self.frame.depth, 4),
            ] {
                if value > limit {
                    (self.emit)(
                        &format!("python.{token}"),
                        line,
                        &self.frame.name,
                        token,
                        "warning",
                    );
                }
            }
        }
        self.frame = outer;
    }
    fn enter_loop(&mut self, iter: &Expr, start: usize) {
        let token = crate::py_dump::expr(iter);
        if self.frame.loops.contains(&token) {
            (self.emit)(
                "python.repeated-scan",
                self.src.line(start),
                &self.frame.name,
                &token,
                "hot-path",
            );
        }
        self.frame.loops.push(token);
    }
}

impl Visitor for Analysis<'_, '_> {
    fn visit_stmt(&mut self, n: Stmt) {
        let range = n.range();
        let scope = match &n {
            Stmt::ClassDef(x) => Some((x.name.to_string(), false, false)),
            Stmt::AsyncFunctionDef(x) => Some((x.name.to_string(), true, true)),
            Stmt::FunctionDef(x) => Some((x.name.to_string(), false, true)),
            _ => None,
        };
        if let Some((name, a, f)) = scope {
            self.scope(&name, range, a, f, |s| s.generic_visit_stmt(n));
            return;
        }
        let choice = matches!(
            n,
            Stmt::If(_) | Stmt::While(_) | Stmt::For(_) | Stmt::AsyncFor(_)
        );
        let block = choice || matches!(n, Stmt::Try(_) | Stmt::With(_) | Stmt::AsyncWith(_));
        self.frame.branches += usize::from(choice);
        self.frame.level += usize::from(block);
        self.frame.depth = self.frame.depth.max(self.frame.level);
        let iter = match &n {
            Stmt::For(x) => Some(&x.iter),
            Stmt::AsyncFor(x) => Some(&x.iter),
            _ => None,
        };
        let is_loop = iter.is_some();
        if let Some(e) = iter {
            self.enter_loop(e, range.start().to_usize());
        }
        self.generic_visit_stmt(n);
        if is_loop {
            self.frame.loops.pop();
        }
        self.frame.level -= usize::from(block);
    }
    fn visit_expr(&mut self, n: Expr) {
        match &n {
            Expr::Lambda(x) => {
                self.scope("<lambda>", x.range, false, true, |s| {
                    s.generic_visit_expr(n)
                });
                return;
            }
            Expr::BoolOp(x) => self.frame.branches += x.values.len().saturating_sub(1),
            Expr::IfExp(_) => self.frame.branches += 1,
            Expr::Call(x) if self.frame.asynchronous => {
                let raw = call_name(&x.func);
                let (top, tail) = raw.split_once('.').unwrap_or((&raw, ""));
                let base = self.imports.aliases.get(top).map_or(top, String::as_str);
                let call = if tail.is_empty() {
                    base.into()
                } else {
                    format!("{base}.{tail}")
                };
                if matches!(
                    call.as_str(),
                    "open"
                        | "time.sleep"
                        | "subprocess.run"
                        | "subprocess.call"
                        | "pathlib.Path().read_text"
                        | "pathlib.Path().read_bytes"
                        | "pathlib.Path().open"
                        | "pathlib.Path().write_text"
                        | "pathlib.Path().write_bytes"
                        | "builtins.open"
                        | "requests.get"
                        | "requests.post"
                        | "requests.request"
                        | "urllib.request.urlopen"
                ) {
                    (self.emit)(
                        "python.async-blocking",
                        self.src.line(x.range.start().to_usize()),
                        &self.frame.name,
                        &call,
                        "hot-path",
                    );
                }
            }
            _ => {}
        }
        self.generic_visit_expr(n);
    }
    fn visit_comprehension(&mut self, n: ast::Comprehension) {
        self.frame.branches += 1 + n.ifs.len();
        self.enter_loop(&n.iter, n.iter.start().to_usize());
        self.visit_expr(n.target);
        self.visit_expr(n.iter);
        for e in n.ifs {
            self.visit_expr(e);
        }
        self.frame.loops.pop();
    }
    fn visit_excepthandler_except_handler(&mut self, n: ast::ExceptHandlerExceptHandler) {
        self.frame.branches += 1;
        if n.type_.as_ref().is_none_or(|e| call_name(e) == "Exception")
            && matches!(n.body.as_slice(), [Stmt::Pass(_)])
        {
            (self.emit)(
                "python.swallowed-exception",
                self.src.line(n.range.start().to_usize()),
                &self.frame.name,
                "pass",
                "high",
            );
        }
        self.generic_visit_excepthandler_except_handler(n);
    }
    fn visit_match_case(&mut self, n: ast::MatchCase) {
        self.frame.branches += usize::from(!matches!(n.pattern, ast::Pattern::MatchAs(_)));
        self.visit_pattern(n.pattern);
        if let Some(e) = n.guard {
            self.visit_expr(*e);
        }
        for s in n.body {
            self.visit_stmt(s);
        }
    }
    fn visit_arguments(&mut self, n: ast::Arguments) {
        for a in n.posonlyargs.into_iter().chain(n.args).chain(n.kwonlyargs) {
            self.visit_arg(a.def);
            if let Some(e) = a.default {
                self.visit_expr(*e);
            }
        }
        for a in n.vararg.into_iter().chain(n.kwarg) {
            self.visit_arg(*a);
        }
    }
    fn visit_arg(&mut self, n: ast::Arg) {
        if let Some(e) = n.annotation {
            self.visit_expr(*e);
        }
    }
    fn visit_keyword(&mut self, n: ast::Keyword) {
        self.visit_expr(n.value);
    }
    fn visit_withitem(&mut self, n: ast::WithItem) {
        self.visit_expr(n.context_expr);
        if let Some(e) = n.optional_vars {
            self.visit_expr(*e);
        }
    }
}

pub fn inspect<'a>(src: &Source, emit: &'a mut Emit<'a>) -> Result<(Scopes, Imports)> {
    crate::python_bounds::validate(&src.code)?;
    let mut imports = Imports::default();
    let Ok(tree) = ast::Suite::parse(src.text, "<source>") else {
        return Ok((vec![], imports));
    };
    imports.valid = true;
    for n in &tree {
        imports.visit_stmt(n.clone());
    }
    let mut visitor = Analysis {
        src,
        imports: &imports,
        emit,
        frame: Frame {
            name: "<module>".into(),
            ..Frame::default()
        },
        scopes: Vec::new(),
    };
    for n in tree {
        visitor.visit_stmt(n);
    }
    Ok((visitor.scopes, imports))
}
