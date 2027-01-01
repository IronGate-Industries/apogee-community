#!/usr/bin/env python3
"""Prepare, build, or run the pinned Apogee 2026.3.2 checkout using upstream Bazel."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ANDROID_URL = "https://github.com/JetBrains/android.git"
ANDROID_TAG = "idea/2026.3.2"
ANDROID_COMMIT = "a9cff76738a2225870d489e998a86bdd28a0ed95"
BAZEL_VERSION = "JetBrains/9.1.0-jb_20260505_126"
TARGET = "//build:idea_community"
GIB = 1024 ** 3
# Conservative planning thresholds, not promises of exact upstream requirements.
CACHE_GIB = 45
ANDROID_GIB = 10


def existing_parent(path):
    while not path.exists():
        parent = path.parent
        if parent == path:
            raise RuntimeError(f"No existing parent for {path}")
        path = parent
    return path


def free_gib(path):
    return shutil.disk_usage(existing_parent(path)).free / GIB


def default_output():
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Apogee" / "Bazel"
    return Path.home() / ".cache" / "Apogee" / "Bazel"


def execute(cmd, cwd=ROOT):
    print("+", subprocess.list2cmdline([str(arg) for arg in cmd]), flush=True)
    subprocess.run([str(arg) for arg in cmd], cwd=cwd, check=True)


def android_head(path):
    result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--verify", "HEAD"],
        capture_output=True, text=True, check=True,
    )
    return result.stdout.strip()


def verify_checkout(root, cache):
    version_file = root / ".bazelversion"
    if not version_file.is_file() or version_file.read_text().strip() != BAZEL_VERSION:
        raise RuntimeError("This is not the pinned 2026.3.2 checkout. Clone a fresh Apogee repository.")
    if shutil.which("git") is None:
        raise RuntimeError("Git is required. Install it through an authorized method.")
    if not (root / "bazel.cmd").is_file():
        raise RuntimeError("The upstream Bazel wrapper is missing.")
    android = root / "android"
    missing = not android.exists()
    if not missing:
        if not (android / ".git").exists():
            raise RuntimeError("The existing android directory is not a Git checkout. It will not be changed.")
        if android_head(android) != ANDROID_COMMIT:
            raise RuntimeError(
                f"Android must be checked out at {ANDROID_COMMIT}. "
                "The existing checkout will not be modified automatically."
            )
    source_free = free_gib(root)
    cache_free = free_gib(cache)
    same_device = existing_parent(root).stat().st_dev == existing_parent(cache).stat().st_dev
    print(f"Source volume: {source_free:.1f} GiB free")
    print(f"Bazel output volume: {cache_free:.1f} GiB free")
    print(f"Android checkout: {'missing' if missing else ANDROID_COMMIT}")
    needed_cache = CACHE_GIB + (ANDROID_GIB if same_device and missing else 0)
    if cache_free < needed_cache:
        raise RuntimeError(
            f"Reserve at least {needed_cache} GiB free for a clean build on this volume. "
            "Use --output-root on a larger drive or free space yourself. "
            "No files have been deleted."
        )
    if missing and source_free < ANDROID_GIB:
        raise RuntimeError(f"Reserve at least {ANDROID_GIB} GiB for Android source.")
    if hasattr(os, "statvfs"):
        for p in (root, cache):
            stat = os.statvfs(existing_parent(p))
            if stat.f_files and stat.f_favail < 500_000:
                raise RuntimeError(
                    f"Insufficient free file entries on {existing_parent(p)} "
                    f"({stat.f_favail:,}); use a larger filesystem."
                )
    return missing


def prepare(root, missing):
    if missing:
        execute(["git", "clone", "--depth", "1", "--single-branch", "--branch",
                 ANDROID_TAG, ANDROID_URL, "android"], cwd=root)
    if android_head(root / "android") != ANDROID_COMMIT:
        raise RuntimeError("The Android tag did not resolve to the pinned commit.")


def bazel_command(root, cache, mode, jobs, heap):
    wrapper = root / "bazel.cmd"
    command = [str(wrapper)] if os.name == "nt" else ["bash", str(wrapper)]
    return command + [
        f"--output_user_root={cache}",
        f"--host_jvm_args=-Xmx{heap}g",
        mode,
        f"--jobs={jobs}",
        TARGET,
    ]


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", choices=["check", "prepare", "build", "run"], default="run")
    parser.add_argument("--output-root", type=Path, default=default_output())
    parser.add_argument("--jobs", type=positive_int, default=2)
    parser.add_argument("--server-heap", type=positive_int, default=4, metavar="GIB")
    args = parser.parse_args(argv)
    try:
        cache = args.output_root.expanduser().resolve()
        missing = verify_checkout(ROOT, cache)
        if args.mode == "check":
            print("Preflight passed; no downloads or build performed.")
            return 0
        prepare(ROOT, missing)
        if args.mode == "prepare":
            print("Pinned Android checkout verified.")
            return 0
        cache.mkdir(parents=True, exist_ok=True)
        execute(bazel_command(ROOT, cache, args.mode, args.jobs, args.server_heap))
        return 0
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Apogee build stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
