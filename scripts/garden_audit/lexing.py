import bisect
import io
import re
import tokenize


class Source:
    def __init__(self, text):
        self.text = text
        self.starts = [0] + [m.end() for m in re.finditer('\n', text)]
        self.code = list(text)
        self.comments = []

    def line(self, offset):
        return bisect.bisect_right(self.starts, offset)

    def hide(self, start, end, comment=False):
        fragment = self.text[start:end]
        if comment:
            self.comments.append((start, fragment))
        self.code[start:end] = re.sub(r'[^\n]', ' ', fragment)


def python_source(text):
    source = Source(text)
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type in (tokenize.STRING, tokenize.COMMENT):
                a, b = tok.start, tok.end
                source.hide(source.starts[a[0] - 1] + a[1], source.starts[b[0] - 1] + b[1],
                            tok.type == tokenize.COMMENT)
    except (SyntaxError, tokenize.TokenError):
        pass
    source.code = ''.join(source.code)
    return source


TOKEN = re.compile(r'''<!--.*?(?:-->|\Z)|//[^\n]*|/\*.*?(?:\*/|\Z)|""".*?(?:"""|\Z)|'''
                   r'''"(?:\\.|[^"\\])*(?:"|\Z)|'(?:\\.|[^'\\\n])*(?:'|(?=\n)|\Z)|'''
                   r'''`(?:\\.|[^`\\])*(?:`|\Z)''', re.S)
RUST_TOKEN = re.compile(r'(?<!\w)b?r(?P<hash>\#*)".*?"(?P=hash)|' +
                        TOKEN.pattern.replace("'(?:", "'(?![A-Za-z_]\\w*\\b(?!'))(?:"), re.S)
REGEX_LITERAL = r'/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n])+/[a-z]*'
JS_TOKEN = re.compile(TOKEN.pattern + r'|(?:[=(,:;!]|\breturn\b)\s*(?P<regex>' + REGEX_LITERAL + ')', re.S)
GO_TOKEN = re.compile(TOKEN.pattern.replace(r'`(?:\\.|[^`\\])*(?:`|\Z)', r'`[^`]*(?:`|\Z)'), re.S)


def foreign_source(text, suffix):
    source = Source(text)
    pattern = {'.rs': RUST_TOKEN, '.go': GO_TOKEN}.get(suffix, TOKEN)
    if suffix in ('.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs', '.vue'):
        pattern = JS_TOKEN
    for match in pattern.finditer(text):
        if match.lastgroup == 'regex':
            source.hide(*match.span('regex'))
        else:
            source.hide(*match.span(), comment=match[0].startswith(('//', '/*', '<!--')))
    source.code = ''.join(source.code)
    return source
