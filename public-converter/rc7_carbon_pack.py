"""Build and consume the converted Carbon component without Carbon originals at install time."""

import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZipFile

PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT / part) for part in ("compiler/source-runtime", "tools")]

from native_vault_recipe import build_recipe, replay_recipe
from palmont_districts import compile_districts
from public_world_effects import (
    compact_emitter_list, compile_emitters, converted_emitter_groups, row_index,
)
from rc7_carbon_sequence_pack import load_pack, make_pack
from rc7_carbon_textures import FALLBACKS, pack_textures, stage_textures


NAMESPACE = "w2v2_"
TABLE_FIELDS = ("class", "name", "hash", "parent")
COMPONENT_FILES = ("physics.json", "vault-merge.json", "ambient.json", "palmont-districts")
VAULT_TOOLS = (
    ("Attribulator-2.0.zip", "https://github.com/NFSTools/Attribulator/releases/download/v2.0.0/release_windows.zip",
     3129812, "3d4d15677c6625eb37ebcebe0d07bd1322d53f632b0ce7d05f1461e183218c95"),
    ("OGVI-1.4.zip", "https://nfsmods.xyz/uploads/mods/5290/b141b9-OGVI_1.4.zip",
     1473528, "8731fb2b85156c56c54210738d883ccced4b8f5262da2a7fb7e021a7e506f975"),
)
LOCAL_TOOLS = "LocalTools"


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, separators=(",", ":")), encoding="utf-8")


def indexed_rows(doc):
    return [row for row in doc["rows"] if row["class"] == "smackable"]


def compiled_physics(pursuit):
    source_doc = read(pursuit / "recipe/source-effective-adapted.json")
    source = {row["name"]: row for row in indexed_rows(source_doc)}
    requested = set()
    with (pursuit / "join/prop-source-join.jsonl").open(encoding="utf-8") as stream:
        required_hashes = {row["parameter"].lower() for row in map(json.loads, stream) if row["active"]}
    for name, row in source.items():
        if row["hash"].lower() not in required_hashes:
            continue
        while name and name not in requested:
            requested.add(name)
            name = source[name]["parent"]
    projected = lambda rows: [{key: row[key] for key in TABLE_FIELDS} for row in rows]
    return {
        "source": projected([source[name] for name in sorted(requested)]),
        "native": projected([row for row in indexed_rows(read(pursuit / "mw-vault.json"))
                             if row["name"] in requested]),
        "compiled": projected([row for row in indexed_rows(read(pursuit / "mw-merged.json"))
                               if row["name"].startswith(NAMESPACE)
                               and row["name"][len(NAMESPACE):] in requested]),
    }


def compiled_ambient(pursuit, source, directory):
    original = read(pursuit / "carbon-vault.json")["rows"]
    for row in original:
        if row["class"] == "emittergroup" and "Emitters" in row["fields"]:
            row["fields"]["Emitters"] = compact_emitter_list(row["fields"]["Emitters"])
    groups = {int(r["hash"],16): r["name"] for r in original if r["class"] == "emittergroup"}
    selected = {r["source"] for r in read(pursuit / "ambient/attribute-adapter-plan.json")
                if r["cls"] == "emittergroup"}
    prepared = None, row_index(original), groups, selected, NAMESPACE, []
    definitions = converted_emitter_groups(prepared, read(pursuit / "mw-merged.json")["rows"])
    compile_emitters(source, directory, packed_groups=definitions)
    if ((directory / "emitters.bin").read_bytes() != (pursuit / "ambient/emitters.bin").read_bytes()):
        raise ValueError("Converted ambient definitions cannot recreate the exact local placements")
    closure = read(pursuit / "ambient/texture-closure.json")
    return {"groups": definitions, "textures": closure}


def publish_component(work, destination, w2c_master):
    from build_world import Container

    source = work / "source"
    pursuit = work / "pursuit"
    summary = read(pursuit / "summary.json")
    if summary["sourceAttributesRecovered"]:
        raise ValueError("This Carbon extraction used W2C attribute definitions")
    if destination.exists():
        raise ValueError("Choose a new Carbon pack directory")
    with TemporaryDirectory(dir=destination.parent, prefix=".rc7-carbon-") as temporary:
        staging = Path(temporary) / "Carbon"
        staging.mkdir()
        write(staging / "physics.json", compiled_physics(pursuit))
        before = (pursuit / "original-mw/attributes.bin").read_bytes()
        merged = (pursuit / "merged/main/attributes.bin").read_bytes()
        recipe = build_recipe(before, merged)
        if replay_recipe(before, recipe) != merged:
            raise ValueError("Carbon vault recipe round trip differs")
        write(staging / "vault-merge.json", {"base": read(pursuit / "vault-base.json"), "recipe": recipe})
        write_vault_script(pursuit, staging)
        write(staging / "ambient.json", compiled_ambient(pursuit, source, Path(temporary) / "ambient-test"))
        (staging / "palmont-districts").write_bytes(compile_districts(pursuit / "carbon-vault.json"))
        make_pack(pursuit, staging / "pursuit", w2c_master)
        with closing(Container(source, "textures", "textures-verified")) as bank:
            pack_textures(bank, staging / "terrain-textures", FALLBACKS)
        with closing(Container(pursuit / "carbon-sprites", "textures")) as bank:
            pack_textures(bank, staging / "ambient-textures", bank.entries.keys())
        files = {p.relative_to(staging).as_posix(): {"sha256": fingerprint(p.read_bytes()), "bytes": p.stat().st_size}
                 for p in sorted(staging.rglob("*")) if p.is_file()}
        write(staging / "component.json", {"schema": 1, "owner": "Carbon", "files": files})
        staging.rename(destination)
    return {"files": len(files), "bytes": sum(row["bytes"] for row in files.values())}


def write_vault_script(pursuit, component):
    recipe = pursuit / "recipe"
    plan = read(recipe / "attribute-adapter-plan.json")
    expected = {(row["cls"], row["target"]) for row in plan}
    rows = [row for row in read(pursuit / "mw-merged.json")["rows"]
            if (row["class"], row["name"]) in expected]
    if not expected or len(rows) != len(plan) or len(rows) != len(expected):
        raise ValueError("Incomplete converted Carbon attribute inventory.")
    shutil.copyfile(recipe / "attributes.nfsms", component / "vault-script.nfsms")
    write(component / "vault-audit.json", rows)


def download_vault_tools(directory):
    from pursuit import validate_vault_tool

    archives = directory / LOCAL_TOOLS
    archives.mkdir(parents=True)
    for name, url, length, expected in VAULT_TOOLS:
        request = Request(url, headers={"User-Agent": "W2CtoMW/0.1.1"})
        with urlopen(request, timeout=30) as response:
            data = response.read(length + 1)
        if len(data) != length or fingerprint(data) != expected:
            raise ValueError(f"Downloaded vault tool differs from the verified release: {name}")
        archive = archives / name
        archive.write_bytes(data)
        with ZipFile(archive) as package:
            package.extractall(directory)
    tool = directory / "release_windows"
    validate_vault_tool(tool)
    return tool


def prepare_packed_vault(work, mw, component, get_vault_tool=None):
    from pursuit import BIN, VAULT_NAMES, copy_vault, run, validate_vault_tool
    from pursuit_exports import export_manifest, verify_receiving_bank

    stage = work / "original-mw"
    baseline = copy_vault(mw, stage, VAULT_NAMES)
    original = (stage / "attributes.bin").read_bytes()
    recipe = read(component / "vault-merge.json")["recipe"]
    merged = work / "merged/main"
    if baseline["attributes.bin"] == recipe["originalSha256"]:
        merged.mkdir(parents=True)
        (merged / "attributes.bin").write_bytes(replay_recipe(original, recipe))
    else:
        script = component / "vault-script.nfsms"
        expected_path = component / "vault-audit.json"
        if not script.is_file() or not expected_path.is_file():
            raise ValueError("Update the bundled Carbon resource pack to use this MW attribute bank.")
        if get_vault_tool is None:
            raise ValueError("This MW attribute bank requires permission to download OGVI and Attribulator.")
        tool = get_vault_tool()
        validate_vault_tool(tool)
        helper = BIN / "PublicVault.exe"
        expected_rows = read(expected_path)
        labels = work / "vault-labels.json"
        write(labels, [{"target": row["name"]} for row in expected_rows])

        def audit(path, name):
            report = work / name
            run([helper, tool, "audit", "MOST_WANTED", path, report, labels], work)
            return {(row["class"], row["hash"]): row for row in read(report)["rows"]}

        prior = audit(stage, "vault-before.json")
        expected = {(row["class"], row["hash"]): row for row in expected_rows}
        if expected.keys() & prior.keys():
            raise ValueError("The MW attribute bank already contains conflicting Carbon attributes.")
        run([helper, tool, "merge", stage, merged.parent, script, "MOST_WANTED"], work)
        for name in VAULT_NAMES[1:]:
            shutil.copyfile(stage / name, merged / name)
        if audit(merged, "vault-after.json") != prior | expected:
            raise ValueError("The reconstructed Carbon attributes differ from the verified records.")
    for name in VAULT_NAMES[1:]:
        destination = merged / name
        if not destination.exists():
            shutil.copyfile(stage / name, destination)
    combined = (merged / "attributes.bin").read_bytes()
    additions = set(map(tuple, export_manifest(original, combined)["collections"]))
    verify_receiving_bank(original, combined, additions, set())
    return baseline


def checked_component(root):
    root = root.resolve(strict=True)
    manifest = read(root / "component.json")
    if manifest["schema"] != 1 or manifest["owner"] != "Carbon":
        raise ValueError("Invalid RC7 Carbon component revision")
    files = manifest["files"]
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if set(files) | {"component.json"} != actual or not set(COMPONENT_FILES) <= files.keys() or len(files) > 80:
        raise ValueError("Unexpected RC7 Carbon component inventory")
    for name, item in files.items():
        path = root / name
        if (path.resolve(strict=True) != path or path.is_symlink() or path.is_junction()
                or not 0 < path.stat().st_size == item["bytes"] <= 32*1024**2
                or fingerprint(path.read_bytes()) != item["sha256"]):
            raise ValueError(f"RC7 Carbon component fingerprint differs: {name}")
    return root


def build_packed_pursuit(work, source, master, stream, model_index, mw, references, component, progress, *,
                         get_vault_tool=None):
    from native_textures import main as compile_native_textures
    from pursuit import import_native_mw, native_references, join_carbon_pursuit_placements
    from carbon_sequences import compile_carbon_prop_payload

    work.mkdir()
    baseline = prepare_packed_vault(work, mw, component, get_vault_tool)

    paths = native_references(mw, references)
    native = work / "mw-native"
    native_master = work / "mw-master"
    progress("MWの小物実体を照合しCarbonの変換済み物理属性に接続", 52)
    import_native_mw(paths, native, work)
    import_native_mw({role: paths[role] for role in ("mw-master-pristine", "mw-globalb-pristine")},
                     native_master, work)
    physics = read(component / "physics.json")
    placements, _ = join_carbon_pursuit_placements(source, native, master, work / "join")
    geometry = compile_carbon_prop_payload(source, native, native_master, physics["source"], physics["native"],
                                           physics["compiled"], placements, model_index, stream,
                                           paths["mw-globalb-pristine"], paths["mw-stream-pristine"], work)
    for name, data in load_pack(component / "pursuit", master).items():
        (work / name).write_bytes(data)

    ambient = work / "ambient"
    ambient_config = read(component / "ambient.json")
    rows = {int(key): tuple(values) for key, values in ambient_config["groups"].items()}
    compile_emitters(source, ambient, packed_groups=rows)
    write(ambient / "texture-closure.json", ambient_config["textures"])
    supplement = work / "carbon-sprites"
    supplement.mkdir()
    stage_textures(component / "ambient-textures", supplement, fallbacks=False)
    compile_native_textures(source, native, ambient, paths["mw-globalb-pristine"], ambient, 0,
                            "W2CMW_V2_AMBIENT", supplement=supplement)
    shutil.copyfile(component / "palmont-districts", work / "palmont-districts")
    write(work / "vault-base.json", baseline)
    parsed_routes = read(work / "sequence-routes")
    with (work / "props/records.jsonl").open(encoding="utf-8") as stream:
        restored = {(row["section"], row["instance"]) for row in map(json.loads, stream)}
    if len(restored) != geometry["props"]["convertedPlacements"]:
        raise ValueError("Duplicate restored native pursuit placement")
    write(work / "summary.json", {"placements": len(restored), "sequences": len(parsed_routes["engines"]),
                                  "cameras": len(parsed_routes["cameraScenes"]),
                                  "missingPlacements": geometry["props"]["unresolvedPlacements"],
                                  "sourceAttributesRecovered": [], "convertedPack": True})
    return restored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("w2c_master", type=Path)
    options = parser.parse_args()
    print(json.dumps(publish_component(options.work, options.destination, options.w2c_master)))


if __name__ == "__main__":
    main()
