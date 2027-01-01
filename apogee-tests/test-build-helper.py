#!/usr/bin/env python3
"""Offline tests for the modern build helper, without cloning or compiling IntelliJ."""
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("apogee_build", Path(__file__).with_name("build-and-run.py"))
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


class BuildHelperTest(unittest.TestCase):
    def test_check_never_prepares_or_builds(self):
        with patch.object(helper, "verify_checkout", return_value=True), \
             patch.object(helper, "prepare") as prepare, patch.object(helper, "execute") as execute:
            self.assertEqual(helper.main(["check"]), 0)
            prepare.assert_not_called()
            execute.assert_not_called()

    def test_low_capacity_stops_before_download(self):
        with patch.object(helper, "verify_checkout", side_effect=RuntimeError("low disk")), \
             patch.object(helper, "prepare") as prepare, patch.object(helper, "execute") as execute:
            self.assertEqual(helper.main(["run"]), 1)
            prepare.assert_not_called()
            execute.assert_not_called()

    def test_prepare_clones_pinned_tag_and_checks_head(self):
        root = Path("/test-apogee")
        with patch.object(helper, "execute") as execute, \
             patch.object(helper, "android_head", return_value=helper.ANDROID_COMMIT):
            helper.prepare(root, True)
            execute.assert_called_once_with(
                ["git", "clone", "--depth", "1", "--single-branch", "--branch",
                 helper.ANDROID_TAG, helper.ANDROID_URL, "android"], cwd=root)
        with patch.object(helper, "execute") as execute, \
             patch.object(helper, "android_head", return_value="wrong"):
            with self.assertRaises(RuntimeError):
                helper.prepare(root, False)
            execute.assert_not_called()

    def test_build_uses_native_target_and_explicit_resources(self):
        cache = Path("/test cache")
        args = helper.bazel_command(Path("/test-apogee"), cache, "build", 2, 6)
        self.assertEqual(args[-5:], [
            f"--output_user_root={cache}", "--host_jvm_args=-Xmx6g", "build",
            "--jobs=2", "//build:idea_community"])

    def test_failed_build_returns_failure(self):
        with patch.object(helper, "verify_checkout", return_value=False), \
             patch.object(helper, "prepare"), patch.object(Path, "mkdir"), \
             patch.object(helper, "execute", side_effect=subprocess.CalledProcessError(1, "bazel")):
            self.assertEqual(helper.main(["build"]), 1)


if __name__ == "__main__":
    unittest.main()
