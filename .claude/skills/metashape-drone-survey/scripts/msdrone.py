"""Giriş noktası:  MetashapePro -r msdrone.py <komut> <config.json> [seçenek]"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True

import msd_common as common  # noqa: E402
import ppk
import stage_ppk
import stage_align  # noqa: E402
import stage_georef  # noqa: E402
import stage_products  # noqa: E402

COMMANDS = {
    "gnss-audit": stage_ppk.audit, "ppk-process": stage_ppk.process,
    "ppk-review": stage_ppk.review, "ppk-import": stage_ppk.import_ppk,
    "status": stage_align.status, "quality": stage_align.quality, "align": stage_align.align,
    "markers-preview": stage_georef.markers_preview, "markers-set": stage_georef.markers_set,
    "import-ykn": stage_georef.import_ykn, "checkpoints": stage_georef.checkpoints, "optimize": stage_georef.optimize, "review": stage_georef.review, "boundary-clean": stage_georef.boundary_clean, "save-master": stage_georef.save_master,
    "parts": stage_products.parts, "cloud": stage_products.cloud, "ground": stage_products.ground,
    "transform": stage_products.transform, "dem": stage_products.dem, "export-asc": stage_products.export_asc,
}


def main(argv):
    if len(argv) < 2 or argv[0] not in COMMANDS:
        common.say("ERROR kullanım: <komut> <config.json>; komutlar:", ", ".join(COMMANDS))
        return
    cmd, config, rest = argv[0], argv[1], argv[2:]
    try:
        if cmd in ("ppk-process", "ppk-review", "gnss-audit") and rest:
            raise common.Stop("Bu komut ek seçenek almıyor.")
        ctx = common.Ctx(config)
        kwargs = {}
        if cmd == "markers-preview" and rest:
            kwargs["window"] = int(rest[0])
        if cmd == "markers-set":
            kwargs = {"picks_path": rest[0], "pin": "--approx" not in rest}
        if cmd == "optimize":
            kwargs["gradual"] = "--no-gradual" not in rest
        if cmd == "ppk-import" and rest not in ([], ["--dry-run"]):
            raise common.Stop("ppk-import yalnız --dry-run seçeneğini kabul eder.")
        if cmd in ("boundary-clean", "ppk-import"):
            kwargs["dry_run"] = "--dry-run" in rest
        if cmd == "review" and rest:
            kwargs["only"] = rest[0]
        if cmd == "cloud" and rest:
            kwargs["only"] = rest[0]
        COMMANDS[cmd](ctx, **kwargs)
        common.say("OK", cmd)
    except (common.Stop, ppk.PPKError) as e:
        common.say("STOP", e)
    except Exception:
        common.say("ERROR", traceback.format_exc())


main(sys.argv[1:])
