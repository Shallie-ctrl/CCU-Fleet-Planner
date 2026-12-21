"""Offline recovery of a local snapshot with preflight and safety copy."""
import os,shutil,tempfile,ctypes
from pathlib import Path
import updater,chains

def restore(path,backup,probe):
    if not backup.is_file() or backup.resolve().parent!=(path.parent/'Backups').resolve():
        raise ValueError('Nur eine lokale Sicherung auswählen')
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        tmp=Path(tmp)
        candidate=tmp/'planner.sqlite'
        shutil.copyfile(backup,candidate)
        probe(tmp)
        # Probe writes test data to its own copy. Never restore that copy.
        if path.exists():chains.snapshot(path,True)
        if any(Path(str(path)+suffix).exists() for suffix in ('-wal','-shm','-journal')):
            raise RuntimeError('Datenbank noch aktiv oder nicht sauber geschlossen')
        shutil.copyfile(backup,candidate)
        candidate.replace(path)

def main():
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateEventW.restype=ctypes.c_void_p
    guard=kernel.CreateEventW(None,False,False,'Local\\CCU02Open')
    if not guard or ctypes.get_last_error()==183:raise RuntimeError('Planer im Tray beenden')
    home=Path(os.environ.get('CCU_HOME') or Path.home()/'.ccu-fleet')
    backups=sorted((home/'Backups').glob('*.sqlite'),key=lambda p:p.stat().st_mtime,reverse=True)
    print('Datenordner:',home)
    for i,b in enumerate(backups,1):print(i,b.name)
    if not backups:return print('Keine Sicherungen vorhanden.')
    n=input('Nummer zum Wiederherstellen oder Enter zum Abbrechen: ')
    if not n.isdecimal() or not 1<=int(n)<=len(backups):return
    if input('Aktuellen Stand sichern und ersetzen? JA eingeben: ')!='JA':return
    restore(home/'planner.sqlite',backups[int(n)-1],lambda tmp:updater.probe(updater.ROOT,tmp))
    print('Sicherung wiederhergestellt.')
if __name__=='__main__':main()
