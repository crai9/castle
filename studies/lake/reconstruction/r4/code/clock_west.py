"""Independent removable west-facing clock panel on the existing open belfry.

The stone face is the conservative option. The clock variant adds hands and
indices, which the oblique references do not by themselves resolve.
This module adds no tower or wall, and never changes the two existing dials.
"""
from math import pi, sin, cos
import numpy as np
from mason3 import Store

# Measured centre and western shaft arris of the actual Q/X open belfry.
CENTRE = np.array([59.778916, -2.660000, 94.728615])
WALL = 4.4
KEY = 'R3_OpenBell'


def add(b, *, hands=False, hood=True, east=False, depth=1., centre=CENTRE):
    """Append to a detail Store. East is only a visibility-control hypothesis."""
    if b.grey:
        return
    prior = b.tag
    b.tag = KEY
    label = 'East' if east else 'West'
    normal = 1. if east else -1.
    h0 = np.asarray(centre, float)
    assert 0.45 <= depth <= 1.75

    def p(x, z, t):
        return h0+np.array([normal*(WALL+(t if t < 0 else t*depth)), normal*x, z])

    def band(name, mat, profile, count=48):
        sections = [[p(r*sin(t), r*cos(t), d) for r, d in profile]
                    for t in np.linspace(0., 2.*pi, count, endpoint=False)]
        b.layers(label+name, mat, sections, ring=True, decor=True)

    def slab(name, mat, xy, lo, hi):
        b.layers(label+name, mat, [[p(x, z, d) for x, z in xy] for d in (lo, hi)], decor=True)

    # Register into masonry by 42 mm. The chapter ring and carved arris
    # overlap their supports. Both end well inside the corner pilasters.
    b.rod(label+'Field', 'trim', p(0., 0., -.042), p(0., 0., .101),
          1.575, 1.50, n=48, decor=True)
    band('Rim', 'lead', [(1.41, .084), (1.41, .121), (1.493, .131), (1.514, .083)])
    band('Surround', 'coping', [(1.487, -.013), (1.487, .123),
                               (1.527, .153), (1.636, .153),
                               (1.698, .092), (1.698, -.013)])
    band('Surround', 'trim', [(1.66, -.029), (1.66, .061),
                              (1.759, .061), (1.78, -.029)])

    if hood:
        levels = []
        for t in np.linspace(0., pi, 25):
            levels.append([p(x*cos(t), .14+z*sin(t), d) for x, z, d in
                           [(1.778, 1.964, -.052), (1.778, 1.964, .092),
                            (1.866, 2.056, .169), (1.995, 2.176, .139),
                            (1.995, 2.176, -.052)]])
        b.layers(label+'Hood', 'trim', levels, decor=True)
        for s in (-1., 1.):
            slab('Hood', 'trim', [(s*x,z) for x,z in
                 [(1.836, -1.851), (1.96, -1.851), (1.96, .176), (1.836, .176)]],
                 -.036, .109)
            slab('Capital', 'coping', [(s*x,z) for x,z in
                 [(1.792, .025), (2.018, .025), (2.087, .196), (1.754, .196)]],
                 -.026, .186)
        slab('Sill', 'coping', [(-2.115, -2.086), (2.115, -2.086),
             (2.247, -1.802), (-2.247, -1.802)], -.069, .17)
        slab('Sill', 'trim', [(-2.19, -1.866), (2.19, -1.866),
             (2.19, -1.78), (-2.19, -1.78)], -.032, .205)

    if hands:
        for a in np.arange(12)*pi/6.:
            slab('Markers', 'lead',
                 [(r*sin(a+t), r*cos(a+t)) for r,t in
                  [(1.104,-.042),(1.366,-.042),(1.366,.042),(1.104,.042)]], .083, .137)
        # The source southern hands have the same angles. Layer the two
        # blades on the pivot, with clearance over the applied markers.
        for angle, length, level in [(1.18,1.268,.143),(-.9,.947,.187)]:
            slab('Hands', 'lead', [(-.096, 0.), (.096, 0.),
                 (length*sin(angle), length*cos(angle))], level, level+.036)
        b.rod(label+'Hub', 'metal', p(0., 0., .082), p(0., 0., .239),
              .163, .126, n=16, decor=True)
    b.tag = prior


def build(grey=False, **options):
    b = Store(grey)
    add(b, **options)
    return b
