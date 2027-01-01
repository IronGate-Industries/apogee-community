# Apogee Community 2026.1 on the actual IntelliJ 2026.3.2 platform

Upstream: https://github.com/JetBrains/intellij-community/releases/tag/idea%2F2026.3.2
Commit: ff79ae7f8b023021e23ee0bca87931b04981cb5b
Tree: 0cf5eae3eceffd3026cb5282a46ab7981513a3be

This is not the 2018.3 platform or its Islands backport. The upstream native
Islands themes, painting, layouts, icons for tools, and action registrations are
retained. The user-supplied Apogee logos, splash and installer imagery replace
the IDEA product imagery only. The product name and separate settings directory
are Apogee Community. Internal platform prefix, plugin IDs, product code and launcher
basename remain compatible with the upstream build (Idea, IC, idea). The
native empty-project generator is the fresh-profile default; existing language
options remain optional and the installer does not associate Java/Kotlin files.
The module-type default and normal directory-open path are language-neutral;
Maven import/launch, external build-system execution and sync (including Gradle),
and remote task refresh are gated.

Local mode leaves the UI controls in place and intercepts selected actions,
remote Git/Mercurial/GitHub requests, IDE and plugin checks/downloads, marketplace
queries, statistics uploads, settings sync and the common Run/Build dispatch
paths. The standalone policy test documents the specific action/command IDs.
Local files, project navigation, editor and terminal are not disabled. This is
feature gating, not a security sandbox: arbitrary terminal commands, third-party
plugins, other VCS providers, or yet-unreviewed service-specific entry points
may perform network or process operations. A complete desktop/egress audit is
still required before calling this an offline-only product.

## Community edition scope

The 2026.1 release is local-first. The normal editor, terminal, navigation,
themes, local VCS and core language plugins remain. The native distribution
and split development distribution do not bundle external MCP/agent access,
Grazie, GitHub or GitLab plugins. Custom headless launcher commands are
disabled and identified AI, remote collaboration and remote development
actions are hidden and blocked. This is product composition, not wholesale
deletion of upstream source modules or a security sandbox. The full graphical
build and service/egress audit remain unverified.

## Build / run

Use the 2026.3.2 upstream Bazel project and pinned JetBrains Runtime 25 toolchain.
Do **not** use the previous JDK 8, Kotlin 1.3 compiler, Gant, or legacy Python
build scripts. The checked-in Bazel wrapper selects the exact upstream version.
Use a new clone rather than copying 2018 build outputs or IDE settings.

- Before opening or building, clone the exact matching Android metadata/source required by the upstream JPS model (do this once, in a fresh checkout):

      git clone --depth 1 --single-branch --branch idea/2026.3.2 https://github.com/JetBrains/android.git android

  Expected Android commit: `a9cff76738a2225870d489e998a86bdd28a0ed95`.
- IntelliJ IDEA 2026.1 or newer with the Bazel plugin: open `.bazelproject`.
- Run configuration: `Run //build:idea_community`.
- Unix terminal: `./bazel.cmd run //build:idea_community`.
- Windows: use the same target via the upstream wrapper on an authorized
  workstation with the necessary developer tools.
- Build all community modules: `./bazel-build-all-community.cmd`.
  Check the original README for the platform's Android module requirements.
- Reserve substantial disk space for source, toolchain, Bazel caches and build
  output. Aim for 100 GiB free on a fresh build workstation; the old 2018
  output cannot be reused.

### Optional Python build helper

The new helper is for **2026.3.2**. It checks the Bazel pin and available disk
space/file entries, clones only the matching Android source if missing, and
invokes the original Bazel target. It does not delete files, modify global Git
settings, install system tools, or replace an existing Android checkout.

    python3 apogee-tests/build-and-run.py check
    python3 apogee-tests/build-and-run.py build --jobs 2
    python3 apogee-tests/build-and-run.py run --jobs 2

On an authorized Windows machine use `py` in place of `python3`; e.g.
`py apogee-tests/build-and-run.py run --output-root D:/ApogeeBazel`.
The Windows wrapper requires normal access to Command Prompt and PowerShell.
Use `prepare` to download the matching Android source without compiling,
or `--server-heap 6` on a machine with sufficient memory. The helper's
disk estimates are conservative preflight recommendations for a clean build,
not guarantees of sufficient disk or RAM. On a machine with an existing build
cache, the original upstream wrapper can reuse it directly.

### Build a compact distributable archive

Use the native installer/distribution assembly, rather than ZIPping the Git
checkout or Bazel output. On an authorized Windows x64 build workstation:

    py apogee-tests/package.py --target windows --arch x64

On Linux:

    python3 apogee-tests/package.py --target linux --arch x64

The Windows target emits a ZIP; the Linux target emits a tar.gz with executable
permissions. Both include the compiled IDE, bundled plugins, platform libraries,
native launcher, license notices and bundled JetBrains Runtime. The helper checks
product metadata, launcher, runtime and boot classpath before copying the archive
to `out/packages/Apogee-Community-2026.1-<target>-<arch>.<extension>`. A Windows archive
can be extracted and launched through its `bin/idea64.exe` (or the launcher
specified in `product-info.json`). Use only on computers where the software is
authorized. The native launcher filename is preserved for compatibility.

The upstream CI build normally skips Windows ZIPs; opt-in portable mode enables
that native ZIP step and skips the redundant installer, non-bundled plugin
archives and standalone JPS artifact, without dropping bundled IDE modules.
The build still requires substantial temporary space (aim for at least 100 GiB
free for a fresh checkout and build). The final archive does not include Git
history, raw checkout or build caches. A 2–4 GiB installed size is an estimate;
the actual package size is printed after validation. No files are deleted.
Use `--output-root` (Bazel cache), `--work-root` (assembly staging) and
`--destination` (final archive folder) to select a larger volume.
To check an existing package without compiling, use `--validate-only PATH`.

The source verification and standalone policy checks do not substitute for an
actual full compile or graphical application smoke test:

    python3 apogee-tests/verify-source.py
    python3 apogee-tests/test-build-helper.py
    python3 apogee-tests/test-package.py
    mkdir -p apogee-policy-check
    javac -d apogee-policy-check platform/core-api/src/com/intellij/openapi/application/ApogeeLocalMode.java apogee-tests/ApogeeLocalModeTest.java
    java -cp apogee-policy-check ApogeeLocalModeTest

The original upstream LICENSE.txt and NOTICE.txt are retained, including
JetBrains and contributor copyright notices. See upstream source for
third-party components. Upstream nightly scheduled workflow triggers are disabled
in this fork to avoid unattended build charges; manually invoked build workflows
are retained.
