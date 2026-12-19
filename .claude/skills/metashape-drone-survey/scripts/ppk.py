"""DJI MRK + RTKLIB GPST/LLH -> WGS84 camera centres. Standard library only."""
import bisect
import csv
import math
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import NamedTuple


class PPKError(ValueError):
    pass


class Solution(NamedTuple):
    lon: float
    lat: float
    height: float
    se: float
    sn: float
    su: float
    quality: str


FIELDS = ("photo", "lon", "lat", "height", "sigma_e", "sigma_n", "sigma_u", "quality")
QUALITY = {"1": "FIX", "2": "FLOAT", "3": "SBAS", "4": "DGPS", "5": "SINGLE", "6": "PPP"}


def validate(s):
    if not all(math.isfinite(x) for x in s[:6]) or not (-180 <= s.lon <= 180 and -90 <= s.lat <= 90):
        raise PPKError("Geçersiz WGS84 koordinatı veya doğruluk.")
    if min(s[3:6]) <= 0 or s.quality not in QUALITY.values():
        raise PPKError("Pozitif metre cinsinden doğruluk ve geçerli çözüm sınıfı gerekli.")
    return s


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        header = stream.readline()
        stream.seek(0)
        rows = csv.DictReader(stream, delimiter=max(",;\t", key=header.count))
        if not rows.fieldnames or not set(FIELDS).issubset(rows.fieldnames) or len(set(rows.fieldnames)) != len(rows.fieldnames):
            raise PPKError("Gerekli sütunlar " + ",".join(FIELDS))
        for row in rows:
            try:
                if None in row or not row["photo"].strip():
                    raise ValueError("Eksik ad veya fazla sütun")
                quality = row["quality"].strip().upper()
                yield row["photo"].strip(), validate(Solution(
                    *(float(row[k]) for k in FIELDS[1:7]), QUALITY.get(quality, quality)))
            except (ValueError, TypeError, AttributeError) as exc:
                raise PPKError(f"{path} satır {rows.line_num} geçersiz: {exc}") from exc


def gps_time(week, tow):
    w, t = int(week), float(tow)
    if w <= 0 or not 0 <= t < 604800:
        raise PPKError("Geçersiz GPS haftası veya saniyesi.")
    return w * 604800 + t


def events(path):
    """Exposure index -> (GPS seconds, N/E/D in mm). Reject invalid or repeated epochs."""
    result = {}
    last = -1
    with open(path, encoding="utf-8-sig") as stream:
        for i, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                index, tow, week, *rest = line.split()
                index = int(index)
                epoch = gps_time(week.strip("[]"), tow)
                if index in result or epoch <= last:
                    raise ValueError("Tekrarlı poz numarası veya sırasız zaman")
                offsets = []
                for item, axis in zip(rest[:3], ("N", "E", "V")):
                    mm, label = item.split(",")
                    if label != axis or not math.isfinite(float(mm)):
                        raise ValueError("MRK N,E,V ofsetleri bekleniyor")
                    offsets.append(float(mm))
                if len(offsets) != 3:
                    raise ValueError("Eksik ofset")
                result[index] = (epoch, offsets)
                last = epoch
            except ValueError as exc:
                raise PPKError(f"{path} MRK satır {i}: {exc}") from exc
    if not result:
        raise PPKError("MRK boş.")
    return result


def positions(path):
    times, fixes = [], []
    header = False
    with open(path, encoding="utf-8-sig", errors="replace") as stream:
        for i, line in enumerate(stream, 1):
            if line.startswith("%"):
                if "GPST" in line and "latitude(deg)" in line and "sdn(m)" in line:
                    header = True
                continue
            if not line.strip():
                continue
            try:
                if not header:
                    raise ValueError("RTKLIB GPST hafta/saniye, LLH derece başlığı gerekli")
                week, tow, lat, lon, h, q, _, sn, se, su = line.split()[:10]
                t = gps_time(week, tow)
                if times and t <= times[-1]:
                    raise ValueError("Sırasız veya tekrarlı zaman")
                times.append(t)
                fixes.append(Solution(float(lon), float(lat), float(h), float(se), float(sn), float(su), QUALITY[q]))
            except (KeyError, ValueError) as exc:
                raise PPKError(f"POS satır {i}: {exc}") from exc
    if not times:
        raise PPKError("RTKLIB çözüm üretmedi. Base/rover zamanlarını ve NAV dosyasını kontrol edin.")
    return times, fixes


def interpolate(track, epoch, gap):
    times, fixes = track
    i = bisect.bisect_left(times, epoch)
    if i < len(times) and times[i] == epoch:
        return validate(fixes[i])
    if not i or i == len(times) or times[i] - times[i-1] > gap:
        raise PPKError("Poz zamanı çözüm dışında veya iki GNSS ölçüsü arasındaki süre fazla.")
    a, b = validate(fixes[i-1]), validate(fixes[i])
    if abs(b.lon - a.lon) > 180:
        raise PPKError("Tarih değiştirme çizgisinde enterpolasyon desteklenmiyor.")
    k = (epoch - times[i-1]) / (times[i] - times[i-1])
    xyz = [x + k * (y - x) for x, y in zip(a[:3], b[:3])]
    sigma = [max(x, y) for x, y in zip(a[3:6], b[3:6])]
    order = ("FIX", "FLOAT", "PPP", "DGPS", "SBAS", "SINGLE")
    return Solution(*xyz, *sigma, max(a.quality, b.quality, key=order.index))


def camera_center(s, offsets):
    """First-order local displacement on WGS84, for short antenna offsets."""
    north, east, down = (x / 1000 for x in offsets)
    phi = math.radians(s.lat)
    e2 = 6.6943799901413165e-3
    w = math.sqrt(1 - e2 * math.sin(phi)**2)
    if abs(math.cos(phi)) < 1e-8 or math.hypot(north, east, down) > 10:
        raise PPKError("MRK ofsetini ve enlemi kontrol edin.")
    dn = math.degrees(north / (6378137 * (1 - e2) / w**3 + s.height))
    de = math.degrees(east / ((6378137 / w + s.height) * math.cos(phi)))
    return validate(s._replace(lon=s.lon + de, lat=s.lat + dn, height=s.height - down))


def photo_index(path):
    match = re.search(r"(?:^|_)(\d{4,6})(?:_[A-Za-z]+)?$", Path(path).stem)
    if not match:
        raise PPKError(f"DJI poz numarası okunamadı: {path}")
    return int(match.group(1))


def file_path(name):
    if not isinstance(name, str) or not name or not Path(name).expanduser().is_file():
        raise PPKError(f"Dosya bulunamadı: {name}")
    return Path(name).expanduser().resolve()


def solver_path():
    custom = os.environ.get("MSD_RNX2RTKP")
    if custom:
        return str(file_path(custom))
    if os.name == "nt":
        local = Path.home() / ".metashape-drone-survey/bin/rnx2rtkp.exe"
    else:
        local = Path.home() / ".local/bin/rnx2rtkp"
    if local.is_file() and os.access(local, os.X_OK):
        return str(local)
    return shutil.which("rnx2rtkp")


def solve(job, dest):
    """Run a trusted local RTKLIB executable, never a command from a project file."""
    exe = solver_path()
    if not exe:
        raise PPKError("rnx2rtkp bulunamadı. RTKLIB yolunu MSD_RNX2RTKP ile belirtin.")
    xyz = job.get("base_ecef_m")
    if not isinstance(xyz, list) or len(xyz) != 3 or not all(type(v) in (float, int) for v in xyz) or not 6.3e6 < math.hypot(*xyz) < 6.5e6:
        raise PPKError("Base anteni için doğrulanmış ECEF XYZ (m) gerekli.")
    files = [str(file_path(job.get(key))) for key in ("rover", "base", "nav")]
    if len(set(files)) != 3:
        raise PPKError("Rover, base ve NAV ayrı dosyalar olmalı.")
    cmd = [exe, "-p", "2", "-d", "6", "-r", *map(str, xyz), "-o", str(dest), *files]
    log = dest.with_suffix(".log")
    with log.open("wb") as stream:
        result = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode or not dest.is_file():
        raise PPKError(f"RTKLIB hata verdi. Günlük: {log}")
    return positions(dest)
