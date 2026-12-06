"""Pair records by owning structure and feature within one view."""
def pair_features(before, after):
    def index(rows):
        result = {}
        for row in rows:
            key = row['structure'], row['feature'].strip()
            if key in result:
                raise ValueError(f"Duplicate feature {key}")
            result[key] = row
        return result

    a, b = index(before), index(after)
    if a.keys() != b.keys():
        raise ValueError(f"Unpaired features: {a.keys() ^ b.keys()}")
    return [(a[key], b[key]) for key in a]
