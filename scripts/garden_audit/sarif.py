from .shortcuts import stable_fingerprint, stable_id


SARIF_SCHEMA = 'https://json.schemastore.org/sarif-2.1.0.json'
REPO_URI = 'https://github.com/luvio-arlan/ai-native-garden'
SAFE_URI_BYTES = set(b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~/')


def encode_uri(rel_path):
    out = []
    for b in rel_path.encode('utf-8'):
        if b in SAFE_URI_BYTES:
            out.append(chr(b))
        else:
            out.append('%{:02X}'.format(b))
    return ''.join(out)


def build_sarif(findings):
    rule_ids = sorted({f.rule for f in findings})
    results = []
    for f in findings:
        level = 'error' if (f.severity == 'high' or f.rule == 'gate.paper-linter') else 'warning'
        results.append({
            'level': level,
            'locations': [{
                'physicalLocation': {
                    'artifactLocation': {'uri': encode_uri(f.rel_path)},
                    'region': {'startLine': max(1, f.line)},
                }
            }],
            'message': {'text': '{}: {} ({})'.format(f.rule, f.symbol, f.normalized_token)},
            'partialFingerprints': {
                'gardenFingerprint': stable_fingerprint(f.rule, f.workspace, f.rel_path, f.symbol, f.normalized_token),
                'gardenId': stable_id(f.rule, f.workspace, f.symbol),
            },
            'ruleId': f.rule,
        })
    return {
        '$schema': SARIF_SCHEMA,
        'runs': [{
            'results': results,
            'tool': {
                'driver': {
                    'informationUri': REPO_URI,
                    'name': 'ai-native-garden',
                    'rules': [{'id': r} for r in rule_ids],
                    'version': '4.0.0',
                }
            },
        }],
        'version': '2.1.0',
    }
