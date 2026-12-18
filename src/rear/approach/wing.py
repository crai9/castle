"""Reversible east range depth study with the lawn silhouette held fixed."""

import bmesh
import bpy
from mathutils import Matrix, Vector


def _underbuild(obj, boxes):
    """Append closed masonry footings in world coordinates to the parent shell."""
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    local = obj.matrix_world.inverted()
    for x, y, width, depth, bottom, top, yaw in boxes:
        center = Matrix.Translation((x, y, (bottom + top) / 2))
        dimensions = Matrix.Diagonal((width, depth, top - bottom, 1))
        transform = center @ Matrix.Rotation(yaw, 4, "Z") @ dimensions
        bmesh.ops.create_cube(mesh, size=1, matrix=local @ transform)
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def apply():
    """Move the range and its applied detail together along fixed lawn rays.

    The depth is inferred. At 90% the terminal spire still reaches winter
    row 750. At 81.2% it drops behind the wooded shoulder around row 940,
    and the nearer conical tower drops below the twin approach caps.
    """
    scene = bpy.context.scene
    eye = scene.objects["CAM_REF_BELOW"].matrix_world.translation
    scale = 0.812
    scene["rear_wing_scale"] = scale
    names = ("STR_EastGothicWing", "STR_EastConicalTower", "STR_EastSpireTower")
    slates = tuple("STUDY_Slate_" + n for n in names)
    for obj in scene.objects:
        shared = obj.name == "STUDY_Skyline_EastLanterns"
        if not (
            shared
            or obj.name in names
            or obj.name.startswith(slates)
            or obj.name == "STUDY_Skyline_EastRange"
        ):
            continue
        world = obj.matrix_world
        local = world.inverted()
        transform = (
            local
            @ Matrix.Translation(eye * (1 - scale))
            @ Matrix.Scale(scale, 4)
            @ world
        )
        if obj.name.startswith(slates):
            # Keep thin tiles near their local origin for signed volumes.
            obj.location = eye + (obj.location - eye) * scale
            obj.data.transform(Matrix.Scale(scale, 4))
        elif shared:
            # The bell turret is in the same batch, separated by >20 m.
            for v in obj.data.vertices:
                if (world @ v.co).x > 75:
                    v.co = transform @ v.co
        else:
            obj.data.transform(transform)
        obj.data.update()

    # The former plateau is now behind the range. Continue the load-bearing
    # walls down through the cliff and step their northern tie up to the
    # existing return. Heights and plan behind the lawn facade are inferred.
    yaw = scene.objects[names[0]].rotation_euler.z
    boxes = [
        (86.8, -21.82, 21.35, 11.62, -1, 53.2, yaw),
        (86.8, -21.82, 21.6, 11.86, 52.55, 53.15, yaw),
        (72.63, -21.82, 6.0, 6.0, -1, 53.2, 0),
        (98.82, -21.82, 6.85, 6.85, -1, 53.2, 0),
        (89.4, -8.2, 6, 22, 18, 65, 0),
        (89.4, 9.8, 6, 16, 48, 70, 0),
        (89.4, 24.5, 6, 15, 58, 73, 0),
        (89.4, 24.5, 6.4, 15.4, 72.8, 73.3, 0),
    ]
    _underbuild(scene.objects[names[0]], boxes)
    # Return the old east end to bare terrain for the woodland roots.
    slab = scene.objects["STR_CampusPlateauSlabs"]
    for vertex in slab.data.vertices:
        if abs(vertex.co.x - 132) < 0.001:
            vertex.co.x = 96
    slab.data.update()
    _transplant(scene)
    bpy.context.view_layer.update()


def _transplant(scene):
    """Lift the trees caught in the shifted plinth onto the vacated plateau."""
    positions = {
        "Canopy_105": (111, 20),
        "Canopy_106": (116, 11),
        "Canopy_107": (104, 17),
        "Canopy_108": (101, 10),
        "Canopy_109": (121, 19),
        "Canopy_110": (114, 26),
        "Cluster_C05_07": (100, 24),
        "Cluster_C05_08": (108, 10),
    }
    ground = scene.objects["TER_MainCliffCampus"]
    for name, (x, y) in positions.items():
        wood = scene.objects["STUDY_Foliage_Wood_" + name]
        leaves = scene.objects["STUDY_Foliage_Leaves_" + name]
        foot = min(
            (wood.matrix_world @ v.co for v in wood.data.vertices), key=lambda p: p.z
        )
        origin = ground.matrix_world.inverted() @ Vector((x, y, 100))
        hit, location, _, _ = ground.ray_cast(origin, (0, 0, -1))
        assert hit, name
        delta = ground.matrix_world @ location - foot - Vector((0, 0, 0.35))
        wood.location += delta
        leaves.location += delta
