from pathlib import Path
VERSION = Path(__file__).with_name('VERSION').read_text('ascii').strip()
REPO = 'Shallie-ctrl/CCU-Fleet-Planner'

def install_path(home):
    import os
    pointer=home/'installation.json'
    if pointer.exists():
        import json
        dest=Path(json.loads(pointer.read_text('utf8'))['path'])
        if not dest.is_absolute() or dest==Path(dest.anchor):
            raise ValueError('Installationspfad ungültig')
        return dest.resolve()
    local=Path(os.environ['LOCALAPPDATA'])
    old=local/'CCU Fleet Planner'
    return (old if (old/'FleetPlanner.exe').is_file() else local/'CLIN'/'CCU Fleet Planner').resolve()
