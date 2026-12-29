"""Leave both historical estimators in the viewer. Matched camera9 pairs add the western sightline test."""
from view13 import *
from camera15 import pairs15
import view13
extra15=['lowfixed','highfixed','lowcore','highcore']
def setup15():
 install10()
 pairs=pairs15()
 for key in extra15:
  n='low'if key.startswith('low')else'high'
  tag='recommended'if key.endswith('fixed')else'core'
  gate[key]=pairs[tag][n];namebase[key]=n
  names5[key]=n.capitalize()+' lake · '+('station held' if tag=='recommended' else 'sightline')
def render15(folder,extra=False):
 setup15()
 check=extra15 if extra else locked+['wide','ivy','close','autumn','up','low','high','34','36','37']+list(gate)
 for kind in ['solid','grey']:ss.drawset(folder,kind,check)
 vegetated(folder,check)
def transfer15(seq):
 from assay13 import shoredata13
 setup15()
 for k in extra15:
  if k not in view13.extra13:view13.extra13.append(k)
 shoredata13(seq)
