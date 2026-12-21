from pathlib import Path
import tempfile,hashlib,zipfile,os,sys
import updater,delivery
def build():
    path=updater.ROOT.parent/('CCU_Fleet_Planner_'+delivery.VERSION+'_Win64.zip')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for name in updater.verify(updater.ROOT):
            z.write(updater.ROOT/name,name)
    with tempfile.TemporaryDirectory() as t:
        app=Path(t)/'App'
        delivery.unpack(path,app,delivery.VERSION)
        for i in range(3):
            updater.probe(app,Path(t)/'Profile',None if os.name=='nt' else sys.executable)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    Path(str(path)+'.sha256').write_text(digest+'  '+path.name+'\n')
    print(path,digest)
if __name__=='__main__':build()

