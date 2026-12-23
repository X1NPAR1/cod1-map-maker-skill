"""light_carry.py old.bsp new.bsp : after q3map -onlyents, copy lightingPrecalc of every misc_model (same model and origin) from the old bsp"""
import struct, re, sys
def read(p):
    d = open(p, 'rb').read(); n, o = struct.unpack_from('<ii', d, 8 + 29 * 8); return d, d[o:o + n].decode('latin-1')
_, a = read(sys.argv[1]); d, b = read(sys.argv[2]); T = {}; an = lambda e: (e.get('model'), tuple(round(float(v), 1) for v in e.get('origin', '0 0 0').split()))
for q in re.findall(r'\{([^{}]*)\}', a):
    e = dict(re.findall(r'"([^"]+)" "([^"]*)"', q))
    if 'lightingPrecalc' in e: T[an(e)] = e['lightingPrecalc']
cnt = [0, 0]
def add(m):
    e = dict(re.findall(r'"([^"]+)" "([^"]*)"', m.group(1)))
    if e.get('classname') != 'misc_model': return m.group(0)
    v = T.get(an(e)); cnt[v is None] += 1
    return m.group(0) if v is None else '{\n"lightingPrecalc" "%s"' % v + m.group(1) + '}'
t = re.sub(r'\{([^{}]*)\}', add, b).encode('latin-1'); d = bytearray(d); d += b'\0' * (-len(d) % 4); struct.pack_into('<ii', d, 8 + 29 * 8, len(t), len(d)); d += t
open(sys.argv[2], 'wb').write(d); print('props with light carried over: %d, not found in the old file: %d' % tuple(cnt))
