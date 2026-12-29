"""Final site review adjustments as a pure function on one previous lamp list."""
import night_final

def site_lamps(roof_lamps, *, chamber):
 lamps=night_final.lamps(roof_lamps,chamber=chamber)
 lamps[43][3]=16884.4
 for j in [44,45,60,61,59]:
  if lamps[j][0]>0:lamps[j][3]*=1.35
 for j in [48,49]:lamps[j][3]*=.4
 return lamps
