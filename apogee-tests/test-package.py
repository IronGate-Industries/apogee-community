#!/usr/bin/env python3
"""Offline native-distribution packaging tests using tiny synthetic artifacts."""
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location("apogee_package", Path(__file__).with_name("package.py"))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def distribution(target="windows", arch="amd64"):
    exe = "bin/idea64.exe" if target == "windows" else "bin/idea"
    java = "jbr/bin/java.exe" if target == "windows" else "jbr/bin/java"
    vm = exe + ".vmoptions"
    data = {"name": "Apogee Community", "version": "2026.1", "productCode": "IC",
            "launch": [{"os": target.title(), "arch": arch, "launcherPath": exe,
                        "javaExecutablePath": java, "vmOptionsFilePath": vm,
                        "bootClassPathJarNames": ["platform-loader.jar"]}]}
    return {"product-info.json": json.dumps(data).encode(), exe: b"MZcompiled fixture",
            java: b"MZruntime fixture", vm: b"-Xmx2g", "lib/platform-loader.jar": b"PK",
            "LICENSE.txt": b"license", "NOTICE.txt": b"notice"}


class PackageTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="apogee-package-test-"))

    def zip(self, data):
        archive = self.root / "apogee-test.win.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for n, contents in data.items():
                z.writestr(n, contents)
        return archive

    def test_complete_zip(self):
        archive = self.zip(distribution())
        self.assertEqual(p.validate_archive(archive, "windows", "x64"), "bin/idea64.exe")

    def test_no_jbr(self):
        data = distribution()
        del data["jbr/bin/java.exe"]
        with self.assertRaises(RuntimeError):
            p.validate_archive(self.zip(data), "windows", "x64")

    def test_reject_source_checkout(self):
        data = distribution()
        data[".git/config"] = b"unexpected"
        with self.assertRaises(RuntimeError):
            p.validate_archive(self.zip(data), "windows", "x64")

    def test_bad_binary(self):
        data = distribution()
        data["bin/idea64.exe"] = b"source file"
        with self.assertRaises(RuntimeError):
            p.validate_archive(self.zip(data), "windows", "x64")

    def test_linux_archive_with_top_level_folder(self):
        out = self.root / "apogee.tar.gz"
        with tarfile.open(out, "w:gz") as tar:
            for n, content in distribution("linux").items():
                info = tarfile.TarInfo("apogee/" + n)
                info.size = len(content)
                tar.addfile(info, io.BytesIO(content))
        self.assertEqual(p.validate_archive(out, "linux", "x64"), "bin/idea")

    def test_wrong_architecture(self):
        with self.assertRaises(RuntimeError):
            p.validate_archive(self.zip(distribution(arch="aarch64")), "windows", "x64")

    def test_native_bazel_invocation(self):
        cmd = p.packaging_command(self.root / "cache", self.root / "stage", "windows", "x64", 2, 4)
        self.assertIn("//build:i_build_target", cmd)
        for expected in ("--jvm_flag=-Dapogee.build.portable=true", "--jvm_flag=-Dintellij.build.target.os=windows",
                         "--jvm_flag=-Dintellij.build.target.arch=x64"):
            self.assertIn(expected, cmd)

    def test_full_mocked_pipeline(self):
        with patch.object(p.build, "verify_checkout", return_value=False), \
             patch.object(p.build, "free_gib", return_value=200), \
             patch.object(p.build, "prepare") as prepare:
            def fake_build(cmd):
                prop = next(x for x in cmd if "intellij.build.output.root=" in x)
                work = Path(prop.split("=", 2)[-1])
                out = work / "artifacts"
                out.mkdir()
                with zipfile.ZipFile(out / "apogee-123.win.zip", "w") as z:
                    for n, data in distribution().items():
                        z.writestr(n, data)
            with patch.object(p.build, "execute", side_effect=fake_build):
                result = p.main(["--target", "windows", "--arch", "x64",
                                 "--output-root", str(self.root / "cache"),
                                 "--work-root", str(self.root / "work"),
                                 "--destination", str(self.root / "dist")])
                self.assertEqual(result, 0)
                prepare.assert_called_once()
                self.assertTrue((self.root / "dist" / "Apogee-Community-2026.1-windows-x64.zip").is_file())

    def test_refuse_overwrite(self):
        dest = self.root / "final.zip"
        dest.write_bytes(b"existing")
        with self.assertRaises(RuntimeError):
            p.deliver(self.zip(distribution()), dest)
        self.assertEqual(dest.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
