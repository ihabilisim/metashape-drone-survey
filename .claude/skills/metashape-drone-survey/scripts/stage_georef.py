"""Adım 4-7: markers-preview, markers-set, checkpoints, optimize, save-master."""
import json
import math
import os

import Metashape as M

from msd_common import (MASTER, WGS84, Stop, aligned, apply_reference_settings, fix_camera_crs, marker_crs, read_points, marker_errors, pinned, sample_tie_points,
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


def optimize(ctx):
    chunk = ctx.chunk()
    o = ctx.cfg["optimize"]
    control = [m for m in chunk.markers if m.reference.enabled and m.reference.location and len(pinned(m)) >= 2]
    if len(control) < 3:
        raise Stop("En az 3 kontrol YKN'si ve her birinde 2+ pinli fotoğraf gerekli (şu an %d)." % len(control))
    apply_reference_settings(chunk, ctx.cfg["reference"])
    not_fixed = 0
    for cam in chunk.cameras:
        cam.reference.enabled = bool(o["use_camera_reference"]) and cam.reference.location is not None
        cam.reference.rotation_enabled = False
        if o["use_camera_reference"]:
            cam.reference.accuracy = M.Vector(ctx.cfg["reference"]["camera_accuracy_m"])
            meta = cam.photo.meta
            if "DJI/RtkFlag" in meta.keys() and meta["DJI/RtkFlag"] != "50":
                not_fixed += 1
    if not_fixed:
        say("UYARI: %d fotoğrafta RTK fix yok (RtkFlag != 50). Bu kameralar için 0.04 m doğruluk iyimser; "
            "MRK/Timestamp dosyalarını kontrol edin." % not_fixed)
    before = len(aligned(chunk))
    removed = 0
    if o["gradual_selection"]:
        removed = _gradual(chunk, M.TiePoints.Filter.ReprojectionError, o["reprojection_error"],
                           o["max_removed_fraction"])
    chunk.optimizeCameras(fit_f=True, fit_cx=True, fit_cy=True, fit_k1=True, fit_k2=True, fit_k3=True, fit_p1=True,
                          fit_p2=True, fit_b1=o["fit_b1_b2"], fit_b2=o["fit_b1_b2"], fit_k4=o["fit_k4"],
                          adaptive_fitting=False)
    if len(aligned(chunk)) < before:
        raise Stop("Optimizasyon %d kameranın hizalamasını düşürdü; KAYDEDİLMEDİ. optimize.gradual_selection=false "
                   "ile çalıştırın ya da eşiği yükseltin." % (before - len(aligned(chunk))))
    ctx.save()
    say("silinen tie point (reprojection error):", removed)
    err = marker_errors(chunk)
    say_errors(err)
    ctx.report("optimize", dict(err, removed_tie_points=removed, cameras_without_rtk_fix=not_fixed))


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
