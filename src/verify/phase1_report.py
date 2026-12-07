"""Assemble the Gate 2 review from the native projections, traces and frozen-camera renders."""
import json
from pathlib import Path
from feature_pairs import pair_features
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "renders/phase1/comparison"
STAGES = ("calibrated", "rebuilt")
TRACES = json.loads((ROOT / "specs/phase1/plate_traces.json").read_text())
PLAN = json.loads((ROOT / "specs/masterplan.json").read_text())

DIAGNOSIS = {
    "GreatHall": "West facade was nearly planar. Project the five-light bay, hip the cap, narrow the twin spacing, raise the nine arches and change the nave roof section.",
    "IvyCourtyardWing": "Roof and parapet had insufficient separation in elevation. The nearer turret hides part of the wing.",
    "IvyOctagonalTurret": "Move the shaft and shorten the upper profile. Individual merlons break the crown section.",
    "EastCourtTurret": "Move the turret along the aerial viewing direction to clear the lower connector. The long shaft edge remains sensitive to taper.",
    "MachicolatedKeep": "Narrow the footprint across its depth and move the south cornice. The diagonal return still has a different slope.",
    "SkylitCorridor": "Turn the long glazed roof across the nave. Part of the far section disappears behind the flèche.",
    "NorthRoundTurret": "The drum between the spires has a recognizable crown height. Its exposed width and overlap with the spire bases are weaker.",
    "NWConnectingWing": "Relocated behind the formal gardens along CAM_REF_ABOVE rays with a crenellated windowed garden range, E-W slate roof, SE hipped block, and front slate lean-to.",
    "FormalGardens": "Rebuild the angled front walk and outer rear boundary. The core terrace and outer enclosure have different plan directions.",
    "HollowRoundTurret": "Move the hollow drum into the foreground and change its elevation. The plate crops its base.",
    "CourtyardStairs": "Turn the flight east and reposition its landings. The bastion masks its east cheek.",
    "LionShieldBastion": "Narrow and relocate the upper block and extend the lower return. The left edge determines how much of the stair is visible.",
    "WisteriaGateway": "Separate the two vaulted passages and raise the west arch and coping. A slim east pier stands forward of the roof.",
    "SunkenLawn": "Extend the garden to the foreground hedge. The rear corners constrain framing, while the lawn side directions disagree with a rectangular plan.",
    "SunkenLawnLeftSteps": "Retain the seven-riser side flight on the lawn level. The held-out west string exposes a depth or landing-location error.",
    "GrandStaircase": "Offset three flights in plan with two level transfers. The lower end turns behind the hedge. Widen the two upper flights on the east side while preserving the lower width.",
    "RetainingArcade": "Expose the arches by lowering the foreground grade. The coping remains partly buried and its crest differs from the arch crowns.",
    "CragWatchPavilion": "Move the cap and change the roof section above the observation sill. The talus obscures the footing.",
    "UpperCragSwitchbackWall": "Follow the stepped crag section with a traversable grade behind the wall. Planting interrupts its skyline.",
    "HillsideGatehouse": "Use an asymmetric roof profile over the through opening. Keep the socket aligned with the approach.",
    "HillsideDrumBastion": "Adjust the west drum width and shoulder location relative to the clock shaft.",
    "HillsideDrumBastionEast": "Separate the east drum from the main shoulder. The outer edge and crown remain offset.",
    "CliffsideArchedConnector": "Expose the recessed arcade between the keep and round tower. Their footprints limit the visible span.",
    "RoundGrandTower": "Narrow and reposition the drum. The stepped east shoulder sets the left edge of the bridge sky opening.",
    "SkybridgeArch": "Raise the shallow arch and lower the parapet. The intrados, two tower faces and lower shoulder bound the opening.",
    "TallGrandTower": "Step the visible shaft and set the west shoulder against the bridge. The plate crops the upper mass.",
    "ArchedGalleryWing": "Place the long gallery across the tall shaft. Its lower course crosses another mass.",
    "ClockBellTower": "Place the clock and open upper stage independently of the nearer bastions. Their crowns hide the foot.",
    "BellTowerTurret": "Set the small cap relative to the belfry. Its lower shaft blends into the adjacent tower.",
    "EastConicalTower": "Reposition the cone relative to the east wing. A visible roof overlap constrains the shoulder.",
    "EastGothicWing": "Rotate the nave and move the west cross-gable along its ridge. The remaining eave mismatch is independent of the peak.",
    "EastSpireTower": "The far-right lantern is a separate silhouette. Its reserved tip tests the overall skyline scale."
}


def read(stage, name):
    return json.loads((OUT / stage / (name + ".json")).read_text())


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header),
                      *["| " + " | ".join(map(str, row)) + " |" for row in rows]])


def paired(name):
    return pair_features(*(read(stage, name) for stage in STAGES))


def point(record):
    value = record.get("distance_px")
    if value is None:
        return record["status"]
    dx, dy = record["delta_px"]
    status = "" if record["status"] == "visible" else " (" + record["status"] + ")"
    return f"{value:g} [{dx:+g}, {dy:+g}]{status}"


def boundary(record):
    return str(record.get("p95_px", "no visible edge"))


def write_measurements():
    report = ["# Native-pixel measurements",
              "Before uses the original geometry through the frozen cameras. After uses those cameras on the rebuilt scene. "
              "All distances are native pixels. Landmark entries give displacement magnitude and [horizontal, vertical] error, positive right and down. "
              "A one-axis section constrains only the measured axis. A cropped or occluded projection cannot establish a visible match.",
              "For each structure the summary selects its largest available rebuilt landmark displacement and its worst rebuilt 95th-percentile trace error. "
              "Both before values refer to the same named features. The detailed tables retain every measured landmark and visible trace, including the terrain. "
              "Trace distances sample the plate polyline about every five pixels and measure to the nearest visible mesh edge belonging to the named owner. "
              "Another crease on the same object can lower the reported error. A small number alone cannot certify correspondence."]
    for side in ("above", "below"):
        landmarks = paired(side + "_landmarks")
        coverage = paired(side + "_coverage")
        rows = []
        for zone in PLAN["zones"]:
            if zone["reference_owner"] != f"reference/{side}.png":
                continue
            for obj in zone["structures"]:
                sid = obj["id"]
                marks = [(a,b) for a,b in landmarks if a["structure"] == sid]
                edges = [(a,b) for a,b in coverage if a["structure"] == sid]
                a,b = max(marks, key=lambda pair: pair[1].get("distance_px",-1))
                c,d = max(edges, key=lambda pair: pair[1].get("p95_px",1e6))
                rows.append([sid, a["feature"], point(a), point(b), d["feature"], boundary(c)+" → "+boundary(d), DIAGNOSIS[sid[4:]]])
        report += ["## "+side.capitalize()+" owning structures",
                   table(["Masterplan ID","Landmark","Before","After","Worst named visible trace","Boundary p95 before → after","Diagnosis and geometry decision"],rows)]
        report += ["### "+side.capitalize()+" landmark correspondence",
                   table(["Structure","Feature","Reference x, y","Measurement","Before","After","Held out"],
                         [(b["structure"],b["feature"],b["plate_px"],b["method"],point(a),point(b),"yes" if b["held_out"] else "") for a,b in landmarks])]
        report += ["### "+side.capitalize()+" visible boundaries",
                   "The signed offset is the vector to the nearest edge at a sample near p95. The worst sample can move along a curve between passes.",
                   table(["Owner","Trace","Mean before → after","p95 before → after","Offset before → after","Held out"],
                         [(b["structure"],b["feature"],str(a.get("mean_px","—"))+" → "+str(b.get("mean_px","—")),boundary(a)+" → "+boundary(b),
                           str(a.get("p95_sample_delta_px","—"))+" → "+str(b.get("p95_sample_delta_px","—")),"yes" if b["held_out"] else "") for a,b in coverage])]
    sections = [read(stage, "opening_sections") for stage in STAGES]
    report += ["## Lower-plate openings and scale",
               "Intervals give the two visible outer edges at a fixed native row. Bridge cuts use contiguous background pixels connected to x=1024 or y=160. "
               "A missing span means that seed is blocked. Figure rows give projected visible heights in pixels.",
               table(["Section","Plate","Before","After","Held out"],
                     [(k,v["plate"],sections[0][k]["mesh"],v["mesh"],"yes" if v.get("held_out") else "") for k,v in sections[1].items()])]
    (OUT/"measurements.md").write_text("\n\n".join(report)+"\n")


def sheet(name, side, box=None, zoom=1):
    size = TRACES[side]["size"]
    if box is None:
        box = (0,0,*size)
    cols = 1 if box == (0,0,*size) else 2
    width = 1540 if cols == 1 else round((box[2]-box[0])*zoom)
    height = round((box[3]-box[1])*width/(box[2]-box[0]))
    canvas = Image.new("RGB", (width*cols,(height+42)*(2//cols)), "#14191e")
    for index,(stage,title) in enumerate(zip(STAGES,["Before · original massing","After · rebuilt massing"])):
        im=Image.open(OUT/stage/(side+"_edges.jpg")).crop(box).resize((width,height),Image.Resampling.LANCZOS)
        x=index%cols*width
        y=index//cols*(height+42)
        canvas.paste(im,(x,y+42))
        draw = ImageDraw.Draw(canvas)
        if width < 650:
            draw.text((x+8,y+2),title,fill="white",font=ImageFont.load_default(size=17))
            draw.text((x+8,y+22),f"{side}  {box}  ·  cyan mesh",fill="white",font=ImageFont.load_default(size=13))
        else:
            draw.text((x+10,y+9), f"{title}   |   {side}   {box}   |   cyan mesh", fill="white",font=ImageFont.load_default(size=18))
    canvas.save(OUT/(name+".jpg"),quality=93)


def iteration_sheet():
    stages = [("terrain","Terrain and ascent"),("hall","Aerial massing and courtyards"),
              ("skyline","Skyline and bridge opening"),("rebuilt","Rebuilt scene")]
    sheet = Image.new("RGB",(1600,500*len(stages)),"#101519")
    draw = ImageDraw.Draw(sheet)
    for i,(stage,title) in enumerate(stages):
        for j,side in enumerate(("above","below")):
            path = OUT/stage/(side+".png")
            if not path.exists():
                path = ROOT/"build/phase1_iterations"/stage/(side+".png")
            if not path.exists():
                return
            frame=Image.open(path)
            frame.thumbnail((798,450))
            sheet.paste(frame,(j*800,i*500+35))
            draw.text((j*800+8,i*500+6),title+" / "+side,fill="white",font=ImageFont.load_default(size=20))
    sheet.save(OUT/"iterations.jpg",quality=91)


if __name__ == "__main__":
    iteration_sheet()
    write_measurements()
    sheet("above_review","above")
    sheet("below_review","below")
    sheet("west_bay_detail","above",(1170,1090,1730,2070),1.5)
    sheet("gallery_detail","above",(1150,744,2010,1168),1.5)
    sheet("stair_detail","below",(1030,595,1188,785),3)
    sheet("bridge_detail","below",(952,65,1100,250),3)
    sheet("gateway_detail","above",(3600,940,4230,1700),1.5)
