#!/usr/bin/env python3
"""aliascheck.py <Main folder> <level> <file.gsc> [...]
Every quoted string that is a sound alias in the paks is checked against its loadspec, and every string
passed to a play function must be an alias. Exit 1 when one would raise 'unknown sound alias'."""
import csv, glob, io, os, re, sys, zipfile
main, level, files = sys.argv[1], sys.argv[2], sys.argv[3:]
spec, src = {}, {}
seen = {}
for pak in sorted(glob.glob(os.path.join(main, '*.pk3')), key=lambda p: os.path.basename(p).lower()):
    try:
        z = zipfile.ZipFile(pak)
    except zipfile.BadZipFile:
        continue
    for n in z.namelist():
        if n.lower().startswith('soundaliases/') and n.lower().endswith('.csv'):
            seen[n.lower()] = z.read(n).decode('latin-1')           # a later pak hides the same file name
for n in glob.glob(os.path.join(main, 'soundaliases', '*.csv')):
    seen['soundaliases/' + os.path.basename(n).lower()] = open(n, encoding='latin-1').read()
for n, text in seen.items():
    hdr = None
    for row in csv.reader(io.StringIO(text)):
        if not row or row[0].startswith('#') or not row[0].strip():
            continue
        if row[0].strip().lower() == 'name':
            hdr = [c.strip().lower() for c in row]; continue
        if not hdr:
            continue
        i = hdr.index('loadspec') if 'loadspec' in hdr else -1
        ls = row[i].strip() if 0 <= i < len(row) else ''
        a = row[0].strip().lower()
        spec.setdefault(a, []).append(ls)          # the same name may have one row per level
        src[a] = n
def allowed(ls):
    """empty = every map; "a b" = only these; "!a" or "! a" = every map but these"""
    ls = ls.lower().replace('! ', '!').split()
    ban = [x[1:] for x in ls if x.startswith('!')]
    if ban:
        return level.lower() not in ban
    return not ls or level.lower() in ls


play = re.compile(r'(?:play\w*sound\w*|ambientplay|musicplay|setsoundblend)\s*\(([^;]*)', re.I)
bad = n_ok = 0
for f in files:
    t = re.sub(r'/\*.*?\*/', '', open(f, encoding='latin-1').read(), flags=re.S)
    must = set()
    for i, line in enumerate(t.split('\n'), 1):
        line = re.sub(r'//.*', '', line)
        for m in play.finditer(line):
            must |= {s.lower() for s in re.findall(r'"([^"]+)"', m.group(1))
                     if not re.match(r'(tag|fx/|xmodel/|\w*done$)', s.lower())}
        for s in re.findall(r'"([^"]+)"', line):
            a = s.lower()
            if a in spec:
                if not any(map(allowed, spec[a])):
                    bad += 1; print('%s:%d  %s  only on: %s' % (os.path.basename(f), i, s, ' / '.join(spec[a])))
                else:
                    n_ok += 1
            elif a in must and '_' in a and ('music' not in line.lower()):
                bad += 1; print('%s:%d  %s  is not an alias in any pak' % (os.path.basename(f), i, s))
print('aliases known %d, uses fine %d, bad %d' % (len(spec), n_ok, bad))
sys.exit(1 if bad else 0)
