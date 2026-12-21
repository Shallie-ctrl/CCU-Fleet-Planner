"""Offline diagnostic summary. No web server or changes to the user profile."""
from pathlib import Path
import json
import updater

def report(home):
    print('CCU Fleet Planner',updater.VERSION)
    try:print('Paket geprüft:',len(updater.verify(updater.ROOT)),'Dateien')
    except Exception as exc:print('Paket prüfen:',exc)
    print('Update-Journal offen:',(home/'update-journal.json').exists())
    print('Letzter Stand:')
    try:
        data=json.loads((home/'last-update.json').read_text('utf8'))
        for key in ('previous','version','status','reason'):print(key,data.get(key,''))
    except (OSError,ValueError):print('Kein lesbarer Updatebericht.')
    path=home/'updates.log'
    if path.exists():
        print('Letzte lokale Meldungen:')
        with path.open('rb') as f:
            f.seek(max(0,path.stat().st_size-12000))
            for line in f.read().decode('utf8','replace').splitlines()[-25:]:
                print(line.replace(str(home.parent),'%USERPROFILE%'))
if __name__=='__main__':report(Path.home()/'.ccu-fleet')
