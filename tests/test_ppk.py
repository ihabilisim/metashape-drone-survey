"""Standard library tests. No project data or Metashape installation needed."""
import csv
import importlib
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / ".claude/skills/metashape-drone-survey/scripts"
sys.path.insert(0, str(SCRIPTS))
import ppk

with patch.dict(sys.modules, {"Metashape": Obj(Vector=list, CoordinateSystem=lambda _: Obj(wkt="WGS84"))}):
    stage = importlib.import_module("stage_ppk")
    georef = importlib.import_module("stage_georef")
    common = importlib.import_module("msd_common")


class PPKTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "coords.txt"
        self.cfg = dict(file=str(self.file), crs="WGS84_ELLIPSOIDAL", allow_float=False, allow_partial=False)
        self.cams = [Obj(key=i, label=str(i), transform=None, meta={},
                         photo=Obj(path=str(self.root / f"{i}.jpg"), meta={}),
                         reference=Obj(location=None, enabled=False, accuracy=None)) for i in range(2)]
        self.chunk = Obj(cameras=self.cams, camera_crs=None, crs=stage.WGS84, point_cloud=None,
                         elevation=None, optimizeCameras=lambda **kw: None)
        self.saved = False
        self.ctx = Obj(chunk=lambda: self.chunk, cfg=dict(common.DEFAULTS, ppk=self.cfg),
                       report=lambda *args: None, work=str(self.root), save=lambda: setattr(self, "saved", True))

    def write(self, rows):
        with self.file.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, delimiter=";")
            writer.writerow(ppk.FIELDS)
            writer.writerows(rows)

    def test_solver_discovery_without_path(self):
        target = self.root / (".metashape-drone-survey/bin/rnx2rtkp.exe" if ppk.os.name == "nt" else ".local/bin/rnx2rtkp")
        target.parent.mkdir(parents=True)
        target.touch()
        target.chmod(0o700)
        with patch.object(Path, "home", return_value=self.root), patch.dict(ppk.os.environ, {"MSD_RNX2RTKP": "", "PATH": ""}):
            self.assertEqual(ppk.solver_path(), str(target))
            ppk.os.environ["MSD_RNX2RTKP"] = str(self.root / "missing")
            with self.assertRaises(ppk.PPKError):
                ppk.solver_path()

    def test_import_and_adjust(self):
        self.write([["1.jpg", 32, 38, 800, .05, .06, .07, "FLOAT"],
                    ["0", 33, 39, 900, .01, .02, .03, "1"]])
        stage.import_ppk(self.ctx, True)
        self.assertFalse(self.saved)
        self.assertIsNone(self.cams[0].reference.location)
        stage.import_ppk(self.ctx)
        self.assertTrue(self.saved)
        georef._adjust(self.ctx, self.chunk, False)
        self.assertEqual(self.cams[0].reference.location, [33, 39, 900])
        self.assertEqual(self.cams[0].reference.accuracy, [.01, .02, .03])
        self.assertTrue(self.cams[0].reference.enabled)
        self.assertFalse(self.cams[1].reference.enabled)
        self.assertEqual(self.cams[1].reference.accuracy, [.05, .06, .07])

    def test_invalid_or_incomplete_no_write(self):
        row = ["0", 30, 40, 100, .1, .2, .3, "FIX"]
        for rows in ([row], [row, row], [row, ["bad"] + row[1:]], [row, ["1", "nan"] + row[2:]],
                     [row, ["1", 30, 40, 100, 0, .1, .1, "FIX"]]):
            self.write(rows)
            with self.assertRaises((common.Stop, ppk.PPKError)):
                stage.import_ppk(self.ctx)
            self.assertFalse(self.saved)
            self.assertIsNone(self.cams[0].reference.location)

    def test_ambiguous_names(self):
        self.cams[1].photo.path = str(self.root / "other/0.jpg")
        self.write([["0.jpg", 30, 40, 100, .1, .2, .3, "FIX"]])
        self.cfg["allow_partial"] = True
        with self.assertRaises(common.Stop):
            stage.import_ppk(self.ctx)

    def test_interpolation_offset_quality_and_gap(self):
        self.file.write_text("% GPST latitude(deg) longitude(deg) height(m) Q ns sdn(m) sde(m) sdu(m)\n"
                             "2200 1.0 40 30 100 1 11 .01 .02 .03\n"
                             "2200 1.2 40 30 102 2 11 .02 .04 .06\n")
        track = ppk.positions(self.file)
        t = ppk.gps_time(2200, 1.1)
        s = ppk.camera_center(ppk.interpolate(track, t, .5), [100, -100, 70])
        self.assertEqual(s.quality, "FLOAT")
        self.assertGreater(s.lat, 40)
        self.assertLess(s.lon, 30)
        self.assertAlmostEqual(s.height, 100.93, places=5)
        self.assertEqual(s[3:6], (.04, .02, .06))
        for epoch, gap in ((t, .1), (t-1, .5), (t+1, .5)):
            with self.assertRaises(ppk.PPKError):
                ppk.interpolate(track, epoch, gap)

    def test_process_matches_mrk_by_number(self):
        mrk = self.root / "sample.MRK"
        mrk.write_text("1 10 [2200] 0,N 0,E 0,V\n2 10.2 [2200] 0,N 0,E 0,V\n")
        for i, cam in enumerate(reversed(self.cams), 1):
            cam.photo.path = str(self.root / f"DJI_{i:04d}.JPG")
        self.cfg.update(file="", flights=[dict(mrk=str(mrk), offset="zero_confirmed")], max_gap_s=.5)
        t = ppk.gps_time(2200, 10)
        track = ([t, ppk.gps_time(2200, 10.2)],
                 [ppk.Solution(30, 40, h, .1, .2, .3, "FIX") for h in (500, 501)])
        with patch.object(ppk, "solve", return_value=track):
            stage.process(self.ctx)
            self.cfg["file"] = str(next(self.root.glob("ppk-*/cameras.csv")))
            _, rows, _, _ = stage.plan(self.ctx)
            self.assertEqual(rows[0][1].height, 501)
            self.assertEqual(rows[1][1].height, 500)
            self.cfg["file"] = ""
            self.cams[0].photo.path = str(self.root / "DJI_0003.JPG")
            with self.assertRaises(common.Stop):
                stage.process(self.ctx)
        self.assertFalse(self.saved)

    def test_existing_accuracy_preserved(self):
        self.cams[0].reference.accuracy = [.3, .4, .5]
        georef._adjust(self.ctx, self.chunk, False)
        self.assertEqual(self.cams[0].reference.accuracy, [.3, .4, .5])

    def test_refuse_aligned_project(self):
        self.write([[str(i), 30, 40, 100, .1, .2, .3, "FIX"] for i in range(2)])
        self.cams[0].transform = True
        with self.assertRaises(common.Stop):
            stage.import_ppk(self.ctx)
        self.assertFalse(self.saved)

    def test_mrk(self):
        self.file.write_text("3 1.234 [2300] 15,N 12,E 71,V\n")
        self.assertEqual(ppk.events(self.file)[3][1], [15, 12, 71])
        self.assertEqual(ppk.photo_index("DJI_20250907144410_0003_V.JPG"), 3)
        self.file.write_text("3 -259200 [-522] 0,N 0,E 0,V\n")
        with self.assertRaises(ppk.PPKError):
            ppk.events(self.file)


if __name__ == "__main__":
    unittest.main()
