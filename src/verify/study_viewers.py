"""Integration checks requiring both local comparison pages and Node."""
import unittest

from src.verify import viewer_links as migration


class StudyViewers(unittest.TestCase):
    def test_no_cross_generation_alias(self):
        r3 = migration.parse(migration.PAGES[0].read_text())[1]
        r4 = migration.parse(migration.PAGES[1].read_text())[1]
        for db, root, alias, expected in ((r3, migration.R3, 'J', 'J-candidate-3'),
                                         (r4, migration.R4, 'J', 'J-candidate'),
                                         (r3, migration.R3, 'Q', 'Lantern19-candidate'),
                                         (r4, migration.R4, 'Q', 'Q-candidate')):
            self.assertEqual(migration.packed_path(root, db['scenes'][alias], 'candidate').stem, expected)
        self.assertFalse(r3["scenes"]["J"].get("layoutRig"))

    def test_no_drift_of_images_or_history(self):
        for page in migration.PAGES:
            text = page.read_text()
            pre, db, after = migration.parse(text)
            self.assertEqual(pre + migration.encode(db["scenes"], page) + after, text)
            new = migration.controls(after)
            self.assertEqual(migration.controls(new), new)
            self.assertEqual(new.split("function hashUpdate()")[1].split("function configure(")[0],
                             after.split("function hashUpdate()")[1].split("function configure(")[0])
            for kind in ["layout", "candidate"]:
                self.assertIn("link(m." + kind + "Proof,", new)
            self.assertEqual(migration.parse(pre + migration.encode(db["scenes"], page) + new)[1], db)

    def test_controller_after_all_link_substitutions(self):
        # Synthetic paths exercise the controls even on a machine with a migration still in progress.
        # The live plan separately checks the real files and Blender evidence.
        for page, states in zip(migration.PAGES, [5400, 8538]):
            text = page.read_text()
            pre, db, after = migration.parse(text)
            counts = 0
            for item in db["scenes"].values():
                for kind in migration.STEMS:
                    if not item.get(kind+"Proof"):
                        continue
                    old = migration.packed_path(page.parent, item, kind)
                    dest = old.parent.parent / "linked" / (old.stem + "-link")
                    item.update({kind+"External":True, kind+"Frames":list(migration.load(old)["views"]),
                                 kind+"Proof":migration.rel(dest.with_suffix(".json"),page.parent),
                                 kind+"Rig":migration.rel(dest.with_suffix(".blend"),page.parent)})
                    counts += 1
            proposed = pre + migration.encode(db["scenes"], page) + migration.controls(after)
            self.assertEqual(counts, 27 if page.parent == migration.R3 else 48)
            self.assertEqual(migration.exercise(page, text, proposed)["states"], states)


if __name__ == "__main__":
    unittest.main()
