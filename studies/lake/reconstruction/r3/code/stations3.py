from space3 import *
def stations():
 q=read(A/'physical.json')['shore-low-rightCrop']
 p={k:np.array(v).round(3) for k,v in q['models'].items()}
 p.update(flanker=np.array([-12.52,164.16,103.8,2.68,7.28]),eastDome=np.array([42.22,193.46,99.52,6.6,15.59]))
 p['small']=np.array([1.28,174.45,78.91,6.12,4.94])
 cam={**poses,**{k:np.array(v)for k,v in q['cameras'].items()}}
 cam['ivy']=np.array(read(A/'ivy-ring.json')['ring']['camera'])
 cam['autumn']=np.array(read(A/'fore.json')['autumn-none-core']['pose'])
 hs=read(A/'hemisphere.json')['None']
 p.update({k:np.array(v).round(3)for k,v in hs['models'].items()})
 p['small']=np.array([4.61,158.90,76.97,6.85,5.81])
 cam['up']=np.array(hs['camera'])
 return cam,p
if __name__=='__main__':
 from north3 import *
 cam,p=stations()
 for grey in [True,False]:
  b=Store(grey);north(p,b);a=b.model();print(grey,len(a['names']),len(a['v']),len(a['f']))
