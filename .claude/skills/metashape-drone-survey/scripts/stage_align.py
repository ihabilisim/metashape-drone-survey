"""Adım 2-3: status, quality, align."""
import Metashape as M

from msd_common import Stop, aligned, apply_reference_settings, fix_camera_crs, marker_crs, pinned, say


def status(ctx):
    data = []
    for c in ctx.doc.chunks:
        acc = sorted(cam.reference.accuracy.x for cam in c.cameras if cam.reference.accuracy)
        gps = {"cameras_with_accuracy": len(acc), "median_accuracy_m": round(acc[len(acc) // 2], 3) if acc else None}
        info = {
            "chunk": c.label, "groups": [g.label for g in c.camera_groups], "cameras": len(c.cameras), "enabled": sum(x.enabled for x in c.cameras),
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
    q_cfg = ctx.cfg["quality"]
    limit = q_cfg["threshold"]
    chunk.analyzeImages(chunk.cameras)
    rows = [{"camera": c.label, "file": c.photo.path, "quality": round(float(c.meta["Image/Quality"]), 3)}
            for c in chunk.cameras]
    low_cams = [c for c in chunk.cameras if float(c.meta["Image/Quality"]) < limit]
    if q_cfg["auto_disable"]:
        for cam in low_cams:
            cam.enabled = False
    ctx.save()
    q = sorted(r["quality"] for r in rows)
    say("foto=%d min=%.2f medyan=%.2f max=%.2f" % (len(q), q[0], q[len(q) // 2], q[-1]))
    say("%.2f altı: %d (%s)" % (limit, len(low_cams), "devre dışı bırakıldı" if q_cfg["auto_disable"]
                               else "DOKUNULMADI; görsel olarak kontrol edin"))
    for c in low_cams[:20]:
        say("  ", c.label, round(float(c.meta["Image/Quality"]), 2), c.photo.path)
    ctx.report("quality", {"threshold": limit, "low": [c.photo.path for c in low_cams], "cameras": rows})


def align(ctx):
    chunk = ctx.chunk()
    a = ctx.cfg["align"]
    fix_camera_crs(chunk)
    if aligned(chunk):
        raise Stop("Chunk zaten hizalı (%d kamera). Yeniden hizalamak marker ve ayarları bozar; "
                   "gerekiyorsa Metashape'te 'Reset Camera Alignment' yapın." % len(aligned(chunk)))
    apply_reference_settings(chunk, ctx.cfg["reference"])
    chunk.matchPhotos(downscale=a["downscale"], generic_preselection=a["generic_preselection"],
                      reference_preselection=True, reference_preselection_mode=M.ReferencePreselectionSource,
                      keypoint_limit=a["keypoint_limit"], tiepoint_limit=a["tiepoint_limit"],
                      filter_stationary_points=a["filter_stationary_points"],
                      guided_matching=a["guided_matching"], keep_keypoints=True)
    ctx.save()
    chunk.alignCameras(adaptive_fitting=False)
    missing = [c for c in chunk.cameras if c.enabled and not c.transform]
    if missing:
        chunk.alignCameras(cameras=missing, reset_alignment=False, adaptive_fitting=False)
        missing = [c for c in chunk.cameras if c.enabled and not c.transform]
    ctx.save()
    n = sum(c.enabled for c in chunk.cameras)
    components = len([k for k in chunk.components if k is not None]) if hasattr(chunk, "components") else None
    say("hizalanan %d / %d, component=%s" % (n - len(missing), n, components))
    if missing:
        say("hizalanmayan:", [c.label for c in missing][:40])
    if components and components > 1:
        say("UYARI: birden fazla component var; devam etmeden önce koridor geometrisini inceleyin.")
    ctx.report("align", {"enabled": n, "not_aligned": [c.label for c in missing], "components": components})
