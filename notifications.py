import os,subprocess,base64,json,time,threading,webbrowser,traceback
from pathlib import Path

def money(n):
    return f'{n/100:.2f} $'.replace('.',',')

def improvement(before,after):
    old={(x['src'],x['dst'],x['cents']) for x in before['path'] if x['wb']} if before else set()
    new=[x for x in after['path'] if x['wb'] and x['kind']!='Hangar' and (x['src'],x['dst'],x['cents']) not in old]
    x=new[-1] if new else after['path'][-1]
    return dict(title='Warbond für deine Flotte' if new else 'Neue Flottenplanung',
        route=' → '.join(filter(None,[x['src'],x['dst']])),ship=x['dst'],
        saving=money(before['cash']-after['cash'])+' weniger für die Flotte' if before else 'Neue vollständige Kette',
        cost=('Upgrade' if x['src'] else 'Basis')+' · '+money(x['cents'])+' netto · Schätzung',
        button='Angebot ansehen' if new else 'Plan öffnen',
        key=[x['src'],x['dst'],after['cash']],time=int(time.time()*1000))

def demo():
    return dict(title='Neues Warbond-Angebot',ship='Galaxy',route='Starlancer TAC → Galaxy',
        saving='35,00 $ zusätzliche Ersparnis',cost='Upgrade-Kosten · 5,00 $',button='Vorschau schließen')

def show(root,home,model,address,event,demo=False,postpone=None):
    def run():
        try:
            env=dict(os.environ,CLIN_DATA=json.dumps(dict(event,img=model['pics'].get(event['ship'],''),demo=demo)))
            cmd=(root/'popup.ps1').read_text('utf8')
            ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
            p=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-STA','-EncodedCommand',
                base64.b64encode(cmd.encode('utf-16le')).decode()],env=env,cwd=home,
                creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=45)
            if p.returncode:
                raise RuntimeError(p.stderr[:1500])
            if b'LATER' in p.stdout and postpone:postpone()
            if b'OPEN' in p.stdout and not demo:
                from urllib.parse import quote
                if event.get('update'):
                    import desktop
                    desktop.show(root,home,address,'#updates')
                else:
                    import desktop
                    desktop.show(root,home,address,'#ship='+quote(event['ship'],safe=''))
        except Exception:
            (home/'popup.log').write_text(traceback.format_exc(),encoding='utf8')
    threading.Thread(target=run,daemon=True).start()

def brand_tray(root):
    """Update the icon of the original 0.4 launcher after its window appears."""
    import ctypes as c
    from ctypes import wintypes as w
    class Icon(c.Structure):
        _fields_=[('size',w.DWORD),('window',w.HWND),('id',w.UINT),('flags',w.UINT),
                  ('callback',w.UINT),('icon',w.HICON),('tip',w.WCHAR*128),
                  ('state',w.DWORD),('mask',w.DWORD),('info',w.WCHAR*256),
                  ('timeout',w.UINT),('title',w.WCHAR*64),('infoFlags',w.DWORD),
                  ('guid',c.c_byte*16),('balloon',w.HICON)]
    u=c.windll.user32
    u.FindWindowW.restype=w.HWND
    u.LoadImageW.restype=w.HICON
    icon=u.LoadImageW(None,str(root/'CCU_Fleet_Planer.ico'),1,16,16,16)
    if not icon:return
    try:
        for _ in range(20):
            hwnd=u.FindWindowW('CCU02','Fleet')
            if hwnd:
                pid=w.DWORD()
                u.GetWindowThreadProcessId(w.HWND(hwnd),c.byref(pid))
                if pid.value==os.getppid():
                    data=Icon(c.sizeof(Icon),hwnd,1,6,0,icon,'CCU Fleet Planner by CLIN · '+__import__('version_info').VERSION)
                    if c.windll.shell32.Shell_NotifyIconW(1,c.byref(data)):break
            time.sleep(.2)
    finally:u.DestroyIcon(w.HICON(icon))
