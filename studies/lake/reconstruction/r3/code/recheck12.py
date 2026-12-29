from recheck11 import *
from bench12 import postSite,bearing
import check8
from night12 import survey
check8.bear['R3_GardenWard_Plinth']=('R3_GardenWard_Foot',)
def validate12(folder,seq,coasts=True):
 d=R/folder
 roof=read(d/'design.json')
 site=np.array(roof['garden'])
 g=detail(folder)
 for grey in [True,False]:
  t=detail(folder,grey)
  reportPath=d/('layout-garden.json'if grey else 'after/geometry-garden.json')
  r=bearing(t,site,True)
  assert r['bad']==0 and min(r['soil'])>0
  # The 3D foot and entrance are measured over the entire aperture and both tread edges.
  base=t['v'][indices(t,'R3_GardenWard_EastJamb')]
  pre=base-site[:3]
  r['aperture']=2*min(abs(pre[:,1]))
  r['head']=t['v'][indices(t,'R3_GardenWard_Lintel')][:,2].min()-base[:,2].min()
  assert r['aperture']>2.28 and r['head']>3.25
  journal=read(d/('layout-walk.json'if grey else 'after/placement-checks.json'))
  stats=(journal['gallery']if grey else journal)['garden_passage']
  assert stats['samples']==483 and not stats['misses'] and not stats['centre_obstacles'] and not stats['headroom'] and stats['max_abs_dz']<.001
  dump(reportPath,r)
 readymodel(folder)
 keep9(folder)
 for grey in [True,False]:easternchecks(detail(folder,grey),d,grey)
 measure10(folder)
 report(seq)
 night=survey(g,TEST,folder)
 dump(d/'after/night-transfer.json',night)
 if coasts:
  install();record9(seq)
if __name__=='__main__':
 args=sys.argv[1:]
 validate12(args[-1],['J','Shore7','Court7','Lantern7','Ridge9','Quay9B','Gallery10','Gate11']+args,'quick'not in sys.argv)
