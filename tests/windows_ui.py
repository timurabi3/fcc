"""Desktop integration with an isolated user profile and a mock local provider."""
import os,sys,subprocess,tempfile,time,secrets,threading,urllib.request,json,shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

assert os.name=="nt"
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

folder=home/'.local'/'bin'
folder.mkdir(parents=True)
shutil.copy('check_cli.exe',folder/'claude.exe')
isolated=dict(os.environ, USERPROFILE=str(home),HOME=str(home),NO_PROXY='127.0.0.1,localhost')
try:
    # Exercise the installed key store under a separate disposable profile.
    # No provider is started and no credential is transmitted.
    with tempfile.TemporaryDirectory() as test_home:
        subprocess.run([BASE/'runtime/python.exe','-IB',Path(__file__).with_name('windows_keys.py').resolve(),BASE/'desktop.py'],
                       env=dict(isolated, USERPROFILE=test_home, HOME=test_home),
                       input=(secrets.token_hex(32)+'\n'+secrets.token_hex(32)+'\n').encode(),check=True,timeout=90)
        print('Provider key protection and recovery OK')
    subprocess.run([BASE/'check_ui.exe',local],env=isolated,check=True,timeout=480)
    assert received
    assert (data/'studio.json').is_file()
    token=next(l.split('=',1)[1] for l in (data/'.env').read_text().splitlines() if l.startswith('ANTHROPIC_AUTH_TOKEN='))
    with subprocess.Popen([BASE/'FCC.exe'],env=isolated) as p:
        try:
            for i in range(160):
                if p.poll() is not None: raise RuntimeError('Launcher exited')
                try:
                    if request('/api/status'):break
                except OSError:time.sleep(.4)
            assert json.loads(request('/api/config'))['model_routing']['sonnet']=='ollama/fcc-test-mini'
            for path in ['/api/status','/api/generation-settings','/api/system-prompt','/api/workspace/profiles','/v1/models']:
                assert request(path)
            for path in ['/api/config','/v1/models','/studio/state']:
                try:request(path,auth=False)
                except urllib.error.HTTPError as ex:assert ex.code in (401,403)
                else:raise AssertionError('Request without credentials succeeded')
            request('/api/workspace/inspection?enabled=true',{},'PUT')
            body=dict(model='sonnet',messages=[dict(role='user',content='hello')])
            assert json.loads(request('/v1/messages/count_tokens',body,'POST'))['input_tokens']>0
            assert b'FCC_OK' in request('/v1/messages',dict(body,max_tokens=50,stream=True),'POST')
            assert received[-1]['model']=='fcc-test-mini'
            assert 'FCC_TEST_PROMPT for local models' in str(received[-1].get('system',''))
            assert received[-1]['max_tokens']==211
            assert received[-1]['temperature']==0.37
            assert json.loads(request('/api/workspace/inspection'))['requests']
            print('Installed FCC.exe restart, settings persistence, streaming, prompt, parameters, inspector and authentication OK')
        finally:
            import ctypes
            h=ctypes.windll.user32.FindWindowW(None,'FCC Studio')
            if h: ctypes.windll.user32.PostMessageW(h,16,0,0)
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:p.kill()
finally:
    if (data/'startup.log').exists():print((data/'startup.log').read_text(encoding='utf-8')[-1100:].replace(token,'[hidden]'))
    server.shutdown()
