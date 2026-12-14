"""Adım 8-16: parts, cloud, ground, transform, dem, export-asc."""
import json
import math
import os

import Metashape as M

from msd_common import (Stop, aligned, from_internal, marker_crs, marker_errors, pinned, read_points, sample_tie_points, say, say_errors,
                        target_crs)

NODATA_IN = -32767


def parts(ctx):
    master = ctx.master()
    p = ctx.cfg["parts"]
    if any(c.label.startswith("PART_") for c in ctx.doc.chunks):
        raise Stop("PART chunk'ları zaten var.")
    if p["groups"]:
        known = {g.label for g in master.camera_groups}
        unknown = {n for grp in p["groups"] for n in grp} - known
        if len(p["groups"]) != p["count"] or unknown:
            raise Stop("parts.groups %d liste olmalı; bilinmeyen grup: %s; mevcut: %s"
                       % (p["count"], sorted(unknown), sorted(known)))
    crs = target_crs(ctx)
    pts = [from_internal(master, q, crs) for q in sample_tie_points(master)]
    n = len(pts)
    mx, my = sum(q.x for q in pts) / n, sum(q.y for q in pts) / n
    sxx = sum((q.x - mx) ** 2 for q in pts)
    syy = sum((q.y - my) ** 2 for q in pts)
    sxy = sum((q.x - mx) * (q.y - my) for q in pts)
    th = 0.5 * math.atan2(2 * sxy, sxx - syy)
    ux, uy = math.cos(th), math.sin(th)

    def uv(x, y):
        return (x - mx) * ux + (y - my) * uy, -(x - mx) * uy + (y - my) * ux

    def xy(u, v):
        return mx + u * ux - v * uy, my + u * uy + v * ux

    us, vs, zs = zip(*[uv(q.x, q.y) + (q.z,) for q in pts])
    lo, hi = sorted(us)[int(n * 0.002)], sorted(us)[int(n * 0.998) - 1]
    vlo, vhi = sorted(vs)[int(n * 0.002)] - 10, sorted(vs)[int(n * 0.998) - 1] + 10
    zlo, zhi = sorted(zs)[int(n * 0.002)] - 30, sorted(zs)[int(n * 0.998) - 1] + 50
    step = (hi - lo) / p["count"]
    # Kamera seçimi konuma göre değil, gördüğü tie pointlere göre (eğik çekimde de doğru).
    tp = master.tie_points
    track_u = {}
    for i, pt in enumerate(tp.points):
        if pt.valid and i % 4 == 0:
            q = from_internal(master, M.Vector([pt.coord.x, pt.coord.y, pt.coord.z]) / pt.coord.w, crs)
            track_u[pt.track_id] = uv(q.x, q.y)[0]
    seen = {c.photo.path: [track_u[pr.track_id] for pr in tp.projections[c] if pr.track_id in track_u]
            for c in aligned(master)}
    info = []
    for i in range(p["count"]):
        a = lo + i * step - (p["overlap_m"] / 2 if i else 10)
        b = lo + (i + 1) * step + (p["overlap_m"] / 2 if i < p["count"] - 1 else 10)
        part = master.copy(items=[M.DataSource.TiePointsData], keypoints=False)
        part.label = "PART_%d" % (i + 1)
        uc, vc, zc = (a + b) / 2, (vlo + vhi) / 2, (zlo + zhi) / 2

        def internal(u, v, z):
            x, y = xy(u, v)
            e = part.crs.unproject(M.CoordinateSystem.transform(M.Vector([x, y, z]), crs, part.crs))
            return part.transform.matrix.inv().mulp(e)

        o = internal(uc, vc, zc)
        ex, ey, ez = internal(uc + 100, vc, zc) - o, internal(uc, vc + 100, zc) - o, internal(uc, vc, zc + 100) - o
        k = ex.norm() / 100
        ex, ey, ez = ex.normalized(), ey.normalized(), ez.normalized()
        region = M.Region()
        region.center = o
        region.rot = M.Matrix([[ex.x, ey.x, ez.x], [ex.y, ey.y, ez.y], [ex.z, ey.z, ez.z]])
        region.size = M.Vector([(b - a) * k, (vhi - vlo) * k, (zhi - zlo) * k])
        part.region = region
        m_ = p["camera_margin_m"]
        keys = {k for k, v in seen.items() if sum(a - m_ <= u <= b + m_ for u in v) >= 25}
        if p["groups"]:  # yalnız bu PART'a ait uçuş grupları
            wanted = set(p["groups"][i])
            keys &= {c.photo.path for c in master.cameras if c.group and c.group.label in wanted}
        for c in part.cameras:
            c.enabled = c.enabled and c.photo.path in keys
        rec = {"part": i + 1, "count": p["count"], "origin": [mx, my], "theta": th, "u": [a, b], "v": [vlo, vhi],
               "epsg": ctx.cfg["target"]["epsg"], "cameras": sum(c.enabled for c in part.cameras)}
        part.meta["msdrone/part"] = json.dumps(rec)
        info.append(rec)
        say("%s uzunluk=%.0f m genişlik=%.0f m kamera=%d" % (part.label, b - a, vhi - vlo, rec["cameras"]))
    weak = [r["part"] for r in info if r["cameras"] < 3]
    if weak:
        raise Stop("PART %s için 3'ten az kamera var; kaydedilmedi. parts.count'u azaltın ya da uçuş/tie point "
                   "kapsamını kontrol edin (eğik fotoğraflar uzaktaki araziyi kapsama katar)." % weak)
    ctx.save()
    ctx.report("parts", info)


def cloud(ctx, only=None):
    c = ctx.cfg["cloud"]
    mode = {"mild": M.MildFiltering, "moderate": M.ModerateFiltering,
            "aggressive": M.AggressiveFiltering, "none": M.NoFiltering}[c["filter"]]
    for part in ctx.parts():
        if only and part.label != only:
            continue
        if part.point_cloud is not None:
            say(part.label, "nokta bulutu zaten var, atlandı")
            continue
        say(part.label, "depth maps başlıyor")
        if not part.depth_maps:
            part.buildDepthMaps(downscale=c["downscale"], filter_mode=mode, reuse_depth=False)
            ctx.save()
        part.buildPointCloud(point_colors=True, point_confidence=True)
        ctx.save()
        say(part.label, "nokta sayısı", part.point_cloud.point_count)


def ground(ctx):
    g = ctx.cfg["ground"]
    out = {}
    for part in ctx.parts():
        if part.point_cloud is None:
            raise Stop("%s nokta bulutu yok; önce cloud." % part.label)
        part.point_cloud.classifyGroundPoints(**g)
        ctx.save()
        say(part.label, "zemin sınıflandırıldı")
        out[part.label] = g
    ctx.report("ground", out)


def _new_refs(ctx, chunk, crs):
    """Markerların hedef sistemdeki yeni koordinatları ve kullanılacak CRS."""
    t = ctx.cfg["target"]
    labels = [m.label for m in chunk.markers if m.reference.location]
    if t["ykn_file"]:
        rows = {k.lower(): v for k, v in read_points(t["ykn_file"], t["columns"], t["delimiter"]).items()}
        missing = [m.label for m in chunk.markers if m.reference.location and m.label.lower() not in rows]
        used = [x for x in missing if pinned(next(m for m in chunk.markers if m.label == x))]
        if used:
            raise Stop("Stereo70 listesinde işaretli marker eksik: %s" % used)
        for m in chunk.markers:
            if m.label in missing:  # projeksiyonsuz ve listede yok: çözüme katma
                m.reference.enabled = False
        return {x: rows[x.lower()] for x in labels if x.lower() in rows}, crs
    if t["ykn_already_target"]:
        if marker_crs(chunk).name != crs.name:
            raise Stop("ykn_already_target=true ama marker CRS'i %s" % marker_crs(chunk).name)
        return {}, crs
    if t["geoid_file"]:
        M.CoordinateSystem.addGeoid(os.path.expanduser(t["geoid_file"]))
        if not t["geoid_crs"]:
            raise Stop("target.geoid_crs boş (ör. 'EPSG::%d+<grid düşey CRS kodu>')." % t["epsg"])
        full = M.CoordinateSystem(t["geoid_crs"])
        old = marker_crs(chunk)
        new = {}
        for m in chunk.markers:
            if m.reference.location:
                q = M.CoordinateSystem.transform(m.reference.location, old, full)
                flat = M.CoordinateSystem.transform(m.reference.location, old, crs)
                if not 20 <= flat.z - q.z <= 60:
                    raise Stop("Geoid uygulanmadı gibi: %s yükseklik farkı %.2f m (Romanya'da ~25-45 m beklenir)."
                               % (m.label, flat.z - q.z))
                new[m.label] = q
        return new, full
    raise Stop("H_MN kaynağı yok. target.ykn_file (Stereo70+H_MN liste), target.ykn_already_target ya da "
               "target.geoid_file verin. EGM96 H_MN yerine KULLANILMAZ.")


def transform(ctx):
    crs = target_crs(ctx)
    out = {}
    for chunk in [ctx.master()] + ctx.parts():
        new, use = _new_refs(ctx, chunk, crs)
        if chunk.camera_crs is None:
            chunk.camera_crs = chunk.crs  # kamera GPS değerleri eski anlamını korusun
        for cam in chunk.cameras:
            cam.reference.enabled = False
        for m in chunk.markers:
            if m.label in new:
                m.reference.location = new[m.label]
        chunk.crs = use
        chunk.marker_crs = use
        chunk.updateTransform()
        ctx.save()
        err = marker_errors(chunk)
        out[chunk.label] = err
        say("==", chunk.label, use.name)
        say_errors(err)
        r = err["rmse_control"]
        if r and max(r["xy"], r["z"]) > 0.10:
            say("UYARI: %s kontrol RMSE 10 cm'yi aşıyor. DEM'e geçmeyin; X/Y sırası, düşey sistem ve marker "
                "pinlerini kontrol edin." % chunk.label)
    ctx.report("transform", out)


def _bounds(rec):
    mx, my = rec["origin"]
    ux, uy = math.cos(rec["theta"]), math.sin(rec["theta"])
    c = [(mx + u * ux - v * uy, my + u * uy + v * ux) for u in rec["u"] for v in rec["v"]]
    return min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)


def _part_rec(part, crs):
    rec = json.loads(part.meta["msdrone/part"])
    if part.crs.name.split(" + ")[0] != crs.name:
        raise Stop("%s henüz %s değil; önce transform." % (part.label, crs.name))
    return rec


def _box(rec, res):
    x0, y0, x1, y1 = _bounds(rec)
    return M.BBox(M.Vector([math.floor(x0 / res) * res, math.floor(y0 / res) * res]),
                  M.Vector([math.ceil(x1 / res) * res, math.ceil(y1 / res) * res]))


def dem(ctx):
    """Zemin sınıfından DEM. Metashape 2.1 DEM'i veri çözünürlüğünde kurar; 1 m grid export'ta uygulanır."""
    crs = target_crs(ctx)
    res = ctx.cfg["dem"]["resolution"]
    for part in ctx.parts():
        rec = _part_rec(part, crs)
        proj = M.OrthoProjection()
        proj.crs = part.crs
        part.buildDem(source_data=M.DataSource.PointCloudData, classes=[M.PointClass.Ground], projection=proj,
                      region=_box(rec, res))
        ctx.save()
        e = part.elevation
        say("%s DEM %dx%d  Z %.2f..%.2f  çözünürlük %.3f" % (part.label, e.width, e.height, e.min, e.max, e.resolution))


def _export_part(ctx, part, rec, res):
    """PART DEM'ini Metashape ile tam grid'e hizalı ASC olarak yazar ve okur: {(col,row): z}."""
    path = os.path.join(ctx.work, part.label + "_DEM.asc")
    proj = M.OrthoProjection()
    proj.crs = part.crs
    part.exportRaster(path, source_data=M.ElevationData, projection=proj, region=_box(rec, res),
                      resolution_x=res, resolution_y=res, nodata_value=NODATA_IN)
    with open(path) as f:
        head = {}
        for _ in range(6):
            k, v = f.readline().split()
            head[k.lower()] = float(v)
        if abs(head["cellsize"] - res) > 1e-6:
            raise Stop("%s: export hücre boyu %s, beklenen %s" % (part.label, head["cellsize"], res))
        col0, row0 = round(head["xllcorner"] / res), round(head["yllcorner"] / res)
        nrows = int(head["nrows"])
        for i, line in enumerate(f):
            row = row0 + nrows - 1 - i
            for j, v in enumerate(line.split()):
                z = float(v)
                if z > NODATA_IN + 1:
                    yield col0 + j, row, z


def export_asc(ctx):
    """PART DEM'lerini ortak 1 m grid'de ağırlıklı birleştirip tek ASC yazar."""
    crs = target_crs(ctx)
    res = ctx.cfg["dem"]["resolution"]
    nodata = ctx.cfg["export"]["nodata"]
    cells, stats = {}, []
    for part in ctx.parts():
        rec = _part_rec(part, crs)
        e = part.elevation
        if e is None:
            raise Stop("%s DEM yok; önce dem." % part.label)
        mx, my = rec["origin"]
        ux, uy = math.cos(rec["theta"]), math.sin(rec["theta"])
        (a, b), n = rec["u"], 0
        for col, row, z in _export_part(ctx, part, rec, res):
            u = ((col + 0.5) * res - mx) * ux + ((row + 0.5) * res - my) * uy
            if not a <= u <= b:
                continue
            w = max(min(u - a, b - u), 0.01)
            c = cells.get((col, row))
            if c is None:
                cells[(col, row)] = [w * z, w, z, z]
            else:
                c[0] += w * z
                c[1] += w
                c[2] = min(c[2], z)
                c[3] = max(c[3], z)
            n += 1
        stats.append({"part": part.label, "cells": n})
        say(part.label, "hücre", n)
    if not cells:
        raise Stop("DEM'lerden hiç değer okunamadı.")
    cols = [k[0] for k in cells]
    rows = [k[1] for k in cells]
    c0, c1, r0, r1 = min(cols), max(cols), min(rows), max(rows)
    folder = os.path.dirname(ctx.project)
    export_dir = os.path.join(os.path.dirname(folder), "_DataExport")
    path = ctx.cfg["export"]["asc_path"] or os.path.join(export_dir if os.path.isdir(export_dir) else folder,
                                                         "DEM_1m.asc")
    path = os.path.expanduser(path)
    with open(path, "w") as f:
        f.write("ncols %d\nnrows %d\nxllcorner %.3f\nyllcorner %.3f\ncellsize %g\nNODATA_value %s\n"
                % (c1 - c0 + 1, r1 - r0 + 1, c0 * res, r0 * res, res, nodata))
        for row in range(r1, r0 - 1, -1):
            f.write(" ".join("%.3f" % (cells[(col, row)][0] / cells[(col, row)][1]) if (col, row) in cells
                             else str(nodata) for col in range(c0, c1 + 1)) + "\n")
    with open(os.path.splitext(path)[0] + ".prj", "w") as f:
        f.write(crs.wkt)
    diff = sorted(c[3] - c[2] for c in cells.values() if c[3] > c[2])
    overlap = ({"cells": len(diff), "median_m": round(diff[len(diff) // 2], 3),
                "p95_m": round(diff[int(len(diff) * 0.95)], 3), "max_m": round(diff[-1], 3)} if diff else None)
    say("ASC:", path, "%dx%d, dolu hücre %d" % (c1 - c0 + 1, r1 - r0 + 1, len(cells)))
    say("PART bindirme farkı:", overlap)
    if overlap and overlap["median_m"] > 0.10:
        say("UYARI: PART'lar bindirmede uyuşmuyor; teslim etmeden önce inceleyin.")
    ctx.report("export", {"asc": path, "cells": len(cells), "parts": stats, "overlap_difference": overlap})
