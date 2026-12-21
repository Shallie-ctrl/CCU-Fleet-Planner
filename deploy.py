"""Publish only the reviewed project tree. No GitHub token is stored here."""
import json, os, re, subprocess, sys, time, traceback
from pathlib import Path
from delivery import version
from version_info import VERSION, REPO

ROOT = Path(__file__).resolve().parent
BASE = '0.5.0-beta.4.2'
TEST = '0.5.0-beta.4.3'
URL = 'https://github.com/'+REPO
os.chdir(ROOT)

def require(condition, msg):
    if not condition:
        raise RuntimeError(msg)

def run(*args):
    p = subprocess.run(args, stdout=subprocess.PIPE, encoding='utf8', errors='replace')
    require(p.returncode == 0, 'Fehler bei '+str(args[0])+' '+str(args[1])+' '+p.stdout[:400])
    return p.stdout.strip()

def audit():
    names = set(Path('public.txt').read_text('utf8').splitlines())
    version(VERSION)
    require(not VERSION.startswith('v'), 'VERSION ohne v angeben')
    for n in names:
        p = Path(n)
        require(re.fullmatch(r'[\w./-]+',n) and p.resolve()==ROOT/n and p.is_file()
                and p.resolve().is_relative_to(ROOT) and not p.is_symlink()
                and p.suffix.lower() not in {'.db','.sqlite','.log','.pem','.key','.pfx','.env'}
                and not (p.suffix.lower() in {'.zip','.dll','.exe','.pyd'} and not n.startswith('runtime/')),
                'Datei fehlt oder unsicher: '+n)
        if not n.startswith('runtime/') and p.suffix!='.ico':
            text=p.read_text('utf8')
            require(not re.search(r'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{25,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?i:[a-z]:[\\/]users[\\/]|Bearer\s+[\w.-]{24,}|data:image/webp;base64,[A-Za-z0-9]{20})',text),'Privaten Inhalt prüfen: '+n)
    require(set(Path('package.txt').read_text().splitlines()) <= names|{'FleetPlanner.exe'},'Paketliste prüfen')
    return sorted(names)

def check_release(ver):
    tag='v'+ver
    r=json.loads(run('gh','api','repos/'+REPO+'/releases/tags/'+tag))
    assets={a['name']:a for a in r['assets']}
    name='CCU_Fleet_Planner_'+ver+'_Win64.zip'
    require(not r['draft'] and r['tag_name']==tag and r['prerelease']==('-beta.' in ver)
            and all(assets[n]['state']=='uploaded' and re.fullmatch('sha256:[a-f0-9]{64}', assets[n].get('digest') or '')
                    for n in [name,name+'.sha256','manifest.json']), 'Release unvollständig')
    return r['html_url']

def deploy(test):
    names=audit()
    require(Path('.git').is_dir() and run('git','branch','--show-current')=='main','Projekt im vorbereiteten main-Ordner entpacken')
    for args in [(),('--push',)]:
        require(run('git','remote','get-url','--all',*args,'origin') in {URL,URL+'.git'},'Falsches Git-Ziel')
    require(run('gh','api','user','--jq','.login').lower()==REPO.split('/')[0].lower(),'GitHub-Konto prüfen')
    require(run('gh','repo','view',REPO,'--json','nameWithOwner','--jq','.nameWithOwner')==REPO,'Projektname prüfen')
    remote=run('git','ls-remote','--heads','origin','refs/heads/main').split()
    local=run('git','branch','--list','main','--format=%(objectname)')
    remote_sha=remote[0] if remote else ''
    if local!=remote_sha:
        require(local and run('git','show','-s','--format=%P','HEAD')==remote_sha
            and run('git','show','HEAD:VERSION')==VERSION and not run('git','status','--porcelain','--untracked-files=no')
            and set(run('git','ls-tree','-r','--name-only','HEAD').splitlines())==set(names)
            and run('git','show','-s','--format=%s','HEAD')=='CCU Fleet Planner v'+VERSION,
            'Lokaler Stand weicht von GitHub ab. Kein automatisches Überschreiben.')
        if input('Ausstehenden Push von v'+VERSION+' wiederholen? [J/N] ').strip().lower()=='j':
            return publish(local,VERSION)
        return
    require(not run('git','diff','--cached','--name-only'),'Bereits vorgemerkte Änderungen prüfen')
    require(set(run('git','ls-files').splitlines())<=set(names),'Fremde versionierte Dateien')
    v=VERSION
    if test:
        require(v==BASE and local and run('git','show','HEAD:VERSION')==BASE,'Zuerst Beta 4.2 veröffentlichen')
        check_release(BASE)
        require(not run('git','diff','--name-only'),'Offene Änderungen vor Update-Test')
        v=TEST
    if local:
        previous=run('git','show','HEAD:VERSION')
        require(version(v)>=version(previous),'Versionsnummer darf nicht sinken')
        if v==previous:
            require(not run('git','ls-remote','--tags','origin','refs/tags/v'+v),'Version bereits veröffentlicht; VERSION erhöhen')
            if not run('git','diff','--name-only','HEAD','--',*names) and set(run('git','ls-files').splitlines())==set(names):
                if input('Ausstehende Veröffentlichung fortsetzen? [J/N] ').strip().lower()=='j':
                    return publish(local,v)
                return
    require(not run('git','ls-remote','--tags','origin','refs/tags/v'+v),'Tag bereits vorhanden')
    if input('Oeffentlich auf '+REPO+' v'+v+' veroeffentlichen? [J/N] ').strip().lower()!='j':
        return
    if test:
        Path('VERSION').write_text(v+'\n',encoding='ascii')
        Path('CHANGELOG.md').write_text('## Beta 4.3\n\nUpdate-Test von Beta 4.2. Bitte Version, Hangar und gespeicherte Ketten nach dem Neustart prüfen. Keine Schemaänderung.\n',encoding='utf8')
    subprocess.run([sys.executable,'-B','-X','utf8','-m','unittest'],check=True)
    run('git','add','--',*names)
    require(set(run('git','ls-files').splitlines())==set(names),'Uploadliste stimmt nicht')
    run('git','-c','user.name=Shallie-ctrl','-c','user.email=Shallie-ctrl@users.noreply.github.com','commit','-m','CCU Fleet Planner v'+v)
    sha=run('git','rev-parse','HEAD')
    publish(sha,v)

def publish(sha,v):
    run('git','push','-u','origin','main')
    print(URL+'/actions',flush=True)
    for i in range(60):
        try:
            ids=run('gh','run','list','-R',REPO,'--commit',sha,'--event','push','--json','databaseId,workflowName','--jq','[.[] | select(.workflowName == "Windows")][0].databaseId // empty')
        except RuntimeError as exc:
            print('Workflow-Abfrage vorübergehend fehlgeschlagen:',exc,flush=True)
            ids=''
        print('Warte auf GitHub Actions (%d/60)'%(i+1),flush=True)
        if ids:
            subprocess.run(['gh','run','watch',ids,'-R',REPO,'--exit-status','--interval','10'],check=True)
            print('Geprüft:',check_release(v))
            return
        time.sleep(3)
    raise RuntimeError('Kein Workflow gefunden. GitHub Actions prüfen.')

if __name__=='__main__':
    try:
        if sys.argv[1:]==['--audit']:
            print(len(audit()),'Projektdateien geprüft')
        else:
            deploy(sys.argv[1:]==['--test-update'])
    except Exception:
        with open('deploy.log','a',encoding='utf8') as f:
            traceback.print_exc(file=f)
        traceback.print_exc()
        sys.exit(1)
