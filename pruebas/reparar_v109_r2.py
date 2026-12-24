#!/usr/bin/env python3
"""Repara el recurso ZIP de SistemaTemperatura 1.0.9 sin ejecutar el EXE.
Uso: python reparar_instalador_v109.py ORIGINAL.exe CORREGIDO.exe
Solo acepta el SHA256 publicado de v1.0.9. No modifica el original.
"""
import argparse
import hashlib
import io
import struct
import zipfile
import zlib
from pathlib import Path

ORIGINAL_SHA = "70c47de16774df5e065548de36e214b15e51753761fd3f8ff3ea4d921e0bde3b"
PTH = "python313._pth"
BOOTSTRAP = "Lib/site-packages/pywin32.pth"
RECOMPRESS = "Lib/site-packages/PyQt5/Qt5/bin/opengl32sw.dll"

def compress(data):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(data) + c.flush()

def repair(source: Path, dest: Path):
    if source.resolve() == dest.resolve() or dest.exists():
        raise ValueError("La salida debe ser un archivo nuevo.")
    wheel = Path(__file__).with_name("colorama-0.4.6-py2.py3-none-any.whl").read_bytes()
    if hashlib.sha256(wheel).hexdigest() != "4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6":
        raise ValueError("El paquete de Colorama no coincide con PyPI.")
    with zipfile.ZipFile(io.BytesIO(wheel)) as whl:
        additions = {"Lib/site-packages/"+n:whl.read(n) for n in whl.namelist() if "/tests/" not in n and not n.endswith("/RECORD")}
    original = source.read_bytes()
    if hashlib.sha256(original).hexdigest() != ORIGINAL_SHA:
        raise ValueError("El SHA256 no corresponde al instalador publicado de v1.0.9.")
    with zipfile.ZipFile(io.BytesIO(original)) as z:
        assert z.testzip() is None
        start = z.infolist()[0].header_offset
    end = original.rfind(b"PK\x05\x06") + 22
    size = struct.unpack_from("<I", original, start - 4)[0]
    assert end - start == size
    payload = original[start:end]
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        assert BOOTSTRAP not in z.namelist()
        assert z.read(PTH) == b".\r\nDLLs\r\nLib\r\nLib\\site-packages\r\nimport site\r\n"
        pth = b".\r\nDLLs\r\nLib\r\nLib\\site-packages\r\nLib\\site-packages\\win32\r\nLib\\site-packages\\win32\\lib\r\nimport site\r\n"
        changed = {PTH: pth, RECOMPRESS: z.read(RECOMPRESS)}
        stream = io.BytesIO()
        updated = {}
        # Copy unchanged local ZIP records byte-for-byte. Recompress an existing
        # DLL without changing its contents, to free space inside the resource.
        for item in z.infolist():
            position = item.header_offset
            header = bytearray(payload[position:position+30])
            assert header[:4] == b"PK\x03\x04" and item.flag_bits == 0
            name_len, extra_len = struct.unpack_from("<HH", header, 26)
            data_start = position + 30 + name_len + extra_len
            offset = stream.tell()
            if item.filename in changed:
                uncompressed = changed[item.filename]
                data = compress(uncompressed)
                crc = zlib.crc32(uncompressed) & 0xffffffff
                struct.pack_into("<III", header, 14, crc, len(data), len(uncompressed))
                stream.write(header)
                stream.write(payload[position+30:data_start])
                stream.write(data)
                updated[item.filename] = (offset, crc, len(data), len(uncompressed))
            else:
                stream.write(payload[position:data_start+item.compress_size])
                updated[item.filename] = (offset, item.CRC, item.compress_size, item.file_size)
        central_start = stream.tell()
        position = z.start_dir
        for item in z.infolist():
            header = bytearray(payload[position:position+46])
            assert header[:4] == b"PK\x01\x02"
            nl, el, cl = struct.unpack_from("<HHH", header, 28)
            offset, crc, compressed, unpacked = updated[item.filename]
            struct.pack_into("<III", header, 16, crc, compressed, unpacked)
            struct.pack_into("<I", header, 42, offset)
            stream.write(header)
            stream.write(payload[position+46:position+46+nl+el+cl])
            position += 46+nl+el+cl
        central_size = stream.tell() - central_start
        count = len(z.infolist())
        stream.write(struct.pack("<4s4H2IH", b"PK\x05\x06", 0, 0, count, count, central_size, central_start, 0))
    # Standard PyWin32 bootstrap registers its DLL directory before imports.
    with zipfile.ZipFile(stream, "a", compression=zipfile.ZIP_DEFLATED) as z:
        info = zipfile.ZipInfo(BOOTSTRAP, (2026, 12, 24, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, b"win32\r\nwin32/lib\r\nimport pywin32_bootstrap\r\n")
        for name,content in additions.items():
            info = zipfile.ZipInfo(name, (2026,12,24,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info,content)
    # The managed assembly embeds the ZIP at a fixed position and length.
    # A legal ZIP comment restores its exact original length.
    padding = size - len(stream.getvalue())
    if not 0 <= padding <= 65535:
        raise ValueError(f"No se puede mantener el tamaño del recurso: {padding}")
    with zipfile.ZipFile(stream, "a") as z:
        z.comment = b" " * padding
    repaired = stream.getvalue()
    assert len(repaired) == size
    with zipfile.ZipFile(io.BytesIO(payload)) as old, zipfile.ZipFile(io.BytesIO(repaired)) as new:
        assert new.testzip() is None
        assert set(new.namelist()) == set(old.namelist()) | {BOOTSTRAP} | set(additions)
        for name,data in additions.items():
            assert new.read(name) == data
        for i in old.infolist():
            if i.filename != PTH:
                assert new.read(i.filename) == old.read(i.filename), i.filename
        assert new.read(PTH) == pth
        assert new.read(BOOTSTRAP) == b"win32\r\nwin32/lib\r\nimport pywin32_bootstrap\r\n"
    result = original[:start] + repaired + original[end:]
    assert len(result) == len(original)
    with dest.open("xb") as f:
        f.write(result)
    print("Instalador corregido (verificación estática):", dest)
    print("SHA256:", hashlib.sha256(result).hexdigest())
    print("Pendiente: probar instalación en Windows x64 limpio.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("corregido", type=Path)
    args = parser.parse_args()
    repair(args.original, args.corregido)
