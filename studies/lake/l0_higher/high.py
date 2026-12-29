import sys
sys.path.append('../l0')
import fit as fx
import numpy as np
fx.W,fx.H=7196,3272
fx.C=np.array([3598,1636])
low=fx.obs.copy()
fx.obs=np.array([[4219,270],[4349,231],[4606,298],[4753,260],[4905,326],[5141,313],[5138,450],[5366,450],[4465,249],[4899,310],[5001,8],[5869,344],[5883,685],[6073,740],[6249,690],[4220,733],[6765,1442],[6146,1305],[7080,1203],[3650,754],[3544,304],[3544,304],[3544,304],[5940,790],[4730,888]],float)
from fit import *
D=Path('../l0')
def geometry(layout=False):return dict(np.load(D/('measure/layout.npz' if layout else 'frozen/before/geometry.npz')))
orig=get(D/'lake-camera.json')
pl=np.array(orig['camera']['params'])
def Lproject(p,b):
 o,A,F=camera(p)
 v=(b-o)@A.T
 return np.array([3710,1696])+p[5]*7420/36*v[...,:2]/v[...,2,None]
def Lray(p,u,v):
 o,A,F=camera(p)
 return ((u-3710)*36/(7420*p[-1])*A[0]+(v-1696)*36/(7420*p[-1])*A[1]+A[2])
if __name__=='__main__':
 for reg in ['free',(1600,20),(1450,25),(1700,10)]:
  for mode in ('core','west','tips'):
   print(reg,mode,'x y z bearing pitch lens | horizon | rms test | gate watch bastion')
   for ll in [21,26,30,35,40,45,55,70,None]:
    p=fit(ll,reg,mode)
    print(' '.join('%5.1f'%k for k in p),'| %4d |'%horizon(p),'%3.0f %3.0f'%(scores(p)[0],rms(error(p)[8:15])),pred(p)[16:19].round().astype(int).ravel())
