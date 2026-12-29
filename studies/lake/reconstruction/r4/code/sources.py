"""Local paths and JSON helpers. Use the archive installer for the clean source inventory."""
from pathlib import Path
import hashlib,json,shutil
root=Path(__file__).resolve().parents[4]
N=Path(__file__).resolve().parents[1]
R=N.parent/'recon3'
def sha(f):
 with open(f,'rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()
def save(f,o):
 f.parent.mkdir(exist_ok=True,parents=True)
 f.write_text(json.dumps(o,indent=1,ensure_ascii=False,allow_nan=False,default=lambda a:a.tolist())+'\n')
def read(f):return json.loads(f.read_text())
