"""One WPF host per running planner. Keep the local URL out of command lines."""
import os,subprocess,threading,base64,time
_proc=None
_stopping=False
_lock=threading.Lock()
def show(root,home,address,fragment=''):
    global _proc
    with _lock:
        if _stopping or os.name!='nt':return
        if _proc is not None and _proc.poll() is None:
            _proc.stdin.write((fragment+'\n').encode('ascii'))
            _proc.stdin.flush()
            return
        ps=os.path.join(os.environ['SystemRoot'],'System32','WindowsPowerShell','v1.0','powershell.exe')
        bootstrap="& ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $env:CLIN_ROOT 'desktop.ps1'))))"
        with open(home/'desktop.log','wb') as log:
            _proc=subprocess.Popen([ps,'-NoProfile','-NonInteractive','-STA','-EncodedCommand',
                base64.b64encode(bootstrap.encode('utf-16le')).decode()],cwd=home,
                env=dict(os.environ,CLIN_ROOT=str(root),CLIN_HOME=str(home),CLIN_URL=address+fragment),
                stdin=subprocess.PIPE,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
def stop():
    global _stopping
    with _lock:
        _stopping=True
        if _proc is not None and _proc.poll() is None:
            try:_proc.stdin.close()
            except OSError:pass
            try:_proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                # Only the WPF child launched by this instance.
                _proc.terminate()
                _proc.wait(timeout=10)
