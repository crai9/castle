# Visual scores

Use **Visual scores** in the local studio to find disagreements worth inspecting. Start with a locked view. Expand a measurement to see its evidence, coverage and change from corrected Q. The source point opens at a measured discrepancy. Compare the corresponding surfaces before moving a building. A small error on one view can accompany a large obstruction on another.

The [current lake baseline](current_state.md) remains J. Corrected Q is the common starting point for Z and Z2. Both proposed lantern sites stay separate. These scores confer no approval and carry no overall ranking.

## Run a measurement

Start with [host checks](health.md), `make sessions`, `make disk` and `make refs-complete`. The local R4 inputs and independent surveys must be present. From the primary checkout run the following commands.

```sh
make visual-score
.venv/bin/python -B -m src.visual_score.verify
```

The first command measures J, corrected Q, Z and Z2. It atomically replaces `build/visual-score/latest.json` after rechecking the inputs. The second audits the full comparison against 115 saved readings from the architecture, terrain, lens, lawn and garden studies. It does not regenerate missing evidence.

Use a named run to test a subset or a new [incremental revision](incremental.md). For a complete named run, use `make visual-score DELTA=OffsetTest SCORE_RUN=trial` once the revision exists. The module also supports multiple deltas and view selection.

```sh
.venv/bin/python -B -m src.visual_score --run winter --views winter reverse below autumn lake26 higher30
.venv/bin/python -B -m src.visual_score --run replay --delta Z --delta Z2
.venv/bin/python -B -m src.visual_score.verify --against replay
.venv/bin/python -B -m src.visual_score --run trial --models Q Z --delta OffsetTest --views winter autumn
```

Choose a named report in the **Scorecard** menu. Its file is `build/visual-score/runs/NAME/latest.json`. Partial comparisons require a name, corrected Q and at least one other model. Omit `--run` and keep all four original models and all views to include an additional candidate in the main report. All names start with a letter and contain only letters, digits, hyphens or underscores. The local `replay` and `packet-check` runs verify the tools with unchanged geometry.

For a separate evaluated detail packet, use `--candidate Trial=build/my-study/Trial/detail.npz`. Include world-space vertices `v`, triangle indices `f`, zero-based face owners `ids` and mesh names `names`. Supply new names with `--labels build/my-study/labels.json`, a JSON object such as `{"Experimental_Bay": "IG"}`. Use the correct atlas code for each part. Unknown names stop the measurement. Never assign an existing building code to unrelated geometry just to satisfy the check.

The host uses the project's native triangle visibility test in temporary storage. It never starts Blender or a render job. Two local cold passes over 120 frames took 6 min 14 s and 6 min 27 s. Subsequent packet runs reused all 120 frames in 1.40–1.55 s. Cache entries require matching geometry, labels, controls and measuring code. No image stack or new review page is created. Use `--fresh` to rebuild the requested measurements if a cache check fails. Run `.venv/bin/python -B -m unittest -b src.visual_score.test_score` for small tests without the private inputs.

## Read the measurements

The 28 study cameras and two radial tests share **14 source images**. These are 11 original PNGs plus the three oval field views 34, 36 and 37. The generated spring study and two enhanced crops are dependent views of existing material. Field image 48 has no R4 camera. Winter B provides a sightline check only. No geometry or camera is fitted by this tool.

The five locked frames are `above`, `below`, `winter`, `lake26` and `higher30`. Compare fitted cameras with the original controls. In the oriel pair compare `ivyring` and `ivynear` with `lensfar` and `lensnear`. The radial tests map model rays onto the same source grid. All 28 stored projection matrices are checked against their poses and 420 control points. Those points verify projection arithmetic. Some photographed annotations helped fit the model or camera, so they are not independent holdouts.

| Measurement | Meaning and limitations |
| --- | --- |
| Landmark | Native-pixel distance between photographed tips and the highest model vertices or between the three photographed chimney crowns and their model centres. RMS gives larger misses more weight. A broad or missing apex has no reading. A hidden tip can still project accurately. The disputed High Lantern identity is always a hypothesis. |
| Silhouette | Mean absolute vertical error along the visible architectural outline. Source gaps wider than six pixels are left open. An empty model column puts the outline at the frame bottom. The narrower winter, Hall and eastern comparisons use the first solid surface in the original strips, which may include terrain. |
| Terrain | Closest visible land–water or sky–ground transition in each surveyed column. Read the unavailable fraction alongside the distance. Another bank can supply a false match. The dense ridge tests isolate the southern and inherited rear ranges. The snow neck uses only the rear range. Haze and the ridge through the arch have separate rows. |
| Occlusion | Family visibility tests use the surveyor's reading radius. A miss may indicate displacement, occlusion or missing geometry. A hit verifies only a family. The garden checks 34 exact sample locations. The lantern sky tests use separate source-specific traces or colour thresholds. An entirely hidden lantern can have no sky overlap. |
| Fixed sightlines | Preserve the 1,850-pixel lawn bridge opening. Check every previously clear J pixel in lawn rows 0–189 and every visible corrected Q Clock Tower pixel in winter A and B. Growth somewhere else cannot offset a lost pixel. A moved tower can also cause a loss. |

The survey contains 680 visible-family picks, 44 secure tip marks, 8,906 outline points, 165 shoreline picks and 2,987 ridge samples across the source images. Repeated cameras reuse those observations. The structural packets omit instanced foliage, lighting, fog and some distant mountains. Only the dedicated ridge measurements restore the omitted frozen mountain layer. Use visual review for colour, lighting, planting and final identity decisions.

## Reading the JSON

Each view records its camera role, source path, native size, notes and metric rows. Each row contains the unit, evidence class, expected observations, measured counts, values, change from Q and a representative worst location per model. `annotation` measures a marked feature, `proxy` depends on a geometric or image assumption, and `control` compares fixed model sightlines.

Read lower errors as closer agreement **within the same row**. Pixel areas are in px². A difference in percentages is a change in percentage points. A null value means no reliable measurement. A null delta means the measured observation sets differ or a value is missing, even if two candidates have the same count. Independent views, different source resolutions and unlike units must stay separate.
