from collections import Counter


FIELDS = ('rule', 'workspace', 'rel_path', 'symbol', 'normalized_token')


def counts(findings):
    return Counter(tuple(getattr(item, field) for field in FIELDS) for item in findings)


def record(key, **values):
    return dict(zip(FIELDS, key), **values)


def baseline(current):
    return {'schema_version': '2.0', 'entries': [record(k, count=current[k]) for k in sorted(current)]}


def load(data):
    if not isinstance(data, dict) or data.get('schema_version') not in ('2.0', '2.1') or not isinstance(data.get('entries'), list):
        raise ValueError('expected schema_version 2.0 or 2.1 and baseline entries')
    result = Counter()
    for row in data['entries']:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in FIELDS):
            raise ValueError('invalid baseline key')
        if 'intent' in row:
            intent = row['intent']
            if (not isinstance(intent, dict)
                    or not set(intent).issubset({'ceiling', 'trigger', 'gate'})
                    or not all(isinstance(v, str) for v in intent.values())):
                raise ValueError('invalid baseline intent')
        key = tuple(row[k] for k in FIELDS)
        if key in result or type(row.get('count')) is not int or row['count'] < 1:
            raise ValueError('invalid or duplicate baseline count')
        result[key] = row['count']
    return result


def compare(previous, current):
    result = {s: [] for s in ('new', 'worsened', 'unchanged', 'resolved')}
    if previous is None:
        return result
    for key in sorted(previous.keys() | current.keys()):
        before, after = previous[key], current[key]
        if not before:
            status = 'new'
        elif after > before:
            status = 'worsened'
        elif after == before:
            status = 'unchanged'
        else:
            status = 'resolved'
        result[status].append(record(key, before=before, after=after))
    return result
