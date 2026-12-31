"""Build each standalone profile by replaying edits on its own pinned Q source."""

import bpy
import numpy as np
from mathutils import Vector

from src.incremental import blender as replay
from src.incremental.store import Study, read, require
from . import packet, spatial

LOOK_AT = (-22.0, 90.0, 44.0)
DIRECTION = (0.9, -0.23, -0.94)
DISTANCE = 455.0
FAR = 32000.0


def water(scene, *, initialise=False):
    """L1 assigned only a viewport colour in layout. Use the detailed lake shader on both."""
    obj = scene.objects["L2_Water"]
    require(
        obj.visible_get()
        and obj.visible_camera
        and not obj.hide_render
        and all(not c.hide_render for c in obj.users_collection),
        "Hidden lake",
    )
    mat = obj.active_material
    require(
        mat.name == "L1 • lake datum" and mat.users == 1,
        "Missing or shared water material",
    )
    surface = mat.node_tree.nodes["Principled BSDF"]
    settings = {
        "Base Color": (0.016, 0.063, 0.098, 1.0),
        "Roughness": 0.23,
        "IOR": 1.333,
    }
    for key, value in settings.items():
        socket = surface.inputs[key]
        if initialise:
            socket.default_value = value
        require(
            not socket.is_linked
            and np.allclose(socket.default_value, value, atol=1e-6, rtol=0),
            f"Unexpected lake shader {key}",
        )
    require(
        np.allclose(mat.diffuse_color, (0.046, 0.136, 0.19, 1.0), atol=1e-6, rtol=0),
        "Lake viewport colour",
    )
    output = mat.node_tree.get_output_node("CYCLES")
    require(
        output
        and any(link.from_node == surface for link in output.inputs["Surface"].links),
        "Disconnected lake shader",
    )
    return settings


def overview(scene):
    """Open on the campus, lake and oval. Leave all study cameras unchanged."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.clip_start = 0.2
            space.clip_end = FAR
            space.lens = 50.0
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
            space.overlay.show_extras = False
            space.overlay.show_floor = False
            space.overlay.show_axis_x = False
            space.overlay.show_axis_y = False
            region = space.region_3d
            region.view_location = LOOK_AT
            region.view_rotation = Vector(DIRECTION).to_track_quat("-Z", "Y")
            region.view_distance = DISTANCE
            region.view_perspective = "PERSP"
    for obj in list(bpy.context.selected_objects):
        obj.select_set(False)
    bpy.context.view_layer.objects.active = None
    bpy.context.view_layer.update()


def verify_overview():
    spaces = [a.spaces.active for a in bpy.context.screen.areas if a.type == "VIEW_3D"]
    require(spaces, "Missing campus viewport")
    for space in spaces:
        region = space.region_3d
        require(
            space.clip_end >= FAR
            and region.view_perspective == "PERSP"
            and abs(region.view_distance - DISTANCE) < 0.01
            and (region.view_location - Vector(LOOK_AT)).length < 0.01
            and (region.view_rotation @ Vector((0, 0, -1))).dot(
                Vector(DIRECTION).normalized()
            )
            > 0.99999,
            "Saved viewport misses the arena or clips the lake",
        )
    return dict(distance_m=DISTANCE, centre_m=list(LOOK_AT), clip_end_m=FAR)


def inventory(scene):
    reserves = {}
    for obj in scene.objects:
        if obj.name.startswith("INT_"):
            bounds = np.array([obj.matrix_world @ Vector(c) for c in obj.bound_box])
            reserves[obj.name] = [bounds.min(0).tolist(), bounds.max(0).tolist()]
    return dict(
        signatures={o.name: replay.signature(o) for o in scene.objects},
        looks={o.name: replay.appearance(o) for o in scene.objects},
        locks=replay.locks(scene),
        reserves=reserves,
        lights={
            o.name: [list(o.location), o.data.energy]
            for o in scene.objects
            if o.type == "LIGHT"
        },
    )


def assemble(stem, *, db=None, chain=None, layout=None):
    db = db or Study(spatial.ARCHIVE)
    chain = chain or packet.prepared(db)
    raw = read(db.control(stem, "raw"))
    scene = replay.open_file(db.control(stem, "blend"))
    require(
        replay.locks(scene) == raw["locks"]
        and {o.name: replay.signature(o) for o in scene.objects} == raw["signature"],
        "Q camera or geometry drift",
    )
    for row in chain:
        replay.apply(db, scene, row, stem)
        if row["name"] == packet.BASE:
            spatial.check_objects(stem, **inventory(scene), check_scenes=False)
    # R4's L2e bed was loose in both parents. Give it the same terrain
    # collection as the lake, with no new object or mesh transformation.
    obj = scene.collection.objects["TER_L2e_Bedding"]
    lake = scene.objects["L2_Water"]
    group = next(c for c in lake.users_collection if c != scene.collection)
    group.objects.link(obj)
    scene.collection.objects.unlink(obj)
    scene["structure_version"] = packet.version(packet.sources())
    scene["structure_packet"] = chain[-1]["sha256"]
    scene["structure_role"] = "layout" if stem == "layout" else "detail"
    scene["structure_source"] = chain[1]["sha256"]
    scene["structure_lantern"] = "Undecided. Z and Z2 remain separate."
    if stem == "candidate":
        from src.study import provenance

        scene["study_source"] = packet.digest(layout)
        scene["study_model"] = provenance.model(scene["study_layers"].split(","))
        scene["study_status"] = "Local structural pair. Visual review and Gate 2 open."
    overview(scene)
    water(scene, initialise=stem == "layout")
    return scene


def dress(scene):
    """A layer preview already contains every common mass from the working layout.

    The dressed skybridge contains its own jambs. The full R4 finish pass
    belongs to assemble("candidate"), separate from opt-in campus previews.
    """
    if (
        scene.get("structure_version") != packet.version(packet.sources())
        or scene.get("structure_role") != "layout"
    ):
        raise ValueError("Use the matching staged layout for campus layers")
    if "skyline" in scene["study_layers"].split(","):
        if "STUDY_Skyline_Bridge" not in scene.objects:
            raise ValueError("Missing dressed skybridge")
        bpy.data.objects.remove(
            scene.objects["STR_SkybridgeArch_PortalReturns"], do_unlink=True
        )
    scene["structure_role"] = "campus"
