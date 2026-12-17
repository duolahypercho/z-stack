"""Run with unittest discovery from the skill directory, using the analyzer dependencies."""

import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import analyze_car as car
import numpy as np
import repair_loop


def view(name):
    def frame(kind):
        return {
            "image": kind + name,
            "anchors": [[40, 80], [160, 80], [100, 45]],
            "ground": 100,
        }

    return {
        "camera": "calibrated",
        "calibration": "synthetic orthographic fixture",
        "reference": frame("ref"),
        "model": frame("model"),
        "landmarks": {
            "line/crease": [[70, 50], [70, 50]],
            "headlight/tip": [[25, 60], [25, 60]],
            "taillight/tip": [[175, 60], [175, 60]],
        },
    }


class Measurements(unittest.TestCase):
    def setUp(self):
        self.spec = {
            "title": "Synthetic check",
            "source": "photograph",
            "views": {"left": view("left")},
        }
        self.left = self.spec["views"]["left"]
        self.pixels = np.zeros((120, 200, 4), dtype=np.uint8)
        self.pixels[40:100, 20:180, 3] = 255
        self.frames = {}
        loader = patch.object(
            car,
            "load_image",
            side_effect=lambda p, _: (p.name, self.frames.get(p.name, self.pixels)),
        )
        loader.start()
        self.addCleanup(loader.stop)

    def report(self):
        return car.analyze(self.spec, Path("."))[0]

    def test_scale_and_translation(self):
        self.frames["modelleft"] = np.pad(
            self.pixels.repeat(2, 0).repeat(2, 1), ((6, 0), (4, 0), (0, 0))
        )
        model = self.left["model"]
        model["anchors"] = (2 * np.array(model["anchors"]) + [4, 6]).tolist()
        model["ground"] = 206
        self.left["landmarks"] = {}
        result = self.report()
        self.assertFalse(result["ranked"])
        self.assertEqual(result["views"]["left"]["offset"], [-2, -3])
        self.assertTrue(result["missing"])

    def test_directions_and_ranking(self):
        image = self.frames["modelleft"] = self.pixels.copy()
        image[60:80, 13:20, 3] = 255
        image[40:44, 20:180, 3] = 0
        self.left["landmarks"]["line/crease"][1] = [73, 46]
        report = self.report()
        rows = {m["part"]: m for m in report["ranked"]}
        self.assertEqual(rows["Front overhang"]["delta"], 7)
        self.assertEqual(rows["Roof peak"]["delta"], -4)
        mark = rows["line/crease"]
        self.assertEqual((mark["delta"], mark["dx"], mark["dy"]), (5, 3, -4))
        self.assertEqual(report["ranked"][0]["severity"], 7 / 1.2)
        for k in ("reference", "model"):
            self.left[k]["anchors"][:2] = self.left[k]["anchors"][1::-1]
        self.assertIn("Rear overhang", [m["part"] for m in self.report()["ranked"]])

    def test_short_high_rear_without_lower_roof(self):
        image = self.frames["modelleft"] = self.pixels.copy()
        image[40:50, 164:180, 3] = 0
        r = self.report()
        rows = {m["part"]: m for m in r["views"]["left"]["metrics"]}
        self.assertEqual(rows["Rear edge at 90% height"]["delta"], -16)
        self.assertEqual(rows["Rear edge at 70% height"]["delta"], 0)
        self.assertEqual(rows["Roof peak"]["delta"], 0)
        self.assertEqual(rows["Rear overhang"]["delta"], 0)

    def test_local_dent_with_small_mean(self):
        self.spec["views"] = {"rear": view("rear")}
        image = self.frames["modelrear"] = self.pixels.copy()
        image[40:48, 94:106, 3] = 0
        report = self.report()
        self.assertEqual(
            [r["part"] for r in report["ranked"]], ["Largest local boundary gap"]
        )
        self.assertEqual(report["ranked"][0]["delta"], 8)
        self.assertEqual(report["views"]["rear"]["worst_pair"][1][1], 48.5)

    def test_holdout_and_conflicting_photos(self):
        self.left["model"]["anchors"][2] = [100, 51]
        self.spec["views"]["right"] = view("right")
        image = self.frames["refright"] = self.pixels.copy()
        image[40:52, 20:180, 3] = 0
        r = self.report()
        self.assertTrue(any("Roof peak" in c for c in r["conflicts"]))
        self.assertTrue(any("Anchor mismatch" in c for c in r["missing"]))
        self.assertTrue(r["status"].startswith("Resolve"))

    def test_bad_inputs(self):
        original = copy.deepcopy(self.left)
        for change in (
            {"image": "refleft"},
            {"ground": 110},
            {"crop": [20, 0, 200, 120]},
            {"anchors": [[40, 80], [160, 80], [40, 80]]},
            {"anchors": [[160, 80], [40, 80], [100, 45]]},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.left["model"] = {**original["model"], **change}
                self.report()
        self.spec["views"] = {"left": original, "right": original}
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.report()

    def complete_fixture(self):
        self.spec["views"] = {name: view(name) for name in car.VIEWS}
        self.spec["dimensions"] = {
            key: {"target_m": 2, "model_m": 2.01, "source": "fixture"}
            for key in ("length", "width", "height", "wheelbase")
        }
        self.spec["reviews"] = {
            k: {"status": "clear", "evidence": "fixture"} for k in car.REVIEWS
        }

    def test_dimensions_and_review_blockers(self):
        self.complete_fixture()
        r = self.report()
        self.assertFalse(r["missing"] or r["ranked"] or r["conflicts"] or r["blockers"])
        self.spec["dimensions"]["length"]["model_m"] = 2.02
        self.spec["reviews"]["surface"]["status"] = "defect"
        r = self.report()
        self.assertEqual(r["ranked"][0]["view"], "Physical")
        self.assertAlmostEqual(r["ranked"][0]["severity"], 2)
        self.assertTrue(r["blockers"])

    def test_strict_writes_incomplete_report(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "case.json"
            manifest.write_text(json.dumps(self.spec))
            out = Path(directory) / "report"
            with patch.object(
                sys, "argv", ["test", str(manifest), "--out", str(out), "--strict"]
            ):
                self.assertEqual(car.main(), 1)
            self.assertTrue(json.loads((out / "analysis.json").read_text())["missing"])
            self.assertNotIn("/*PAYLOAD*/", (out / "index.html").read_text())

    def test_fixes_and_regressions(self):
        self.complete_fixture()
        self.spec["dimensions"]["width"]["model_m"] = 2.1
        before = self.report()
        self.spec["dimensions"]["width"]["model_m"] = 2
        self.spec["views"]["left"]["landmarks"]["headlight/tip"][1][1] += 8
        after = self.report()
        self.assertEqual(repair_loop.evaluate(after, Path("."), before), "repair")
        states = {row["part"]: row["state"] for row in after["changes"]}
        self.assertEqual(states, {"width": "fixed", "headlight/tip": "regressed"})

    def test_control_drift_is_rejected(self):
        self.complete_fixture()
        prior = self.report()
        original = copy.deepcopy(self.spec)
        for change in (
            lambda s: s.update(limits={"outline": 5}),
            lambda s: s["views"].pop("top"),
            lambda s: s["views"]["left"].update(uncertainty_px=2),
            lambda s: s["views"]["rear"]["landmarks"].pop("line/crease"),
            lambda s: s["dimensions"]["width"].update(target_m=2.5),
            lambda s: s["views"]["top"]["reference"].update(image="substitute"),
        ):
            self.spec = copy.deepcopy(original)
            change(self.spec)
            with self.assertRaises(ValueError):
                repair_loop.evaluate(self.report(), Path("."), prior)

    def test_full_final_requires_current_review(self):
        self.complete_fixture()
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            master = base / "fixture.blend"
            master.write_bytes(b"synthetic master hash fixture")
            self.spec["blend"] = master.name
            manifest = base / "case.json"

            def run(name, *args):
                manifest.write_text(json.dumps(self.spec))
                out = base / name
                with (
                    patch.object(
                        sys, "argv", ["test", str(manifest), "--out", str(out), *args]
                    ),
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    code = car.main()
                return code, json.loads((out / "analysis.json").read_text())

            code, preflight = run("first", "--strict")
            self.assertEqual((code, preflight["action"]), (0, "final review"))
            args = ["--final", "--previous", str(base / "first" / "analysis.json")]
            self.assertEqual(run("unreviewed", *args)[0], 1)
            self.spec["reviewed_candidate"] = preflight["candidate"]
            code, r = run("approved", *args)
            self.assertEqual((code, r["action"]), (0, "pass"))
            self.spec["reviews"]["surface"]["status"] = "defect"
            self.assertEqual(run("surface", *args)[0], 1)
            self.spec["reviews"]["surface"]["status"] = "clear"
            self.spec["views"]["left"]["model"]["image"] = "updated"
            self.assertEqual(run("image", *args)[0], 1)
            self.spec["views"]["left"]["model"]["image"] = "modelleft"
            master.write_bytes(b"modified fixture")
            self.assertEqual(run("stale", *args)[0], 1)

    def test_batch_iterates_and_hands_back_for_review(self):
        self.complete_fixture()
        self.spec["dimensions"]["width"]["model_m"] = 2.25
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            program = base / "repair"
            program.write_text("""#!/usr/bin/env python3
import json,sys
from pathlib import Path
report=json.loads(Path(sys.argv[1]).read_text())
spec=report['inputs']
spec['dimensions']['width']['model_m']=max(2,spec['dimensions']['width']['model_m']-0.125)
(Path(sys.argv[2])/'candidate.json').write_text(json.dumps(spec))
""")
            program.chmod(0o700)
            manifest = base / "case.json"
            manifest.write_text(json.dumps(self.spec))
            out = base / "batch"
            with (
                patch.object(
                    sys,
                    "argv",
                    [
                        "test",
                        str(manifest),
                        "--out",
                        str(out),
                        "--repair",
                        str(program),
                    ],
                ),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(car.main(), 1)
            r = json.loads((out / "repair-02" / "report" / "analysis.json").read_text())
            self.assertEqual(r["action"], "final review")
            self.assertEqual(r["changes"][0]["state"], "fixed")
            self.assertFalse((out / "repair-03").exists())

    def test_batch_stops_blind_retries(self):
        self.complete_fixture()
        self.spec["dimensions"]["width"]["model_m"] = 2.1

        def repeat(_manifest, _out, previous):
            unchanged = self.report()
            repair_loop.evaluate(unchanged, Path("."), previous)
            return unchanged

        r = self.report()
        repair_loop.evaluate(r, Path("."))
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(repair_loop.subprocess, "run") as call,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            repair_loop.run_repairs(r, Path(directory), Path("fixture"), repeat)
            call.assert_called_once()
        self.spec["views"]["front"]["camera"] = "estimated"
        r = self.report()
        repair_loop.evaluate(r, Path("."))
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(repair_loop.subprocess, "run") as call,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            repair_loop.run_repairs(r, Path(directory), Path("fixture"), repeat)
            call.assert_not_called()
