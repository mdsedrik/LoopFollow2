"""Minimal Swift string-literal scanner: finds top-level "..." literals (with
nested interpolation), skipping comments, multi-line and raw strings."""

def _scan_string(s, i):
    # s[i] == '"' ; returns (end_index_exclusive, segments) where segments is list of
    # ('text', str) / ('interp', str) ; raises ValueError if unterminated
    assert s[i] == '"'
    i += 1
    segs = []; buf = []
    while i < len(s):
        c = s[i]
        if c == '\n':
            raise ValueError("newline in string")
        if c == '\\':
            if i + 1 < len(s) and s[i+1] == '(':
                if buf: segs.append(('text', ''.join(buf))); buf = []
                j = _scan_code_until_close(s, i + 2)
                segs.append(('interp', s[i+2:j]))
                i = j + 1
                continue
            buf.append(s[i:i+2]); i += 2; continue
        if c == '"':
            if buf: segs.append(('text', ''.join(buf)))
            return i + 1, segs
        buf.append(c); i += 1
    raise ValueError("unterminated")

def _scan_code_until_close(s, i):
    depth = 1
    while i < len(s):
        c = s[i]
        if c == '"':
            if s.startswith('"""', i): raise ValueError("multiline in interp")
            i, _ = _scan_string(s, i); continue
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: return i
        i += 1
    raise ValueError("unbalanced")

def scan(src):
    """Return list of dicts: start, end, segs for each top-level single-line literal."""
    out = []; i = 0; n = len(src)
    while i < n:
        c = src[i]
        if src.startswith('//', i):
            j = src.find('\n', i); i = n if j < 0 else j; continue
        if src.startswith('/*', i):
            j = src.find('*/', i + 2); i = n if j < 0 else j + 2; continue
        if src.startswith('"""', i) or (c == '#' and src.startswith('#"', i)) or src.startswith('#"""', i):
            # skip multi-line or raw strings
            if src.startswith('#', i):
                k = i
                while k < n and src[k] == '#': k += 1
                hashes = src[i:k]
                if src.startswith('"""', k):
                    close = '"""' + hashes; j = src.find(close, k + 3)
                else:
                    close = '"' + hashes; j = src.find(close, k + 1)
                i = n if j < 0 else j + len(close); continue
            j = src.find('"""', i + 3); i = n if j < 0 else j + 3; continue
        if c == '"':
            try:
                e, segs = _scan_string(src, i)
            except ValueError:
                j = src.find('\n', i); i = n if j < 0 else j; continue
            out.append({'start': i, 'end': e, 'segs': segs})
            i = e; continue
        i += 1
    return out

def placeholder_text(segs):
    k = 0; parts = []
    for t, v in segs:
        if t == 'text': parts.append(v)
        else:
            k += 1; parts.append('{%d}' % k)
    return ''.join(parts)

def interps(segs):
    return [v for t, v in segs if t == 'interp']

import re
_JOIN = re.compile(r'\s*\+?\s*\n\s*\+?\s*$|\s*\+\s*$')
def groups(src, lits):
    """Join literals concatenated across lines ("a " + "b" / "a"\n+ "b")."""
    res = []; cur = None
    for L in lits:
        if cur is not None:
            between = src[cur['end']:L['start']]
            if re.fullmatch(r'\s*\+\s*', between) or (re.fullmatch(r'\s*\n\s*\+\s*|\s*\+\s*\n\s*', between)):
                cur = {'start': cur['start'], 'end': L['end'], 'segs': cur['segs'] + L['segs'], 'parts': cur['parts'] + 1}
                continue
            res.append(cur)
        cur = dict(L); cur['parts'] = 1
    if cur is not None: res.append(cur)
    return res
