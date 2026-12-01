import ast


FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
SCOPE = FUNCTION + (ast.ClassDef,)
CHOICES = (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.comprehension)
BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)


def call_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return (call_name(node.value) + '.' + node.attr).lstrip('.')
    if isinstance(node, ast.Call):
        return call_name(node.func) + '()'
    return ''


def inspect_python(source, emit):
    try:
        tree = ast.parse(source.text, type_comments=True)
    except (SyntaxError, ValueError):
        return {}
    symbols = {}
    aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for item in node.names:
                prefix = (node.module or '') if isinstance(node, ast.ImportFrom) else ''
                aliases[item.asname or item.name] = (prefix + '.' + item.name).lstrip('.')

    def scope(root, name):
        branches, depth = 1, 0

        def visit(node, level, loops):
            nonlocal branches, depth
            if isinstance(node, SCOPE) and node is not root:
                child = getattr(node, 'name', '<lambda>')
                scope(node, name + '.' + child if name != '<module>' else child)
                return
            if isinstance(node, CHOICES):
                branches += 1
            if isinstance(node, ast.BoolOp):
                branches += len(node.values) - 1
            if isinstance(node, ast.comprehension):
                branches += len(node.ifs)
            if type(node).__name__ == 'match_case' and type(node.pattern).__name__ != 'MatchAs':
                branches += 1
            if isinstance(node, BLOCKS):
                level += 1
                depth = max(depth, level)
            if isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
                target = ast.dump(node.iter)
                if target in loops:
                    emit('python.repeated-scan', getattr(node, 'lineno', node.iter.lineno),
                         name, target, 'hot-path')
                loops = loops + (target,)
            if isinstance(node, ast.ExceptHandler) and (node.type is None or call_name(node.type) == 'Exception'):
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    emit('python.swallowed-exception', node.lineno, name, 'pass', 'high')
            if isinstance(node, ast.Call) and isinstance(root, ast.AsyncFunctionDef):
                raw = call_name(node.func).split('.')
                call = '.'.join([aliases.get(raw[0], raw[0])] + raw[1:])
                if call in ('open', 'time.sleep', 'subprocess.run', 'subprocess.call',
                            'pathlib.Path().read_text', 'pathlib.Path().read_bytes', 'pathlib.Path().open',
                            'pathlib.Path().write_text', 'pathlib.Path().write_bytes', 'builtins.open',
                            'requests.get', 'requests.post', 'requests.request', 'urllib.request.urlopen'):
                    emit('python.async-blocking', node.lineno, name, call, 'hot-path')
            for child in ast.iter_child_nodes(node):
                visit(child, level, loops)

        if isinstance(root, SCOPE):
            symbols.update(dict.fromkeys(range(root.lineno, root.end_lineno + 1), name))
        visit(root, 0, ())
        if isinstance(root, FUNCTION):
            for rule, value, limit in [('complexity', branches, 10), ('nesting', depth, 4)]:
                if value > limit:
                    emit('python.' + rule, root.lineno, name, rule, 'warning')

    scope(tree, '<module>')
    return symbols
