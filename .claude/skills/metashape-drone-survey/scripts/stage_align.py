"""Adım 2-3: status, quality, align."""
import Metashape as M

from msd_common import Stop, aligned, fix_camera_crs, marker_crs, pinned, say


def status(ctx):
    data = []
    for c in ctx.doc.chunks:
        acc = sorted(cam.reference.accuracy.x for cam in c.cameras if cam.reference.accuracy)
        gps = {"cameras_with_accuracy": len(acc), "median_accuracy_m": round(acc[len(acc) // 2], 3) if acc else None}
        info = {
            "chunk": c.label, "cameras": len(c.cameras), "enabled": sum(x.enabled for x in c.cameras),
            "aligned": len(aligned(c)), "gps": gps,
            "crs": c.crs.name if c.crs else None,
            "marker_crs": marker_crs(c).name if c.crs else None,
            "tie_points": c.tie_points is not None, "point_cloud": c.point_cloud is not None,
            "dem": c.elevation is not None,
            "markers": [{"label": m.label, "ref": list(m.reference.location) if m.reference.location else None,
                         "enabled": m.reference.enabled, "pins": len(pinned(m))} for m in c.markers],
        }
        data.append(info)
        say(c.label, {k: v for k, v in info.items() if k not in ("chunk", "markers")})
        for m in info["markers"]:
            say("   marker", m)
    ctx.report("status", data)


def quality(ctx):
    chunk = ctx.chunk()
    limit = ctx.cfg["quality_threshold"]
    chunk.analyzeImages(chunk.cameras)
    rows = [{"camera": c.label, "quality": round(float(c.meta["Image/Quality"]), 3)} for c in chunk.cameras]
    low = {r["camera"] for r in rows if r["quality"] < limit}
    for cam in chunk.cameras:
        if cam.label in low:
            cam.enabled = False
    ctx.save()
    q = sorted(r["quality"] for r in rows)
    say("foto=%d min=%.2f medyan=%.2f max=%.2f" % (len(q), q[0], q[len(q) // 2], q[-1]))
    say("%.2f altı (devre dışı bırakıldı, silinmedi): %d %s" % (limit, len(low), sorted(low)[:20]))
    if len(low) > 0.1 * len(rows):
        say("UYARI: fotoğrafların %10'undan fazlası bulanık; hizalamadan önce kullanıcıya sorun.")
    ctx.report("quality", {"threshold": limit, "disabled": sorted(low), "cameras": rows})


def align(ctx):
    chunk = ctx.chunk()
    a = ctx.cfg["align"]
    fix_camera_crs(chunk)
    if aligned(chunk):
        raise Stop("Chunk zaten hizalı (%d kamera). Yeniden hizalamak marker ve ayarları bozar; "
                   "gerekiyorsa Metashape'te 'Reset Camera Alignment' yapın." % len(aligned(chunk)))
    chunk.matchPhotos(downscale=a["downscale"], generic_preselection=True, reference_preselection=True,
                      keypoint_limit=a["keypoint_limit"], tiepoint_limit=a["tiepoint_limit"], keep_keypoints=True)
    ctx.save()
    chunk.alignCameras()
    missing = [c for c in chunk.cameras if c.enabled and not c.transform]
    if missing:
        chunk.alignCameras(cameras=missing, reset_alignment=False)
        missing = [c for c in chunk.cameras if c.enabled and not c.transform]
    ctx.save()
    n = sum(c.enabled for c in chunk.cameras)
    say("hizalanan %d / %d" % (n - len(missing), n))
    if missing:
        say("hizalanmayan:", [c.label for c in missing][:40])
    ctx.report("align", {"enabled": n, "not_aligned": [c.label for c in missing]})
