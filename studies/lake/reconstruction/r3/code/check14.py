"""Reopen, measure structural additions on both models, repeat the existing integration checks."""
from assay13 import validate13,shoredata13
from shots14 import *
def check14(folder='Ward14',baseline='Loch13',test=True,coast=True):
 seq=list(read(V/'fit/anchors.json')['low'])
 if folder not in seq:seq.append(folder)
 assess14(folder,baseline,test)
 validate13(folder,seq,False)
 if coast:shoredata13(seq)
 print('complete checks',folder,flush=True)
if __name__=='__main__':check14(*sys.argv[1:])
