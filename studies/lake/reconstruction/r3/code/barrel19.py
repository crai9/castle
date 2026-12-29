"""The returned service gable and the cap above the earlier wall remain a separate, removable hypothesis."""
from landing19 import *
stack19=np.array([-.372,157.192,70.847]);ridge19=np.array([11.493,159.056,70.798])
def stackwork19(b):
 b.select('Hearth')
 p=stack19[:2];a=np.deg2rad(14.)
 # Rise from the coping over the old wall. Two tapered brick flues on a common base.
 b.block('Shoe','dark',p,65.952,67.233,.968,1.301,a,False,(.95,.92))
 b.block('Breast','wall',p,67.233,69.834,.882,1.158,a)
 b.block('Course','trim',p,69.834,70.058,1.018,1.324,a)
 for sign in (-1,1):
  q=p+plane(a)[1]*sign*.287
  b.block('Pot','wall',q,70.058,70.618,.519,.422,a)
  b.block('Pot','coping',q,70.618,70.749,.626,.504,a)
  b.block('Pot','dark',q,70.749,stack19[2],.517,.391,a)
  b.block('Pot','trim',q,70.721,70.768,.655,.523,a,True)
def court19(b):
 b.select('EastGable')
 # The side next to the much higher longitudinal arcade has the shorter pitch.
 # Its entrance is on the lower southern platform, kept away from the winter switchback.
 x0,x1=7.594,12.143;y0,y1=153.387,158.822;z=65.312;r=68.671
 p=np.array([(x0+x1)/2,(y0+y1)/2])
 w=x1-x0;L=y1-y0
 b.block('Foot','dark',p,61.228,z-.115,w+.167,L+.179)
 b.block('Threshold','stone',p,z-.115,z,w+.317,L+.318)
 for sign in [-1.,1.]:
  a=pi/2*sign
  for j in range(3):
   # north lancet triplet and a service door under the gable on the south
   y=p[1]+sign*(L*.5-.55)
   d=sign<0 and j==1
   xy=np.array([p[0]+w/3*(j-1),y])
   portal(b,'Gables',xy,a,0.,.55,w/6,w/6,z-.023,r,z if d else z+.681,67.514 if d else 67.314,.54 if d else .677,1.287 if d else .822,shape=.416,glass=None if d else 'recess',deco=1,windows=1 if d else 2)
   if d:
    b.block('Door','oak',xy+plane(a)[0]*.05,z,z+2.176,.091,1.274,a,True)
  xx=ridge19[0]-p[0]
  b.frieze('Attic','wall',[(-w/2,r),(w/2,r),(-xx*sign,70.68)],p,a,L/2-.512,L/2)
  b.block('Walls','wall',[p[0]+sign*(w/2-.281),p[1]],z,r,.563,L-1.088)
  b.block('Cornice','coping',[p[0]+sign*(w/2-.259),p[1]],r-.183,r,.694,L+.11)
 # The slate bedding and the two metal verge strips meet at a continuous lead ridge.
 b.block('Loft','wood',p,r-.146,r,w,L)
 for side,edge in [(-1,7.405),(1,12.278)]:
  z0=68.681;z1=ridge19[2];h=ridge19[0]
  b.frieze('Slate','slate',[(edge,z0-.112),(h,z1-.108),(h,z1),(edge,z0)],np.zeros(2),-pi/2,-ridge19[1],-y0+.093)
  b.rod('Verge','lead',[edge,159.056,z0],[h,159.056,z1],.065,n=6)
  for j in range(1,9):
   t=j*.109
   q=edge*(1-t)+h*t;z2=z0*(1-t)+z1*t
   b.rod('Verge','slateSmoked',[q,y0,z2],[q,159.056,z2],.034,n=5)
 b.rod('Ridge','lead',[h,y0-.15,z1],[h,159.056,z1],.092,n=9)
 # Small stone approach. One step change per 0.36 m tread.
 for i in range(8):
  h=z-1.298/8*(i+1)
  b.block('Stooping','stone',[p[0],y0-.157-(i+.5)*.321],62.,h,1.683,.321)
def additions19(grey):
 b=Store(grey);stackwork19(b);court19(b);hearthroof19(b)
 return b
def testwing19(g):
 t=combine(g,additions19(False).model())
 c=pairs15()['core']
 exposed19(t,c)
 for k in 'NU':
  n=orig13[k];diag(t,'wing19',n,c[n],711,boxes19[k])
 topmap(t,'wing19',[0.,18.,146.,164.],31)
 return t
def terminal19(t):
 s=Field(t,lambda k:k in ['P3_RetainingWalls','STR_RearHighRetaining'])
 key='R3_Hearth_Shoe'
 q=t['v'][indices(t,key)];q=q[q[:,2]<66.]
 print('hearth',s(q)-q[:,2])
 for name in ['R3_EastGable_Foot','R3_RoundLink_SpringPier','R3_Small_Foot','R3_Rotunda_Foot']:
  q=t['v'][indices(t,name)];q=q[q[:,2]<q[:,2].min()+.001]
  h=Field(t,bed)(q)-q[:,2]
  print(name,h.min(),h.max())
def hearthroof19(b):
 b.select('Hearth')
 p=stack19[:2]
 u=unit(small19-p);t=np.array([-u[1],u[0]]);phi=atan2(u[1],u[0]);ll=np.linalg.norm(small19-p)-2.217
 # The existing 66.94 m upper wall carries most of the stack. A stone return
 # braces the inner shoulder and brings the eaves to the small octagon.
 spanwall(b,p+u*.468,p+u*(ll-.066),62.044,66.881,2.663,'wall','Return')
 spanwall(b,p-.53*u,p+u*ll,66.746,67.109,3.175,'coping','Eave')
 b.frieze('Gable','wall',[(-1.393,67.109),(1.393,67.109),(0,68.869)],p,phi,-.473,ll-.037)
 for sign in [-1.,1.]:
  b.frieze('GableRoof','slate',[(0,68.808),(1.634*sign,66.967),(1.634*sign,67.104),(0,68.96)],p,phi,-.731,ll+.038)
  b.rod('Trim','lead',xyz(p-u*.751,68.905),xyz(p-u*.751+t*sign*1.633,67.032),.076,n=6)
  for j in range(1,7):
   off=j/7
   d=p+t*sign*off*1.634
   h=68.965-1.854*off
   b.rod('Trim','slateSmoked',xyz(d-u*.736,h),xyz(d+u*(ll+.038),h),.032,n=5)
 b.rod('Trim','lead',xyz(p-u*.715,68.945),xyz(p+u*(ll+.034),68.945),.078,n=6)
if __name__=='__main__':
 t=testwing19(test19());terminal19(t)
 from winter11 import treads
 print(treads(t))
