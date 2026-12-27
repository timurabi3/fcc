import os,sys,subprocess,tempfile,time,secrets,threading,urllib.request,json
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
class Provider(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"models":[{"name":"fcc-test"}]}')
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['content-length'])))
        assert body['model']=='fcc-test'
        assert 'FCC_TEST_PROMPT' in str(body['system'])
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.end_headers()
        for event in [dict(type='message_start',message=dict(id='test',type='message',role='assistant',model='fcc-test',content=[],usage=dict(input_tokens=2,output_tokens=0))),dict(type='content_block_start',index=0,content_block=dict(type='text',text='')),dict(type='content_block_delta',index=0,delta=dict(type='text_delta',text='FCC_OK')),dict(type='content_block_stop',index=0),dict(type='message_delta',delta=dict(stop_reason='end_turn'),usage=dict(output_tokens=1)),dict(type='message_stop')]:
            self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())
server=ThreadingHTTPServer(('127.0.0.1',0),Provider)
threading.Thread(target=server.serve_forever,daemon=True).start()
home=Path(tempfile.mkdtemp())
data=home/'.config'/'fcc-studio'
data.mkdir(parents=True)
token=secrets.token_hex(32)
(data/'.env').write_text(f'MODEL=ollama/fcc-test\nOLLAMA_BASE_URL=http://127.0.0.1:{server.server_port}\nMODEL_DISCOVERY_PROVIDERS=ollama\nANTHROPIC_AUTH_TOKEN={token}\nHOST=127.0.0.1\nPORT=18082\n')
base=Path(sys.argv[1]).resolve()
cmd=[str(base/'runtime/pythonw.exe'),'-IB',str(base/'desktop.py')] if os.name=='nt' else [str(base/'Contents/MacOS/FCC')]
p=subprocess.Popen(cmd,env=dict(os.environ,HOME=str(home),USERPROFILE=str(home),CFFIXED_USER_HOME=str(home)))
print('Started',p.pid,home,flush=True)
def request(path,obj=None,method='GET'):
    req=urllib.request.Request('http://127.0.0.1:18082'+path,method=method,headers={'Content-Type':'application/json','x-api-key':token,'x-fcc-workspace':'1'},data=json.dumps(obj).encode() if obj else None)
    with urllib.request.urlopen(req,timeout=10) as r:
        return r.read()
try:
    for i in range(120):
        if p.poll() is not None: raise RuntimeError('Launcher exited')
        try: request('/api/status');break
        except OSError: time.sleep(.4)
    for endpoint in ['/api/status','/api/config','/api/system-prompt','/api/generation-settings','/workspace','/dashboard','/api/workspace/profiles','/v1/models']:
        assert request(endpoint)
        print(endpoint,'OK',flush=True)
    request('/api/system-prompt',{'mode':'custom','custom_prompt':'FCC_TEST_PROMPT'},'PUT')
    request('/api/generation-settings',{'enabled':True,'temperature':0.3},'PUT')
    body=dict(model='sonnet',messages=[dict(role='user',content='hello')])
    assert json.loads(request('/v1/messages/count_tokens',body,'POST'))['input_tokens']>0
    assert b'FCC_OK' in request('/v1/messages',dict(body,max_tokens=50,stream=True),'POST')
    cli=os.environ.get('FCC_TEST_CLAUDE')
    if cli and sys.platform=='darwin':
        cli=Path(cli).expanduser().resolve(strict=True)
        project=home/'Project Atlas'
        project.mkdir()
        (home/'bin').mkdir()
        shim=home/'bin'/'claude'
        shim.write_text('''#!/bin/sh
set -eu
test "$PWD" -ef "$HOME/Project Atlas" || exit 91
test "$ANTHROPIC_BASE_URL" = "http://127.0.0.1:18082" || exit 92
test -n "$ANTHROPIC_AUTH_TOKEN" || exit 93
exec "$FCC_TEST_CLAUDE" -p --model sonnet --no-session-persistence 'Reply FCC_OK'
''')
        shim.chmod(0o700)
        engine=base/'Contents/Resources/engine'
        env=dict(PATH=str(home/'bin')+':/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin',
                 HOME=str(home),CFFIXED_USER_HOME=str(home),CLAUDE_CONFIG_DIR=str(home/'.claude'),
                 FCC_TEST_CLAUDE=str(cli),LANG='en_US.UTF-8',NO_PROXY='localhost,127.0.0.1',
                 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1',DISABLE_AUTOUPDATER='1')
        result=subprocess.run([engine/'runtime/bin/python3.14','-IB',engine/'desktop.py','client',project],
                              env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=90)
        assert result.returncode==0 and b'FCC_OK' in result.stdout, f'Client returned {result.returncode}'
        print('Mac client helper, project, real Claude Code and routed response OK',flush=True)
    time.sleep(2)
    assert p.poll() is None
    print('Stream and launch verified',flush=True)
    if os.name=='nt':
        import ctypes
        assert ctypes.windll.user32.FindWindowW(None,'FCC Studio')
    if len(sys.argv)>2: time.sleep(int(sys.argv[2]))
finally:
    if (data/'startup.log').exists(): print((data/'startup.log').read_text()[-1200:].replace(token,'[redacted]'))
    if os.name=='nt':
        import ctypes
        h=ctypes.windll.user32.FindWindowW(None,'FCC Studio')
        if h: ctypes.windll.user32.PostMessageW(h,16,0,0)
        else: subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'])
    else: p.terminate()
    p.wait(timeout=15)
