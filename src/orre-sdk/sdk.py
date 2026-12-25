"""Orre SDK v1. Project inspection never imports project code or sources local.env."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SDK = Path(__file__).resolve().parent
VERSION = (SDK / "VERSION").read_text(encoding="utf-8").strip()
API = 1
RELEASE = r"([1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-beta\.([1-9][0-9]*))?"
SOURCES = {"xd": "GXXE01", "colosseum": "GC6E01", "ultra": "Ultra Sun or Ultra Moon"}
REQUIRED = ("orre", "src/build.sh", "src/play.sh", "src/orre-sdk/campaign.sh", "src/orre-sdk/xd.sh",
            "src/orre-sdk/sdk.py", "src/orre-sdk/sync_tree.py")
PHASES = ("check", "build", "play")
ID = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate field {key}")
        result[key] = value
    return result


def check_release(release):
    match = isinstance(release, str) and re.fullmatch(RELEASE, release)
    require(match and (not match[4] or match[3] == "0"), "Expected X.Y.Z or X.Y.0-beta.N for sdkRelease")
    require(int(match[1]) == API, f"Unsupported SDK release {release}. Use SDK major {API}.")


def project(root):
    data = json.loads((root / "orre.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    fields = {"sdkVersion", "id", "name", "version", "status", "engine", "recipe", "inputs", "outputs"}
    require(isinstance(data, dict) and set(data) - {"sdkRelease"} == fields,
            f"Expected fields: {', '.join(sorted(fields))}")
    require(type(data["sdkVersion"]) is int and data["sdkVersion"] == API, f"Expected sdkVersion {API}")
    # Before the first GitHub release, v1 snapshots had neither a pin nor a VERSION file.
    version_file = root / "src/orre-sdk/VERSION"
    if "sdkRelease" in data or version_file.exists():
        require("sdkRelease" in data, "Set sdkRelease in orre.json to match the bundled SDK.")
        check_release(data["sdkRelease"])
        require(version_file.is_file() and not version_file.is_symlink() and
                version_file.read_text(encoding="utf-8").strip() == data["sdkRelease"],
                f"Expected bundled SDK {data['sdkRelease']}. Restore the pinned SDK or update the project.")
    require(data["engine"] == "xd" and data["recipe"] == "campaign", "Expected the XD campaign recipe")
    require(isinstance(data["id"], str) and re.fullmatch(ID, data["id"]), "Invalid project id")
    require(isinstance(data["name"], str) and data["name"].strip(), "Missing project name")
    require(isinstance(data["version"], str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", data["version"]),
            "Expected a major.minor.patch version")
    require(data["status"] in ("development", "early-access", "stable"), "Unknown release status")
    inputs = data["inputs"]
    require(isinstance(inputs, dict) and set(inputs) == set(PHASES), "Declare inputs for check, build and play")
    for phase in PHASES:
        keys = inputs[phase]
        require(isinstance(keys, list) and all(isinstance(k, str) and k in SOURCES for k in keys)
                and len(set(keys)) == len(keys), f"Invalid {phase} inputs")
    require("xd" in inputs["play"] and "ultra" not in inputs["play"]
            and set(inputs["build"]) >= set(inputs["play"] + inputs["check"]),
            "Build inputs must cover check and play. Play needs XD and cannot require Ultra.")
    require(isinstance(data["outputs"], list), "Expected an outputs list")
    for name in data["outputs"]:
        require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*(/[A-Za-z0-9_][A-Za-z0-9_.-]*)*", name),
                f"Invalid preview output: {name}")
    for name in REQUIRED:
        file = root / name
        require(file.is_file() and not file.is_symlink() and file.stat().st_size, f"Missing {name}")
    return data


def check_input(key):
    value = os.getenv("ORRE_" + key.upper())
    hint = f"Set ORRE_{key.upper()} to your {SOURCES[key]} image."
    require(value and Path(value).is_file(), hint)
    with open(value, "rb") as src:
        header = src.read(512)
        if key != "ultra":
            require(len(header) == 512 and header[:6] == SOURCES[key].encode()
                    and header[28:32] == bytes.fromhex("c2339f3d")
                    and (key != "colosseum" or header[7] == 0), hint)
            return
        require(header[256:260] == b"NCSD", hint)
        src.seek(int.from_bytes(header[288:292], "little") * 512)
        partition = src.read(512)
        require(len(partition) == 512 and partition[256:260] == b"NCCH"
                and partition[336:346] in (b"CTR-P-A2AA", b"CTR-P-A2BA")
                and partition[399] & 4, "Choose a decrypted Ultra Sun or Ultra Moon cartridge image.")


def verify_outputs(root, data):
    exe = data["id"] + "-xd" + (".exe" if os.getenv("ORRE_WINDOWS") else "")
    for name in [exe] + data["outputs"]:
        file = root / "preview" / name
        require(file.is_file() and file.stat().st_size, f"Missing preview/{name}. Run ./orre build.")


def init(directory):
    slug = directory.name
    require(re.fullmatch(ID, slug), "Use a lowercase project id, e.g. my-quest")
    require(SDK not in directory.resolve().parents, "Create the project outside the SDK folder")
    directory.mkdir()
    sdk = directory / "src/orre-sdk"
    sdk.mkdir(parents=True)
    for name in ("VERSION", "sdk.py", "campaign.sh", "sync_tree.py", "xd.sh", "README.md",
                 "template/build.sh", "template/play.sh", "tests/test_sdk.py"):
        (sdk / name).parent.mkdir(exist_ok=True)
        shutil.copy2(SDK / name, sdk / name)
    # Keep the SDK notice with the SDK, separate from the creator's own license.
    notice = SDK / "LICENSE"
    shutil.copy2(notice if notice.exists() else SDK.parent.parent / "LICENSE", sdk / "LICENSE")
    shutil.copy2(SDK.parent.parent / "orre", directory / "orre")
    (directory / ".gitattributes").write_text("/orre text eol=lf\n*.sh text eol=lf\n", encoding="utf-8")
    for script in ("build.sh", "play.sh"):
        shutil.copy2(sdk / "template" / script, directory / "src" / script)
    data = {
        "sdkVersion": API, "sdkRelease": VERSION, "id": slug, "name": slug.replace("-", " ").title(),
        "version": "0.1.0", "status": "development", "engine": "xd", "recipe": "campaign",
        "inputs": {"check": [], "build": ["xd"], "play": ["xd"]}, "outputs": [],
    }
    (directory / "orre.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (directory / ".gitignore").write_text(
        "/preview/\n/.deps/\n/discs/\n/local.env\n__pycache__/\n*.iso\n*.gcm\n*.3ds\n*.sav\n", encoding="utf-8")
    (directory / "discs").mkdir()
    project(directory)
    print(f"Created {directory}. See src/orre-sdk/README.md to start building.")


def package(root, data):
    """Ship only committed source and the SDK. Never walk the player's working files."""
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args])

    require(not git("rev-parse", "--show-prefix").strip(), "Initialize Git at the project root")
    commit = git("rev-parse", "--verify", "HEAD").decode().strip()
    entries = {"orre", "orre.json", "src", "README.md", ".gitignore", "build.sh", "play.sh",
               "build.cmd", "play.cmd", ".gitattributes", "LICENSE"}
    require(not git("status", "--porcelain", "--untracked-files=all", "--", *sorted(entries)),
            "Commit your project source before packaging")
    links = {"build.sh": "src/build.sh", "play.sh": "src/play.sh", "src/README.md": "../README.md"}
    selected = set()
    for entry in git("ls-tree", "-rz", commit).split(b"\0"):
        if not entry:
            continue
        meta, name = entry.decode().split("\t", 1)
        parts = name.split("/")
        if parts[0] not in entries:
            continue
        mode, _, oid = meta.split()
        if mode == "120000":
            require(name in links and git("cat-file", "blob", oid).decode() == links[name],
                    f"Unexpected symlink: {name}")
        else:
            require(mode in ("100644", "100755"), f"Unexpected Git entry: {name}")
        require(not any(p.lower() in (".deps", "discs", "preview", "__pycache__", ".env", "local.env")
                        or p.lower().startswith(".env.") for p in parts)
                and not name.lower().endswith((".iso", ".gcm", ".3ds", ".cci", ".cxi", ".cia", ".rvz",
                                              ".wbfs", ".sav", ".gci", ".key", ".pem", ".env", ".pyc")),
                f"Remove private or generated file: {name}")
        selected.add(name)
    require(set(REQUIRED) | {"orre.json"} <= selected, "Commit the SDK and project files first")
    require("src/orre-sdk/VERSION" in selected, "Commit the SDK version first")
    require("src/orre-sdk/LICENSE" in selected or "LICENSE" in selected, "Commit the SDK license first")
    stem = f'{data["id"]}-{data["version"]}'
    preview = root / "preview"
    preview.mkdir(exist_ok=True)
    target = preview / (stem + ".tar.gz")
    with tempfile.TemporaryDirectory(dir=preview) as tmp:
        archive = Path(tmp) / target.name
        subprocess.run(["git", "-C", str(root), "archive", "--format=tar.gz", "--prefix=" + stem + "/",
                        "--output=" + str(archive), commit, "--", *sorted({s.split("/")[0] for s in selected})],
                       check=True)
        os.replace(archive, target)
    print(target)


def main():
    check_release(VERSION)
    cli = argparse.ArgumentParser(description="Orre SDK · XD campaigns")
    cli.add_argument("--version", action="version", version=f"Orre Launcher SDK {VERSION}")
    cli.add_argument("action", choices=["validate", "init", "package", "check", "build", "play", "verify"])
    cli.add_argument("directory", nargs="?")
    args = cli.parse_args()
    root = SDK.parent.parent
    if args.action == "init":
        require(args.directory, "Usage: ./orre init <new-project-folder>")
        return init(Path(args.directory).absolute())
    if args.directory:
        require(args.action == "validate", "Run the command in your project folder")
        root = Path(args.directory).resolve()
    data = project(root)
    if args.action == "package":
        return package(root, data)
    if args.action in PHASES:
        for key in data["inputs"][args.action]:
            check_input(key)
    if args.action in ("play", "verify"):
        verify_outputs(root, data)
    if args.action == "validate":
        print(f'{data["name"]} {data["version"]} · Orre SDK {data.get("sdkRelease", "v1 snapshot")} · XD campaign')
    else:
        print(data["id"])

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"orre: {error}")
