"""Hillside vaulted room approached over a projecting stone landing.
Local axes: u runs to viewer's right, t enters the face, z relative to threshold.
Roof and chamber behind the photographed opening are conjectural."""
from cut16 import *
from mason3 import Store,portal,arch,pi,plane
angle16=np.deg2rad(X16[2]);front16=angle16-pi/2
e16=-X16[4];side16=-7.19;east16=2.392
def walk16():
 out={}
 def path(n,a,b,m,w):
  out['postern_'+n]=dict(points=np.linspace(pos16(*a),pos16(*b),m),width=w)
 path('approach',(0.,-1.876,0.),(0.,3.51,0.),84,.472)
 path('shelter',(.23,2.347,0.),(-5.864,2.347,0.),95,.73)
 path('ledge',(-5.58,-1.162,0.),(.52,-1.162,0.),92,.618)
 return out
def build16(grey=False):
 b=Store(grey).select('Postern')
 def cub(n,x,X,y,Y,z,h,m='wall',deco=False):
  b.block(n,m,pos16((x+X)/2,(y+Y)/2,0.)[:2],z+z16,h+z16,X-x,Y-y,angle16,deco)
 def prism(n,m,profile,y,Y,deco=False):
  b.frieze(n,m,[(x,z+z16)for x,z in profile],p16,front16,-Y,-y,deco)
 def wedge(n,m,x,X,y,Y,z,h,H,deco=False):
  prism(n,m,[(x,z),(X,z),(X,H),(x,h)],y,Y,deco)
 def door(n,x,l,r,sill,height,rise,ap,glass,top,bottom=-.127):
  left,right=x-l,r-x
  half=min(left,right)
  portal(b,n,pos16(x,0,0)[:2],front16,-.866,0.,half,half,z16+bottom,z16+top,z16+sill,z16+height-rise,rise,ap,'wall',shape=.079,glass=glass,deco=(2 if glass else 1),ns=16,relief=.114,trim='trim',splay=(.045 if glass else -.033))
  if left>half+.001:cub(n,l,x-half,.004,.867,bottom,top)
  if right>half+.001:cub(n,x+half,r,.004,.867,bottom,top)
 # Deep foot set into a projecting spur, floor and exterior landing in common courses.
 cub('Foot',side16-.18,east16+.11,-2.09,4.76,-4.44,-.216,'dark')
 cub('Setts',side16-.219,east16+.156,-2.185,4.81,-.241,0.,'coping')
 # The interior sill sits 36 mm below the paved walk so player clearance is uninterrupted.
 door('Arch',0.,-3.482,1.148,-.036,X16[5],.655,1.221,None,5.191)
 door('Slit',e16,side16,-3.482,X16[7],X16[7]+X16[6],.182,.837,'glass',5.191)
 # Short flank extending on viewer's right with a weathering and a recessed slit in the return.
 cub('Return',side16,side16+.737,.863,4.785,-.03,5.247)
 cub('Return',1.138,east16,.019,4.787,-.025,5.257)
 cub('Rear',side16+.724,1.149,4.074,4.778,-.087,5.242)
 cub('Salient',1.315,east16+.28,-.473,.722,-.046,3.251)
 wedge('Salient','coping',1.238,east16+.34,-.545,.773,3.241,3.405,3.687)
 wedge('Salient','wall',1.41,east16+.042,-.192,1.17,3.226,4.123,4.855)
 # Ceiling continuous over two structural ribs. Build the curved intrados down to springing at the sides.
 for index,(x0,x1) in enumerate([(side16+.699,1.177),(-3.651,-3.339),(.756,1.052),(-6.483,-6.186)]):
  rib=index>0
  mid=2.471;span=1.617 if not rib else 1.606
  rows=[]
  for theta in np.linspace(np.pi,0,21):
   y=mid+span*np.cos(theta)
   z=3.196+1.573*np.sin(theta)-(.121 if rib else .0)
   hi=5.386 if not rib else z+.308
   rows.append([pos16(x0,y,z),pos16(x1,y,z),pos16(x1,y,hi),pos16(x0,y,hi)])
  b.layers('Vault' if not rib else 'Rib','wall' if not rib else 'trim',rows)
  if rib:
   for y in [.857,3.918]:
    cub('Respond',x0,x1,y,y+.186,-.012,3.245,'trim')
    cub('Springer',x0-.065,x1+.065,y-.046,y+.224,3.086,3.219,'coping',True)
 # Concave parapet follows the two photographed shoulders and dips in front of the turf.
 cub('Roof',side16-.02,east16+.019,.013,4.81,5.167,5.478,'wall')
 shoulder=[(side16,6.18),(-6.673,6.54),(-6.202,6.698),(-6.004,6.922),(-5.856,7.453),(-5.647,7.343),(-5.308,6.689),(-5.035,6.324),(-4.766,6.244),(-4.39,6.227),(-3.684,6.331),(-3.372,5.986),(-2.903,5.731),(-2.285,5.642),(-1.937,5.697),(-1.329,5.885),(-.937,6.002),(-.393,6.124),(.102,6.298),(.566,6.652),(.988,7.121),(1.283,6.813),(1.571,6.723),(2.392,6.385)]
 for j,((x,h),(X,H)) in enumerate(zip(shoulder,shoulder[1:])):
  wedge('Crown','wall',x,X,-.009,.682,5.17,h,H)
  prism('Copes','coping',[(x,h-.031),(X,H-.031),(X,H+.104),(x,h+.104)],-.076,.759)
  if j%2:
   cub('Keys',x-.047,x+.047,-.041,.089,5.536,max(5.61,h-.085),'trim',True)
 # Return matching the curb from above. Gutter discharges at east.
 for x,X,h in [(side16,side16+.556,6.18),(east16-.601,east16,6.385)]:
  b.layers('Haunch','wall',[[pos16(i,y,z)for i,z in [(x,5.362),(X,5.362),(X,k),(x,k)]] for y,k in [(.67,h),(1.738,5.964),(3.94,5.739),(4.787,5.697)]])
 # Gothic impost moulds, stone quoins, subtle splayed parapet cap. Keep aperture free.
 for i in (-1.,1.):
  for j in range(7):
   c=i*.698;s=(X16[5]-.655)/7.
   cub('Jamb',c-.082,c+.082,-.114,.075,s*j+.014,s*(j+1)-.006,'trim'if j%2 else'coping',True)
  cub('Impost',i*.735-.092,i*.735+.092,-.164,.069,X16[5]-.742,X16[5]-.62,'coping',True)
 # Landing edge is low in the centre and cut back toward the door.
 cub('Kerb',side16-.144,-2.145,-2.194,-1.914,-.021,.281,'wall')
 cub('KerbCap',side16-.176,-2.108,-2.22,-1.872,.264,.391,'coping',True)
 cub('Kerb',side16-.082,side16+.277,-2.15,-.014,-.013,.944,'wall')
 cub('KerbCap',side16-.126,side16+.299,-2.173,-.011,.921,1.051,'coping',True)
 # A single low lamp on the western ledge, matching the fire beside the slit.
 for x in [e16+1.063]:
  P=pos16(x,-.34,0.)
  for w,z,h,m in [(.16,-.025,.122,'dark'),(.083,.117,.298,'trim'),(.117,.298,.341,'coping'),(.077,.33,.561,'ember'),(.123,.559,.59,'coping')]:
   b.cyl('Lanterns',m,P[:2],z16+z,z16+h,w,N=8,decor=True)
  b.cyl('Lanterns','trim',P[:2],z16+.59,z16+.703,.109,.018,8,decor=True)
 return b
if __name__=='__main__':
 g=build16().model()
 print(g['names'],g['v'].min(0),g['v'].max(0))
 print(model15.wall.fraction14(g,walk16()))
