from rise import *
# Crown and footing change as one design for both outputs. The inherited T dictionary remains immutable.
V=dict(TOWERS,S01=(-103.65,70.5,3.38,34.3,43.8,53.1),S02=(-95.55,74.1,3.50,42.5,53.25,63.35))
# The corrected revision J uses the V dimensions unchanged. In rise.py J raises
# the S01 slits and lower course by 2.25 m to keep the sill above the rock.
