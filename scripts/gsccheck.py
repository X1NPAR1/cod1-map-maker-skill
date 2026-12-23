#!/usr/bin/env python3
"""gsccheck.py <Main folder> <map name> [extra.gsc ...]
Static check of <Main>/maps/<map>*.gsc against the stock scripts in the paks and the .map file:
ASCII, brackets, nested/duplicate functions, unknown calls, module paths, undeclared %anims, names that do not
exist in the paks (xmodel, fx), loops without wait, targetnames that are missing in the map. Exit 1 on errors."""
import glob, os, re, sys, zipfile
main, level = sys.argv[1], sys.argv[2]
files = sorted(set(glob.glob(os.path.join(main, 'maps', level + '*.gsc')) + sys.argv[3:]))
err = warn = 0


def say(kind, f, line, msg):
    global err, warn
    err += kind == 'ERROR'; warn += kind == 'WARN'
    print('%s %s:%s %s' % (kind, os.path.basename(f), line, msg))


names, stock, nm_defs, mod_defs, calls = set(), '', set(), {}, set()
for pak in glob.glob(os.path.join(main, '*.pk3')):
    try:
        z = zipfile.ZipFile(pak)
    except zipfile.BadZipFile:
        continue
    for n in z.namelist():
        l = n.lower(); names.add(l)
        if l.endswith('.gsc'):
            mod_defs.setdefault(l[:-4].replace('/', '\\'), set())
            t = z.read(n).decode('latin-1')
            t = re.sub(r'/\*.*?\*/', '', t, flags=re.S); t = re.sub(r'//.*', '', t)
            d = {m.lower() for m in re.findall(r'(?m)^\s*(\w+)\s*\([^()\n]*\)\s*\r?\n?\s*\{', t)}
            mod_defs[l[:-4].replace('/', '\\')] |= d
            if '#include' not in t:
                calls |= {m.lower() for m in re.findall(r'(?<![\w:\\])(\w+)\s*\(', t)} - d   # bare calls it does not define
            stock += t.lower()
for n in glob.glob(os.path.join(main, 'maps', '*.gsc')):
    t = re.sub(r'//.*', '', open(n, encoding='latin-1').read())
    mod_defs.setdefault('maps\\' + os.path.basename(n)[:-4].lower(), set()).update(
        m.lower() for m in re.findall(r'(?m)^\s*(\w+)\s*\([^()\n]*\)\s*\r?\n?\s*\{', t))
allstock = set().union(*mod_defs.values())
builtin = calls | {"getweaponslotclipammo"}                        # real, but unused in stock scripts (tested in game)
KEY = set('if else for while switch return thread wait waittill waittillmatch notify endon case break continue'.split())
mp = os.path.join(main, 'maps', level + '.map')
mt = open(mp, encoding='latin-1').read() if os.path.exists(mp) else ''
have = {v.lower() for v in re.findall(r'"(?:targetname|script_noteworthy|classname)" "([^"]*)"', mt)}
src = {}
for f in files:
    raw = open(f, 'rb').read()
    for i, l in enumerate(raw.split(b'\n'), 1):
        if any(c > 127 for c in l):
            say('WARN' if any(x in l.split(b'//')[0] for x in l if x > 127) is False else 'ERROR', f, i, 'not ASCII'); break
    t = raw.decode('latin-1').replace('\r', '')
    t = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), t, flags=re.S)
    src[f] = re.sub(r'//.*', '', t)
made = ' '.join(src.values()).lower()
for f, t in src.items():
    code = re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', t)
    ln = lambda i: t.count('\n', 0, i) + 1
    lnc = lambda i: code.count('\n', 0, i) + 1
    for a, b in ('{}', '()', '[]'):
        if code.count(a) != code.count(b):
            say('ERROR', f, '-', 'unbalanced %s%s: %d / %d' % (a, b, code.count(a), code.count(b)))
    seen, own, depth = {}, set(), 0
    L = code.split('\n')
    for i, l in enumerate(L):
        m = re.match(r'\s*(\w+)\s*\(([\w\s,]*)\)\s*(\{?)\s*$', l)
        if m and m.group(1) not in KEY and (m.group(3) or next((x.strip() for x in L[i + 1:] if x.strip()), '') == '{'):
            n = m.group(1).lower(); own.add(n)
            if depth:
                say('ERROR', f, i + 1, 'function %s is defined inside another function' % n)
            if n in seen:
                say('ERROR', f, i + 1, 'function %s already defined at line %d' % (n, seen[n]))
            seen[n] = i + 1
        depth = max(0, depth + l.count('{') - l.count('}'))
    for m in re.finditer(r'(\w+(?:\\\w+)+)::(\w+)', code):
        mod, fn = m.group(1).lower(), m.group(2).lower()
        if mod not in mod_defs:
            say('ERROR', f, lnc(m.start()), 'no script ' + mod)
        elif fn not in mod_defs[mod]:
            say('ERROR', f, lnc(m.start()), '%s has no function %s' % (mod, fn))
    inc = set()
    for m in re.finditer(r'#include\s+([\w\\]+)', code):
        inc |= mod_defs.get(m.group(1).lower(), set())
    for m in re.finditer(r'(?<![\w:\\.%])(\w+)\s*\(', code):
        n = m.group(1).lower()
        if n not in KEY and n not in own and n not in inc and n not in builtin and not n.isdigit():
            say('ERROR', f, lnc(m.start()), 'unknown function %s%s' % (n, ' (stock function: needs its module path)' if n in allstock else ''))
    for m in re.finditer(r'(?<![\w)\]"])\s*%([a-z_]\w+)', code, re.I):
        if '#using_animtree' not in code[:m.start()]:
            say('ERROR', f, lnc(m.start()), '%anim without #using_animtree')
        if 'xanim/' + m.group(1).lower() not in names:
            say('WARN', f, lnc(m.start()), 'animation %s not in the paks' % m.group(1))
    for m in re.finditer(r'"((?:xmodel|fx)/[^"]+)"', t):
        n = m.group(1).lower()
        if n not in names and not os.path.exists(os.path.join(main, n)):
            say('ERROR', f, ln(m.start()), 'not in the paks: ' + m.group(1))
    for m in re.finditer(r'\bwhile\s*\(|\bfor\s*\(\s*;\s*;', code):
        i = code.find('{', m.end())
        if 0 <= i < m.end() + 300:
            d, j = 0, i
            while j < len(code):
                d += (code[j] == '{') - (code[j] == '}')
                if not d:
                    break
                j += 1
            if not re.search(r'wait|return|break|\+\+|--|\+=|-=', code[i:j]):
                say('WARN', f, lnc(m.start()), 'loop without wait')
    if mt:
        for m in re.finditer(r'get(?:ent|entarray|node|nodearray|vehiclenode|vehiclenodearray)\s*\(\s*"([^"]+)"\s*,\s*"(?:targetname|script_noteworthy)"', t, re.I):
            n = m.group(1).lower()
            if n not in have and not re.search(r'targetname\s*=\s*"%s"' % re.escape(n), made):
                say('WARN', f, ln(m.start()), 'not in the map: ' + m.group(1))
print('%d files, %d errors, %d warnings' % (len(files), err, warn))
sys.exit(1 if err else 0)
