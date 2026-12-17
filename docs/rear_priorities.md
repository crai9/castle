# Rear campus · Ten priorities for reference accuracy

17 December 2026 · [Rear study](rear_study.md) · [Landscaped viewer](../renders/rear/landscape/index.html) · [Geometry comparisons](../renders/rear/revision/index.html)

**Start with the left wing and central skyline.** They change the outline of the castle most. Resolve their visibility and depth before refining the buildings and terrain around them.

## How to compare the views

Use the [winter original](../reference/rear-winter.png) for architecture, ground contours and overlap, ignoring snow and seasonal effects. Use the [enhanced lantern crop](../reference/enhanced_crops/enhanced-winter-lantern-high.png) for detail. The [generated spring image](../reference/rear-generated-spring.png) suggests planting and clearings but supplies no independent depth evidence.

Use [Rear A](../renders/rear/landscape/A.jpg) as the working view and [Rear B](../renders/rear/landscape/B.jpg) to check depth. Keep both cameras fixed during the initial investigation. Test proposed changes against the [aerial](../reference/above.png) and [lawn](../reference/below.png) references and preserve the walk from the lawn to the Hall. The perspectives disagree in places, so a single layout may not match every view exactly.

All pixel measurements below use the 6356 × 3256 winter frame, with the origin at the top left. The landscaped rear plates are displayed at half those dimensions. See the [winter targets](../specs/rear/winter.json), [camera analysis](rear_pass1.md) and [revision measurements](../renders/rear/revision/measurements.json).

![Current landscaped campus from Rear A](../renders/rear/landscape/A.jpg)

## Ranked improvements

### 1. Resolve the oversized left wing · Critical

The reference drops into woodland beyond the winding road. A long, mostly blank elevation and tall spire occupy that space in Rear A. Both small conical turret tips project to their target coordinates, but existing architecture obscures them.

- Test the depth, orientation and position of EastGothicWing and its connecting structures in reversible study variants.
- Recover the hillside silhouette and reveal the two approach turrets while preserving the established lawn elevation.
- Check which surfaces are actually visible at the turret tips, even when the projected coordinates match.

### 2. Correct the central tower and skyline · Critical

The banded shaft continues beyond the top of the winter frame. Rear A shows its crown, shifts the shaft left and exposes a pointed round tower and bridge to its right.

| Landmark | Winter | Rear A | Rear B |
| --- | ---: | ---: | ---: |
| Shaft centre at row 100 | x 2302 | x 2098 | x 2302 |
| Shaft width at row 100 | ≈346 px | 313 px | 456 px |
| First band interval | 179 px | ≈267 px | ≈375 px |
| Visible bridge span at row 710 | None identifiable | 127 px | 193 px |

- Investigate the shaft height, band spacing and relative depth of the adjoining structures. Rear B centres the shaft but makes it about 32% too wide.
- Use the open sky beside the shaft to test whether the round tower and bridge should be partly occluded. Protect the bridge silhouette in the lawn view.

### 3. Reconstruct the right-hand terraces · Critical

The [current terraces](../renders/rear/landscape/terraces.jpg) read as long continuous walls. The enhanced crop shows successive retaining faces, rocky shelves, landings and small openings.

- Separate the visible levels with intermediate rock platforms, shorter wall returns, buttresses and recessed arches.
- Trace the route between the upper and lower flights. The lower descent starts 7.54 m below the upper landing. Their connection remains unconfirmed.
- Fit planting to the individual shelves and check the result from the [lantern stair](../renders/rear/landscape/stair.jpg) and [lower flight](../renders/rear/landscape/descent.jpg).

### 4. Strengthen the rock formations and ravine · Very high

The road and drum stand on distinct fractured spurs in winter. Parts of the model still read as smooth slopes beneath the foundations.

- Follow the [measured ground contacts](../specs/rear/relief.json) to sharpen the inclined beds, exposed ridges and cleft between the road and drum.
- Expose more rock at foundation level and scatter smaller broken slabs, boulders and scree at the cliff bases.
- Check that the road and bastion remain supported after any terrain changes.

### 5. Add depth and variety to the middle campus · Very high

The [middle campus](../renders/rear/landscape/middle.jpg) has the principal masses. The reference shows more roof breaks, narrow gaps and overlapping ranges. The measured seven-bay front already aligns closely.

- Preserve its bay spacing while refining the transverse roofs, projecting ranges and narrow spaces around it.
- Match the visible dormer groups, chimney stacks, stepped gables, eave heights and roof pitches.
- Check the overlaps in both rear views before inferring hidden connections.

### 6. Build the surrounding mountain landscape · Very high

The castle sits within layered mountain ridges and forest in the references. The current distant slope is simple, with exposed terrain boundaries and large areas of empty sky.

- Extend the valley beyond the campus and stagger the silhouettes of distant ridges.
- Vary woodland density across the slopes and use atmospheric depth to separate successive ridges.
- Check the horizon at both frame edges and beyond the lower stair under the existing study lighting.

### 7. Refine the left belfry and approach towers · High

The reference shows a more intricate upper silhouette around the clock and slender lantern. The [road bend](../renders/rear/landscape/road.jpg) also brings the lower masonry close to the viewer.

- Detail the open bell chamber, internal supports, clock surround and projecting cornices.
- Reproduce the corner pinnacles, flanking spires, pointed tracery and lantern roof.
- Resolve the adjoining stepped gables where they overlap the tower bases.

### 8. Detail the foreground enclosure · High

The drum crown is within about two pixels of its target and the chimney-gable apex within seven. Keep those anchors and focus on the depth of the visible features.

- Deepen the machicolations and corbels. Sharpen turret battlements, copings and corner dressings.
- Refine the chimney-gable windows, projecting guard bay and smaller wall returns.
- Tie the foundations into the rock and inspect the [enclosure walk](../renders/rear/textured/walk.jpg) for clearance.

### 9. Refine the woodland, meadow and foreground paths · High

The [landscaped view](../renders/rear/landscape/A.jpg) has good coverage. The spring interpretation shows a stronger contrast between dense woodland and open meadow.

- Group taller narrow conifers and mature broadleaf trees around the bastion, leaving larger clearings and selected rock faces exposed.
- Trace the faint diagonal paths across the foreground. Treat uncertain connections as inferred.
- Add isolated specimen trees, fallen branches and scattered boulders where they help define the clearings. Keep the approaches open.

### 10. Finish HighLantern and the eastern keep · High

The HighLantern, HighCone, HighFarPeak and eastern needle tips all project within about one pixel of their targets. Preserve the principal proportions and compare the [current close-up](../renders/rear/textured/lantern.jpg) with the [enhanced crop](../reference/enhanced_crops/enhanced-winter-lantern-high.png).

- Refine the balcony tracery, railings, projecting chamber supports, finials and ridge details.
- Vary the eastern keep’s window surrounds and chimney stacks. Give the gallery openings more visible depth.
- Test restrained interior lighting and metalwork without changing the overall daylight treatment.

## Recommended modelling sequence

| Pass | Priorities | Main check |
| --- | --- | --- |
| 1. Skyline and massing | 1, 2 | Recover the left hillside and central silhouette while retaining the lawn and aerial landmarks. |
| 2. Terrain and environment | 3, 4, 6 | Check foundation contacts, landings, the ravine and the distant horizon together. |
| 3. Architectural detail | 5, 7, 8, 10 | Compare roof overlaps and close views while protecting the measured anchors. |
| 4. Landscape integration | 9 | Check woodland groups, paths and exposed rock from both rear cameras and at 1.65 m eye height. |

These are proposed study changes. Gate 2 remains open for visual approval.
