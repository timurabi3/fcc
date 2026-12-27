"""Desktop integration with an isolated user profile and a mock local provider."""
import os,sys,subprocess,tempfile,time,secrets,threading,urllib.request,json,shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
WIN=os.name=='nt'
BASE=Path(sys.argv[1]).resolve()
URL='http://127.0.0.1:18082'
out=Path('screenshots')
out.mkdir(exist_ok=True)
received=[]
class Provider(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(b'{"models":[{"name":"fcc-test"},{"name":"fcc-test-mini"}]}')
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['content-length'])))
        received.append(body)
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.end_headers()
        for event in [dict(type='message_start',message=dict(id='msg_fcc',type='message',role='assistant',model='fcc-test',content=[],usage=dict(input_tokens=2,output_tokens=0))),dict(type='content_block_start',index=0,content_block=dict(type='text',text='')),dict(type='content_block_delta',index=0,delta=dict(type='text_delta',text='FCC_OK')),dict(type='content_block_stop',index=0),dict(type='message_delta',delta=dict(stop_reason='end_turn'),usage=dict(output_tokens=1)),dict(type='message_stop')]:
            self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())
server=ThreadingHTTPServer(('127.0.0.1',0),Provider)
threading.Thread(target=server.serve_forever,daemon=True).start()
home=Path(tempfile.mkdtemp(prefix='FCC Test '))
data=home/'.config'/'fcc-studio'
data.mkdir(parents=True)
for idx,name in enumerate(['Web Studio','Project Atlas','Mobile App','3D Printing','Desktop Tools','API Server','Voice Notes','Photo Editor','Design System','Docs','Game Lab','Windows Widgets']):
    d=home/'Documents'/name
    d.mkdir(parents=True)
    t=time.time()-60*60*idx*24
    os.utime(d,(t,t))
token=secrets.token_hex(32)
secret=secrets.token_hex(32)
local=f'http://127.0.0.1:{server.server_port}'
def write_config():
    (data/'.env').write_text(f'MODEL=ollama/fcc-test\nOLLAMA_BASE_URL={local}\nMODEL_DISCOVERY_PROVIDERS=ollama\nANTHROPIC_AUTH_TOKEN={token}\nHOST=127.0.0.1\nPORT=18082\n')
def request(path,obj=None,method='GET',auth=True):
    req=urllib.request.Request(URL+path,method=method,headers={'Content-Type':'application/json','x-api-key':token if auth else '', 'x-fcc-workspace':'1'},data=json.dumps(obj).encode() if obj else None)
    with urllib.request.urlopen(req,timeout=12) as r:
        return r.read()
def waitfor(fn,seconds=50):
    limit=time.monotonic()+seconds
    err=None
    while time.monotonic()<limit:
        if p.poll() is not None:raise RuntimeError('Launcher exited')
        try:
            result=fn()
            if result:return result
        except Exception as e:err=e
        time.sleep(.25)
    raise RuntimeError(f'Timeout waiting for desktop. Last error: {err}')
def stop():
    if p.poll()!=None:return
    if WIN:
        import ctypes
        h=ctypes.windll.user32.FindWindowW(None,'FCC Studio')
        if h: ctypes.windll.user32.PostMessageW(h,16,0,0)
        else: subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'])
    else:p.stdin.close()
    try:p.wait(timeout=12)
    except subprocess.TimeoutExpired:p.kill()
def start():
    global p
    if WIN:
        os.environ['NO_PROXY']='127.0.0.1,localhost'
        folder=home/'.local'/'bin'
        folder.mkdir(parents=True,exist_ok=True)
        shutil.copy('check_cli.exe',folder/'claude.exe')
        cmd=[str(BASE/'FCC.exe')]
        p=subprocess.Popen(cmd,env=dict(os.environ,USERPROFILE=str(home),WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS='--remote-debugging-port=9222'))
    else:
        p=subprocess.Popen([str(BASE/'runtime/bin/python3.14'),'-IB',str(BASE/'desktop.py')],env=dict(os.environ,HOME=str(home)),stdin=subprocess.PIPE)
        p.stdin.write((secret+'\n'+token+'\n').encode());p.stdin.flush()
    print('Host started',p.pid,flush=True)
def ready():
    req=urllib.request.Request(URL+'/studio/state',headers={'X-FCC-Desktop':secret})
    return urllib.request.urlopen(req,timeout=1).status==200

def test(browser,page):
    global token
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('dialog',lambda dialog:dialog.accept())
    page.set_default_timeout(16000)
    def shot(name):
        page.wait_for_timeout(200)
        page.screenshot(path=str(out/(name+'.png')))
    try:
        page.wait_for_selector('#providerForm')
        shot('01-setup')
        page.select_option('#provider','ollama')
        page.fill('#modelId','fcc-test')
        page.fill('#endpoint',local)
        page.click('#saveProvider')
        if not WIN:
            page.wait_for_timeout(200)
            stop();start();waitfor(ready)
            page.reload()
        page.wait_for_selector('[data-role=coder]',timeout=60000)
        token=next(l.split('=',1)[1] for l in (data/'.env').read_text().splitlines() if l.startswith('ANTHROPIC_AUTH_TOKEN='))
        for endpoint in ['/api/status','/api/config','/api/system-prompt','/api/generation-settings','/api/workspace/profiles','/v1/models']:
            assert request(endpoint)
        for endpoint in ['/studio/state','/api/config','/v1/models']:
            try:request(endpoint,auth=False)
            except urllib.error.HTTPError as ex:assert ex.code in (401,403)
            else:raise AssertionError('Request without credentials succeeded')
        print('Setup, proxy, authentication and project listing OK')
        assert page.locator('.project').count()==13
        page.fill('#filter','atlas')
        assert page.locator('.project').count()==1
        if WIN:
            page.click('.launch')
            waitfor(lambda:(home/'cli-check.txt').exists(),75)
            result=(home/'cli-check.txt').read_text().strip()
            assert result=='OK' and received, result
            print('Claude Code CLI produced the expected response via the desktop Launch button')
        page.fill('#filter','')
        page.keyboard.press('ArrowDown')
        page.click('[data-apply=hacker]')
        page.wait_for_selector('[data-role=hacker].active')
        shot('02-presets')
        assert any(it['profile']['active'] and it['profile']['name']=='Hacker' for it in json.loads(request('/api/workspace/profiles')))
        page.click('#tune')
        page.fill('[name=name]','Sample user')
        page.click('#userForm button')
        page.wait_for_selector('#tune')
        page.click('[data-apply=user]')
        page.wait_for_selector('[data-role=user].active')
        page.click('#inspectPrompt')
        assert 'Sample user' in page.input_value('#promptText')
        page.fill('#promptText','FCC_TEST_PROMPT')
        page.click('#savePrompt')
        page.wait_for_function("() => document.querySelector('#quick').textContent.includes('Custom')")
        page.click('#previewButton')
        page.wait_for_selector('#preview:not([hidden])')
        assert 'FCC_TEST_PROMPT' in page.inner_text('#preview')
        shot('03-prompt')
        page.click('#saveAs')
        page.fill('#presetName','My preset')
        page.click('#nameForm button')
        page.wait_for_selector('#nameForm',state='hidden')
        page.select_option('#scope','ollama/*')
        page.fill('#promptText','FCC_TEST_PROMPT for local models')
        page.click('#savePrompt')
        waitfor(lambda:'ollama/*' in json.loads(request('/api/system-prompt'))['model_overrides'],5)
        page.click('[data-tab=params]')
        page.fill('#p-temperature','0.37')
        page.check('#on-max_tokens')
        page.fill('#p-max_tokens','211')
        page.click('#paramForm button[type=submit]')
        page.wait_for_selector('#toast.error')
        assert '2,048' in page.inner_text('#toast')
        page.select_option('#p-thinking_enabled','false')
        page.click('#paramForm button[type=submit]')
        waitfor(lambda:json.loads(request('/api/generation-settings'))['max_tokens']==211,5)
        shot('04-parameters')
        page.click('[data-tab=models]')
        page.click('[data-check=ollama]')
        page.wait_for_function("() => document.querySelector('#modelCount-ollama').textContent.includes('advertised')")
        page.fill('#route-sonnet','ollama/fcc-test-mini')
        page.click('#routesForm button[type=submit]')
        waitfor(lambda:json.loads(request('/api/config'))['model_routing']['sonnet']=='ollama/fcc-test-mini',5)
        shot('05-models')
        print('Role, profile, prompts, preview, generation controls and routing OK')
        page.click('#traces')
        f=page.frame_locator('#frame iframe')
        f.locator('[data-tab=inspector][aria-current=page]').wait_for()
        request('/api/workspace/inspection?enabled=true',{},'PUT')
        body=dict(model='sonnet',messages=[dict(role='user',content='hello')])
        assert json.loads(request('/v1/messages/count_tokens',body,'POST'))['input_tokens']>0
        assert b'FCC_OK' in request('/v1/messages',dict(body,max_tokens=50,stream=True),'POST')
        assert received[-1]['model']=='fcc-test-mini'
        assert 'FCC_TEST_PROMPT for local models' in str(received[-1].get('system',''))
        assert received[-1]['max_tokens']==211
        assert received[-1]['temperature']==0.37
        assert json.loads(request('/api/workspace/inspection'))['requests']
        page.wait_for_timeout(1700)
        shot('06-traces')
        page.click('#back')
        page.click('[data-tab=presets]')
        page.click('#collapse')
        assert not page.locator('#content').is_visible()
        page.click('#collapse')
        assert page.locator('#content').is_visible()
        if not WIN:
            page.set_viewport_size(dict(width=805,height=580))
            shot('07-small')
        assert not errors,errors
        print('Streaming, effective model, max tokens, prompt, inspection and inspector toggle OK')
    except Exception:
        print('Browser errors',errors)
        try:shot('failure')
        except Exception:pass
        raise

def main():
    start()
    with sync_playwright() as pw:
        if WIN:
            import http.client
            def debugging():
                conn=http.client.HTTPConnection('127.0.0.1',9222,timeout=4)
                try:
                    conn.request('GET','/json/version')
                    return conn.getresponse().status==200
                finally:conn.close()
            try:waitfor(debugging,32)
            except RuntimeError:
                subprocess.run(['powershell','-NoProfile','-Command', '''Get-Process FCC | Select-Object ProcessName,MainWindowTitle,Responding
Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" | Select-Object ProcessId,ParentProcessId,@{n='DebugOption';e={$_.CommandLine -match 'remote-debugging-port=9222'}}
Get-NetTCPConnection -LocalPort 9222,18082 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,State,OwningProcess | Format-Table'''])
                raise
            browser=pw.chromium.connect_over_cdp('http://127.0.0.1:9222',timeout=20000)
            ctx=browser.contexts[0]
            page=waitfor(lambda:next((p for p in ctx.pages if p.url.startswith(URL)),None) or (pw.chromium.name and ctx.pages and ctx.pages[0].wait_for_timeout(200)))
        else:
            waitfor(ready)
            browser=pw.chromium.launch(channel='chrome',headless=True)
            ctx=browser.new_context(viewport=dict(width=1140,height=720),extra_http_headers={'X-FCC-Desktop':secret})
            ctx.add_init_script("""window.chrome.webview={
                addEventListener(type,cb){window.send=cb},
                postMessage({cmd,id}){if(cmd==='info') window.send({data:{id,result:{cli:true,winget:true}}})}
            }""")
            page=ctx.new_page()
            page.goto(URL+'/studio')
        test(browser,page)
        if not WIN:ctx.close();browser.close()
try:
    main()
finally:
    stop()
    if (data/'startup.log').exists():print((data/'startup.log').read_text(encoding='utf-8')[-1300:].replace(token,'[hidden]').replace(secret,'[hidden]'))
    server.shutdown()
