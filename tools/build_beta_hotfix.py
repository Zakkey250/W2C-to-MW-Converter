"""Recompile selected Python units while retaining the verified beta payloads.

Requires CPython 3.12 and PyInstaller 6.22.3. No conversion or native build is run.
The official PyInstaller readers and CArchive TOC serializer are used. Unchanged
compressed entries, loader options and bootloader resources are retained.
"""
import argparse
import hashlib
import io
import json
import marshal
from pathlib import Path
import struct
import subprocess
import sys
import types
import zlib

from PyInstaller.archive.readers import CArchiveReader
from PyInstaller.archive.writers import CArchiveWriter
import pefile

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def semantics(code):
    # Line positions may move when the new validator is inserted.
    return (code.co_code, code.co_names, code.co_varnames, code.co_freevars, code.co_cellvars,
            code.co_flags, code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount,
            code.co_exceptiontable,
            tuple(semantics(c) if isinstance(c, types.CodeType) else c for c in code.co_consts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-exe", type=Path, required=True)
    parser.add_argument("--base-sha256", required=True)
    parser.add_argument("--base-ref", required=True, help="Git ref corresponding to the base executable")
    parser.add_argument("--module", dest="modules", action="append", default=[], metavar="PATH")
    parser.add_argument("--script", dest="scripts", action="append", default=[], metavar="PATH")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    import PyInstaller
    assert sys.version_info[:2] == (3, 12) and PyInstaller.__version__ == "6.22.3"
    raw = args.base_exe.read_bytes()
    assert digest(raw) == args.base_sha256.lower(), "Base executable differs from beta release manifest"
    original_pe = pefile.PE(data=raw)
    assert original_pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size == 0, "Cannot retain an invalidated signature"
    archive = CArchiveReader(str(args.base_exe))
    pyz_name, = [name for name, entry in archive.toc.items() if entry[-1] == "z"]
    pyz = archive.open_embedded_archive(pyz_name)
    pyz_raw = archive.extract(pyz_name)
    assert pyz_raw[4:8] == __import__("importlib.util", fromlist=["MAGIC_NUMBER"]).MAGIC_NUMBER

    def compile_replacements(paths, read_original):
        replacements = {}
        for relative in paths:
            path = Path(relative)
            original = subprocess.check_output(
                ["git", "show", f"{args.base_ref}:{path.as_posix()}"], cwd=ROOT)
            expected = compile(original, path.name, "exec")
            assert semantics(expected) == semantics(read_original(path.stem)), (
                f"Published source differs from frozen {path.stem}")
            replacements[path.stem] = compile((ROOT / path).read_bytes(), path.name, "exec")
        return replacements

    modules = compile_replacements(args.modules, pyz.extract)
    scripts = compile_replacements(args.scripts, lambda name: marshal.loads(archive.extract(name)))
    assert modules or scripts, "Specify at least one module or script to replace"

    # Keep the compressed payload of every unchanged module byte for byte.
    rebuilt_pyz = io.BytesIO()
    rebuilt_pyz.write(pyz_raw[:17])
    toc = []
    for name, (kind, at, length) in pyz.toc.items():
        payload = pyz_raw[at:at + length]
        if name in modules:
            payload = zlib.compress(marshal.dumps(modules[name]), 6)
        toc.append((name, (kind, rebuilt_pyz.tell(), len(payload))))
        rebuilt_pyz.write(payload)
    toc_offset = rebuilt_pyz.tell()
    rebuilt_pyz.write(marshal.dumps(toc))
    rebuilt_pyz.seek(8)
    rebuilt_pyz.write(struct.pack("!i", toc_offset))
    replacements = {pyz_name: rebuilt_pyz.getvalue(),
                    **{name: marshal.dumps(code) for name, code in scripts.items()}}
    pkg = io.BytesIO()
    pkg_toc = []
    for name, (at, length, unpacked, compressed, kind) in archive.toc.items():
        data = raw[archive._start_offset + at:archive._start_offset + at + length]
        if name in replacements:
            payload = replacements[name]
            unpacked = len(payload)
            data = zlib.compress(payload, 9) if compressed else payload
        pkg_toc.append((pkg.tell(), len(data), unpacked, compressed, kind, name))
        pkg.write(data)
    for option in archive.options:
        pkg_toc.append((pkg.tell(), 0, 0, 0, "o", option))
    pkg_toc_offset = pkg.tell()
    pkg_toc_data = CArchiveWriter._serialize_toc(pkg_toc)
    pkg.write(pkg_toc_data)
    cookie = struct.unpack(archive._COOKIE_FORMAT,
                           raw[archive._end_offset - archive._COOKIE_LENGTH:archive._end_offset])
    pkg.write(struct.pack(archive._COOKIE_FORMAT, cookie[0], pkg.tell() + archive._COOKIE_LENGTH,
                          pkg_toc_offset, len(pkg_toc_data), cookie[4], cookie[5]))
    # Keep original PE/bootloader prefix. Only its checksum changes for the rebuilt overlay.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output = bytearray(raw[:archive._start_offset] + pkg.getvalue())
    pe = pefile.PE(data=output)
    struct.pack_into("<I", output, pe.OPTIONAL_HEADER.get_field_absolute_offset("CheckSum"), pe.generate_checksum())
    args.output.write_bytes(output)
    updated = CArchiveReader(str(args.output))
    updated_pyz = updated.open_embedded_archive(pyz_name)
    assert updated.options == archive.options and updated.toc.keys() == archive.toc.keys()
    assert updated_pyz.toc.keys() == pyz.toc.keys()
    for name, (kind, at, length) in pyz.toc.items():
        if name not in modules:
            next_kind, next_at, next_length = updated_pyz.toc[name]
            assert next_kind == kind
            assert updated.extract(pyz_name)[next_at:next_at + next_length] == pyz_raw[at:at + length], name
    for name in archive.toc:
        if name not in replacements:
            assert updated.extract(name) == archive.extract(name), name
    for name, code in modules.items():
        assert semantics(updated_pyz.extract(name)) == semantics(code)
    for name, code in scripts.items():
        assert semantics(marshal.loads(updated.extract(name))) == semantics(code)
    report = dict(baseExeSha256=digest(raw), hotfixExeSha256=digest(output), bytes=len(output),
                  pyzModules=len(pyz.toc), changedPyzModules=sorted(modules), changedScripts=sorted(scripts),
                  unchangedOtherModulesExact=True,
                  loaderOptionsUnchanged=True, nativeBinariesRebuilt=False)
    args.output.with_suffix(".build.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
