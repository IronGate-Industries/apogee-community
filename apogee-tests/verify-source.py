"""Dependency-free source checks; does not claim to compile or start the IDE."""
from pathlib import Path
from xml.etree import ElementTree
import json
import hashlib
import struct

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return (ROOT / path).read_text(encoding="utf-8")
def blob(path):
    data = (ROOT / path).read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

base = ROOT / "community-resources/resources"
info = ElementTree.parse(base / "idea/IdeaApplicationInfo.xml").getroot()
ns = {"app": "http://jetbrains.org/intellij/schema/application-info"}
assert info.find("app:names", ns).get("fullname") == "Apogee Community"
assert info.find("app:names", ns).get("product") == "Apogee Community"
assert "Java" not in info.find("app:names", ns).get("motto")
assert info.find("app:company", ns).get("name") == "IronGate Industries LLC"
assert info.find("app:version", ns).get("major") == "2026"
assert info.find("app:version", ns).get("minor") == "1"

for tag in ("icon", "icon-eap"):
    for name in ("svg", "svg-small"):
        path = base / info.find("app:" + tag, ns).get(name).lstrip("/")
        assert path.exists()
        assert ElementTree.parse(path).getroot().get("viewBox") == "0 0 64 64"
for file, dimensions in (("idea_community_logo.png", (640,400)), ("idea_community_logo@2x.png", (1280,800))):
    data = (base / file).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == dimensions

# The two primary Islands assets must match upstream byte for byte.
assert blob("platform/platform-resources/src/themes/islands/ManyIslandsDark.theme.json") == "413098cf42007544051ac137acf61d7889a2d6fa"
assert blob("platform/platform-resources/src/themes/islands/IslandSchemeDark.xml") == "07e34d73705caaf55fd5fe0fa6afff4d4081bbd1"
laf = read("platform/platform-impl/src/com/intellij/ide/ui/laf/LafManagerImpl.kt")
assert 'if (isDark) "Islands Dark" else "Islands Light"' in laf

launch = json.loads(read("build/dev-dist-launch/idea_community.launch.json"))
assert launch["dataDirectoryBaseName"] == "ApogeeCommunity"
assert launch["minRequiredJavaVersion"] == 25
assert launch["productCode"] == "IC"
assert launch["customCommands"] == []
layout = read("build/src/org/jetbrains/intellij/build/IdeaCommunityProperties.kt")
bundled = read("build/dev-dist-content/dev_dist_content_sets.bzl").split('    "AndroidStudio": {', 1)[0]
for module in ("intellij.mcpserver.plugin", "intellij.grazie", "intellij.vcs.github", "intellij.vcs.gitlab"):
    assert '.removing("' + module + '")' in layout
    assert '"' + module + '":' not in bundled
assert "launcherCustomCommands = false" in layout
assert "ApogeeLocalMode.hiddenInCommunity" in read("platform/platform-api/src/com/intellij/openapi/actionSystem/ex/ActionUtil.kt")

assert 'ApogeeLocalMode.blocksGitCommand' in read("plugins/git4idea/backend/src/commands/GitImplBase.java")
assert 'ApogeeLocalMode.blocksGitCommand' in read("plugins/git4idea/backend/src/commands/GitHandler.java")
assert 'ApogeeLocalMode.blocksAction' in read("platform/platform-api/src/com/intellij/openapi/actionSystem/ex/ActionUtil.kt")
assert 'EMPTY_PROJECT' in read("java/idea-ui/src/com/intellij/ide/projectWizard/projectTypeStep/ProjectTypeList.kt")
assert "super.getDefaultModuleType()" in read("java/java-impl/src/com/intellij/openapi/module/impl/JavaAwareModuleTypeManagerImpl.java")
project = read("platform/platform-impl/src/com/intellij/ide/impl/ProjectUtil.kt")
assert project.index("ApogeeLocalMode.enabled() && Files.isDirectory(file)") < project.index("for (provider in ProjectOpenProcessor.EXTENSION_POINT_NAME.lazySequence())")
assert "ApogeeLocalMode.enabled()" in read("plugins/maven/src/main/java/org/jetbrains/idea/maven/project/MavenProjectsManagerEx.kt")
# External build-system sync and execution must stop before any extension can prepare a process.
for task in ("ExternalSystemResolveProjectTask", "ExternalSystemExecuteTaskTask"):
    source = read("platform/external-system-impl/src/com/intellij/openapi/externalSystem/service/internal/" + task + ".java")
    execute = source[source.index("protected void doExecute()"):]
    assert execute.index("ApogeeLocalMode.enabled()") < execute.index("executionAware.prepareExecution")
    assert "throw new ExternalSystemException(ApogeeLocalMode.MESSAGE)" in execute
assert "a9cff76738a2225870d489e998a86bdd28a0ed95" in read("apogee-tests/README.md")
assert "2026" in read("README.md")
for license_file in ("LICENSE.txt", "NOTICE.txt"):
    assert (ROOT / license_file).stat().st_size > 0
print("Apogee product metadata, assets, original Islands theme and local-mode source checks passed")
