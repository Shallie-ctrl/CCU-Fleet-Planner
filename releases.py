"""Opt-in stable GitHub release notifications. Never execute remote payloads."""
import json,re,urllib.request
from urllib.parse import quote

def repository(value):
    value=value.strip()
    if value and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}',value):
        raise ValueError('GitHub als Besitzer/Projekt angeben')
    return value

def latest(repo,fetch):
    if not repository(repo):raise ValueError('Noch kein GitHub-Projekt hinterlegt')
    d=fetch('https://api.github.com/repos/'+repo+'/releases/latest')
    tag=d['tag_name']
    match=re.fullmatch(r'v?(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})\.(0|[1-9]\d{0,6})',tag)
    # A stable 0.5.0 supersedes this prerelease.
    if d.get('draft') or d.get('prerelease') or not match or tuple(map(int,match.groups()))<(0,5,0):
        return None
    return dict(tag=tag,url='https://github.com/'+repo+'/releases/tag/'+quote(tag),
        notes=' '.join((d.get('body') or '').split())[:160])

def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'CLIN-Fleet-Planner'})
    with urllib.request.urlopen(req,timeout=12) as res:
        return json.loads(res.read(4000000))

def message(info):
    return dict(title='Ein neues Update ist verfügbar',ship='',update=True,
        route='Version '+info['tag']+' steht bereit.',saving=info['notes'][:130] or 'Details auf GitHub ansehen.',
        cost='Vor der Installation wird die Datenbank gesichert.',button='Update ansehen')
