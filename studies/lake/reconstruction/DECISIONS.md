# Reading the reconstruction

The model uses metres, with Z up. Image coordinates use native pixels, X right and Y down. A pose stores world XYZ, heading, elevation and roll in degrees, focal length in millimetres and optional horizontal and vertical principal-point offsets in pixels. The film gate is 36 mm wide. Camera shifts and crops belong to the study.

## Which feature is which

| Code | Meaning in this study |
|---|---|
| IV → IG → HG → NT | Ivy Turret through Ivy Gallery and High Gallery into North Tower. NT is the western drum, S04. The gallery floor is at 79.989 m. |
| CR, MI | Chimney Range and the stepped back range beyond. The three pots sit about 24 m behind the IV glazing. |
| GA, IO | The aerial Garden Arcade and the Great Hall court octagon have separate identities. The GA and HG rhythms resemble each other. A single arc failed the current views. |
| HL, JL | J's High Lantern has the old mesh name that Q reuses for its gallery landing. The mapper assigns that landing JL. The transformed lantern in Z and Z2 is HL. |
| WT, WL | Q's forward Watch Tower is removed. Its West Lantern is the source moved to the selected HL site. Each trial has one HL. |
| CB, GH | Clock Tower and Great Hall. Retain the current Great Hall and lawn route as controls. |

[The dictionary](landmarks.json) records 110 architectural entries and four other groups for ground, water, people and planting. Use `keys4.code(mesh, version)` for special cases and longest-prefix matching. The dictionary includes historical parts that are absent in some variants.

## The geometry to preserve

**Q service flight.** The original eight treads at 321 mm crossed the terrace. The repair scales Y about 153.23 m by 266/321 at 64 vertices, pulling the toe back 0.44 m. The landing, rise and width are unchanged. `rig19.service_check19` corrects the Blender copy. `site4.geometry` corrects the earlier numerical mesh, and `packet4.freeze` updates the sampled tread centres. Applying that transform twice would move the stair again.

**Gallery.** Preserve the measured 49.893 m curve. The complete centreline between towers is 61.815 m. The two night frames put 24 window axes within 2.39 and 2.50 px horizontal RMS. The stepped shoulder still rises about 41 px too high. Raising the middle window heads to the night estimate conflicts with the nearer Ivy views. Test the retaining scroll separately at 1.85 m lower, with its feet and seat fixed. Neither final model contains that proposed edit.

**One lantern in two places.** Each option's six placement values give centre X and Y, upper height datum, horizontal scale, yaw in radians and foot datum. Exact values and all tree transforms are in [the measurements](measurements.json).

| Test | Z · winter | Z2 · eastern |
|---|---:|---:|
| HL centre XY in metres | −23.052, 105.933 | 69.391, 40.068 |
| Upper datum in metres | 141.003 | 111.900 |
| Winter central skyline mean error | 11.3 px | 192.9 px |
| Autumn east skyline mean error | 106.2 px | 62.9 px |
| Lantern over lower lake source sky | 116,505 px | 0 px |
| Lawn sky newly occupied relative to J | 875 px | 854 px |

The current rays disagree by about 73 m. The best constrained common point still misses a picked coordinate by at least 187 px. Z preserves the strongest winter fit. Z2 protects the lower lake silhouette and has a better autumn fit, with new left-edge obstruction in both Ivy views. The separate eastern vector in `unbuilt_east_test` remains a numerical proposal.

**Reopened checks.** Each model and its layout passed 825 lawn samples, nine sockets, 33 passages, 12,048 local passage samples and 2,710 stair samples. The gallery body cleared a 3 m sweep and both portals cleared 1.56 m. Minimum headroom measured 2.751 m over 14,100 samples. The five piers embed at least 7.87 m. The eastern translation of (+3.428, +7.708, +2.439) m still fails the old fixed-site probes. Current-site joins pass. The body and portal sweeps in `audit4.py` complement the floor samples in `bake4.py`.

## What the investigations settled

The [decision index](decisions.json) retains the 86 source issue identifiers. It records 36 adopted findings, 20 partial implementations, 12 open issues, 11 conflicts and seven rejected proposals. The statuses describe trial work. Owner approval is separate.

| Independent work | Decision or remaining test |
|---|---|
| Camera, architecture and terrain surveys | Preserve native controls, separate uncertain tower identities and retain the measured shoreline and terrain parameters. Keep the competing lake fits distinct. |
| Arcade identity and Ivy parallax | Keep both arcades, the separate CR roof and the second oriel station. The 3.301 m baseline gives a 1.985 px median withheld error across 334 tracks. The frieze depth and foliage intersections remain open. |
| Lantern parallax and access | Compare Z and Z2 under the same cameras. Verify the unbuilt eastern alternative against the winter and stair controls before construction. |
| Projection gaps, oval structure, ridge and slope contact | Keep the buried supports, repaired bridge bearing, six field uprights, local terrain shaping and tree seats. Retain the 402-point water route as a clearance check. |
| Recommendation review | Keep the gallery curve and protect winter retaining stone. The second night shot adds one chamber source to the same 71 lights. The lake remains too cool and the steps too dark. |

The 28 inspection views include 25 carried from Q, the closer oriel, a level autumn trial and an upward alternate. The reverse winter camera reuses an image. Count it as a sightline check. Keep the accepted cameras fixed while testing any alternative.
