import re
from dataclasses import dataclass


SHORTCUT_RE = re.compile(r'^(?:#|//|/\*+)\s*(?:garden:shortcut|shortcut)\s*:\s*(.*)$', re.I | re.S)
TRIGGER_SPLIT = re.compile(r'\btrigger\s*=\s*', re.I)
CEILING_PREFIX = re.compile(r'^ceiling\s*=\s*', re.I)
ISO_DATE_RE = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')


@dataclass(frozen=True, order=True)
class ShortcutRecord:
    workspace: str
    rel_path: str
    line: int
    symbol: str
    ceiling: str
    trigger: str


def stable_id(rule, workspace, symbol):
    h = 2166136261
    for b in (rule + '\0' + workspace + '\0' + symbol).encode('utf-8'):
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return '#{:03d}'.format(h % 1000)


def parse_shortcut(comment):
    raw = comment.strip()
    if raw.startswith('/*') and raw.endswith('*/') and len(raw) >= 4:
        raw = raw[:-2].rstrip()
    match = SHORTCUT_RE.match(raw)
    if not match:
        return None
    body = ' '.join(match.group(1).split())
    if TRIGGER_SPLIT.search(body):
        before, after = TRIGGER_SPLIT.split(body, maxsplit=1)
        ceiling = CEILING_PREFIX.sub('', before).strip(' ,;')
        trigger = after.strip(' ,;')
    elif CEILING_PREFIX.search(body):
        ceiling = CEILING_PREFIX.sub('', body).strip(' ,;')
        trigger = ''
    elif ',' in body:
        left, right = body.split(',', 1)
        ceiling, trigger = left.strip(), right.strip()
    else:
        ceiling, trigger = body.strip(), ''
    return ceiling, trigger


def stable_fingerprint(rule, workspace, rel_path, symbol, token):
    h = 14695981039346656037
    raw = '\0'.join((rule, workspace, rel_path, symbol, token)).encode('utf-8')
    for b in raw:
        h = ((h ^ b) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return '{:016x}'.format(h)


def is_valid_iso_date(value):
    if len(value) != 10 or value[4] != '-' or value[7] != '-':
        return False
    digits = value[:4] + value[5:7] + value[8:10]
    if not all('0' <= c <= '9' for c in digits):
        return False
    year, month, day = int(value[:4]), int(value[5:7]), int(value[8:10])
    if not (1 <= month <= 12 and day >= 1):
        return False
    leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
    days = (0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    return day <= days[month]


def shortcut_status(trigger, as_of=None):
    if not trigger:
        return 'no-trigger'
    if as_of:
        for match in ISO_DATE_RE.finditer(trigger):
            cand = match.group(1)
            if is_valid_iso_date(cand) and cand <= as_of:
                return 'trigger-met'
    return 'unverified'
