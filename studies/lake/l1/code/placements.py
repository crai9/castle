import numpy as np
WEST={'S01':(-70.35,145.86,60.17,3.35,43.,10.),'S02':(-63.99,142.22,71.91,3.7,51.,11.5),
      'S04':(-40.06,129.2,120.64,7.35,66.,17.5),'S07':(-90.06,6.06,52.71,3.60,31.,9.3)}
def rotation(angle):
 c,s=np.cos(angle),np.sin(angle)
 return np.array([[c,-s],[s,c]])
def move_drums(v):
 u=v.copy();u[...,:2]=(v[...,:2]-[42.6,-62.])@rotation(np.radians(-38)).T+[50.,-80.]
 u[...,2]-=14.2
 return u
def gate(z):return np.where(z>29.7,29.7+(z-29.7)*.55,z)
def heights(v,group):
 # Above springings only. Do not move the bridge bearings, doors or occupied floors.
 limits={'hall':(87.1,96.8,4.5),'keep':(92.,101.95,1.5),'round':(115.,142.14,-12.),
 'tall':(115.,148.1,-5.),'clock':(88.,132.29,-16.),'east':(81.5,88.45,-3.),'spire':(87.5,94.54,-4.)}
 a,b,d=limits[group]
 return v+d*np.maximum(v-a,0)/(b-a)
