import com.intellij.openapi.application.ApogeeLocalMode;

public final class ApogeeLocalModeTest {
  private static void check(boolean result, String message) {
    if (!result) throw new AssertionError(message);
  }

  public static void main(String[] args) {
    check(ApogeeLocalMode.enabled(), "local mode disabled");
    for (String id : new String[]{"Vcs.Push", "Vcs.UpdateProject", "Git.Fetch", "Git.Pull", "Git.Clone",
      "CheckForUpdate", "Github.Create.Pull.Request", "AI.Assistant.Open", "Junie.Open",
      "Run", "Debug", "Make", "RebuildProject", "Maven.RunBuild", "SendFeedback",
      "ExternalSystem.RunTask", "ExternalSystem.RefreshAllProjects", "ExternalSystem.RefreshProject", "ExternalSystem.LinkProject"}) {
      check(ApogeeLocalMode.blocksAction(id, null), "missing placeholder: " + id);
    }
    for (String id : new String[]{"EditorCopy", "EditorPaste", "OpenFile", "SaveAll", "Settings",
      "NewProject", "ActivateTerminalToolWindow", "Vcs.Commit"}) {
      check(!ApogeeLocalMode.blocksAction(id, null), "local action blocked: " + id);
    }
    for (String id : new String[]{"AIAssistant.Chat", "Junie.Open", "McpServer.Settings", "CodeWithMe.Invite", "RemoteDev.Connect", "Qodana.Run"}) {
      check(ApogeeLocalMode.hiddenInCommunity(id, null), "commercial action not hidden: " + id);
      check(ApogeeLocalMode.blocksAction(id, null), "commercial action permitted: " + id);
    }
    for (String id : new String[]{"EditorCopy", "OpenFile", "SaveAll", "Vcs.Commit", "ActivateTerminalToolWindow"}) {
      check(!ApogeeLocalMode.hiddenInCommunity(id, null), "ordinary local action hidden: " + id);
    }
    for (String cmd : new String[]{"push", "pull", "fetch", "clone", "ls-remote", "submodule"}) {
      check(ApogeeLocalMode.blocksGitCommand(cmd), "remote git command permitted: " + cmd);
    }
    for (String cmd : new String[]{"status", "diff", "log", "add", "commit", "checkout", "branch", "init"}) {
      check(!ApogeeLocalMode.blocksGitCommand(cmd), "local git command blocked: " + cmd);
    }
    for (String cmd : new String[]{"push", "pull", "clone", "incoming", "outgoing"}) {
      check(ApogeeLocalMode.blocksHgCommand(cmd), "remote hg command permitted: " + cmd);
    }
    check(!ApogeeLocalMode.blocksHgCommand("status"), "local hg status blocked");
    System.out.println("Apogee local-mode policy checks passed");
  }
}
