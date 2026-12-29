import numpy as np
def step(v,amount):
    # Preserve shape, seam grouping and XY of the two obstructions.
    # These numbers index the original W bedding solids, each 57 vertices.
    a=v.copy().reshape(-1,57,3)
    assert len(a)==248 and np.linalg.norm(a[77].mean(0)[:2]-[-121,-14])<1
    for j,dz in [(67,3.6),(68,2.15),(71,3.5),(77,6.35),(78,2.15),(79,3),(80,2.4),(81,1),(82,3.7)]:a[j,:,2]-=dz*amount
    return a.reshape(v.shape)
