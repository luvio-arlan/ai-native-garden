import re
from collections import Counter

from .discovery import STACK
from .lexing import foreign_source, python_source
from .models import Finding
from .python_rules import inspect_python
from .shortcuts import ShortcutRecord, parse_shortcut


JS = {'.ts', '.js', '.tsx', '.jsx', '.mjs', '.cjs', '.vue'}
FUNCTIONS = {
    '.rs': r'\bfn\s+(\w+)',
    '.go': r'\bfunc\s+(?:\([^)]*\)\s*)?(\w+)\s*\(',
    '.java': r'\b(?:void|[\w<>\[\].]+)\s+(\w+)\s*\([^;{}]*\)\s*(?:throws\s+[\w., ]+)?\{',
}
JS_FUNCTION = (r'\bfunction\s+(\w+)|\b(?:const|let)\s+(\w+)\s*=\s*(?:async\s+)?'
               r'(?:function\b|\([^)]*\)\s*(?::[^=;{}]+)?=>|\w+\s*=>)|'
               r'(?:^|[;{}\n])\s*(?:async\s+)?(?!if\b|for\b|while\b)(\w+)\s*\([^()]*\)\s*\{')


def pairs(code):
    ends, stack = {}, []
    for m in re.finditer(r'[(){}]', code):
        if m[0] in '({':
            stack.append((m[0], m.start()))
        elif stack and (stack[-1][0], m[0]) in [('(', ')'), ('{', '}')]:
            ends[stack.pop()[1]] = m.start()
    return ends


def body_end(code, start, ends):
    marker = re.search(r'[;{\n]', code[start:])
    if not marker:
        return len(code)
    pos = start + marker.start()
    if marker[0] == '\n' and code[pos:].lstrip().startswith('{'):
        pos = code.index('{', pos)
    return ends.get(pos, pos)


def inspect_foreign(item, src, emit):
    code, ext = src.code, item.path.suffix
    ends = pairs(code)
    scopes = []
    if ext in JS or ext in FUNCTIONS:
        for m in re.finditer(FUNCTIONS.get(ext, JS_FUNCTION), code):
            start = m.end() - int(m[0].endswith('{'))
            scopes.append((m.start(), body_end(code, start, ends), next(x for x in m.groups() if x)))
    excluded = []
    if ext == '.rs':
        for m in re.finditer(r'#\s*\[\s*cfg\s*\(\s*test\s*\)\s*\]', code):
            brace = re.search(r'[;{]', code[m.end():])
            if brace:
                pos = m.end() + brace.start()
                excluded.append((m.start(), ends.get(pos, pos)))

    def symbol(pos):
        return next((name for a, b, name in reversed(scopes) if a <= pos <= b), '<module>')

    def hit(rule, pos, token, severity='warning'):
        if not any(a <= pos <= b for a, b in excluded):
            emit(rule, src.line(pos), symbol(pos), ' '.join(token.split()), severity)

    def matches(rule, pattern, level='warning', regions=None):
        for m in re.finditer(pattern, code):
            if regions is None or any(a < m.start() < b for a, b in regions):
                hit(rule, m.start(), m[0], level)

    loops = []
    for m in re.finditer(r'\b(?:for|while|loop)\b|\.(?:forEach|map|reduce)\s*\(', code):
        if m[0].startswith('.'):
            end = ends.get(m.end() - 1, m.end())
        else:
            start = re.match(r'\s*\(', code[m.end():])
            header = ends.get(m.end() + start.end() - 1, m.end()) + 1 if start else m.end()
            end = body_end(code, header, ends)
        begin = m.start() if m[0].startswith('.') else header
        loops.append((begin, end))
    if ext in JS:
        cast = r'(?:\b[\w$.]+[ \t]+)?\bas\s+(?:any\b|never\b|unknown\s+as\s+[\w$.]+)'
        for m in re.finditer(cast, code):
            prefix = code[code.rfind('\n', 0, m.start()) + 1:m.start()]
            binding = re.search(r'\b(?:const|let|var)\s+(\w+)\s*=\s*$', prefix)
            token = (binding[1] + ' = ' if binding else '') + m[0]
            hit('js.unsafe-cast', m.start(), token, 'high')
        matches('js.loop-scan', r'(?:\.filter|\bfetch)\s*\(', 'hot-path', loops)
        for i, m in enumerate(re.finditer(r'\b(?:watch|watchEffect|useEffect)\s*\(', code)):
            if i >= 4:
                hit('js.effect-hotspot', m.start(), m[0], 'hot-path')
    if ext in ('.css', '.vue') and item.path.name != 'tokens.css':
        for m in re.finditer(r'\{([^{}]+)\}', code):
            if (re.search(r'\bbackground(?:-color)?\s*:\s*var\(--ink\)', m[1])
                    and re.search(r'(?<![-\w])color\s*:\s*(?:#fff(?:fff)?\b|white\b|var\(--(?:bg|text-on-accent)\))', m[1], re.I)):
                hit('css.dark-ink', m.start(), '--ink')
        matches('css.raw-z-index', r'\bz-index\s*:\s*(?:[5-9]\d|[1-9]\d{2,})\b')
        for m in re.finditer(r':z-index\s*=\s*(["\'])(\d+)\1', src.text):
            if code[m.start():].startswith(':z-index') and int(m[2]) >= 50:
                hit('css.raw-z-index', m.start(), m[2])
        for m in re.finditer(r'(?i)(?:\.dark\b|prefers-color-scheme\s*:\s*dark)[^{]*\{', code):
            body = code[m.end():ends.get(m.end() - 1, m.end())]
            light = r'(?:white|#fff(?:fff)?|#[ef][0-9a-f][ef][0-9a-f][ef][0-9a-f])\b'
            if (re.search(r'(?i)(?<![-\w])color\s*:\s*' + light, body)
                    and re.search(r'(?i)background(?:-color)?\s*:\s*' + light, body)):
                hit('css.dark-ink', m.start(), 'light on light')
    if ext == '.go':
        matches('go.discard-error', r'(?<!\w)_\s*(?::=|=)\s*[\w.]*\b(?:Unmarshal|Decode|Scan|Exec|Commit|Close)\s*\(', 'high')
        if any(re.fullmatch(r'api|handlers?', p.lower()) for p in item.path.parts[:-1]):
            matches('go.handler-sql', r'\.(?:Query(?:Row)?|Exec)(?:Context)?\s*\(')
        matches('go.loop-query', r'\.QueryContext\s*\(', 'hot-path', loops)
        matches('go.loop-goroutine', r'\bgo\s+func\s*\(', 'hot-path', loops)
    if ext == '.rs':
        matches('rust.crate-allow', r'#!\s*\[\s*allow\s*\([^)]*\)', 'high')
        matches('rust.unwrap', r'\.unwrap\s*\(\s*\)', 'high')
        matches('rust.loop-clone', r'\.clone\s*\(', 'hot-path', loops)
    if ext == '.java':
        for m in re.finditer(r'@SuppressWarnings\s*\(', code):
            args = src.text[m.end():ends.get(m.end() - 1, m.end())]
            if re.search(r'"(?:all|unchecked|rawtypes)"', args):
                hit('java.broad-suppression', m.start(), args.strip(), 'high')
        matches('java.empty-catch', r'\bcatch\s*\([^)]*\)\s*\{\s*\}', 'high')
        matches('java.loop-jdbc', r'\.execute(?:Query|Update|Batch)?\s*\(', 'hot-path', loops)
    return symbol


def is_doc_comment(comment):
    return ((comment.startswith('///') and not comment.startswith('////'))
            or comment.startswith('//!')
            or (comment.startswith('/**') and not comment.startswith('/***') and comment != '/**/'))


def inspect_all(inventory, limit):
    found = []
    shortcuts = []
    dirs = Counter()
    agents = any(f.path.name == 'AGENTS.md' and f.role == 'prod' for f in inventory.files.values())
    for item in inventory.files.values():
        path = item.path

        def emit(rule, line, symbol, token, severity='warning'):
            found.append(Finding(rule, item.workspace, item.rel, symbol, token, line, severity))

        if item.rel in inventory.tracked and (path.name == '.env' or path.suffix in ('.key', '.pem')):
            emit('repo.tracked-secret', 1, '<file>', path.name, 'high')
        if item.role != 'prod':
            continue
        if agents and (path.name in ('CLAUDE.md', '.cursorrules') or '/.cursor/rules/' in '/' + item.rel):
            emit('repo.duplicate-rules', 1, '<file>', path.name)
        if path.name == 'AGENTS.md' and len(inventory.text(item.rel).splitlines()) > 200:
            emit('repo.bloated-agents', 1, '<file>', 'AGENTS.md')
        if path.suffix not in STACK:
            continue
        dirs[item.workspace, str(path.parent)] += 1
        text = inventory.text(item.rel)
        lines = text.splitlines()
        if len(lines) > limit:
            emit('repo.oversized', 1, '<file>', 'lines')
        if path.suffix == '.py':
            src = python_source(text)
            symbols = inspect_python(src, emit)
            symbol = lambda p: symbols.get(src.line(p), '<module>')
        else:
            src = foreign_source(text, path.suffix)
            symbol = inspect_foreign(item, src, emit)
        comment_lines = set()
        for offset, comment in src.comments:
            start = src.line(offset)
            sym = symbol(offset)
            shortcut = parse_shortcut(comment)
            if shortcut is not None:
                ceiling, trigger = shortcut
                shortcuts.append(ShortcutRecord(item.workspace, item.rel, start, sym, ceiling, trigger))
                if not trigger:
                    emit('ledger.no-trigger', start, sym, (ceiling or 'shortcut')[:80], 'high')
            elif not (start == 1 and comment.startswith('#!')) and not is_doc_comment(comment):
                comment_lines.update(range(start, start + len(comment.splitlines())))
            directives = []
            if path.suffix == '.py':
                directives = [('python.type-ignore', r'^#\s*type:\s*ignore\b(?!\s*\[)')]
            if path.suffix in JS:
                directives = [('js.unscoped-suppression', r'^(?://|/\*)\s*(?:@ts-(?:ignore|expect-error)|eslint-disable(?:-next-line|-line)?)(?:\s*\*/)?\s*$')]
            if path.suffix == '.go':
                directives = [('go.bare-nolint', r'^//\s*nolint\b(?!:)')]
            for rule, pattern in directives:
                if re.search(pattern, comment):
                    emit(rule, start, sym, comment.strip(), 'high')
            if path.name != 'audit-slop.py' and 'garden_audit' not in path.parts:
                for m in re.finditer(r'\b(?:TO' + r'DO|FIX' + r'ME|HACK)\b', comment):
                    emit('repo.debt-marker', src.line(offset + m.start()), sym, m[0])
        if len(comment_lines) > .05 * sum(bool(line.strip()) for line in lines):
            emit('repo.comment-ratio', 1, '<file>', 'comment lines')
    for (workspace, directory), count in dirs.items():
        if count >= 20:
            found.append(Finding('repo.flat-directory', workspace, directory, '<directory>', 'files', 1, 'warning'))
    return found, sorted(shortcuts)


def findings(inventory, limit):
    return inspect_all(inventory, limit)[0]
