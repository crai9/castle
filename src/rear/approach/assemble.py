"""Group approach pieces into stable named meshes."""
P4_BUCKET_RULES = [
    ("ApproachRoad_Deck", "P4_ApproachRoad"),
    ("ApproachRoad_RockBench", "P4_ApproachRockBench"),
    ("ApproachRoad_ArrivalSeat", "P4_ApproachRockBench"),
    ("ApproachRoad_Crag", "P4_ApproachRockBench"),
    ("ApproachRoad_", "P4_ApproachParapets"),
    ("WestConeCap", "P4_WestConeCap"),
    ("WestCone", "P4_WestCone"),
    ("InnerConeCap", "P4_InnerConeCap"),
    ("InnerCone", "P4_InnerCone"),
    ("EastWingReturn", "P4_EastWingReturn"),
    ("LeftLanternCap", "P4_LeftLanternCap"),
    ("LeftLantern", "P4_LeftLantern"),
    ("LeftGableRoof", "P4_LeftGableRoof"),
    ("LeftGable_RearLinkRoof", "P4_LeftGableRoof"),
    ("LeftGable", "P4_LeftGable"),
    ("LeftShoulderRoof", "P4_LeftShoulderRoof"),
    ("LeftShoulder", "P4_LeftShoulder"),
    ("MiddleRoof", "P4_MiddleRoof"),
    ("Middle_RightReturnRoof", "P4_MiddleRoof"),
    ("MiddleSpireCap", "P4_MiddleSpireCap"),
    ("MiddleSpire", "P4_MiddleSpire"),
    ("Middle", "P4_Middle"),
    ("BackRoofRoof", "P4_BackRoofRoof"),
    ("BackRoof", "P4_BackRoof"),
    ("StepRoof", "P4_StepRoof"),
    ("Step_RightShoulderRoof", "P4_StepRoof"),
    ("Step", "P4_Step"),
    ("CrossRoof", "P4_CrossRoof"),
    ("Cross_ForeBayRoof", "P4_CrossRoof"),
    ("Cross", "P4_Cross"),
    ("EndGableRoof", "P4_EndGableRoof"),
    ("EndGable_RightBayRoof", "P4_EndGableRoof"),
    ("EndGable", "P4_EndGable"),
    ("RightLinkRoof", "P4_RightLinkRoof"),
    ("RightLink", "P4_RightLink"),
]


def _p4_bucket_name(part_name):
    for prefix, bucket in P4_BUCKET_RULES:
        if part_name.startswith(prefix):
            return bucket
    return "P4_" + part_name
