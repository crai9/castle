"""Detail-only, metre-based materials for the new north ward. No changes to inherited materials."""
import bpy
def configure(mat,palette):
 def material(k,grey):
  colors={**palette,'slateSmoked':(.084,.097,.113),'slateLight':(.154,.163,.169),
          'leaded':(.111,.194,.224),'gold':(.221,.118,.073),'light':(.66,.314,.079)}
  if k not in colors:return mat(k,grey)
  if grey:return mat('slate' if k.startswith('slate')else 'glass',True)
  n='R3 • '+k;db=bpy.data.materials
  if n in db:return db[n]
  m=db.new(n);m.use_nodes=True;nodes=m.node_tree.nodes;link=m.node_tree.links.new
  b=nodes.get('Principled BSDF');i=b.inputs
  rgb=colors[k];m.diffuse_color=(*rgb,1.);i['Base Color'].default_value=m.diffuse_color
  def tex(freq,detail,x,y):
   q=nodes.new('ShaderNodeTexNoise');q.location=(x,y);q.inputs['Scale'].default_value=freq;q.inputs['Detail'].default_value=detail
   s=nodes.new('ShaderNodeTexCoord');s.location=(x-213,y)
   link(s.outputs['Object'],q.inputs['Vector'])
   return q.outputs['Fac']
  def tone(q,c,s,t):
   a=nodes.new('ShaderNodeValToRGB');a.location=(-384,353)
   x,y=a.color_ramp.elements;x.position=.223;y.position=.813
   x.color=(*[f*s for f in c],1.);y.color=(*[f*t for f in c],1.)
   link(q,a.inputs[0]);link(a.outputs['Color'],i['Base Color'])
  def relief(f,d):
   a=nodes.new('ShaderNodeBump');a.location=(-360,-362)
   a.inputs['Strength'].default_value=.366;a.inputs['Distance'].default_value=d
   link(tex(f,2.2,-611,-378),a.inputs['Height']);link(a.outputs['Normal'],i['Normal'])
  if k in ('leaded','gold','light'):
   i['Metallic'].default_value=.37 if k!='light'else .06
   i['Roughness'].default_value=.291
   i['Transmission Weight'].default_value=.164
   i['Emission Color'].default_value=(1.,.419,.086,1.) if k!='leaded'else (.63,.396,.151,1.)
   i['Emission Strength'].default_value={'leaded':.048,'gold':1.53,'light':8.4}[k]
   tone(tex(3.41,2.14,-657,360),rgb,.48,1.64)
   relief(21.84,.0035)
  elif k.startswith('slate'):
   tone(tex(3.82,3.6,-657,360),rgb,.525,1.77);relief(33.1,.005)
   i['Roughness'].default_value=.64
  else:
   i['Roughness'].default_value=.596
   tone(tex(9.3,1.8,-660,360),rgb,.36,1.73)
   if k not in ('twig','stem','tendril'):
    i['Subsurface Weight'].default_value=.073
    i['Subsurface Scale'].default_value=.0177
    i['Sheen Weight'].default_value=.046
  return m
 return material
