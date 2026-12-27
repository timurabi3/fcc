using System;
using System.IO;
using System.Diagnostics;
class CliProbe {
  static int Main() {
    var home=Environment.GetEnvironmentVariable("USERPROFILE");
    if (new DirectoryInfo(Environment.CurrentDirectory).Name!="Project Atlas" ||
        Environment.GetEnvironmentVariable("ANTHROPIC_BASE_URL")!="http://127.0.0.1:18082" ||
        string.IsNullOrEmpty(Environment.GetEnvironmentVariable("ANTHROPIC_AUTH_TOKEN"))) return 1;
    var start=new ProcessStartInfo(Environment.GetEnvironmentVariable("FCC_OFFICIAL_TEST_CLI"),
        "-p --model sonnet --no-session-persistence \"Reply FCC_OK\"");
    start.UseShellExecute=false;
    start.RedirectStandardOutput=true;
    start.RedirectStandardError=true;
    start.RedirectStandardInput=true;
    start.EnvironmentVariables["CLAUDE_CONFIG_DIR"]=Path.Combine(home,".claude");
    start.EnvironmentVariables["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"]="1";
    start.EnvironmentVariables["DISABLE_AUTOUPDATER"]="1";
    start.EnvironmentVariables["HOME"]=home;
    using (var proc=Process.Start(start)) {
        proc.StandardInput.Close();
        var output=proc.StandardOutput.ReadToEndAsync();
        var error=proc.StandardError.ReadToEndAsync();
        if (!proc.WaitForExit(130000)) { proc.Kill();return 2; }
        var result=proc.ExitCode==0 && output.Result.Contains("FCC_OK") ? "OK" : "CLI exit "+proc.ExitCode;
        File.WriteAllText(Path.Combine(home,"cli-check.txt"),result);
        return result=="OK"?0:1;
    }
  }
}
