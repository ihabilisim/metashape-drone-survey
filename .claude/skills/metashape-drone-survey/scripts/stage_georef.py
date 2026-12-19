"""Adım 4-7: markers-preview, markers-set, checkpoints, optimize, save-master."""
import json
import math
import os
import shutil

import Metashape as M

import boundary
from msd_common import (MASTER, WGS84, Stop, aligned, apply_reference_settings, fix_camera_crs, marker_crs, from_internal, read_points, marker_errors, pinned, sample_tie_points,
                        say, say_errors)


def _predict(chunk, markers):
    """Her marker için iç koordinat tahmini. Pinli >=2 ise gerçek konum; değilse YKN'nin yatay
    konumu + yakın tie point'lerin yüksekliği (H_MN / elipsoidal farkından etkilenmez)."""
    cloud = None
    out = {}
    for m in markers:
        if len(pinned(m)) >= 2 and m.position is not None:
            out[m.label] = (m.position, "triangulation")
            continue
        if cloud is None:
            cloud = []
            for p in sample_tie_points(chunk):
                g = M.CoordinateSystem.transform(chunk.crs.project(chunk.transform.matrix.mulp(p)), chunk.crs, WGS84)
                cloud.append((g.x, g.y, g.z))
        g = M.CoordinateSystem.transform(m.reference.location, marker_crs(chunk), WGS84)
        kx, ky = 111320 * math.cos(math.radians(g.y)), 111132
        near = sorted((((x - g.x) * kx) ** 2 + ((y - g.y) * ky) ** 2, z) for x, y, z in cloud)[:60]
        if not near or near[0][0] > 50 ** 2:
            say("UYARI: %s fotoğraf kapsamı dışında (en yakın tie point %.0f m). X/Y sırası ya da CRS yanlış olabilir."
                % (m.label, math.sqrt(near[0][0]) if near else -1))
            continue
        h = sorted(z for _, z in near)[len(near) // 2]
        ecef = chunk.crs.unproject(M.CoordinateSystem.transform(M.Vector([g.x, g.y, h]), WGS84, chunk.crs))
        out[m.label] = (chunk.transform.matrix.inv().mulp(ecef), "gps-estimate")
    return out


def _crop(image, cx, cy, window, out_size):
    w, h, ch = image.width, image.height, image.cn
    x0 = int(min(max(cx - window / 2, 0), w - window))
    y0 = int(min(max(cy - window / 2, 0), h - window))
    raw = image.tostring()
    bpp = len(raw) // (w * h)
    rows = [bytearray(raw[((y0 + r) * w + x0) * bpp:((y0 + r) * w + x0 + window) * bpp]) for r in range(window)]
    crop = M.Image.fromstring(bytes(b"".join(rows)), window, window, image.channels, image.data_type)
    return (crop.resize(out_size, out_size) if out_size != window else crop), x0, y0


def markers_preview(ctx, window=1200):
    chunk = ctx.chunk()
    if not aligned(chunk):
        raise Stop("Önce align çalıştırın.")
    want = ctx.cfg["markers"]["crops_per_marker"]
    fix_camera_crs(chunk)
    markers = [m for m in chunk.markers if m.reference.location and len(pinned(m)) < want]
    if not chunk.markers:
        raise Stop("Chunk'ta marker yok. YKN koordinatlarını Reference panelinden içe aktarın (Create new markers).")
    pred = _predict(chunk, markers)
    folder = os.path.join(ctx.work, "crops")
    os.makedirs(folder, exist_ok=True)
    out_size = 1200 if window >= 1200 else 1000
    index = {}
    for m in markers:
        if m.label not in pred:
            continue
        point, source = pred[m.label]
        cand = []
        for cam in aligned(chunk):
            if not cam.enabled or (cam in m.projections.keys() and m.projections[cam].pinned):
                continue
            if cam.transform.inv().mulp(point).z <= 0:
                continue
            uv = cam.project(point)
            if uv is None:
                continue
            w, h = cam.sensor.width, cam.sensor.height
            if not (0.03 * w < uv.x < 0.97 * w and 0.03 * h < uv.y < 0.97 * h):
                continue
            approx = m.projections[cam].coord if cam in m.projections.keys() else None
            cand.append((0 if approx is not None else 1, math.hypot(uv.x - w / 2, uv.y - h / 2), cam.key, cam,
                         approx if approx is not None else uv))
        cand.sort(key=lambda t: t[:3])
        for _, _, _, cam, uv in cand[:max(0, want - len(pinned(m)))]:
            win = min(window, cam.sensor.width, cam.sensor.height)
            img, x0, y0 = _crop(cam.photo.image(), uv.x, uv.y, win, out_size)
            cid = "%s__%s" % ("".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in m.label), cam.key)
            path = os.path.join(folder, cid + ".jpg")
            img.save(path)
            index[cid] = {"marker": m.label, "camera_key": cam.key, "camera": cam.label, "x0": x0, "y0": y0,
                          "scale": out_size / win, "size": out_size, "file": path, "prediction": source}
        say("%s: %d kırpım (%s)" % (m.label, sum(v["marker"] == m.label for v in index.values()), source))
    with open(os.path.join(ctx.work, "crops.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    say("kırpımlar:", folder, "| liste: crops.json | boyut %dx%d" % (out_size, out_size))


def markers_set(ctx, picks_path, pin=True):
    """picks: {"<crop_id>": [x, y] | null}. x,y kırpım görüntüsünün piksel koordinatı (sol üst 0,0)."""
    chunk = ctx.chunk()
    with open(os.path.join(ctx.work, "crops.json"), encoding="utf-8") as f:
        index = json.load(f)
    with open(picks_path, encoding="utf-8") as f:
        picks = json.load(f)
    by_label = {m.label: m for m in chunk.markers}
    cams = {c.key: c for c in chunk.cameras}
    n = 0
    for cid, xy in picks.items():
        if xy is None:
            continue
        if cid not in index:
            raise Stop("crops.json içinde yok: %s" % cid)
        c = index[cid]
        if xy == "sil":
            by_label[c["marker"]].projections[cams[c["camera_key"]]] = None
            n += 1
            continue
        if not (0 <= xy[0] <= c["size"] and 0 <= xy[1] <= c["size"]):
            raise Stop("%s: koordinat kırpım dışında: %s" % (cid, xy))
        coord = M.Vector([c["x0"] + xy[0] / c["scale"], c["y0"] + xy[1] / c["scale"]])
        by_label[c["marker"]].projections[cams[c["camera_key"]]] = M.Marker.Projection(coord, pin)
        n += 1
    if pin:
        ready = [m for m in chunk.markers if m.reference.enabled and m.reference.location and len(pinned(m)) >= 2]
        if len(ready) >= 3 and not ctx.cfg["optimize"]["use_camera_reference"]:
            for cam in chunk.cameras:  # kamera GPS yüksekliği YKN düşey sistemiyle çakışmasın
                cam.reference.enabled = False
        chunk.updateTransform()
    ctx.save()
    say("%d projeksiyon yazıldı (%s)" % (n, "pinli" if pin else "yaklaşık"))
    if pin:
        say_errors(marker_errors(chunk))


def import_ykn(ctx):
    """_References içindeki BLh listesinden marker oluşturur / referanslarını yazar."""
    chunk = ctx.chunk()
    m_cfg = ctx.cfg["markers"]
    if not m_cfg["ykn_file"]:
        raise Stop("markers.ykn_file boş.")
    rows = read_points(m_cfg["ykn_file"], m_cfg["columns"], m_cfg["delimiter"])
    crs = M.CoordinateSystem("EPSG::%d" % m_cfg["epsg"])
    if m_cfg["epsg"] == 4326 and any(abs(p.x) > 180 or abs(p.y) > 90 for p in rows.values()):
        raise Stop("Dosya enlem/boylam gibi değil. BLh dosyasını verdiğinizden ve columns ayarından emin olun.")
    existing = {m.label.lower(): m for m in chunk.markers}
    added = 0
    for name, point in rows.items():
        m = existing.get(name.lower())
        if m is None:
            m = chunk.addMarker()
            m.label = name
            added += 1
        m.reference.location = point
    chunk.marker_crs = crs
    fix_camera_crs(chunk)
    apply_reference_settings(chunk, ctx.cfg["reference"])
    ctx.save()
    say("YKN: %d nokta okundu, %d yeni marker, CRS %s" % (len(rows), added, crs.name))


def checkpoints(ctx):
    chunk = ctx.chunk()
    names = {n.lower() for n in ctx.cfg["markers"]["check_points"]}
    unknown = names - {m.label.lower() for m in chunk.markers}
    if unknown:
        raise Stop("Check point adı markerlarda yok: %s" % sorted(unknown))
    for m in chunk.markers:
        if m.label.lower() in names:
            m.reference.enabled = False
    check = [m.label for m in chunk.markers if not m.reference.enabled]
    control = [m.label for m in chunk.markers if m.reference.enabled]
    if not check and not ctx.cfg["markers"]["allow_no_check_points"]:
        raise Stop("Hiç check point yok. Kullanıcıdan adlarını alıp markers.check_points'e yazın.")
    ctx.save()
    say("kontrol (%d): %s" % (len(control), control))
    say("check   (%d): %s" % (len(check), check))


def _gradual(chunk, criterion, limit, max_fraction):
    f = M.TiePoints.Filter()
    f.init(chunk, criterion=criterion)
    values = sorted(f.values)
    if not values:
        return 0
    threshold = max(limit, values[int(len(values) * (1 - max_fraction)) - 1])
    n = sum(v > threshold for v in values)
    f.removePoints(threshold)
    return n


def _adjust(ctx, chunk, gradual):
    o = ctx.cfg["optimize"]
    apply_reference_settings(chunk, ctx.cfg["reference"])
    not_fixed = 0
    for cam in chunk.cameras:
        cam.reference.enabled = bool(o["use_camera_reference"]) and cam.reference.location is not None
        cam.reference.rotation_enabled = False
        if "msdrone/ppk_quality" in cam.meta.keys():
            if cam.reference.accuracy is None or "msdrone/ppk_use" not in cam.meta.keys():
                raise Stop("Eksik PPK doğruluk bilgisi: %s" % cam.label)
            cam.reference.enabled = cam.reference.enabled and cam.meta["msdrone/ppk_use"] == "1"
            continue
        if o["use_camera_reference"]:
            if cam.reference.accuracy is None:
                cam.reference.accuracy = M.Vector(ctx.cfg["reference"]["camera_accuracy_m"])
            meta = cam.photo.meta
            if "DJI/RtkFlag" in meta.keys() and meta["DJI/RtkFlag"] != "50":
                not_fixed += 1
    if not_fixed:
        say("UYARI: %d fotoğrafta RTK fix yok (RtkFlag != 50). Kamera doğruluklarını ve "
            "MRK/Timestamp dosyalarını kontrol edin." % not_fixed)
    removed = 0
    if o["gradual_selection"] and gradual:
        removed = _gradual(chunk, M.TiePoints.Filter.ReprojectionError, o["reprojection_error"],
                           o["max_removed_fraction"])
    chunk.optimizeCameras(fit_f=True, fit_cx=True, fit_cy=True, fit_k1=True, fit_k2=True, fit_k3=True, fit_p1=True,
                          fit_p2=True, fit_b1=o["fit_b1_b2"], fit_b2=o["fit_b1_b2"], fit_k4=o["fit_k4"],
                          adaptive_fitting=False)
    return removed, not_fixed


def optimize(ctx, gradual=True):
    chunk = ctx.chunk()
    o = ctx.cfg["optimize"]
    control = [m for m in chunk.markers if m.reference.enabled and m.reference.location and len(pinned(m)) >= 2]
    if len(control) < 3:
        raise Stop("En az 3 kontrol YKN'si ve her birinde 2+ pinli fotoğraf gerekli (şu an %d)." % len(control))
    before = len(aligned(chunk))
    removed, not_fixed = _adjust(ctx, chunk, gradual)
    if len(aligned(chunk)) < before:
        raise Stop("Optimizasyon %d kameranın hizalamasını düşürdü; KAYDEDİLMEDİ. optimize.gradual_selection=false "
                   "ile çalıştırın ya da eşiği yükseltin." % (before - len(aligned(chunk))))
    ctx.save()
    say("silinen tie point (reprojection error):", removed)
    err = marker_errors(chunk)
    say_errors(err)
    ctx.report("optimize", dict(err, removed_tie_points=removed, cameras_without_rtk_fix=not_fixed))


def _split(chunk, region, crs):
    """(içeride kalan track_id'ler, dışarıdaki nokta indisleri, geçerli nokta sayısı)"""
    matrix, keep, outside, total = chunk.transform.matrix, set(), [], 0
    for i, p in enumerate(chunk.tie_points.points):
        if not p.valid:
            continue
        total += 1
        c = p.coord
        g = from_internal(chunk, M.Vector([c.x / c.w, c.y / c.w, c.z / c.w]), crs)
        if region.contains(g.x, g.y):
            keep.add(p.track_id)
        else:
            outside.append(i)
    return keep, outside, total


def _remove(chunk, indices):
    points = chunk.tie_points.points
    for p in points:
        p.selected = False
    for i in indices:
        points[i].selected = True
    chunk.tie_points.removeSelectedPoints()


def _trial(ctx, chunk, region, crs):
    """Kopya üzerinde dengeleme: (check point ortalama karesel 3B hatası, hizalı kamera sayısı). Kopya silinir."""
    trial = chunk.copy(items=[M.DataSource.TiePointsData], keypoints=True)
    try:
        if region is not None:
            _remove(trial, _split(trial, region, crs)[1])
        _adjust(ctx, trial, True)
        check = [r["total"] for r in marker_errors(trial)["markers"] if r["type"] == "check" and r["pins"] >= 2]
        return (math.sqrt(sum(x * x for x in check) / len(check)) if check else None), len(aligned(trial))
    finally:
        ctx.doc.remove([trial])


def boundary_clean(ctx, dry_run=False):
    """Sınırın (tampon dahil) yatayda dışında kalan tie point'leri siler. Önce --dry-run."""
    chunk = ctx.chunk()
    b = ctx.cfg["boundary"]
    if not b["file"]:
        raise Stop("boundary.file boş. Kullanıcıdan sınır dosyasını (DXF/DWG) isteyin.")
    path = os.path.abspath(os.path.expanduser(b["file"]))
    if not os.path.isfile(path):
        raise Stop("Sınır dosyası yok: %s" % path)
    if not aligned(chunk) or chunk.tie_points is None or chunk.transform.matrix is None:
        raise Stop("Önce align çalıştırın (konumlandırılmış chunk gerekli).")
    try:
        shapes = boundary.read_dxf(boundary.as_dxf(path, ctx.work))
    except boundary.BoundaryError as e:
        raise Stop(str(e))
    layers = {}
    for layer, closed, pts in shapes:
        n = layers.setdefault(layer, [0, 0])
        n[0 if closed else 1] += 1
    for layer, (c, o) in sorted(layers.items()):
        say("katman %-30s kapalı=%d açık=%d" % (layer, c, o))
    wanted = {x.lower() for x in b["layers"]}
    unknown = wanted - {x.lower() for x in layers}
    if unknown:
        raise Stop("Sınır katmanı dosyada yok: %s" % sorted(unknown))
    chosen = [s for s in shapes if not wanted or s[0].lower() in wanted]
    polygons = [pts for _, closed, pts in chosen if closed and len(pts) >= 3]
    if not polygons:
        raise Stop("Seçilen katmanda kapalı poligon yok. Sınırı kapalı polyline olarak çizip verin "
                   "(açık sol/sağ çizgilerden alan uydurulmaz).")
    if not wanted and len(layers) > 1:
        raise Stop("Dosyada birden çok katman var; hangisi sınır? Kullanıcıya sorup boundary.layers'a yazın.")
    region = boundary.Region(polygons, b["buffer_m"])

    crs = M.CoordinateSystem("EPSG::%d" % b["epsg"])
    tp = chunk.tie_points
    keep, outside, total = _split(chunk, region, crs)
    if not keep:
        raise Stop("Sınırın içinde hiç tie point yok. boundary.epsg ya da dosyanın koordinat sistemi yanlış olabilir.")
    weak = [cam.label for cam in aligned(chunk)
            if sum(pr.track_id in keep for pr in tp.projections[cam]) < b["min_camera_points"]]
    share = len(outside) / total
    say("sınır: %d poligon, tampon %.0f m | tie point: %d, silinecek: %d (%%%.0f)"
        % (len(polygons), b["buffer_m"], total, len(outside), 100 * share))
    ctx.report("boundary", {"file": path, "buffer_m": b["buffer_m"], "total": total, "outside": len(outside),
                            "weak_cameras": weak})
    if weak:
        say("zayıf kalacak kamera: %d, ör. %s" % (len(weak), weak[:5]))
    control = [m for m in chunk.markers if m.reference.enabled and m.reference.location and len(pinned(m)) >= 2]
    check = [m for m in chunk.markers if not m.reference.enabled and m.reference.location and len(pinned(m)) >= 2]
    if len(control) < 3 or not check:
        raise Stop("Temizliğin zarar verip vermediği ölçülemiyor: önce YKN'leri pinleyin (3+ kontrol, 1+ check) "
                   "ve checkpoints çalıştırın.")
    worse, detail = None, None
    if outside and not weak:
        before, n_before = _trial(ctx, chunk, None, crs)
        after, n_after = _trial(ctx, chunk, region, crs)
        say("deneme dengelemesi, check point hatası: temizliksiz %.3f m (%d kamera) → temizlikli %.3f m (%d kamera)"
            % (before, n_before, after, n_after))
        worse = n_after < n_before or after > max(before * 1.25, before + 0.02)
        detail = {"check_before_m": round(before, 4), "check_after_m": round(after, 4), "worse": worse}
        ctx.report("boundary", {"file": path, "buffer_m": b["buffer_m"], "total": total, "outside": len(outside),
                                "weak_cameras": weak, "trial": detail})
    if dry_run:
        say("deneme çalışması: hiçbir şey silinmedi" + (" | UYARI: temizlik sonucu bozuyor" if worse else ""))
        return
    if worse:
        raise Stop("Sınır temizliği check point hatasını ya da hizalamayı bozuyor; SİLİNMEDİ. boundary.buffer_m "
                   "değerini büyütüp --dry-run ile yeniden deneyin ya da temizliği atlayın.")
    if weak:
        raise Stop("%d kamerada %d'den az tie point kalacak; SİLİNMEDİ. boundary.buffer_m değerini büyütün ya da "
                   "bu fotoğrafları kullanıcıyla değerlendirin." % (len(weak), b["min_camera_points"]))
    if not outside:
        return
    if not any(c.label.startswith("YEDEK_") for c in ctx.doc.chunks):
        backup = chunk.copy(items=[M.DataSource.TiePointsData], keypoints=True)
        backup.label = "YEDEK_sinir_oncesi"
    _remove(chunk, outside)
    ctx.save()
    say("silindi: %d tie point | yedek chunk: YEDEK_sinir_oncesi | sırada: optimize" % len(outside))


def _safe(name):
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)


def _crosshair(image, x, y, gap=14, arm=60):
    """Pinin yerine, merkezi boş sarı artı çizer (hedef görünür kalsın). Yeni görüntü döndürür."""
    w, h = image.width, image.height
    raw = bytearray(image.tostring())
    bpp = len(raw) // (w * h)
    colour = bytes([255, 255, 0, 255][:bpp])
    x, y = int(round(x)), int(round(y))
    for d in range(gap, arm):
        for t in (-1, 0, 1):
            for px, py in ((x - d, y + t), (x + d, y + t), (x + t, y - d), (x + t, y + d)):
                if 0 <= px < w and 0 <= py < h:
                    raw[(py * w + px) * bpp:(py * w + px + 1) * bpp] = colour
    return M.Image.fromstring(bytes(raw), w, h, image.channels, image.data_type)


def review(ctx, only=""):
    """Hatası diğerlerinden yüksek YKN'leri bulur; her biri için pinlerin görsellerini ve bir rapor hazırlar."""
    chunk = ctx.chunk()
    rv = ctx.cfg["review"]
    err = marker_errors(chunk)
    if not err["markers"]:
        raise Stop("Hata hesaplanacak marker yok; önce pinleyip optimize çalıştırın.")
    medians = {}
    for kind in ("control", "check"):
        t = sorted(r["total"] for r in err["markers"] if r["type"] == kind)
        if t:
            medians[kind] = t[len(t) // 2]
    by_label = {m.label: m for m in chunk.markers}
    rows = {r["label"]: r for r in err["markers"]}
    folder = os.path.join(ctx.work, "inceleme")
    shutil.rmtree(folder, ignore_errors=True)  # yalnız bu komutun ürettiği klasör
    os.makedirs(folder)
    index_path = os.path.join(ctx.work, "crops.json")
    index = {}
    if os.path.isfile(index_path):
        with open(index_path, encoding="utf-8") as f:
            index = json.load(f)
    flagged = []
    for m in chunk.markers:
        if not m.reference.location:
            continue
        pins = []
        for cam in pinned(m):
            uv = cam.project(m.position) if (cam.transform and m.position is not None) else None
            coord = m.projections[cam].coord
            pins.append((math.hypot(uv.x - coord.x, uv.y - coord.y) if uv else None, cam, coord))
        pins.sort(key=lambda p: -(p[0] if p[0] is not None else 1e9))
        r = rows.get(m.label)
        why = []
        if not pins:
            continue  # hiç pinlenmemiş (ör. fotoğraf alanı dışında); raporda ayrıca listelenir
        if len(pins) < rv["min_pins"]:
            why.append("yalnız %d pin" % len(pins))
        if r:
            limit = max(rv["min_error_m"], rv["error_factor"] * medians[r["type"]])
            if r["total"] > limit:
                why.append("toplam hata %.3f m (aynı türün ortancası %.3f m)" % (r["total"], medians[r["type"]]))
        bad = sum(p[0] is None or p[0] > rv["pixel_error"] for p in pins)
        if bad:
            why.append("%d pinde %.1f pikselden büyük sapma" % (bad, rv["pixel_error"]))
        if only:
            if m.label.lower() != only.lower():
                continue
        elif not why:
            continue
        sub_dir = os.path.join(folder, _safe(m.label))
        os.makedirs(sub_dir)
        items = []
        for px, cam, coord in pins:
            win = min(200, cam.sensor.width, cam.sensor.height)
            img, x0, y0 = _crop(cam.photo.image(), coord.x, coord.y, win, 800)
            scale = 800 / win
            cid = "%s__%s__r" % (_safe(m.label), cam.key)
            path = os.path.join(sub_dir, "%s__%s__%s.jpg" % ("yok" if px is None else "%05.1fpx" % px,
                                                            _safe(cam.label), cam.key))
            _crosshair(img, (coord.x - x0) * scale, (coord.y - y0) * scale).save(path)
            index[cid] = {"marker": m.label, "camera_key": cam.key, "camera": cam.label, "x0": x0, "y0": y0,
                          "scale": scale, "size": 800, "file": path, "prediction": "review"}
            items.append({"crop_id": cid, "camera": cam.label, "error_px": None if px is None else round(px, 2),
                          "file": path})
        flagged.append({"label": m.label, "type": r["type"] if r else "?", "why": why, "error": r, "pins": items})
    # en bozuk olan en üstte: tek hatalı pin diğer YKN'leri de bozabilir
    flagged.sort(key=lambda f: -max((p["error_px"] or 1e9) for p in f["pins"]))
    unpinned = [m.label for m in chunk.markers if m.reference.location and not pinned(m)]
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    lines = ["# YKN incelemesi", ""]
    lines += ["RMSE kontrol: %s" % err["rmse_control"], "RMSE check: %s" % err["rmse_check"], ""]
    if len(flagged) > 1:
        lines += ["Listenin en üstündekinden başlayın: tek hatalı pin diğerlerini de yüksek gösterebilir. "
                  "Düzelttikten sonra `optimize --no-gradual` ve `review` yeniden çalıştırılır.", ""]
    if not flagged:
        lines.append("Eşikleri aşan YKN yok. Bu, pinlerin doğru yerde olduğunun kanıtı değildir.")
    for item in flagged:
        lines += ["## %s (%s)" % (item["label"], item["type"]), "", "Neden: " + "; ".join(item["why"] or ["istendi"]), ""]
        if item["type"] == "check":
            lines += ["Check point: pini yalnız artı hedefin merkezinde DEĞİLSE düzeltin. Hata küçülsün diye "
                      "oynatmayın; yoksa bağımsız denetim olmaktan çıkar.", ""]
        lines += ["| Fotoğraf | Sapma (px) | Görsel |", "|---|---|---|"]
        for p in item["pins"]:
            rel = os.path.relpath(p["file"], folder)
            lines.append("| %s | %s | [%s](<%s>) |" % (p["camera"], p["error_px"], os.path.basename(rel), rel))
        lines.append("")
    if unpinned:
        lines += ["Hiç pinlenmemiş: %s" % ", ".join(unpinned), ""]
    report = os.path.join(folder, "INCELEME.md")
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    ctx.report("review", {"flagged": flagged, "unpinned": unpinned})
    say_errors(err)
    for item in flagged:
        say("İNCELE %s: %s" % (item["label"], "; ".join(item["why"] or ["istendi"])))
    say("incelenecek YKN: %d | %s" % (len(flagged), report))


def save_master(ctx):
    chunk = ctx.chunk()
    if any(c.label == MASTER for c in ctx.doc.chunks):
        raise Stop("%s zaten var. Üzerine yazılmaz; yenilemek için eskisini kullanıcı silsin/yeniden adlandırsın." % MASTER)
    path = os.path.join(os.path.dirname(ctx.project), MASTER + ".psx")
    if os.path.exists(path):
        raise Stop("Dosya zaten var: %s" % path)
    master = chunk.copy(items=[M.DataSource.TiePointsData], keypoints=True)
    master.label = MASTER
    ctx.save()
    ctx.report("master", {"chunk": MASTER, "backup": path, "errors": marker_errors(master)})
    ctx.doc.save(path, chunks=[master])  # yedek; bu oturumda başka kayıt yapılmaz
    say("MASTER kaydedildi:", path)
