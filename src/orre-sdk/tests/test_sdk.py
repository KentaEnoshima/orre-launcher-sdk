import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sdk


class Campaign(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="An author's project ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "test-quest"
        sdk.init(self.root)
        self.file = self.root / "orre.json"
        self.data = sdk.project(self.root)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=self.root, check=True)

    def test_starter(self):
        (self.root / "local.env").write_text("touch sourced")
        subprocess.run(["bash", "orre", "validate"], cwd=self.root, check=True)
        self.assertFalse((self.root / "sourced").exists())
        self.assertEqual(self.data["id"], "test-quest")
        with self.assertRaises(FileExistsError):
            sdk.init(self.root)
        with self.assertRaises(ValueError):
            sdk.init(self.root.parent / "Bad Project")

    def test_sdk_notice_stays_separate_from_campaign_license(self):
        notice = self.root / "src/orre-sdk/LICENSE"
        self.assertIn("MIT License", notice.read_text())
        self.assertFalse((self.root / "LICENSE").exists())
        (self.root / "LICENSE").write_text("Campaign license")
        child = self.root.parent / "another-game"
        subprocess.run(["bash", "orre", "init", str(child)], cwd=self.root, check=True)
        self.assertFalse((child / "LICENSE").exists())
        self.assertEqual((child / "src/orre-sdk/LICENSE").read_bytes(), notice.read_bytes())
        self.assertEqual(sdk.project(child)["id"], "another-game")

    def test_starter_has_stable_script_line_endings(self):
        attributes = (self.root / ".gitattributes").read_text()
        self.assertIn("/orre text eol=lf", attributes)
        self.assertIn("*.sh text eol=lf", attributes)
        for name in ("build.sh", "play.sh"):
            script = self.root / "src" / name
            self.assertEqual(script.read_bytes(), (sdk.SDK / "template" / name).read_bytes())

    def test_version_pin(self):
        self.assertEqual(self.data["sdkRelease"], sdk.VERSION)
        for version in ("1.0.0", "1.5.0-beta.2", "1.5.1"):
            sdk.check_release(version)
        for invalid in (None, 1, "latest", "1.0", "1.02.3", "1.0.0-beta.0", "1.2.3-beta.1", "2.0.0"):
            with self.subTest(version=invalid), self.assertRaises(ValueError):
                sdk.check_release(invalid)
        version_file = self.root / "src/orre-sdk/VERSION"
        version_file.write_text("1.99.0")
        with self.assertRaisesRegex(ValueError, "Expected bundled SDK"):
            sdk.project(self.root)
        self.data.pop("sdkRelease")
        self.file.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Set sdkRelease"):
            sdk.project(self.root)
        version_file.unlink()
        self.assertEqual(sdk.project(self.root)["sdkVersion"], 1)

    def test_bad_manifest(self):
        for key, value in [("sdkVersion", True), ("sdkVersion", 2), ("id", "../test"),
                           ("outputs", ["../saved"]), ("outputs", ["C:\\secret"]), ("engine", "other"),
                           ("inputs", {**self.data["inputs"], "play": ["xd", "ultra"]}),
                           ("inputs", {**self.data["inputs"], "build": []}), ("command", "run")]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.file.write_text(json.dumps({**self.data, key: value}))
                sdk.project(self.root)
        self.file.write_text('{"id":"one","id":"two"}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            sdk.project(self.root)

    def test_input_and_outputs(self):
        image = self.root / "discs/GXXE01.iso"
        header = bytearray(512)
        header[:6] = b"GXXE01"
        header[28:32] = bytes.fromhex("c2339f3d")
        image.write_bytes(header)
        with patch.dict(os.environ, {"ORRE_XD": str(image), "ORRE_COLOSSEUM": str(image), "ORRE_WINDOWS": ""}):
            sdk.check_input("xd")
            with self.assertRaisesRegex(ValueError, "GC6E01"):
                sdk.check_input("colosseum")
            preview = self.root / "preview"
            preview.mkdir()
            (preview / "test-quest-xd").write_bytes(b"exe")
            self.data["outputs"] = ["art.bin"]
            (preview / "art.bin").touch()
            with self.assertRaisesRegex(ValueError, "art.bin"):
                sdk.verify_outputs(self.root, self.data)
            (preview / "art.bin").write_bytes(b"art")
            sdk.verify_outputs(self.root, self.data)

    def test_cartridge(self):
        image = self.root / "discs/ultra.3ds"
        header = bytearray(1024)
        header[256:260] = b"NCSD"
        header[288] = 1
        header[768:772] = b"NCCH"
        header[848:858] = b"CTR-P-A2BA"
        with patch.dict(os.environ, {"ORRE_ULTRA": str(image)}):
            image.write_bytes(header)
            with self.assertRaisesRegex(ValueError, "decrypted"):
                sdk.check_input("ultra")
            header[911] = 4
            image.write_bytes(header)
            sdk.check_input("ultra")

    def test_package_only_committed_source(self):
        self.git("init", "-q")
        for name in ["local.env", "discs/data", ".deps/cache", "preview/save", "personal.txt"]:
            file = self.root / name
            file.parent.mkdir(exist_ok=True)
            file.write_bytes(b"private")
        (self.root / "LICENSE").write_text("Campaign license")
        self.git("add", ".")
        self.git("commit", "-qm", "starter")
        sdk.package(self.root, self.data)
        with tarfile.open(self.root / "preview/test-quest-0.1.0.tar.gz") as archive:
            names = archive.getnames()
            self.assertIn("test-quest-0.1.0/orre", names)
            self.assertIn("test-quest-0.1.0/.gitattributes", names)
            self.assertEqual(archive.extractfile("test-quest-0.1.0/LICENSE").read(), b"Campaign license")
            self.assertIn(b"MIT License", archive.extractfile("test-quest-0.1.0/src/orre-sdk/LICENSE").read())
            self.assertFalse(any(name.endswith(("local.env", "/data", "/cache", "/save", ".txt")) for name in names))
        (self.root / "src/leak.3ds").touch()
        self.git("add", "-f", "src/leak.3ds")
        with self.assertRaisesRegex(ValueError, "Commit"):
            sdk.package(self.root, self.data)
        self.git("commit", "-qm", "bad file")
        with self.assertRaisesRegex(ValueError, "leak"):
            sdk.package(self.root, self.data)
