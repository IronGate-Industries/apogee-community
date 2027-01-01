// Apogee local workspace policy.
package com.intellij.openapi.application;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

/**
 * Local-workspace mode for the Apogee fork. Keep the existing action registrations
 * and presentations intact; disable integrations at dispatch and service boundaries.
 * This is a product feature policy, not an operating-system network sandbox.
 */
public final class ApogeeLocalMode {
  public static final String MESSAGE = "This feature is not available in Apogee yet.";
  private static final Set<String> PLACEHOLDERS = new HashSet<>(Arrays.asList(
    "CheckForUpdate", "WelcomeScreen.Update", "ShowUpdateDialogAction",
    "Vcs.Push", "Vcs.Force.Push", "Vcs.UpdateProject", "UpdateFiles",
    "Git.Clone", "Git.Fetch", "Git.Pull", "Git.Commit.And.Push.Executor",
    "Hg.Commit.And.Push.Executor", "hg4idea.pull",
    "ReportProblem", "SendFeedback", "WhatsNew", "WhatsNewAction",
    "RunDashboard.Run", "RunDashboard.Debug", "Vcs.Checkout",
    "MergeSettings", "ResetToTheirsSettings", "ResetToMySettings", "ConfigureIcs",
    "Subversion.BrowseSVNRepository", "Subversion.ShareWholeProject",
    "Subversion.Share", "Subversion.Create.External", "Subversion.Relocate",
    "Subversion.Lock", "Subversion.Unlock", "Subversion.Copy",
    "Run", "Debug", "RunClass", "DebugClass", "RunAnything", "Rerun",
    "RerunTests", "RerunFailedTests", "ChooseRunConfiguration", "ChooseDebugConfiguration",
    "Compile", "CompileDirty", "CompileProject", "Make", "RebuildProject", "BuildArtifact",
    "ExternalSystem.RunTask", "ExternalSystem.RefreshAllProjects", "ExternalSystem.RefreshProject",
    "ExternalSystem.LinkProject", "UpdateRunningApplication",
    "Maven.Reimport", "Maven.ReimportProject", "Maven.ShowEffectivePom",
    "Maven.AddManagedFiles", "Maven.AddFileAsMavenProject", "Maven.RemoveManagedFiles",
    "Maven.RunBuild", "Maven.ExecuteGoal"
  ));
  private static final Set<String> REMOTE_GIT = new HashSet<>(Arrays.asList(
    "push", "fetch", "pull", "clone", "ls-remote", "submodule"
  ));

  private static final Set<String> REMOTE_HG = new HashSet<>(Arrays.asList(
    "push", "pull", "clone", "incoming", "outgoing", "identify", "serve"
  ));
  private static final Set<String> REMOTE_SVN = new HashSet<>(Arrays.asList(
    "up", "update", "commit", "checkout", "switch", "relocate", "lock", "unlock",
    "import", "export", "list", "mkdir", "merge"
  ));

  private static final Set<String> JVM_TEMPLATES = new HashSet<>(Arrays.asList(
    "java", "java enterprise", "kotlin", "groovy", "scala", "android", "maven", "gradle",
    "javafx", "intellij platform plugin", "plugin development", "spring initializr"
  ));

  /** Keep generic and future language templates visible; hide the old JVM-centric generators. */
  public static boolean isJvmTemplate(String name, String moduleTypeId) {
    return "JAVA_MODULE".equals(moduleTypeId) || (name != null &&
      JVM_TEMPLATES.contains(name.toLowerCase(Locale.ROOT)));
  }

  private ApogeeLocalMode() {}

  public static boolean enabled() {
    return true;
  }

  /** AI/agent, cloud collaboration, and remote development actions are not part of Community. */
  public static boolean hiddenInCommunity(String id, String className) {
    return (id != null &&
            (id.startsWith("AIAssistant.") || id.startsWith("AI.Assistant.") ||
             id.startsWith("JetBrains.AI.") || id.startsWith("Junie.") || id.startsWith("AI.") ||
             id.startsWith("McpServer.") || id.startsWith("MCP.") ||
             id.startsWith("CodeWithMe.") || id.startsWith("RemoteDev.") ||
             id.startsWith("Qodana."))) ||
           (className != null &&
            (className.startsWith("com.intellij.ml.llm.") ||
             className.startsWith("com.intellij.mcpserver.") ||
             className.startsWith("com.jetbrains.rdserver.") ||
             className.startsWith("com.jetbrains.codeWithMe.") ||
             className.startsWith("com.intellij.remoteDev.")));
  }

  public static boolean blocksAction(String id, String className) {
    if (hiddenInCommunity(id, className)) return true;
    if (id != null && (PLACEHOLDERS.contains(id) ||
                     id.startsWith("Github.") || id.startsWith("GitHub.") || id.startsWith("GitLab.") || id.startsWith("Maven.Download") || id.startsWith("AIAssistant.") ||
                     id.startsWith("AI.Assistant.") || id.startsWith("JetBrains.AI.") || id.startsWith("Junie.") || id.startsWith("AI."))) {
      return true;
    }
    return className != null &&
           (className.equals("com.intellij.openapi.vcs.checkout.CheckoutAction") ||
            className.startsWith("com.intellij.ml.llm."));
  }

  public static boolean blocksHgCommand(String name) {
    return REMOTE_HG.contains(name);
  }

  public static boolean blocksSvnCommand(String name) {
    return REMOTE_SVN.contains(name);
  }

  public static boolean blocksGitCommand(String name) {
    return REMOTE_GIT.contains(name);
  }
}
