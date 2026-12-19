"""Builds the car-pack prototype's test pack: a copy of a stock car zip with one stored file added
(so its central directory moves, and only a zipmanifest.xml line made from the copy can open it),
and an SQL file that changes the car's price.

usage: make_probe_pack.py <stock car zip> <pack folder> <media name> <price>

Writes <pack folder>/media/cars/<zip name> and <pack folder>/pack.sql. The stock zip is only read.
FH2's zips keep each entry's data offset in a 0x1123 extra field of its central-directory record
(4 bytes); the added entry gets one too."""
import os
import struct
import sys
import zlib

src, pack, media_name, price = sys.argv[1:5]
data = open(src, 'rb').read()
eocd = data.rfind(b'PK\x05\x06')
_, _, _, n, cd_size, cd_off, clen = struct.unpack_from('<HHHHIIH', data, eocd + 4)
assert cd_off + cd_size == eocd and clen == 0, 'unexpected zip layout'

name = b'pack-probe.txt'
body = b'FH2 Mod Platform car-pack prototype: this zip was served from a pack folder.\r\n'
crc = zlib.crc32(body) & 0xFFFFFFFF
# time/date of the first entry, so the new one looks like the rest
t, d = struct.unpack_from('<HH', data, cd_off + 12)
local = struct.pack('<IHHHHHIIIHH', 0x04034B50, 10, 0, 0, t, d, crc, len(body), len(body), len(name), 0) + name + body
data_at = cd_off + 30 + len(name)
extra = struct.pack('<HHI', 0x1123, 4, data_at)
central = struct.pack('<IHHHHHHIIIHHHHHII', 0x02014B50, 0x0A, 10, 0, 0, t, d, crc, len(body), len(body), len(name),
                      len(extra), 0, 0, 0, 0, cd_off) + name + extra
new_cd_off = cd_off + len(local)
new_cd_size = cd_size + len(central)
end = struct.pack('<IHHHHIIH', 0x06054B50, 0, 0, n + 1, n + 1, new_cd_size, new_cd_off, 0)
out = data[:cd_off] + local + data[cd_off:eocd] + central + end

dst = os.path.join(pack, 'media', 'cars', os.path.basename(src))
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst + '.tmp', 'wb').write(out)
os.replace(dst + '.tmp', dst)
sql = (f"-- car-pack prototype: shows that this pack's database change is used\r\n"
       f"UPDATE Data_Car SET BaseCost = {int(price)} WHERE MediaName = '{media_name}';\r\n")
open(os.path.join(pack, 'pack.sql'), 'w', newline='').write(sql)
print(f'{dst}: {len(out)} bytes, {n + 1} entries, central directory at {new_cd_off} (stock {cd_off}), '
      f'dirsize {len(out) - new_cd_off} (stock {len(data) - cd_off})')
