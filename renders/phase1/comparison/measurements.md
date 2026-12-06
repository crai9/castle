# Native-pixel measurements

Before uses the original geometry through the frozen cameras. After uses those cameras on the rebuilt scene. All distances are native pixels. Landmark entries give displacement magnitude and [horizontal, vertical] error, positive right and down. A one-axis section constrains only the measured axis. A cropped or occluded projection cannot establish a visible match.

For each structure the summary selects its largest available rebuilt landmark displacement and its worst rebuilt 95th-percentile trace error. Both before values refer to the same named features. The detailed tables retain every measured landmark and visible trace, including the terrain. Trace distances sample the plate polyline about every five pixels and measure to the nearest visible mesh edge belonging to the named owner. Another crease on the same object can lower the reported error. A small number alone cannot certify correspondence.

## Above owning structures

| Masterplan ID | Landmark | Before | After | Worst named visible trace | Boundary p95 before → after | Diagnosis and geometry decision |
|---|---|---|---|---|---|---|
| STR_GreatHall | north tip | 113.9 [-111.2, -24.7] | 18.9 [-1.3, -18.9] | bay cap eave and side return | 13.7 → 43.2 | West facade was nearly planar. Project the five-light bay, hip the cap, narrow the twin spacing, raise the nine arches and change the nave roof section. |
| STR_IvyCourtyardWing | upper wing outline at parapet column | 536 [+0, +536] | 93 [+0, -93] | parapet | 72.9 → 35.6 | Roof and parapet had insufficient separation in elevation. The nearer turret hides part of the wing. |
| STR_IvyOctagonalTurret | crown silhouette | 67 [+0, -67] | 1 [+0, +1] | crown | 62.4 → 33.6 | Move the shaft and shorten the upper profile. Individual merlons break the crown section. |
| STR_EastCourtTurret | crown silhouette | no visible crossing | 13 [+0, -13] | shaft right | 559.3 → 55.8 | Move the turret along the aerial viewing direction to clear the lower connector. The long shaft edge remains sensitive to taper. |
| STR_MachicolatedKeep | west/south cornice corner | 290 [-271.8, -101] | 27.5 [+27.5, +0.8] | west corner | 11.4 → 30.8 | Narrow the footprint across its depth and move the south cornice. The diagonal return still has a different slope. |
| STR_SkylitCorridor | east exposed roof edge | no visible crossing | 10 [+0, -10] | glazed ridge east | 513.1 → 59.7 | Turn the long glazed roof across the nave. Part of the far section disappears behind the flèche. |
| STR_NorthRoundTurret | crown in spire gap | 12 [+0, +12] | 12 [+0, +12] | crown | 117.6 → 117.6 | The drum between the spires has a recognizable crown height. Its exposed width and overlap with the spire bases are weaker. |
| STR_NWConnectingWing | garden wing roof | 646 [+0, +646] | 36 [+0, -36] | apron | 475.2 → 72.5 | Move the wing behind the garden. The apron is too simple where the planting obscures its base. |
| STR_FormalGardens | back enclosure | no visible crossing | 3 [+0, +3] | front walk edge | no visible edge → 85.1 | Rebuild the angled front walk and outer rear boundary. The core terrace and outer enclosure have different plan directions. |
| STR_HollowRoundTurret | highest rim | no visible crossing | 19 [+0, -19] | open rim | no visible edge → 24.0 | Move the hollow drum into the foreground and change its elevation. The plate crops its base. |
| STR_CourtyardStairs | left string at midflight | 8 [+8, +0] | 41 [-41, +0] | upper tread | 53.0 → 7.9 | Turn the flight east and reposition its landings. The bastion masks its east cheek. |
| STR_LionShieldBastion | upper parapet | no visible crossing | 10 [+0, -10] | front crown | 241.3 → 45.7 | Narrow and relocate the upper block and extend the lower return. The left edge determines how much of the stair is visible. |
| STR_WisteriaGateway | exposed pier head | no visible crossing | 28 [+0, -28] | arch opening | 146.1 → 21.7 | Separate the two vaulted passages and raise the west arch and coping. A slim east pier stands forward of the roof. |

### Above landmark correspondence

| Structure | Feature | Reference x, y | Measurement | Before | After | Held out |
|---|---|---|---|---|---|---|
| STR_GreatHall | north tip | [1272, 27] | corresponding world point | 113.9 [-111.2, -24.7] | 18.9 [-1.3, -18.9] |  |
| STR_GreatHall | south tip | [1824, 30] | corresponding world point | 277.3 [+276.4, +22.5] | 7.7 [-0.2, +7.7] |  |
| STR_GreatHall | ridge east end | [2824, 467] | corresponding world point | 144.4 [-124.9, -72.4] | 1.1 [+0.1, +1.1] |  |
| STR_GreatHall | south eave east end | [3029, 786] | corresponding world point | 121.4 [+93.7, +77.2] (occluded) | 0.8 [+0.8, +0] (occluded) |  |
| STR_GreatHall | bay cap front south corner | [1582, 1329] | corresponding world point | feature absent | 4.2 [+3, +3] |  |
| STR_GreatHall | south window sill | [1561, 2024] | corresponding world point | 242.7 [+234.2, +64] | 6.7 [+0.5, +6.7] |  |
| STR_GreatHall | gallery south sill | [1875, 1130] | corresponding world point | 333.4 [+24.9, +332.5] | 7.1 [+6.9, +1.6] |  |
| STR_GreatHall | gallery south return | [1980, 1082] | corresponding world point | 305.4 [+87.1, +292.7] (occluded) | 14.5 [+14.4, +1.8] |  |
| STR_GreatHall | flying pier outer line | [2469, 2079] | world vertical at plate row | 12.1 [-12.1, -0] | 12.1 [-12.1, -0] | yes |
| STR_IvyCourtyardWing | upper wing outline at parapet column | [3150, 735] | visible owner top section | 536 [+0, +536] | 93 [+0, -93] |  |
| STR_IvyOctagonalTurret | crown silhouette | [3692, 509] | visible owner top section | 67 [+0, -67] | 1 [+0, +1] |  |
| STR_EastCourtTurret | crown silhouette | [3930, 401] | visible owner top section | no visible crossing | 13 [+0, -13] |  |
| STR_MachicolatedKeep | west/south cornice corner | [3138, 145] | corresponding world point | 290 [-271.8, -101] | 27.5 [+27.5, +0.8] |  |
| STR_SkylitCorridor | east exposed roof edge | [2472, 413] | visible owner top section | no visible crossing | 10 [+0, -10] |  |
| STR_NorthRoundTurret | crown in spire gap | [1549, 467] | visible owner top section | 12 [+0, +12] | 12 [+0, +12] | yes |
| STR_NWConnectingWing | garden wing roof | [781, 506] | visible owner top section | 646 [+0, +646] | 36 [+0, -36] |  |
| STR_FormalGardens | back enclosure | [434, 1072] | visible owner top section | no visible crossing | 3 [+0, +3] |  |
| STR_HollowRoundTurret | highest rim | [648, 1783] | visible owner top section | no visible crossing | 19 [+0, -19] |  |
| STR_CourtyardStairs | left string at midflight | [3144, 1985] | visible owner left section | 8 [+8, +0] | 41 [-41, +0] |  |
| STR_LionShieldBastion | upper parapet | [3496, 1705] | visible owner top section | no visible crossing | 10 [+0, -10] |  |
| STR_WisteriaGateway | exposed pier head | [4138, 994] | visible owner top section | no visible crossing | 28 [+0, -28] |  |

### Above visible boundaries

The signed offset is the vector to the nearest edge at a sample near p95. The worst sample can move along a curve between passes.

| Owner | Trace | Mean before → after | p95 before → after | Offset before → after | Held out |
|---|---|---|---|---|---|
| STR_GreatHall | north westwork spire | 49.4 → 8.7 | 101.8 → 23.7 | [-100.2, 18.0] → [23.3, -4.2] |  |
| STR_GreatHall | south westwork spire | 179.8 → 7.1 | 275.6 → 25.0 | [272.3, 42.4] → [24.1, -5.2] |  |
| STR_GreatHall | gallery crown | 10.4 → 3.7 | 48.1 → 7.1 | [-48.1, 0.1] → [-2.3, -6.7] |  |
| STR_GreatHall | gallery sill | 11.0 → 1.8 | 47.6 → 3.5 | [-47.8, -0.5] → [-1.8, 3.0] |  |
| STR_GreatHall | bay cap eave and side return | 6.6 → 10.1 | 13.7 → 43.2 | [13.7, -0.3] → [-41.3, -12.3] |  |
| STR_GreatHall | bay cap ridge | 9.7 → 0.9 | 24.0 → 1.6 | [-23.4, 0.0] → [-1.3, 0.8] |  |
| STR_GreatHall | five-light head | 13.7 → 12.2 | 31.7 → 20.1 | [8.9, -30.5] → [-16.8, 11.1] |  |
| STR_GreatHall | five-light sill | 14.4 → 2.7 | 32.5 → 5.6 | [-16.5, -27.6] → [2.2, -5.1] |  |
| STR_GreatHall | bay return | 5.7 → 13.4 | 10.1 → 32.7 | [-8.4, 5.6] → [-27.7, -17.5] |  |
| STR_GreatHall | roof ridge east | 51.7 → 0.9 | 70.2 → 1.3 | [-18.9, -67.6] → [0.4, 1.2] |  |
| STR_GreatHall | roof eave | 26.7 → 2.7 | 64.1 → 13.8 | [63.5, 0.2] → [10.5, 6.0] |  |
| STR_GreatHall | fleche shoulder | 7.7 → 12.3 | 22.4 → 30.7 | [-23.0, 0.2] → [30.3, 6.4] |  |
| STR_GreatHall | west cheek | 24.4 → 26.6 | 28.0 → 28.4 | [-27.6, 4.7] → [-28.1, 3.9] |  |
| STR_GreatHall | south flying pier outside edge | 3.0 → 3.5 | 6.7 → 9.7 | [6.7, -0.4] → [-9.7, 0.4] | yes |
| STR_IvyCourtyardWing | parapet | 61.0 → 19.8 | 72.9 → 35.6 | [-12.7, 71.9] → [-3.8, 35.5] |  |
| STR_IvyCourtyardWing | roof contour | 179.8 → 8.6 | 232.0 → 16.4 | [-33.8, 229.8] → [-0.3, -16.4] |  |
| STR_IvyOctagonalTurret | crown | 20.6 → 11.5 | 62.4 → 33.6 | [-60.4, 12.3] → [-16.5, -29.2] |  |
| STR_IvyOctagonalTurret | west shaft | 15.4 → 7.1 | 25.2 → 12.3 | [-24.3, -6.9] → [12.3, -0.1] |  |
| STR_EastCourtTurret | crown | 134.9 → 4.2 | 221.2 → 10.5 | [-200.0, -94.3] → [-10.4, -0.2] |  |
| STR_EastCourtTurret | shaft right | 344.5 → 50.4 | 559.3 → 55.8 | [-135.3, -542.0] → [55.7, 4.0] |  |
| STR_MachicolatedKeep | corbel line | 44.1 → 9.3 | 204.0 → 18.1 | [-202.5, -7.1] → [3.6, 17.6] |  |
| STR_MachicolatedKeep | west corner | 10.7 → 5.1 | 11.4 → 30.8 | [11.4, 0.3] → [0.1, -29.8] |  |
| STR_SkylitCorridor | glazed ridge | 31.5 → 3.1 | 85.2 → 6.7 | [-81.8, 27.5] → [0.3, -6.7] |  |
| STR_SkylitCorridor | glazed ridge east | 418.1 → 17.3 | 513.1 → 59.7 | [-500.0, -117.7] → [-57.0, 19.3] |  |
| STR_NorthRoundTurret | crown | 37.4 → 37.7 | 117.6 → 117.6 | [-115.1, 15.2] → [-115.1, 15.2] | yes |
| STR_NorthRoundTurret | rim lower | 30.3 → 30.3 | 93.3 → 93.3 | [-94.8, 7.4] → [-94.8, 7.4] |  |
| STR_NWConnectingWing | west roof | 228.3 → 13.9 | 335.6 → 28.6 | [-271.9, 193.0] → [3.5, -28.0] |  |
| STR_NWConnectingWing | gable hip | 461.7 → 23.7 | 540.8 → 44.7 | [-483.5, 242.8] → [-9.6, 43.8] |  |
| STR_NWConnectingWing | apron | 342.9 → 17.6 | 475.2 → 72.5 | [-345.5, 324.4] → [-69.5, 9.4] |  |
| STR_FormalGardens | upper garden wall | — → 12.3 | no visible edge → 76.3 | — → [-74.2, 13.0] |  |
| STR_FormalGardens | front walk edge | — → 9.7 | no visible edge → 85.1 | — → [-76.0, 32.9] |  |
| STR_FormalGardens | west parapet | — → 13.8 | no visible edge → 47.0 | — → [-43.7, -17.2] |  |
| STR_HollowRoundTurret | open rim | — → 9.2 | no visible edge → 24.0 | — → [-22.8, 7.6] |  |
| STR_CourtyardStairs | left cheek | 19.2 → 2.0 | 42.8 → 4.0 | [42.1, 3.0] → [-3.2, -2.4] |  |
| STR_CourtyardStairs | upper tread | 29.5 → 4.0 | 53.0 → 7.9 | [-40.9, 31.1] → [-2.9, 7.1] |  |
| STR_LionShieldBastion | front crown | 102.8 → 14.9 | 241.3 → 45.7 | [229.0, 70.8] → [44.0, 3.8] |  |
| STR_LionShieldBastion | upper return | 11.8 → 9.7 | 23.8 → 23.3 | [20.0, 13.0] → [-5.1, 22.9] |  |
| STR_WisteriaGateway | crown | 51.7 → 5.3 | 108.0 → 17.5 | [73.3, 78.1] → [2.9, -17.1] |  |
| STR_WisteriaGateway | arch opening | 49.2 → 9.3 | 146.1 → 21.7 | [145.4, 19.4] → [21.7, -2.0] |  |
| STR_WisteriaGateway | east pier | 174.2 → 8.5 | 188.1 → 20.5 | [-186.2, -26.7] → [-20.2, -1.7] |  |
| STR_RoundGrandTower | belt | 208.5 → — | 357.9 → no visible edge | [-345.0, -86.1] → — |  |

## Below owning structures

| Masterplan ID | Landmark | Before | After | Worst named visible trace | Boundary p95 before → after | Diagnosis and geometry decision |
|---|---|---|---|---|---|---|
| STR_SunkenLawn | northwest coping corner | 12.2 [+1.2, +12.1] | 12.2 [+1.2, +12.1] | back wall | 32.6 → 14.3 | Extend the garden to the foreground hedge. The rear corners constrain framing, while the lawn side directions disagree with a rectangular plan. |
| STR_SunkenLawnLeftSteps | top of west string | 36.3 [+11.4, +34.5] | 36.3 [+11.4, +34.5] | west string | 33.3 → 33.3 | Retain the seven-riser side flight on the lawn level. The held-out west string exposes a depth or landing-location error. |
| STR_GrandStaircase | west cheek at foot | 31.4 [-26.7, +16.4] | 18.8 [-9, +16.5] | lower right cheek | 4.6 → 10.6 | Offset three flights in plan with two level transfers. The lower end turns behind the hedge. Widen the two upper flights on the east side while preserving the lower width. |
| STR_RetainingArcade | third arch apex | 74.4 [+70.7, +23.2] (occluded) | 3.5 [+0.2, -3.5] | coping west | 131.6 → 39.4 | Expose the arches by lowering the foreground grade. The coping remains partly buried and its crest differs from the arch crowns. |
| STR_CragWatchPavilion | roof tip | 19.7 [-5.7, +18.8] | 0.7 [-0.7, -0.2] | roof | 31.8 → 4.7 | Move the cap and change the roof section above the observation sill. The talus obscures the footing. |
| STR_UpperCragSwitchbackWall | terrace crest | 30 [+0, +30] | 9 [+0, +9] | crenellated ledge | 29.4 → 3.0 | Follow the stepped crag section with a traversable grade behind the wall. Planting interrupts its skyline. |
| STR_HillsideGatehouse | door apex | 8.1 [+8, +1.1] | 8.1 [+8, +1.1] | roof | 20.3 → 13.6 | Use an asymmetric roof profile over the through opening. Keep the socket aligned with the approach. |
| STR_HillsideDrumBastion | corbeled drum crown | 5 [+0, +5] | 8 [+0, +8] | crown | 7.4 → 9.2 | Adjust the west drum width and shoulder location relative to the clock shaft. |
| STR_HillsideDrumBastionEast | east drum crown | no visible crossing | 11 [+0, +11] | crown | 24.0 → 12.4 | Separate the east drum from the main shoulder. The outer edge and crown remain offset. |
| STR_CliffsideArchedConnector | arcade roof | no visible crossing | 1 [+0, -1] | arcade | 47.2 → 13.6 | Expose the recessed arcade between the keep and round tower. Their footprints limit the visible span. |
| STR_RoundGrandTower | east bartizan tip | 46.8 [+21.8, +41.5] | 4.2 [-1, +4.1] | shoulder | 17.6 → 5.2 | Narrow and reposition the drum. The stepped east shoulder sets the left edge of the bridge sky opening. |
| STR_SkybridgeArch | intrados crown | 28.8 [+15.1, +24.5] | 5.7 [+4.8, -3.1] | soffit | 37.7 → 4.7 | Raise the shallow arch and lower the parapet. The intrados, two tower faces and lower shoulder bound the opening. |
| STR_TallGrandTower | east shaft | 22 [+22, +0] | 11 [+11, +0] | east shoulder | 2.7 → 3.5 | Step the visible shaft and set the west shoulder against the bridge. The plate crops the upper mass. |
| STR_ArchedGalleryWing | roof against lower tower | 17 [+0, +17] | 2 [+0, +2] | lower course | 21.3 → 7.0 | Place the long gallery across the tall shaft. Its lower course crosses another mass. |
| STR_ClockBellTower | clock face centre | 5.3 [+4.3, -3.1] | 5.3 [+4.3, -3.1] | belfry floor | 4.4 → 4.4 | Place the clock and open upper stage independently of the nearer bastions. Their crowns hide the foot. |
| STR_BellTowerTurret | cap tip | 15.5 [+6.6, -14] | 0.2 [-0.1, -0.2] | cap | 11.2 → 2.8 | Set the small cap relative to the belfry. Its lower shaft blends into the adjacent tower. |
| STR_EastConicalTower | cap tip | 8.7 [+7.9, +3.5] | 3.7 [-0.6, +3.7] | shaft | 34.7 → 4.4 | Reposition the cone relative to the east wing. A visible roof overlap constrains the shoulder. |
| STR_EastGothicWing | cross-gable peak | 42.4 [+41.9, -6.5] | 0.3 [-0.2, +0.2] | cross gable | 23.6 → 5.3 | Rotate the nave and move the west cross-gable along its ridge. The remaining eave mismatch is independent of the peak. |
| STR_EastSpireTower | lantern spire tip | 17.7 [+16.4, +6.6] | 7.7 [+3.3, +6.9] | tip | 17.5 → 7.6 | The far-right lantern is a separate silhouette. Its reserved tip tests the overall skyline scale. |

### Below landmark correspondence

| Structure | Feature | Reference x, y | Measurement | Before | After | Held out |
|---|---|---|---|---|---|---|
| STR_SunkenLawn | northwest coping corner | [454, 744] | corresponding world point | 12.2 [+1.2, +12.1] | 12.2 [+1.2, +12.1] |  |
| STR_SunkenLawn | northeast coping corner | [1286, 751] | corresponding world point | 7.8 [+1.7, +7.6] | 7.8 [+1.7, +7.6] |  |
| STR_SunkenLawnLeftSteps | top of west string | [591, 713] | corresponding world point | 36.3 [+11.4, +34.5] | 36.3 [+11.4, +34.5] | yes |
| STR_GrandStaircase | landing west edge | [1069, 614] | corresponding world point | 24.7 [-23.7, -7] (occluded) | 5.2 [-3.9, -3.4] (occluded) |  |
| STR_GrandStaircase | landing east edge | [1110, 614] | corresponding world point | 16.5 [+14.8, -7.2] | 3.6 [+0.8, -3.5] |  |
| STR_GrandStaircase | west cheek at foot | [1120, 767] | corresponding world point | 31.4 [-26.7, +16.4] | 18.8 [-9, +16.5] |  |
| STR_GrandStaircase | east cheek at foot | [1161, 767] | corresponding world point | 42.2 [+38.7, +16.8] | 17 [+3.1, +16.7] |  |
| STR_RetainingArcade | first arch apex | [890, 465] | corresponding world point | 65.8 [+60.6, +25.6] | 1.3 [+0.6, -1.1] |  |
| STR_RetainingArcade | third arch apex | [947, 467] | corresponding world point | 74.4 [+70.7, +23.2] (occluded) | 3.5 [+0.2, -3.5] |  |
| STR_CragWatchPavilion | roof tip | [821, 369] | corresponding world point | 19.7 [-5.7, +18.8] | 0.7 [-0.7, -0.2] |  |
| STR_UpperCragSwitchbackWall | terrace crest | [1149, 296] | visible owner top section | 30 [+0, +30] | 9 [+0, +9] |  |
| STR_HillsideGatehouse | door apex | [1231, 418] | corresponding world point | 8.1 [+8, +1.1] | 8.1 [+8, +1.1] |  |
| STR_HillsideDrumBastion | corbeled drum crown | [1267, 170] | visible owner top section | 5 [+0, +5] | 8 [+0, +8] |  |
| STR_HillsideDrumBastionEast | east drum crown | [1324, 159] | visible owner top section | no visible crossing | 11 [+0, +11] |  |
| STR_CliffsideArchedConnector | arcade roof | [879, 214] | visible owner top section | no visible crossing | 1 [+0, -1] |  |
| STR_RoundGrandTower | drum west shoulder | [891, 92] | visible owner left section | 2 [-2, +0] | 1 [+1, +0] |  |
| STR_RoundGrandTower | east bartizan tip | [956, 20] | corresponding world point | 46.8 [+21.8, +41.5] | 4.2 [-1, +4.1] |  |
| STR_SkybridgeArch | intrados crown | [1014, 117] | corresponding world point | 28.8 [+15.1, +24.5] | 5.7 [+4.8, -3.1] |  |
| STR_TallGrandTower | west shaft | [1052, 150] | visible owner left section | 12 [+12, +0] | 3 [-3, +0] |  |
| STR_TallGrandTower | east shaft | [1143, 150] | visible owner right section | 22 [+22, +0] | 11 [+11, +0] |  |
| STR_ArchedGalleryWing | roof against lower tower | [1181, 188] | visible owner top section | 17 [+0, +17] | 2 [+0, +2] |  |
| STR_ClockBellTower | clock face centre | [1264, 90] | corresponding world point | 5.3 [+4.3, -3.1] | 5.3 [+4.3, -3.1] |  |
| STR_BellTowerTurret | cap tip | [1236, 108] | corresponding world point | 15.5 [+6.6, -14] | 0.2 [-0.1, -0.2] |  |
| STR_EastConicalTower | cap tip | [1391, 79] | corresponding world point | 8.7 [+7.9, +3.5] | 3.7 [-0.6, +3.7] |  |
| STR_EastGothicWing | cross-gable peak | [1426, 130] | corresponding world point | 42.4 [+41.9, -6.5] | 0.3 [-0.2, +0.2] |  |
| STR_EastSpireTower | lantern spire tip | [1574, 31] | corresponding world point | 17.7 [+16.4, +6.6] | 7.7 [+3.3, +6.9] | yes |

### Below visible boundaries

The signed offset is the vector to the nearest edge at a sample near p95. The worst sample can move along a curve between passes.

| Owner | Trace | Mean before → after | p95 before → after | Offset before → after | Held out |
|---|---|---|---|---|---|
| STR_SunkenLawn | back wall | 10.6 → 8.9 | 32.6 → 14.3 | [-32.6, -6.6] → [-11.6, 8.4] |  |
| STR_SunkenLawn | east wall | 6.0 → 4.0 | 25.6 → 10.3 | [-7.6, -23.4] → [2.2, -10.0] |  |
| STR_SunkenLawn | west wall | 8.6 → 6.8 | 16.3 → 11.5 | [-0.1, 16.5] → [0.2, -11.5] |  |
| STR_SunkenLawn | foreground hedge | 49.0 → 1.8 | 72.9 → 4.1 | [-10.3, -72.1] → [0.3, 4.1] |  |
| STR_SunkenLawnLeftSteps | west string | 22.6 → 22.6 | 33.3 → 33.3 | [8.0, 34.0] → [8.0, 34.0] | yes |
| STR_SunkenLawnLeftSteps | east edge | 12.8 → 12.8 | 29.0 → 29.0 | [0.0, 31.0] → [0.0, 31.0] |  |
| STR_GrandStaircase | lower left cheek | 4.7 → 2.7 | 10.8 → 6.5 | [-0.5, -11.0] → [0.1, -7.5] |  |
| STR_GrandStaircase | lower right cheek | 2.2 → 5.1 | 4.6 → 10.6 | [0.0, -5.0] → [-10.7, 0.0] |  |
| STR_GrandStaircase | upper left cheek | 4.2 → 0.6 | 9.4 → 1.1 | [0.0, -9.6] → [-1.0, 0.4] |  |
| STR_GrandStaircase | upper right cheek | 6.5 → 1.9 | 11.6 → 3.5 | [0.4, -11.6] → [-3.4, -0.4] |  |
| STR_GrandStaircase | upper landing | 7.0 → 3.1 | 7.0 → 4.0 | [-0.4, -7.0] → [-0.4, -4.0] |  |
| STR_RetainingArcade | coping west | 85.3 → 7.7 | 131.6 → 39.4 | [-108.7, 76.7] → [40.8, -2.9] |  |
| STR_RetainingArcade | central coping | 57.1 → 10.5 | 141.8 → 39.4 | [-135.8, 38.8] → [38.6, 5.2] |  |
| STR_RetainingArcade | arch crowns | 41.7 → 2.1 | 53.6 → 5.1 | [54.0, 8.0] → [-3.0, -5.0] |  |
| STR_RetainingArcade | third arch | 2.1 → 2.2 | 4.4 → 3.0 | [-2.0, -4.0] → [0.0, -3.0] |  |
| STR_CragWatchPavilion | roof | 21.4 → 2.5 | 31.8 → 4.7 | [-22.7, 21.2] → [-2.7, 3.7] |  |
| STR_CragWatchPavilion | lookout sill | 7.4 → 2.7 | 16.8 → 4.0 | [-14.0, 13.0] → [0.4, -4.0] |  |
| STR_UpperCragSwitchbackWall | crenellated ledge | 24.8 → 1.2 | 29.4 → 3.0 | [1.5, 28.8] → [-3.0, 0.4] |  |
| STR_HillsideGatehouse | roof | 16.4 → 6.2 | 20.3 → 13.6 | [-1.7, 19.9] → [-0.3, 13.4] |  |
| STR_HillsideGatehouse | portal | 11.2 → 4.5 | 27.3 → 12.0 | [-16.0, -21.0] → [12.0, 0.0] |  |
| STR_HillsideGatehouse | west door | 5.3 → 5.7 | 10.5 → 10.5 | [-10.7, 0.3] → [-10.7, 0.3] |  |
| STR_HillsideDrumBastion | crown | 4.7 → 5.5 | 7.4 → 9.2 | [2.0, 7.0] → [4.0, 8.0] |  |
| STR_HillsideDrumBastion | shaft left | 5.9 → 1.3 | 9.0 → 3.5 | [9.1, 0.2] → [1.8, 3.3] |  |
| STR_HillsideDrumBastionEast | crown | 13.2 → 8.2 | 24.0 → 12.4 | [23.0, 10.0] → [4.0, 12.0] |  |
| STR_HillsideDrumBastionEast | shaft right | 10.0 → 6.1 | 20.3 → 10.1 | [2.6, -18.7] → [10.1, -0.5] |  |
| STR_CliffsideArchedConnector | arcade | 34.2 → 8.9 | 47.2 → 13.6 | [47.0, 13.0] → [4.0, -14.0] |  |
| STR_CliffsideArchedConnector | arch mouth | 27.5 → 2.2 | 34.8 → 3.1 | [35.0, -4.0] → [-3.0, 1.0] |  |
| STR_RoundGrandTower | left drum | 5.7 → 1.0 | 13.1 → 1.7 | [11.5, -6.3] → [-1.7, 0.0] |  |
| STR_RoundGrandTower | shoulder | 8.0 → 2.4 | 17.6 → 5.2 | [-15.0, -8.0] → [-0.3, 5.0] |  |
| STR_RoundGrandTower | east bartizan | 6.5 → 2.9 | 13.4 → 5.2 | [11.2, -5.0] → [-1.0, 5.0] |  |
| STR_SkybridgeArch | deck | 15.0 → 2.4 | 25.1 → 4.3 | [21.5, 10.2] → [-1.9, -3.6] |  |
| STR_SkybridgeArch | soffit | 21.9 → 3.3 | 37.7 → 4.7 | [30.0, 22.0] → [0.3, -4.7] |  |
| STR_SkybridgeArch | opening left | 8.2 → 0.7 | 8.9 → 1.2 | [-8.1, 3.7] → [-1.2, 0.2] |  |
| STR_SkybridgeArch | opening right | 10.4 → 0.9 | 12.0 → 1.2 | [12.0, -0.4] → [1.0, -0.5] |  |
| STR_TallGrandTower | west shoulder | 8.2 → 1.1 | 12.3 → 2.5 | [12.3, -0.2] → [2.5, -0.4] |  |
| STR_TallGrandTower | east shoulder | 1.6 → 1.9 | 2.7 → 3.5 | [-2.6, -0.1] → [3.4, -0.3] |  |
| STR_ArchedGalleryWing | upper eave | 11.0 → 2.6 | 22.0 → 3.1 | [20.8, 8.2] → [-0.1, 3.1] |  |
| STR_ArchedGalleryWing | lower course | 7.4 → 3.3 | 21.3 → 7.0 | [22.0, 0.3] → [-7.0, 1.7] |  |
| STR_ClockBellTower | belfry floor | 2.0 → 2.0 | 4.4 → 4.4 | [0.0, -4.0] → [0.0, -4.0] |  |
| STR_ClockBellTower | clock centre | 3.6 → 3.6 | 3.6 → 3.6 | [-3.0, 2.0] → [-3.0, 2.0] |  |
| STR_BellTowerTurret | cap | 5.6 → 1.2 | 11.2 → 2.8 | [10.6, -3.6] → [2.6, -0.6] |  |
| STR_EastConicalTower | spire | 7.5 → 1.9 | 10.5 → 3.2 | [10.0, 3.1] → [3.0, 0.0] |  |
| STR_EastConicalTower | shaft | 12.6 → 3.1 | 34.7 → 4.4 | [3.1, -33.6] → [-3.3, -2.7] |  |
| STR_EastGothicWing | cross gable | 16.3 → 3.1 | 23.6 → 5.3 | [17.0, 17.0] → [5.0, 3.0] |  |
| STR_EastGothicWing | long eave | 6.1 → 2.1 | 11.3 → 4.0 | [-2.2, 11.0] → [0.2, 4.0] |  |
| STR_EastSpireTower | tip | 17.5 → 7.6 | 17.5 → 7.6 | [16.0, 7.0] → [3.0, 7.0] | yes |
| STR_EastSpireTower | lantern shoulder | 8.5 → 3.0 | 18.9 → 6.7 | [20.0, 3.0] → [7.0, 3.0] |  |
| STR_GreatHall | west tips | 6.6 → 4.7 | 14.0 → 10.7 | [-14.0, 0.0] → [-9.4, 4.4] |  |
| STR_GreatHall | ridge and fleche | 5.7 → 18.8 | 14.1 → 37.1 | [-13.2, 3.5] → [-36.0, 9.0] |  |
| STR_IvyCourtyardWing | upper wall | 29.3 → 27.9 | 54.9 → 57.6 | [53.1, 5.9] → [56.1, -0.1] |  |
| STR_IvyOctagonalTurret | crown | 3.7 → 4.6 | 8.8 → 13.0 | [-10.0, 0.0] → [-15.0, 0.0] |  |
| STR_MachicolatedKeep | pinnacles | 9.5 → 6.6 | 22.5 → 17.0 | [6.1, 22.2] → [-8.0, 15.0] |  |
| TER_MainCliffCampus | left crag break | 54.6 → 20.3 | 75.7 → 32.0 | [-39.9, -64.7] → [9.4, -31.0] |  |
| TER_MainCliffCampus | crag below keep | 16.8 → 12.7 | 31.8 → 22.2 | [-23.8, -21.8] → [-6.0, 22.0] |  |
| TER_MainCliffCampus | arcade talus | 3.0 → 4.8 | 7.0 → 11.6 | [7.0, 2.0] → [-5.1, 10.4] |  |
| FIG_Human | front row | 17.3 → 21.2 | 25.4 → 22.2 | [-16.0, -22.0] → [22.0, 4.0] |  |
| FIG_Human | rear row | 2.1 → 12.1 | 3.8 → 13.4 | [-3.0, 3.0] → [13.0, 4.0] |  |
| FIG_Human | gold centre | 6.8 → 0.6 | 8.0 → 1.7 | [8.0, 0.0] → [-2.0, 0.0] |  |

## Lower-plate openings and scale

Intervals give the two visible outer edges at a fixed native row. Bridge cuts use contiguous background pixels connected to x=1024 or y=160. A missing span means that seed is blocked. Figure rows give projected visible heights in pixels.

| Section | Plate | Before | After | Held out |
|---|---|---|---|---|
| bridge sky @ y=125 | [998, 1040] | None | [999, 1028] |  |
| bridge sky @ y=140 | [998, 1052] | None | [999, 1048] |  |
| bridge sky @ y=165 | [1000, 1052] | [1006, 1046] | [1000, 1048] |  |
| bridge sky @ y=190 | [999, 1052] | [997, 1058] | [1000, 1049] |  |
| bridge sky @ y=220 | [1020, 1053] | [994, 1060] | [1001, 1050] |  |
| bridge sky floor @ x=1016 | 222 | 305 | 236 | yes |
| bridge sky floor @ x=1025 | 232 | 306 | 235 | yes |
| bridge sky floor @ x=1035 | 235 | 307 | 233 | yes |
| stair outer cheeks @ y=625 | [1065, 1120] | [1036, 1153] | [1061, 1118] |  |
| stair outer cheeks @ y=660 | [1068, 1128] | [1047, 1164] | [1064, 1126] |  |
| stair outer cheeks @ y=700 | [1070, 1138] | [1057, 1188] | [1070, 1138] |  |
| stair outer cheeks @ y=756 | [1120, 1160] | [1078, 1213] | [1102, 1164] |  |
| figure height front | 46 | 39 | 52 | yes |
| figure height rear | 30 | 34 | 33 | yes |
| figure height gold | 36 | 39 | 39 | yes |
