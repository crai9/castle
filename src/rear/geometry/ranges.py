"""The two ranges visible on opposite sides of the lantern, in garden metres."""

from ..upper import gallery
from ..upper.common import (
    DATUMS,
    point,
    GALLERY_ANGLE,
    MAT_DARK,
    MAT_SLATE,
    MAT_TRIM,
    MAT_WALL,
    N_VEC,
    ORIGIN,
    U_VEC,
    ShellBuilder,
)

# The nearer roof ends inside the lantern shaft. Keep the measured pier
# spacing along U but bring the near face forward to meet the tower side.
LANTERN_END = -7.05
BLOCK_END = -26.0
SKEW = 0.265
RIDGE = 106.89
GROUP = "HighRange"


def station(u, n):
    """Map the old 10 m deep section onto the 7.5 m wide connecting range."""
    return 28 + (n - 28) * 0.75 + (u - BLOCK_END) * SKEW


def _winter_bays(b):
    """The enhanced view resolves a tall arch under each upper window."""

    def box(label, u, w, n0, n1, z, h, mat=MAT_TRIM):
        b.gbox("HighRange_NE_" + label, u - w / 2, u + w / 2, n0, n1, z, h, mat, GROUP)

    pitch = DATUMS["bay_pitch"]
    for i in range(6):
        a = gallery.WINTER_FIRST_PIER + i * pitch
        u = a + pitch / 2
        key = f"Bay{i}"
        # Thin clustered legs and actual pointed arch soffits.
        for j, sign in enumerate((-1, 1)):
            x = u + sign * 1.10
            box(key + f"Leg{j}", x, 0.5, 26.94, 28.02, 67.18, 95.05, MAT_WALL)
            box(key + f"Reed{j}", x, 0.2, 27.95, 28.2, 91.42, 95.15)
            box(key + f"Spring{j}", x, 0.48, 27.89, 28.26, 94.94, 95.15)
        b.pointed_arch_spandrel(
            "HighRange_NE_" + key + "Arch",
            a,
            a + pitch,
            26.95,
            28.02,
            95.04,
            96.44,
            96.85,
            1.7,
            group=GROUP,
        )
        # A closed stone back with one narrow blind light in the upper
        # register. The full-height black plane previously hid the inner bay.
        box(key + "Reveal", u, 0.62, 26.91, 27.01, 91.64, 94.77, MAT_DARK)
        box(key + "Bench", u, 1.78, 26.91, 28.14, 91.29, 91.58)
        for j, sign in enumerate((-1, 1)):
            box(
                key + f"Return{j}",
                u + sign * 0.59,
                0.54,
                26.91,
                27.24,
                91.55,
                94.34,
                MAT_WALL,
            )
            box(key + f"Base{j}", u + sign * 1.04, 0.55, 27.76, 28.26, 91.52, 91.83)
        b.pointed_arch_spandrel(
            "HighRange_NE_" + key + "InnerArch",
            u - 0.86,
            u + 0.86,
            26.91,
            27.24,
            94.33,
            94.76,
            96.46,
            0.64,
            group=GROUP,
        )
        # Four slim lights below, paired lights above. Keep the middle
        # mullion in gallery.build and bond the outer bars into the head.
        for k, sign in enumerate((-1, 1)):
            box(key + f"Bar0_{k}", u + sign * 0.49, 0.06, 27.12, 27.63, 98.09, 100.75)
        for j, z in enumerate((99.87, 103.32)):
            box(key + f"Transom{j}", u, 2.04, 27.11, 27.65, z, z + 0.065)
        for k in range(4):
            x = a + 0.45 + k * 0.60
            box(key + f"Panel{k}", x, 0.5, 28.12, 28.22, 101.35, 101.78)
        box(key + "Crest", u, 0.24, 27.69, 28.04, 104.95, 105.17)
        box(key + "CrestCap", u, 0.15, 27.72, 28.01, 105.16, 105.26)
    box("CorniceLip", -16.525, 18.95, 27.91, 28.44, 104.62, 104.76)
    for i in range(7):
        u = gallery.WINTER_FIRST_PIER + i * pitch
        for j, (z, w, depth) in enumerate(
            ((70, 1.18, 1.37), (86.38, 1.06, 1.15), (90.94, 0.8, 0.84))
        ):
            box(
                f"Rib{i}_{j}",
                u,
                w,
                27.81,
                28 + depth,
                z,
                (86.38, 90.94, 91.38)[j],
                MAT_WALL,
            )
        box(f"RibCap{i}", u, 1.2, 27.78, 29.26, 91.26, 91.58)
        box(f"Capital{i}", u, 0.85, 27.96, 28.52, 96.34, 96.91)
    for i, z in enumerate((97.71, 101.24, 102.04)):
        box(f"Drip{i}", -16.49, 18.95, 27.78, 28.45, z - 0.12, z + 0.05)


def _high_range(b):
    original = ShellBuilder()
    gallery.build(original, lantern_end=LANTERN_END)
    _winter_bays(original)
    for name, (vertices, faces) in original.parts.items():
        if name.startswith(
            (
                "HighRange_NE_ArcPier",
                "HighRange_NE_Grand",
                "HighRange_NE_SubArch",
                "HighRange_NE_But",
            )
        ):
            continue
        v = vertices.copy()
        u = (v[:, :2] - ORIGIN) @ U_VEC
        n = (v[:, :2] - ORIGIN) @ N_VEC
        v[:, :2] += (station(u, n) - n)[:, None] * N_VEC
        # Hold the winter ridge at (4250,670) after the pivot.
        v[:, 2] -= (107 - RIDGE) * ((v[:, 2] - 104.7) / 2.3).clip(0, 1)
        b.solid(name, v, faces, original.materials[name], GROUP)


def _garden(b):
    """Thicken the back of the existing GardenArcade, retaining its front.

    The arcade's rear wall ends at N=6.35, the paved walk is at N=12.20.
    The new wall runs between those lines, then returns towards the cone
    beyond the walk. Its three bays follow the piers in study/range.py.
    """
    prefix = "GardenArcadeRear_"

    def box(name, a, c, p, q, z, h, mat=MAT_WALL):
        b.gbox(prefix + name, a, c, p, q, z, h, mat, GROUP)

    def bay(name, a, c, wall, sill, spring, head, top):
        # Open masonry surrounds, with the shadow face set back 0.55 m.
        pier = 0.32
        box(name + "L", a, a + pier, wall - 0.67, wall, sill, spring)
        box(name + "R", c - pier, c, wall - 0.67, wall, sill, spring)
        # Broad lower arches are blind masonry. Upper glazing sits
        # behind the narrow central shaft and a continuous sill.
        glazed = name.startswith("Light")
        box(
            name + "Recess",
            a,
            c,
            wall - 0.75,
            wall - 0.55,
            sill,
            head,
            MAT_DARK if glazed else MAT_WALL,
        )
        if glazed:
            x = (a + c) / 2
            box(
                name + "Mullion",
                x - 0.065,
                x + 0.065,
                wall - 0.58,
                wall - 0.22,
                sill,
                head + 0.04,
                MAT_TRIM,
            )
            box(
                name + "Bar",
                a + 0.28,
                c - 0.28,
                wall - 0.56,
                wall - 0.28,
                spring - 0.5,
                spring - 0.39,
                MAT_TRIM,
            )
        box(name + "Foot", a, c, wall - 0.75, wall + 0.08, sill, sill + 0.21, MAT_TRIM)
        b.pointed_arch_spandrel(
            prefix + name,
            a,
            c,
            wall - 0.67,
            wall,
            spring,
            head,
            top,
            c - a - 2 * pier,
            group=GROUP,
        )

    # The upper roof sits above the existing garden parapet. The visible
    # west end disappears into the far peak, aligned with the first pier.
    a, c = 1.1, 19.62
    box("Back", a, c, 6.27, 9.73, 56, 91.7)
    box("Plinth", a, c, 6.27, 10.55, 56, 65.2, MAT_TRIM)
    box("Upper", a, c, 3.2, 9.73, 91.65, 104.43)
    box("Eaves", a - 0.12, c + 0.12, 3, 10.69, 104.28, 104.73, MAT_TRIM)
    b.ggable(prefix + "Roof", a, c, 3, 10.62, 104.7, 107.83, MAT_SLATE, GROUP)
    box("Ridge", a, c, 6.68, 6.94, 107.7, 107.97, MAT_TRIM)
    box("Parapet", a, c, 9.96, 10.52, 104.72, 105.18)
    gallery._crenellations(b, prefix + "Head", a, c, 9.96, 10.52, 105.18, 105.64)
    # Keep the short end fully bonded to the shaft below its stepped head.
    box("West", a, 4.45, 9.58, 10.45, 65, 104.36)
    # Turn the rear pier up to the eave below the peak. The stepped
    # capital stays inside the existing return and clear of the walk.
    box("WestQuoin", 4.15, 4.75, 9.63, 10.65, 93.45, 104.33)
    box("WestHead", 4.05, 4.85, 9.65, 10.74, 104.01, 104.38, MAT_TRIM)
    for i, (x, y) in enumerate(((4.45, 11.97), (11.97, 19.62))):
        bay(f"Arch{i}", x, y, 10.43, 65.2, 75.2, 80.4, 81.1)
        for j in range(3):
            lo = x + j * (y - x) / 3
            hi = x + (j + 1) * (y - x) / 3
            for k, (z, s, h, t) in enumerate(
                (
                    (81.1, 85.2, 86.6, 87.2),
                    (87.2, 91, 92.4, 93.2),
                    (93.2, 97.1, 98.5, 99.2),
                    (99.2, 102.4, 103.85, 104.4),
                )
            ):
                bay(f"Light{i}_{j}_{k}", lo, hi, 10.43, z, s, h, t)
    for i, z in enumerate((81, 87.1, 93.1, 99.1)):
        box(f"String{i}", a, c, 9.6, 10.66, z - 0.16, z + 0.19, MAT_TRIM)
    for i, u in enumerate((4.45, 11.97, 19.55)):
        box(f"Pier{i}", u - 0.44, u + 0.44, 9.75, 10.98, 64, 93.25)
        box(f"Cap{i}", u - 0.6, u + 0.6, 9.64, 11.09, 93.14, 93.49, MAT_TRIM)
    # Short transverse pitch laps both the long ridge and cone drum.
    box("Return", 13.86, 19.6, 10.1, 16.32, 56, 104.5)
    box("ReturnLip", 13.66, 19.79, 10.08, 16.4, 104.27, 104.73, MAT_TRIM)
    b.gable(
        prefix + "ReturnRoof",
        *point(16.725, 11.775),
        9.25,
        5.99,
        104.72,
        107.6,
        GALLERY_ANGLE + 90,
        mat=MAT_SLATE,
        group=GROUP,
    )


def build(b):
    _high_range(b)
    _garden(b)
