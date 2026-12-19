"""Read-only inventory and PPK review, optional RTKLIB solve and explicit import."""
import csv
import json
import math
import os
import re
import statistics
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import Metashape as M

import ppk
from msd_common import Stop, WGS84, aligned, say

TAG = "msdrone/ppk_quality"


def photo_path(cam):
    return Path(cam.photo.path).resolve()


def audit(ctx):
    groups = defaultdict(list)
    for cam in ctx.chunk().cameras:
        groups[photo_path(cam).parent].append(cam)
    inventory = []
    for folder, cams in groups.items():
        flags = Counter()
        for cam in cams:
            meta = cam.photo.meta
            flags[str(meta["DJI/RtkFlag"]) if "DJI/RtkFlag" in meta.keys() else "unknown"] += 1
        data = {"folder": str(folder), "photos": len(cams), "rtk_flags": dict(flags),
                "missing": [c.label for c in cams if not photo_path(c).is_file()]}
        files = [p for p in folder.iterdir() if p.is_file()] if folder.is_dir() else []
        data["gnss"] = [p.name for p in files if re.fullmatch(
            r"\.(mrk|obs|nav|bin|rtk|pos|rnx|\d\d[ong])", p.suffix.lower())]
        data["mrk"] = {}
        for f in files:
            if f.suffix.lower() == ".mrk":
                try:
                    data["mrk"][f.name] = len(ppk.events(f))
                except ppk.PPKError as exc:
                    data["mrk"][f.name] = str(exc)
                    say("UYARI", exc)
        say(folder.name, "fotoğraf", len(cams), "RTK bayrakları", dict(flags), "GNSS", data["gnss"],
            "eksik fotoğraf", len(data["missing"]))
        inventory.append(data)
    ctx.report("gnss-audit", inventory)


def process(ctx):
    cfg = ctx.cfg["ppk"]
    jobs = cfg["flights"]
    if not isinstance(jobs, list) or not jobs or cfg["file"]:
        raise Stop("Ham hesap için ppk.flights doldurulmalı ve ppk.file boş olmalı.")
    gap = cfg["max_gap_s"]
    if not isinstance(gap, (int, float)) or not math.isfinite(gap) or gap <= 0:
        raise Stop("ppk.max_gap_s pozitif olmalı.")
    cams = ctx.chunk().cameras
    output = Path(tempfile.mkdtemp(prefix="ppk-", dir=ctx.work))
    rows, seen = [], set()
    folders = defaultdict(list)
    for cam in cams:
        path = photo_path(cam)
        folders[path.parent].append(path)
    for i, job in enumerate(jobs, 1):
        if not isinstance(job, dict) or job.get("offset") not in ("dji_ned_mm", "zero_confirmed"):
            raise Stop("Her uçuşta MRK ofset biçimini doğrulayın (offset).")
        mrk = ppk.file_path(job.get("mrk"))
        if mrk.parent in seen:
            raise Stop("Aynı uçuş klasörü iki kez seçilmiş.")
        seen.add(mrk.parent)
        events = ppk.events(mrk)
        photos = {}
        for path in folders[mrk.parent]:
            key = ppk.photo_index(path)
            if key in photos:
                raise Stop(f"Tekrarlı poz numarası: {key}, {mrk.parent}")
            photos[key] = path
        if set(photos) != set(events):
            raise Stop(f"{mrk.name} ile kamera numaraları uyuşmuyor. MRK eksik {len(photos.keys()-events.keys())}, "
                       f"fotoğraf eksik {len(events.keys()-photos.keys())}.")
        track = ppk.solve(job, output / f"flight-{i}.pos")
        for key, path in photos.items():
            epoch, offsets = events[key]
            if job["offset"] == "zero_confirmed" and any(offsets):
                raise Stop("Sıfır ofset seçildi ama MRK ofsetleri sıfır değil.")
            try:
                s = ppk.camera_center(ppk.interpolate(track, epoch, gap), offsets)
            except ppk.PPKError as exc:
                raise Stop(f"{path.name}: {exc}") from exc
            rows.append((str(path), *s))
    out = output / "cameras.csv"
    with out.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(ppk.FIELDS)
        writer.writerows(rows)
    say("Proje değişmedi. ppk.file için üretilen dosya", out)
    ctx.report("ppk-process", {"file": str(out), "photos": len(rows),
                               "quality": dict(Counter(r[-1] for r in rows))})


def plan(ctx):
    cfg, chunk = ctx.cfg["ppk"], ctx.chunk()
    path = ppk.file_path(cfg["file"])
    if cfg["crs"] != "WGS84_ELLIPSOIDAL":
        raise Stop("Kamera merkezi koordinatlarını ve elipsoidal kotu doğrulayıp ppk.crs ayarlayın.")
    if not isinstance(cfg["allow_partial"], bool):
        raise Stop("ppk.allow_partial true veya false olmalı.")
    if not isinstance(cfg["allow_float"], bool):
        raise Stop("ppk.allow_float true veya false olmalı.")
    # Use full paths or unambiguous exact labels/file names, never row order.
    lookup = defaultdict(dict)
    for cam in chunk.cameras:
        f = photo_path(cam)
        for key in (str(f), f.name, cam.label):
            lookup[os.path.normcase(key)][cam.key] = cam
    matches, counts = {}, Counter()
    for name, s in ppk.read_csv(path):
        if Path(name).is_absolute():
            name = str(Path(name).resolve())
        candidates = lookup.get(os.path.normcase(name), {})
        if len(candidates) != 1:
            raise Stop(f"{name} için {len(candidates)} eşleşme. Fotoğrafın tam yolunu kullanın.")
        key, cam = next(iter(candidates.items()))
        if key in matches:
            raise Stop(f"Aynı kamera iki kez listelendi: {name}")
        matches[key] = (cam, s)
        counts[s.quality] += 1
    if not matches:
        raise Stop("PPK listesi boş.")
    missing = [str(photo_path(c)) for c in chunk.cameras if c.key not in matches]
    enabled = {"FIX", "FLOAT"} if cfg["allow_float"] else {"FIX"}
    rejected = [str(photo_path(c)) for c, s in matches.values() if s.quality not in enabled]
    flights = defaultdict(Counter)
    shifts = []
    crs = chunk.camera_crs or chunk.crs
    for cam, solution in matches.values():
        flights[str(photo_path(cam).parent)][solution.quality] += 1
        ref = cam.reference.location
        if ref is not None and crs and crs.wkt == WGS84.wkt:
            dx = math.radians(solution.lon - ref.x) * math.cos(math.radians(solution.lat))
            dy = math.radians(solution.lat - ref.y)
            shifts.append((6371000 * math.hypot(dx, dy), abs(solution.height - ref.z)))
    report = {"file": str(path), "matched": len(matches), "quality": dict(counts),
              "flight_quality": {k: dict(v) for k, v in flights.items()},
              "fix_percent": round(100 * counts["FIX"] / len(matches), 2),
              "unmatched": missing, "disabled_references": rejected,
              "sigma_max_enu_m": [max(s[i] for _, s in matches.values()) for i in range(3, 6)]}
    if shifts:
        report["reference_delta_m"] = {
            "xy_median": statistics.median(x for x, _ in shifts), "xy_max": max(x for x, _ in shifts),
            "z_median": statistics.median(z for _, z in shifts), "z_max": max(z for _, z in shifts)}
        say("Önceki kamera konumuna göre yaklaşık fark (m)", report["reference_delta_m"])
    ctx.report("ppk-review", report)
    say("PPK", dict(counts), "FIX %", report["fix_percent"], "eşleşmeyen", len(missing),
        "kapalı referans", len(rejected), "maks. sigma ENU (m)", report["sigma_max_enu_m"])
    return chunk, matches, enabled, report


def review(ctx):
    plan(ctx)


def import_ppk(ctx, dry_run=False):
    chunk, matches, enabled, report = plan(ctx)
    if aligned(chunk) or chunk.point_cloud is not None or chunk.elevation is not None:
        raise Stop("PPK aktarımı hizalamadan önce, ham proje kopyasında yapılmalı.")
    if report["unmatched"] and not ctx.cfg["ppk"]["allow_partial"]:
        raise Stop("Eşleşmeyen kameralar var. Karma uçuşta kalan referansları doğrulayıp allow_partial kullanın.")
    if len(matches) == len(report["disabled_references"]):
        raise Stop("Etkinleştirilebilecek PPK çözümü yok.")
    crs = chunk.camera_crs or chunk.crs
    if report["unmatched"] and (not crs or crs.wkt != WGS84.wkt):
        raise Stop("Kısmi aktarımda mevcut kamera CRS'i WGS84 olmalı.")
    if not ctx.cfg["optimize"]["use_camera_reference"]:
        say("UYARI: optimize.use_camera_reference kapalı, PPK dengelemede kullanılmayacak.")
    if dry_run:
        say("Önizleme tamamlandı, proje değiştirilmedi.")
        return
    backup = {"camera_crs": crs.wkt if crs else None, "cameras": []}
    for cam, _ in matches.values():
        ref = cam.reference
        backup["cameras"].append({"key": cam.key, "photo": str(photo_path(cam)), "enabled": ref.enabled,
                                  "location": list(ref.location) if ref.location is not None else None,
                                  "accuracy": list(ref.accuracy) if ref.accuracy is not None else None})
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="ppk-before-", suffix=".json",
                                     dir=ctx.work, delete=False) as stream:
        json.dump(backup, stream, ensure_ascii=False, indent=2)
        say("Eski referanslar", stream.name)
    chunk.camera_crs = WGS84
    for cam, s in matches.values():
        cam.reference.location = M.Vector(list(s[:3]))
        cam.reference.accuracy = M.Vector(list(s[3:6]))
        cam.reference.enabled = s.quality in enabled
        cam.meta[TAG] = s.quality
        cam.meta["msdrone/ppk_use"] = "1" if cam.reference.enabled else "0"
    ctx.save()
    say("Aktarılan kamera", len(matches))
