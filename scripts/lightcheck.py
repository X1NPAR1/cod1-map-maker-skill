#!/usr/bin/env python3
"""lightcheck.py map.bsp : is the map lit? Exit 1 when the lightmap lump is empty (fullbright map)."""
import struct, sys
d = open(sys.argv[1], 'rb').read()
if d[:4] != b'IBSP':
    sys.exit('not an IBSP file')
lump = lambda i: struct.unpack_from('<ii', d, 8 + i * 8)          # (length, offset)
light, soups, grid = lump(1)[0], lump(6)[0] // 16, lump(32)[0]
pages = light // 49152
nolm = sum(1 for i in range(soups) if struct.unpack_from('<h', d, lump(6)[1] + i * 16 + 2)[0] < 0)
print('lightmap %d pages, %.1f per 1000 surfaces (stock 25-87); surfaces without a page %d of %d; vclog cache %d bytes (stock 3145728)'
      % (pages, 1000 * pages / max(1, soups), nolm, soups, grid))
sys.exit(0 if pages else 1)
