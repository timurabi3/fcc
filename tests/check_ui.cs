// Windows-only component test. Load the installed form in this process and exercise
// WebView2 using its normal host API. No debug listener or test code in the app.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;

class StudioCheck {
  static Form window;
  static WebView2 web;
  static string output;
  static int status=1;
  [STAThread]
  static int Main(string[] args) {
    output=Path.GetFullPath("screenshots");
    Directory.CreateDirectory(output);
    Application.EnableVisualStyles();
    Application.SetCompatibleTextRenderingDefault(false);
    var app=Assembly.LoadFrom(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"FCC.exe"));
    window=(Form)Activator.CreateInstance(app.GetType("Studio",true),true);
    web=window.Controls.OfType<WebView2>().Single();
    window.Shown+=async (sender,ev)=>{
      try {
        Console.WriteLine("Installed desktop window opened");
        await Test(args[0]);
        status=0;
      } catch(Exception e) {
        Console.WriteLine(e.Message);
      }
      if(status!=0 && web.CoreWebView2!=null) {
          Console.WriteLine(await Eval("document.title+' | '+document.querySelector('#dialogError')?.textContent+' | '+document.querySelector('#toast')?.textContent"));
          await Shot("failure");
      }
      window.Close();
    };
    Application.Run(window);
    return status;
  }
  static Task<string> Eval(string code) {return web.CoreWebView2.ExecuteScriptAsync(code);}
  static async Task Until(string js) {
    for(var i=0;i<720;i++) {
      if(web.CoreWebView2!=null && await Eval("Boolean("+js+")")=="true")return;
      await Task.Delay(150);
    }
    throw new Exception("Timeout waiting for "+js);
  }
  static async Task Click(string query) {
    await Until("document.querySelector('"+query+"')");
    await Eval("document.querySelector('"+query+"').click()");
    await Task.Delay(650);
  }
  static async Task Set(string selector,string value) {
    await Eval("(()=>{const el=document.querySelector('"+selector+"');el.value='"+value+"';for(const name of ['input','change'])el.dispatchEvent(new Event(name,{bubbles:true}))})()");
  }
  static async Task Shot(string name) {
    await Task.Delay(400);
    using(var file=File.Create(Path.Combine(output,name+".png")))
      await web.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,file);
  }
  static async Task Test(string local) {
    await Until("document.querySelector('#providerForm')");
    await Shot("01-setup");
    Console.WriteLine("Provider picker visible");
    await Set("#provider","ollama");
    await Set("#modelId","fcc-test");
    await Set("#endpoint",local);
    var start=DateTime.UtcNow;
    await Click("#saveProvider");
    await Until("document.querySelectorAll('.project').length===13 && document.querySelector('[data-apply=coder]')");
    Console.WriteLine("First launch, setup and proxy restart OK. Provider ready after "+(DateTime.UtcNow-start).TotalSeconds+" s");
    await Set("#filter","atlas");
    await Until("document.querySelectorAll('.project').length===1");
    await Click(".launch");
    var file=Path.Combine(Environment.GetEnvironmentVariable("USERPROFILE"),"cli-check.txt");
    for(int i=0;i<600&&!File.Exists(file);i++)await Task.Delay(250);
    if(!File.Exists(file))throw new Exception("CLI did not report back");
    var result=File.ReadAllText(file);
    if(result!="OK")throw new Exception(result);
    Console.WriteLine("Real Claude Code CLI, selected project and routed response OK");
    await Set("#filter","");
    await Click("[data-apply=hacker]");
    await Until("document.querySelector('[data-role=hacker].active')");
    await Task.Delay(3100);
    await Shot("02-presets");
    await Click("#tune");
    await Set("[name=name]","Alex");
    await Click("#userForm button");
    await Until("!document.querySelector('dialog[open]') && document.querySelector('.user').textContent.includes('Alex')");
    await Click("[data-apply=user]");
    await Until("document.querySelector('[data-role=user].active')");
    await Click("#inspectPrompt");
    await Until("document.querySelector('#promptText').value.includes('Alex')");
    await Set("#promptText","FCC_TEST_PROMPT");
    await Eval("document.querySelector('#toast').textContent=''");
    await Click("#savePrompt");
    await Until("document.querySelector('#toast').textContent.includes('System prompt saved')");
    await Until("document.querySelector('#quick').textContent.includes('Custom')");
    await Click("#previewButton");
    await Until("document.querySelector('#preview').textContent.includes('FCC_TEST_PROMPT')");
    await Shot("03-prompt");
    await Set("#scope","ollama/*");
    await Set("#promptText","FCC_TEST_PROMPT for local models");
    await Eval("document.querySelector('#toast').textContent=''");
    await Click("#savePrompt");
    await Until("document.querySelector('#toast').textContent.includes('System prompt saved')");
    await Until("document.querySelector('#scope').value==='ollama/*' && document.querySelector('#promptText').value==='FCC_TEST_PROMPT for local models'");
    Console.WriteLine("Global and provider-specific prompts saved");
    await Click("[data-tab=params]");
    await Until("document.querySelector('#p-temperature')");
    await Set("#p-temperature","0.37");
    await Click("#on-max_tokens");
    await Set("#p-max_tokens","211");
    await Set("#p-thinking_enabled","false");
    await Click("#paramForm button[type=submit]");
    await Until("document.querySelector('#toast').textContent.includes('parameters saved')");
    await Shot("04-parameters");
    Console.WriteLine("Generation settings saved");
    await Click("[data-tab=models]");
    await Click("[data-check=ollama]");
    await Until("document.querySelector('#modelCount-ollama').textContent.includes('advertised')");
    await Set("#route-sonnet","ollama/fcc-test-mini");
    await Click("#routesForm button[type=submit]");
    await Until("document.querySelector('#toast').textContent.includes('routes updated')");
    await Shot("05-models");
    await Click("#traces");
    await Until("document.querySelector('iframe').contentDocument.querySelector('#capture-toggle')");
    await Eval("document.querySelector('iframe').contentDocument.querySelector('#capture-toggle').click()");
    await Shot("06-traces");
    Console.WriteLine("Roles, prompt editing, model discovery, generation and inspector OK");
  }
}
