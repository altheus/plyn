"""Cross-build DTS Enabler's webOS 6 parser with its 1.14.4 compatibility headers."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tarfile

root = Path("vendor/fel")
source = root / "source"
source.mkdir(parents=True, exist_ok=True)
for record in Path("ci/fel-sources.txt").read_text().splitlines():
    digest, url = record.split()
    dest = root / url.split("/")[-1]
    if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
        subprocess.run(["curl", "-fsSL", "--retry", "3", url, "-o", dest], check=True)
    if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"checksum mismatch for {dest}")
    if dest.suffix != ".deb":
        (source / dest.name).write_bytes(dest.read_bytes())
    else:
        data = subprocess.check_output(["ar", "p", dest, "data.tar.xz"])
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:xz") as archive:
            for member in archive:
                if member.isfile() and (member.name.endswith(".h") or ".so." in member.name):
                    path = root / member.name
                    path.resolve().relative_to(root.resolve())
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(archive.extractfile(member).read())

lib = root / "usr/lib/arm-linux-gnueabi"
inc = root / "usr/include"
# C1/G1 (o20n) only. Do not read system-wide DTS Enabler configuration.
compat = (source / "compat-fel-114.h").read_text()
start = compat.index("static inline int\nwebos6_spare_buffers")
end = compat.index("\n", compat.index("#define SPARE_BUFFERS", start))
(source / "compat-fel-114.h").write_text(compat[:start] + "#define SPARE_BUFFERS 4" + compat[end:])
rpu = source / "dovi-rpu-normalize.h"
rpu.write_text(rpu.read_text().replace('"/run/dts25/home/dts25/dv-l5-full"', '""'))
# Only the explicitly armed Feed seam may select the factory, never decodebin.
plugin = source / "gstdovifel.c"
plugin.write_text(plugin.read_text().replace("GST_RANK_SECONDARY + 12", "GST_RANK_NONE"))
sysroot = Path(os.environ["WEBOS_SDK"]) / "arm-webos-linux-gnueabi/sysroot"
subprocess.run([
    "ci/arm-cc.py", f"--sysroot={sysroot}", "-shared", "-fPIC", "-O2", "-std=gnu11", "-fvisibility=hidden",
    "-include", source / "compat-fel-114.h", "-D_GNU_SOURCE=", '-DDOVIFEL_LOG="/dev/null"',
    '-DVERSION="1.14.4-webosdts"', '-DPACKAGE="dts_restore_plus"',
    '-DGST_PACKAGE_NAME="WebOS DTS restore"',
    '-DGST_PACKAGE_ORIGIN="https://github.com/josippapez/dts_restore_plus"',
    "-I", inc / "gstreamer-1.0", "-I", inc / "glib-2.0", "-I", lib / "glib-2.0/include",
    source / "gstdovifel.c", source / "felshvc.c", "-Wl,--no-undefined", "-Wl,--as-needed",
    *[next(lib.glob("lib" + name + ".so.0.*")) for name in ("gstreamer-1.0", "gobject-2.0", "glib-2.0")],
    "-ldl", "-o", "pkg/libgstdovifel.so",
], check=True)
