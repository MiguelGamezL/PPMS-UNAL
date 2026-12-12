import json,os,sys,zipfile
from pathlib import Path
repo=Path(__file__).parent.resolve()
import tempfile
os.environ['MPLBACKEND']='Agg'
tmp=tempfile.TemporaryDirectory()
os.chdir(tmp.name)
for name in ['*4_Hall*ipynb','*2_VSM*ipynb','*5_Thermo*ipynb']:
 p=next(repo.glob(name))
 ns={}
 for i,c in enumerate(json.loads(p.read_text(encoding='utf8'))['cells']):
    if c['cell_type']=='code':
        exec(compile(''.join(c['source']),p.name+':'+str(i),'exec'),ns)
 with zipfile.ZipFile(ns['paquete']) as z:
    assert z.testzip() is None and len(z.namelist())>=5
 print(p.name,'OK')
 ns['plt'].close('all')

os.chdir(repo)
tmp.cleanup()
