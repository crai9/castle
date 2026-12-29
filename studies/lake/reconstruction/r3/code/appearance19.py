"""Stone exposed to run-off beside the north caps. Retain the inherited metre UVs, mark a source swatch.
Lead cames follow the cut glass. A glow local to the upper warm pane is positioned in world metres."""
import bpy
from appearance10 import configure as first
from math import exp
def node(m,k,x=0,y=0):
 w=m.node_tree.nodes.new('ShaderNode'+k)
 w.location=(x,y)
 return w
def plug(m,socket,val):
 if isinstance(val,bpy.types.NodeSocket):m.node_tree.links.new(val,socket)
 else:socket.default_value=val
def op(m,t,*args,x=0,y=0):
 n=node(m,'Math',x,y);n.operation=t
 for v,s in zip(args,n.inputs):plug(m,s,v)
 return n.outputs['Value']
def vv(m,t,a,b,x,y):
 n=node(m,'VectorMath',x,y);n.operation=t
 plug(m,n.inputs[0],a);plug(m,n.inputs[1],b)
 return n.outputs['Value' if t=='DISTANCE'else'Vector']
def noise(m,u,f,detail,x,y):
 n=node(m,'TexNoise',x,y)
 plug(m,n.inputs[0],u);n.inputs['Scale'].default_value=f;n.inputs['Detail'].default_value=detail
 return n.outputs['Fac']
def tonal(m,u,knots,x,y):
 r=node(m,'ValToRGB',x,y)
 first,last=r.color_ramp.elements
 first.position=knots[0][0];first.color=(*knots[0][1],1.)
 last.position=knots[-1][0];last.color=(*knots[-1][1],1.)
 for k,c in knots[1:-1]:r.color_ramp.elements.new(k).color=(*c,1.)
 plug(m,r.inputs[0],u);return r.outputs['Color']
def mix(m,a,b,weight,x,y,method='MIX'):
 n=node(m,'MixRGB',x,y);n.blend_type=method
 for socket,val in zip(n.inputs,[weight,a,b]):plug(m,socket,val)
 return n.outputs['Color']
def setbump(m,b,h,scale=.003):
 n=node(m,'Bump',-223,-417);n.inputs['Distance'].default_value=scale;n.inputs['Strength'].default_value=.324
 plug(m,n.inputs['Height'],h);plug(m,b.inputs['Normal'],n.outputs['Normal'])
def configure(mat,palette):
 basic=first(mat,palette)
 def material(k,grey):
  col={'cames':(.124,.097,.076),'lanternLight':(.224,.138,.081),'roseGrey':(.163,.129,.116),'azure':(.109,.189,.237),'slateTawny':(.108,.095,.077),'slateDark':(.088,.079,.072),'slatePale':(.128,.122,.107)}
  if k not in col:return basic(k,grey)
  if grey:return basic('slate' if k.startswith('slate')else 'glass',True)
  db=bpy.data.materials;name='R3 • '+k
  if name in db:return db[name]
  m=db.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF')
  u=node(m,'TexCoord',-1587,97).outputs['Object']
  rgb=col[k];m.diffuse_color=(*rgb,1.);src=b.inputs
  tex=noise(m,u,4.11,3.6,-927,137)
  amt=.488 if k in ('azure','roseGrey','lanternLight')else .427
  tone=tonal(m,tex,[(.255,[c*(1.-amt)for c in rgb]),(.79,[c*(1.+amt) for c in rgb])],-523,166)
  plug(m,src['Base Color'],tone)
  if k.startswith('slate'):
   src['Roughness'].default_value=.627
   setbump(m,b,noise(m,u,45.,3.3,-716,-401),.003)
  elif k=='cames':
   src['Roughness'].default_value=.55;src['Metallic'].default_value=.63
  else:
   src['Metallic'].default_value=.392;src['Roughness'].default_value=.251
   src['Transmission Weight'].default_value=.128;src['Coat Weight'].default_value=.21
   src['Coat Roughness'].default_value=.297
   setbump(m,b,noise(m,u,14.1,3.8,-711,-443),.004)
   src['Emission Color'].default_value=((.389,.556,.658,1.)if k=='azure' else (1.,.483,.181,1.))
   if k!='lanternLight':
    src['Emission Strength'].default_value=.072 if k=='azure'else .039
   else:
    # A single pool of amber in upper bay seven. The remaining window still reads as neutral glass.
    dist=vv(m,'DISTANCE',u,(22.198,121.247,95.835),-1334,-920)
    dist2=op(m,'MULTIPLY',dist,dist,x=-1149,y=-914)
    def halo(spread,strength,y):
     e=op(m,'DIVIDE',dist2,-spread,x=-961,y=y)
     return op(m,'MULTIPLY',op(m,'EXPONENT',e,x=-770,y=y),strength,x=-586,y=y)
    x=op(m,'ADD',halo(.035,3.68,-881),halo(.283,.357,-1098),x=-406,y=-955)
    plug(m,src['Emission Strength'],op(m,'ADD',x,.073,x=-221,y=-997))
  return m
 return material
def blocks(old,trim):
 # Only on new geometry. Copy the packed study graphs, leaving earlier models and shared materials intact.
 name='R3 • Weathered '+old.name
 if name in bpy.data.materials:return bpy.data.materials[name]
 m=old.copy();m.name=name
 bs=next(s for s in m.node_tree.nodes if s.type=='BSDF_PRINCIPLED')
 i=bs.inputs['Base Color'];base=i.links[0].from_socket if i.links else tuple(i.default_value)
 offset=(int(bs.location.x),int(bs.location.y+790))
 X,Y=offset
 pos=node(m,'TexCoord',X-1857,Y).outputs['Object']
 streaks=vv(m,'MULTIPLY',pos,(3.532,3.532,.318),X-1651,Y)
 drips=noise(m,streaks,2.67,3.,X-1432,Y)
 weather=tonal(m,drips,[(.196,(.335,.247,.172)),(.486,(.963,.889,.787)),(.837,(1.149,1.082,.96))],X-1084,Y+132)
 coal=noise(m,pos,2.436,4.3,X-1533,Y+468)
 buff=tonal(m,coal,[(.211,(.264,.202,.146)),(.643,(.456,.404,.321)),(.833,(.551,.495,.411))],X-1236,Y+479)
 sand=mix(m,base,buff,.556 if not trim else .591,X-829,Y+628)
 sand=mix(m,sand,weather,.533 if not trim else .217,X-604,Y+438,'MULTIPLY')
 sand=mix(m,sand,(1.248,1.274,1.243,1.),.77,X-357,Y+252,'MULTIPLY')
 plug(m,i,sand)
 if bs.inputs['Normal'].links:
  s=bs.inputs['Normal'].links[0].from_node
  if s.type=='BUMP':s.inputs['Strength'].default_value*=.68
 return m
def weather(apply):
 def decorate(s,d,stem,spec,grey):
  ret=apply(s,d,stem,spec,grey)
  if not grey:
   for k in list(spec['additions']):
    if not k.startswith(('R3_Range_','R3_IvyGallery_','R3_Landing_','R3_SouthRange_','R3_Clerestory_','R3_S04_','R3_Cowl_','R3_Flue_','R3_Chimes_','R3_S05_','R3_Flanker_','R3_S06_','R3_Rotunda_','R3_Small_','R3_RoundLink_','R3_EastGable_','R3_Hearth_')):continue
    slots=s.objects[k].data.materials
    for i,m in enumerate(slots):
     if m.name in ('MAT_Greybox_Stone_Trim','MAT_Greybox_Stone_Warm','Rear_Coping'):
      slots[i]=blocks(m,m.name!='MAT_Greybox_Stone_Warm')
  bpy.context.view_layer.update()
  return ret
 return decorate
