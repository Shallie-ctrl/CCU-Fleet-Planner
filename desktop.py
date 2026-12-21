"""One WPF host per running planner. Keep the local URL out of command lines."""
import os,subprocess,threading,base64,time
_proc=None
_lock=threading.Lock()
def show(root,home,address,fragment=''):
    global _proc
    with _lock:
        if os.name!='nt':return
        if _proc is not None and _proc.poll() is None:
            _proc.stdin.write((fragment+'\n').encode('ascii'))
            _proc.stdin.flush()
            return
        ps=os.path.join(os.environ['SystemRoot'],'System32','WindowsPowerShell','v1.0','powershell.exe')
        bootstrap="& ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $env:CLIN_ROOT 'desktop.ps1'))))"
        with open(home/'desktop.log','wb') as log:
            _proc=subprocess.Popen([ps,'-NoProfile','-NonInteractive','-STA','-EncodedCommand',
                base64.b64encode(bootstrap.encode('utf-16le')).decode()],cwd=root,
                env=dict(os.environ,CLIN_ROOT=str(root),CLIN_HOME=str(home),CLIN_URL=address+fragment),
                stdin=subprocess.PIPE,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
def stop():
    with _lock:
        if _proc is not None and _proc.poll() is None:
            _proc.stdin.close()
            try:_proc.wait(3)
            except subprocess.TimeoutExpired:_proc.terminate()
