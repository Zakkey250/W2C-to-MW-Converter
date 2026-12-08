"""Focused entry-validation regression checks; does not convert or install a world."""
import ast
import hashlib
import json
import struct
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def functions(path, names, scope):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert len(body) == len(names)
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), scope)


def run(stock=None):
    rules = json.loads((ROOT / "public-converter/rules.json").read_bytes())
    scope = dict(struct=struct, hashlib=hashlib, RULES=rules, STREAM="TRACKS/STREAML2RA.BUN")
    functions(ROOT / "public-converter/preflight.py", {"file_at", "file_digest"}, scope)
    functions(ROOT / "public-converter/build_world.py", {"validate_mw_reference", "mw_inputs"}, scope)
    validate, inputs = scope["validate_mw_reference"], scope["mw_inputs"]
    required = {"TRACKS/L2RA.BUN": {0x34110, 0x3B800, 0x8003B900},
                "TRACKS/STREAML2RA.BUN": {0x80134000, 0x80034100},
                "GLOBAL/InGameA.bun": {0xB3300000}}
    results = {}
    with tempfile.TemporaryDirectory(prefix="w2c-hotfix-entry-") as tmp:
        root = Path(tmp).resolve()
        for name, tags in required.items():
            path = root / name
            path.parent.mkdir(exist_ok=True)
            # Valid unknown hashes, including unrelated chunks and changed payloads.
            path.write_bytes(b"".join(struct.pack("<II", tag, 4) + b"DATA" for tag in sorted(tags))
                             + struct.pack("<II", 0x12345678, 3) + b"EXT")
        # Use the fixture's stream identity for the positive unit checks; the real
        # stock test below restores the released rules and uses the actual file.
        stock_stream_hash = rules["mwInputs"]["TRACKS/STREAML2RA.BUN"]
        stream_fixture = root / "TRACKS/STREAML2RA.BUN"
        rules["mwInputs"]["TRACKS/STREAML2RA.BUN"] = hashlib.sha256(stream_fixture.read_bytes()).hexdigest()
        assert len(inputs(root, root)) == 5
        results["validUnknownNonStreamHashesAccepted"] = True
        data = stream_fixture.read_bytes()
        stream_fixture.write_bytes(data.replace(b"DATA", b"EDIT"))
        try:
            inputs(root, root)
        except ValueError as error:
            assert "Unsupported MW stream identity" in str(error)
            results["structurallyValidDifferentStreamRejected"] = True
        else:
            raise AssertionError("unsupported stream accepted")
        stream_fixture.write_bytes(data)
        probe = root / "probe.bin"
        for name, data in {
            "empty": b"", "shortHeader": b"1234567",
            "oversizedPayload": struct.pack("<II", 0x34110, 0xFFFFFFFF),
            "missingResource": struct.pack("<II", 0x12345678, 1) + b"X",
            "emptyRequiredChunk": struct.pack("<II", 0x34110, 0),
            "trailingPartialHeader": struct.pack("<II", 0x34110, 1) + b"XY",
        }.items():
            probe.write_bytes(data)
            try:
                validate(probe, {0x34110})
            except ValueError:
                results[name + "Rejected"] = True
            else:
                raise AssertionError(name)
        for name in required:
            backup = root / "W2CMWPublic/originals" / name
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes((root/name).read_bytes())
        selected = inputs(root)
        assert all("originals" in path.parts for path in selected.values())
        results["retainedOriginalsPreferred"] = True
        (root / "TRACKS/L2RA.BUN").write_bytes(b"broken")
        assert len(inputs(root)) == 3
        try:
            inputs(root, root)
        except ValueError as error:
            assert "TRACKS/L2RA.BUN" in str(error)
            results["explicitBrokenReferenceRejectedWithoutFallback"] = True
        else:
            raise AssertionError("explicit reference unexpectedly fell back")
        (root / "W2CMWPublic/originals/TRACKS/L2RA.BUN").unlink()
        try:
            inputs(root)
        except ValueError:
            results["missingAndBrokenCandidatesRejected"] = True
        else:
            raise AssertionError("all bad candidates accepted")
    rules["mwInputs"]["TRACKS/STREAML2RA.BUN"] = stock_stream_hash
    if stock:
        result = inputs(Path(stock).resolve(), Path(stock).resolve())
        results["stockAccepted"] = {key: str(value) for key, value in result.items()}
    return results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.stock)
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    print(text)
