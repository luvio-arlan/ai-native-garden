import posixpath
import re
import shlex


def scalar(value):
    value = value.strip()
    if value.startswith('#'):
        return ''
    for match in re.finditer(r'''"(?:\\.|[^"\\])*"|'(?:''|[^'])*'|\s+#''', value):
        if match[0].lstrip().startswith('#'):
            value = value[:match.start()].rstrip()
            break
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def workflows(text):
    lines = text.splitlines()
    steps, ancestors, settings = [], [], {}
    skip_to = 0
    for index, line in enumerate(lines):
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if index < skip_to or not stripped or stripped.startswith('#'):
            continue
        ancestors = [(i, key) for i, key in ancestors if i < indent or (i == indent and stripped.startswith('-'))]
        keys = tuple(key for _, key in ancestors)
        if stripped.startswith('- ') and keys[:1] == ('jobs',) and keys[-1:] == ('steps',):
            block = [stripped[2:]]
            for row in lines[index + 1:]:
                if row.strip() and not row.lstrip().startswith('#') and len(row) - len(row.lstrip()) <= indent:
                    break
                block.append(row[indent + 2:])
            steps.append((keys[:2], block))
            skip_to = index + len(block)
        elif ':' in stripped:
            key, value = stripped.split(':', 1)
            settings[keys + (key,)] = scalar(value)
            if not scalar(value):
                ancestors.append((indent, key))
    for job, block in steps:
        fields = {}
        for i, row in enumerate(block):
            field = re.match(r'^([\w-]+):\s*(.*)$', row)
            if not field:
                continue
            key, value = field.groups()
            if value.startswith(('|', '>')):
                body = []
                for extra in block[i + 1:]:
                    if extra and not extra[0].isspace():
                        break
                    body.append(extra.strip())
                value = (' ' if value[0] == '>' else '\n').join(body)
            else:
                value = scalar(value)
            fields[key] = value
        if 'run' in fields:
            inherited = settings.get(job + ('continue-on-error',)) == 'true'
            directory = ('defaults', 'run', 'working-directory')
            cwd = fields.get('working-directory', settings.get(job + directory, settings.get(directory, '.')))
            condition = fields.get('if', '').lower()
            if condition in ('false', '${{ false }}'):
                continue
            soft = bool(inherited or fields.get('continue-on-error', '').lower() == 'true')
            yield fields['run'], cwd, soft


LEX = re.compile(r'''(?:"(?:\\.|[^"\\])*"|'[^']*'|\\.|[^\s;|&'"\\])+|&&|\|\||[;|&]|\S''')


def command_groups(text):
    heredoc = None
    groups, tokens = [], []
    text = text.replace('\\\n', ' ')
    offset = 0
    while offset < len(text):
        newline = text.find('\n', offset)
        end = newline if newline != -1 else len(text)
        if heredoc:
            if text[offset:end].strip() == heredoc:
                heredoc = None
            offset = end + 1
            continue
        while offset < end:
            match = LEX.search(text, offset)
            if not match or match.start() >= end:
                break
            token = match[0]
            if token.startswith('#'):
                break
            offset = match.end()
            if offset > end:
                newline = text.find('\n', offset)
                end = newline if newline != -1 else len(text)
            if token in ('&&', '||', ';', '|', '&'):
                groups.append((tokens, token))
                tokens = []
            else:
                try:
                    tokens.extend(shlex.split(token))
                except ValueError:
                    tokens.append('$unknown')
        groups.append((tokens, ''))
        offset = end + 1
        for i, (argv, operator) in enumerate(groups):
            if not argv:
                continue
            marker = next((a for a in argv if a.startswith('<<')), '')
            if marker:
                heredoc = marker.lstrip('<-') or argv[-1]
            soft = (operator in ('||', '|', '&') or
                    (operator == ';' and groups[i + 1][0][:1] in (['true'], [':'])))
            yield argv, soft, operator
        groups, tokens = [], []


def commands(text, script=False):
    groups = list(command_groups(text))
    errexit = not script or bool(re.match(r'^#![^\n]*\s-\w*e', text))
    for index, (argv, soft, operator) in enumerate(groups):
        if argv[:1] == ['set']:
            for flag in argv[1:]:
                if re.fullmatch(r'[+-][a-z]*e[a-z]*', flag):
                    errexit = flag.startswith('-')
                elif flag == 'errexit':
                    errexit = '-o' in argv
        if not errexit and index < len(groups) - 1 and operator != '&&':
            soft = True
        yield argv, soft


def functions(text):
    pattern = r'(?ms)^[ \t]*(?:function\s+)?(\w+)\s*\(\)\s*\{[ \t]*\n(.*?)^[ \t]*\}[ \t]*$'
    bodies = {}

    def extract(match):
        bodies[match[1]] = match[2]
        return '\n'

    return re.sub(pattern, extract, text), bodies


def join(base, path):
    return posixpath.normpath(posixpath.join(base, path))
