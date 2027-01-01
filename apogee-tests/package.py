#!/usr/bin/env python3
"""Build a single-platform Apogee Community 2026.1 distribution, not a source archive."""
import argparse
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("apogee_build", Path(__file__).with_name("build-and-run.py"))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
GIB = 1024 ** 3
VERSION = "2026.1"
PACKAGE_TARGET = "//build:i_build_target"


def host_target():
    return {"Windows": "windows", "Linux": "linux"}.get(platform.system(), "windows")


def host_arch():
    return "aarch64" if platform.machine().lower() in {"arm64", "aarch64"} else "x64"


def packaging_command(cache, work, target, arch, jobs, heap):
    command = build.bazel_command(ROOT, cache, "run", jobs, heap)
    command[-1] = PACKAGE_TARGET
    return command + ["--", "--jvm_flag=-Dapogee.build.portable=true",
                      f"--jvm_flag=-Dintellij.build.target.os={target}",
                      f"--jvm_flag=-Dintellij.build.target.arch={arch}",
                      f"--jvm_flag=-Dintellij.build.output.root={work}"]


def archive_path(name):
    # Native build artifacts use POSIX member paths on all target systems.
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
        raise RuntimeError(f"Unsafe archive member: {name}")
    return p.as_posix()


def validate_metadata(names, info_path, metadata, target, arch):
    prefix = str(PurePosixPath(info_path).parent)
    if prefix == ".":
        prefix = ""
    def member(relative):
        return archive_path(f"{prefix}/{relative}" if prefix else relative)
    if metadata.get("name") != "Apogee Community" or metadata.get("version") != VERSION:
        raise RuntimeError("Archive is not the branded Apogee Community 2026.1 product.")
    if metadata.get("productCode") != "IC":
        raise RuntimeError("Unexpected product code.")
    expected_arch = {"x64": {"amd64", "x86_64", "x64"},
                     "aarch64": {"aarch64", "arm64"}}[arch]
    launches = [l for l in metadata.get("launch", [])
                if l.get("os", "").lower() == target and l.get("arch") in expected_arch]
    if len(launches) != 1:
        raise RuntimeError("Archive lacks the selected operating system/architecture launcher.")
    launch = launches[0]
    paths = [launch.get(key) for key in ("launcherPath", "javaExecutablePath", "vmOptionsFilePath")]
    if any(not isinstance(p, str) or not p for p in paths):
        raise RuntimeError("Archive does not contain a bundled runtime and launcher.")
    required = paths + ["LICENSE.txt", "NOTICE.txt"]
    boot = launch.get("bootClassPathJarNames", [])
    if not boot:
        raise RuntimeError("Archive does not declare its boot classpath.")
    required.extend("lib/" + p for p in boot)
    missing = [p for p in required if member(p) not in names]
    if missing:
        raise RuntimeError("Incomplete distribution: " + ", ".join(missing[:8]))
    source_dirs = (".git/", ".idea/", "bazel-out/", "bazel-bin/", "bazel-testlogs/")
    if any(any(n.startswith(member(d.rstrip("/")) + "/") for d in source_dirs) for n in names):
        raise RuntimeError("Artifact unexpectedly contains source-control or build-cache directories.")
    return launch, prefix


def validate_archive(path, target, arch):
    if target == "windows":
        with zipfile.ZipFile(path) as archive:
            entries = [i for i in archive.infolist() if not i.is_dir()]
            names = {archive_path(i.filename) for i in entries}
            infos = [i for i in entries if PurePosixPath(i.filename).name == "product-info.json"]
            if len(infos) != 1:
                raise RuntimeError("Expected exactly one product-info.json.")
            info = infos[0]
            if info.file_size > 1_000_000:
                raise RuntimeError("Unexpected product metadata size.")
            launch, prefix = validate_metadata(names, archive_path(info.filename),
                                               json.loads(archive.read(info)), target, arch)
            for key in ("launcherPath", "javaExecutablePath"):
                with archive.open(f"{prefix}/{launch[key]}" if prefix else launch[key]) as executable:
                    if executable.read(2) != b"MZ":
                        raise RuntimeError(f"{key} is not a compiled Windows executable.")
            bad = archive.testzip()
            if bad:
                raise RuntimeError(f"Corrupt ZIP entry: {bad}")
            return launch["launcherPath"]
    # Iterate all members without extracting anything (including symlinks).
    with tarfile.open(path, "r:gz") as archive:
        names = set()
        infos = []
        for entry in archive:
            name = archive_path(entry.name)
            if entry.isfile() or entry.issym() or entry.islnk():
                names.add(name)
            if entry.isfile() and PurePosixPath(name).name == "product-info.json":
                if entry.size > 1_000_000:
                    raise RuntimeError("Unexpected product metadata size.")
                infos.append((name, json.load(archive.extractfile(entry))))
        if len(infos) != 1:
            raise RuntimeError("Expected exactly one product-info.json.")
        launch, prefix = validate_metadata(names, infos[0][0], infos[0][1], target, arch)
        return launch["launcherPath"]


def find_artifact(work, target):
    artifact_dir = work / "artifacts"
    suffix = ".win.zip" if target == "windows" else ".tar.gz"
    matches = [p for p in artifact_dir.glob("apogee-*" + suffix)
               if p.is_file() and "-no-jbr" not in p.name and "-no-runtime" not in p.name]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one bundled-runtime archive in {artifact_dir}; found {len(matches)}.")
    return matches[0]


def deliver(source, destination):
    if destination.exists():
        raise RuntimeError(f"Refusing to overwrite {destination}")
    if shutil.disk_usage(build.existing_parent(destination.parent)).free < source.stat().st_size:
        raise RuntimeError("Not enough space for the final archive. Native artifact remains available.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as src, destination.open("xb") as dst:
        shutil.copyfileobj(src, dst, length=8 * 1024 * 1024)
    return destination


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=["windows", "linux"], default=host_target())
    parser.add_argument("--arch", choices=["x64", "aarch64"], default=host_arch())
    parser.add_argument("--output-root", type=Path, default=build.default_output(), help="Bazel cache")
    parser.add_argument("--work-root", type=Path, default=ROOT / "out" / "apogee-package-work")
    parser.add_argument("--destination", type=Path, default=ROOT / "out" / "packages")
    parser.add_argument("--jobs", type=build.positive_int, default=2)
    parser.add_argument("--server-heap", type=build.positive_int, default=4, metavar="GIB")
    parser.add_argument("--validate-only", type=Path, metavar="ARCHIVE",
                        help="Check a previously built archive without compiling")
    args = parser.parse_args(argv)
    try:
        if args.validate_only is not None:
            print("Verified packaged launcher:", validate_archive(args.validate_only, args.target, args.arch))
            return 0
        cache = args.output_root.expanduser().resolve()
        work_parent = args.work_root.expanduser().resolve()
        ext = ".zip" if args.target == "windows" else ".tar.gz"
        destination = args.destination.expanduser().resolve() / f"Apogee-Community-{VERSION}-{args.target}-{args.arch}{ext}"
        if destination.exists():
            raise RuntimeError(f"Refusing to overwrite {destination}; choose a new --destination.")
        missing = build.verify_checkout(ROOT, cache)
        # Distribution assembly is additional to Bazel compilation storage.
        work_free = build.free_gib(work_parent)
        same_device = build.existing_parent(cache).stat().st_dev == build.existing_parent(work_parent).stat().st_dev
        # Require room for temporary distribution trees, bundled runtime and archive.
        source_same = build.existing_parent(ROOT).stat().st_dev == build.existing_parent(work_parent).stat().st_dev
        wanted = 20 + (build.CACHE_GIB if same_device else 0) + (build.ANDROID_GIB if missing and source_same else 0)
        if work_free < wanted:
            raise RuntimeError(f"Reserve at least {wanted} GiB free on the work volume; choose --work-root on a larger disk.")
        build.prepare(ROOT, missing)
        work_parent.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="build-", dir=work_parent))
        print("Build staging directory:", work, flush=True)
        build.execute(packaging_command(cache, work, args.target, args.arch, args.jobs, args.server_heap))
        artifact = find_artifact(work, args.target)
        launcher = validate_archive(artifact, args.target, args.arch)
        print(f"Native compiled artifact: {artifact}", flush=True)
        final = deliver(artifact, destination)
        print(f"Package: {final} ({final.stat().st_size / GIB:.2f} GiB)")
        print(f"Launch after extraction: {launcher}")
        print("Source and build caches remain separate. Nothing has been deleted.")
        return 0
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.CalledProcessError,
            zipfile.BadZipFile, tarfile.TarError) as exc:
        print(f"Apogee packaging stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
