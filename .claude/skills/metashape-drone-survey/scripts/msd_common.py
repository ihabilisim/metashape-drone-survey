"""Ortak yardımcılar. Metashape 2.1.3 gömülü Python 3.9 ile çalışır (numpy/PIL yok)."""
import json
import math
import os

import Metashape as M

MASTER = "MASTER_FINAL_ALIGNMENT"
WGS84 = M.CoordinateSystem("EPSG::4326")

DEFAULTS = {
    "project": "",
    "chunk": "",
    "ppk": {"file": "", "crs": "", "flights": [], "max_gap_s": 0.5, "allow_partial": False, "allow_float": False},
    "quality": {"threshold": 0.5, "auto_disable": False},
    "reference": {"camera_accuracy_m": [0.04, 0.04, 0.06], "rotation_accuracy_deg": 1000.0,
                  "marker_accuracy_m": 0.025, "scalebar_accuracy_m": 0.001, "marker_accuracy_pix": 0.5,
                  "tiepoint_accuracy_pix": 1.0},
    "align": {"downscale": 1, "keypoint_limit": 80000, "tiepoint_limit": 0, "generic_preselection": False,
              "filter_stationary_points": True, "guided_matching": False},
    "markers": {"ykn_file": "", "columns": "nyxz", "delimiter": "", "epsg": 4326, "check_points": [],
                "allow_no_check_points": False, "crops_per_marker": 8},
    "optimize": {"use_camera_reference": True, "gradual_selection": True, "reprojection_error": 0.5,
                 "max_removed_fraction": 0.1, "fit_b1_b2": False, "fit_k4": False},
    "review": {"pixel_error": 1.5, "error_factor": 2.0, "min_error_m": 0.05, "min_pins": 4},
    "boundary": {"file": "", "layers": [], "epsg": 3844, "buffer_m": 100.0, "min_camera_points": 100},
    "parts": {"count": 4, "overlap_m": 50.0, "camera_margin_m": 120.0, "groups": []},
    "cloud": {"downscale": 2, "filter": "mild"},
    "ground": {"max_angle": 30.0, "max_distance": 0.5, "max_terrain_slope": 90.0, "cell_size": 20.0,
               "erosion_radius": 0.5},
    "target": {"epsg": 3844, "ykn_file": "", "columns": "nyxz", "delimiter": "",
               "ykn_already_target": False, "geoid_file": "", "geoid_crs": ""},
    "dem": {"resolution": 1.0},
    "export": {"asc_path": "", "nodata": -9999},
}

class Stop(Exception):
    """Kullanıcının müdahalesi gereken, beklenen bir durma."""


def say(*a):
    print("[MSD]", *a, flush=True)


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        if k not in base:
            raise Stop("Bilinmeyen ayar: %s" % k)
        out[k] = _merge(base[k], v) if isinstance(base[k], dict) else v
    return out


class Ctx:
    def __init__(self, config_path):
        with open(config_path, encoding="utf-8") as f:
            self.cfg = _merge(DEFAULTS, json.load(f))
        self.project = os.path.abspath(os.path.expanduser(self.cfg["project"]))
        if not os.path.isfile(self.project):
            raise Stop("Proje bulunamadı: %s" % self.project)
        self.work = os.path.splitext(self.project)[0] + "_msdrone"
        os.makedirs(self.work, exist_ok=True)
        self.doc = M.Document()
        self.doc.open(self.project, read_only=False, ignore_lock=False)
        if self.doc.read_only:
            raise Stop("Proje salt okunur açıldı. Metashape arayüzünde kaydedip projeyi kapatın.")

    def save(self):
        self.doc.save()

    def chunk(self):
        """Hizalama aşamasının çalışma chunk'ı (PART ve MASTER dışındaki)."""
        name = self.cfg["chunk"]
        cands = [c for c in self.doc.chunks if (c.label == name if name else
                 not (c.label.startswith(("PART_", "YEDEK_")) or c.label == MASTER))]
        if len(cands) != 1:
            raise Stop("Çalışma chunk'ı tek değil (%s). Ayarda \"chunk\" adını verin. Mevcut: %s"
                       % (len(cands), [c.label for c in self.doc.chunks]))
        return cands[0]

    def master(self):
        for c in self.doc.chunks:
            if c.label == MASTER:
                return c
        raise Stop("%s yok; önce save-master çalıştırın." % MASTER)

    def parts(self):
        p = sorted((c for c in self.doc.chunks if c.label.startswith("PART_")), key=lambda c: c.label)
        if not p:
            raise Stop("PART chunk yok; önce parts çalıştırın.")
        return p

    def report(self, name, data):
        path = os.path.join(self.work, name + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        say("rapor:", path)


def marker_crs(chunk):
    return chunk.marker_crs or chunk.crs


def target_crs(ctx):
    return M.CoordinateSystem("EPSG::%d" % ctx.cfg["target"]["epsg"])


def fix_camera_crs(chunk):
    """YKN önce yüklenip chunk projeksiyona çevrildiyse kamera GPS'i hâlâ enlem/boylamdır."""
    loc = next((c.reference.location for c in chunk.cameras if c.reference.location), None)
    if loc and abs(loc.x) <= 180 and abs(loc.y) <= 90 and chunk.camera_crs is None \
            and not chunk.crs.wkt.startswith("GEOGCS"):
        chunk.camera_crs = WGS84
        say("kamera CRS'i WGS84 olarak ayarlandı")


def aligned(chunk):
    return [c for c in chunk.cameras if c.transform]


def pinned(marker):
    return [c for c, p in marker.projections.items() if p.pinned]


def to_ecef(chunk, xyz, crs):
    return chunk.crs.unproject(M.CoordinateSystem.transform(xyz, crs, chunk.crs))


def from_internal(chunk, point, crs):
    return M.CoordinateSystem.transform(chunk.crs.project(chunk.transform.matrix.mulp(point)), chunk.crs, crs)


def marker_errors(chunk):
    """Kontrol (YKN) ve check point hataları, metre."""
    rows = []
    crs = marker_crs(chunk)
    for m in chunk.markers:
        ref = m.reference.location
        if ref is None or m.position is None:
            continue
        true = to_ecef(chunk, ref, crs)
        d = chunk.crs.localframe(true).mulv(chunk.transform.matrix.mulp(m.position) - true)
        rows.append({"label": m.label, "type": "control" if m.reference.enabled else "check",
                     "pins": len(pinned(m)), "dx": round(d.x, 4), "dy": round(d.y, 4), "dz": round(d.z, 4),
                     "total": round(d.norm(), 4)})

    def rmse(kind):
        r = [x for x in rows if x["type"] == kind]
        if not r:
            return None
        return {"n": len(r), "xy": round(math.sqrt(sum(x["dx"] ** 2 + x["dy"] ** 2 for x in r) / len(r)), 4),
                "z": round(math.sqrt(sum(x["dz"] ** 2 for x in r) / len(r)), 4)}

    return {"markers": rows, "rmse_control": rmse("control"), "rmse_check": rmse("check")}


def say_errors(err):
    for r in err["markers"]:
        say("  %-12s %-7s pin=%-2d dX=%+.3f dY=%+.3f dZ=%+.3f m"
            % (r["label"], r["type"], r["pins"], r["dx"], r["dy"], r["dz"]))
    say("RMSE kontrol:", err["rmse_control"])
    say("RMSE check  :", err["rmse_check"])


def sample_tie_points(chunk, limit=40000):
    tp = chunk.tie_points
    if tp is None:
        raise Stop("Tie point yok; önce align çalıştırın.")
    pts = tp.points
    step = max(1, len(pts) // limit)
    out = []
    for i in range(0, len(pts), step):
        if pts[i].valid:
            c = pts[i].coord
            out.append(M.Vector([c.x / c.w, c.y / c.w, c.z / c.w]))
    return out


def read_points(path, columns, delimiter):
    """YKN listesi: {ad: Vector(x, y, z)}. Ayırıcı boşsa sekme/virgül/noktalı virgül/boşluk sezilir.
    Sayı içermeyen satırlar (başlık, boş) atlanır."""
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        raise Stop("YKN dosyası bulunamadı: %s" % path)
    rows, skipped = {}, []
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            sep = delimiter or next((c for c in ("\t", ";", ",") if c in line), None)
            v = [x.strip() for x in line.split(sep)]
            d = {k: v[i] for i, k in enumerate(columns) if i < len(v)}
            try:
                point = M.Vector([float(d["x"]), float(d["y"]), float(d["z"])])
                name = d["n"]
            except (KeyError, ValueError):
                skipped.append(line)
                continue
            if name in rows:
                raise Stop("YKN dosyasında aynı ad iki kez: %s" % name)
            rows[name] = point
    if not rows:
        raise Stop("YKN dosyasından nokta okunamadı; columns/delimiter ayarını kontrol edin: %s" % path)
    if skipped:
        say("okunmayan satır:", len(skipped), skipped[:3])
    return rows


def apply_reference_settings(chunk, ref):
    """Reference Settings penceresindeki değerler."""
    acc = ref["marker_accuracy_m"]
    chunk.camera_location_accuracy = M.Vector(ref["camera_accuracy_m"])
    chunk.camera_rotation_accuracy = M.Vector([ref["rotation_accuracy_deg"]] * 3)
    chunk.marker_location_accuracy = M.Vector([acc, acc, acc])
    chunk.marker_projection_accuracy = ref["marker_accuracy_pix"]
    chunk.scalebar_accuracy = ref["scalebar_accuracy_m"]
    chunk.tiepoint_accuracy = ref["tiepoint_accuracy_pix"]
