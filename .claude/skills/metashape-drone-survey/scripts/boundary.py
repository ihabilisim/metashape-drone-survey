"""Sınır dosyası (DXF; DWG dönüştürülerek) okuma ve "sınırın içinde/yakınında mı" testi. Metashape'e bağımlı değil."""
import math
import os
import re
import shutil
import subprocess
import tempfile


class BoundaryError(Exception):
    pass


def _pairs(path):
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith(b"AutoCAD Binary DXF"):
        raise BoundaryError("İkili (binary) DXF okunamıyor; ASCII DXF olarak kaydedin.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1254", errors="replace")
    text = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), text)
    lines = text.splitlines()
    for i in range(0, len(lines) - 1, 2):
        try:
            yield int(lines[i].strip()), lines[i + 1].strip()
        except ValueError:
            raise BoundaryError("DXF yapısı bozuk (satır %d): %s" % (i + 1, path))


def _arc(a, b, bulge):
    """a-b arasındaki yayın ara noktaları (DXF bulge)."""
    theta = 4 * math.atan(bulge)
    dx, dy = b[0] - a[0], b[1] - a[1]
    chord = math.hypot(dx, dy)
    if chord == 0:
        return []
    k = 1 / (2 * math.tan(theta / 2))
    cx, cy = (a[0] + b[0]) / 2 - dy * k, (a[1] + b[1]) / 2 + dx * k
    r = math.hypot(a[0] - cx, a[1] - cy)
    start = math.atan2(a[1] - cy, a[0] - cx)
    n = max(2, int(abs(theta) / math.radians(5)))
    return [(cx + r * math.cos(start + theta * i / n), cy + r * math.sin(start + theta * i / n)) for i in range(1, n)]


def _ring(vertices, closed):
    out = []
    last = len(vertices) if closed else len(vertices) - 1
    for i, (x, y, bulge) in enumerate(vertices):
        out.append((x, y))
        if bulge and i < last:
            nx, ny, _ = vertices[(i + 1) % len(vertices)]
            out += _arc((x, y), (nx, ny), bulge)
    return out


def read_dxf(path):
    """[(katman, kapalı_mı, [(x, y), ...])]; LWPOLYLINE ve POLYLINE (blok içindekiler hariç)."""
    result, section, entity, data, poly = [], None, None, [], None

    def finish(layer, closed, vertices):
        if len(vertices) < 2:
            return
        if not closed and len(vertices) > 3 and math.dist(vertices[0][:2], vertices[-1][:2]) < 0.01:
            closed, vertices = True, vertices[:-1]
        result.append((layer, closed, _ring(vertices, closed)))

    def flush():
        nonlocal poly
        first = {}
        for c, v in data:
            first.setdefault(c, v)
        if entity == "LWPOLYLINE":
            vertices = []
            for c, v in data:
                if c == 10:
                    vertices.append([float(v), 0.0, 0.0])
                elif c == 20 and vertices:
                    vertices[-1][1] = float(v)
                elif c == 42 and vertices:
                    vertices[-1][2] = float(v)
            finish(first.get(8, "0"), int(first.get(70, 0)) & 1 == 1, vertices)
        elif entity == "POLYLINE":
            flags = int(first.get(70, 0))
            poly = None if flags & (16 | 64) else (first.get(8, "0"), flags & 1 == 1, [])
        elif entity == "VERTEX" and poly:
            if not int(first.get(70, 0)) & 16:  # spline kontrol noktası değil
                poly[2].append([float(first.get(10, 0)), float(first.get(20, 0)), float(first.get(42, 0))])
        elif entity == "SEQEND" and poly:
            finish(*poly)
            poly = None

    for code, value in _pairs(path):
        if code == 0:
            if section == "ENTITIES" and entity:
                flush()
            entity, data = value, []
            if value == "ENDSEC":
                section, entity = None, None
        elif code == 2 and entity == "SECTION":
            section, entity = value, None
        else:
            data.append((code, value))
    return result


def _dwg_converter():
    oda = [shutil.which("ODAFileConverter"), "/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter"]
    for root in (os.environ.get("ProgramFiles"),):
        if root and os.path.isdir(os.path.join(root, "ODA")):
            oda += [os.path.join(root, "ODA", d, "ODAFileConverter.exe") for d in os.listdir(os.path.join(root, "ODA"))]
    for p in oda:
        if p and os.path.isfile(p):
            return "oda", p
    p = shutil.which("dwg2dxf") or next((x for x in ("/opt/homebrew/bin/dwg2dxf", "/usr/local/bin/dwg2dxf")
                                         if os.path.isfile(x)), None)
    return ("libredwg", p) if p else (None, None)


def as_dxf(path, workdir):
    """DXF ise kendisi; DWG ise dönüştürülmüş kopyası (kaynak dosyaya dokunulmaz)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".dxf":
        return path
    if ext != ".dwg":
        raise BoundaryError("Sınır dosyası DXF ya da DWG olmalı: %s" % path)
    kind, exe = _dwg_converter()
    if not kind:
        raise BoundaryError("DWG okumak için dönüştürücü yok. Civil 3D/AutoCAD'de sınırı DXF olarak kaydedin "
                            "(SAVEAS → DXF) ya da ODA File Converter kurun.")
    os.makedirs(workdir, exist_ok=True)
    out = os.path.join(workdir, "sinir.dxf")
    if os.path.exists(out):
        os.remove(out)
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, "in"), os.path.join(tmp, "out")
        os.makedirs(src)
        os.makedirs(dst)
        shutil.copy(path, os.path.join(src, "sinir.dwg"))
        if kind == "oda":
            subprocess.run([exe, src, dst, "ACAD2018", "DXF", "0", "1"], timeout=900)
        else:
            subprocess.run([exe, "-o", os.path.join(dst, "sinir.dxf"), os.path.join(src, "sinir.dwg")], timeout=900)
        made = os.path.join(dst, "sinir.dxf")
        if not os.path.isfile(made):
            raise BoundaryError("DWG dönüştürülemedi; sınırı DXF olarak kaydedip verin.")
        shutil.copy(made, out)
    return out


class Region:
    """Kapalı poligonlar + tampon mesafesi. Sonuçlar ızgara hücresi başına önbelleklenir
    (hassasiyet yaklaşık bir hücre)."""

    def __init__(self, polygons, buffer_m, cell=5.0):
        self.buffer, self.cell, self.cache = float(buffer_m), float(cell), {}
        self.band = max(self.buffer, 50.0)
        self.rows, self.near = [], {}
        for ring in polygons:
            rows = {}
            for a, b in zip(ring, ring[1:] + ring[:1]):
                lo, hi = sorted((a[1], b[1]))
                for j in range(int(lo // self.band), int(hi // self.band) + 1):
                    rows.setdefault(j, []).append((a, b))
                x0, x1 = sorted((a[0], b[0]))
                for i in range(int((x0 - self.buffer) // self.band), int((x1 + self.buffer) // self.band) + 1):
                    for j in range(int((lo - self.buffer) // self.band), int((hi + self.buffer) // self.band) + 1):
                        self.near.setdefault((i, j), []).append((a, b))
            self.rows.append(rows)

    def _test(self, x, y):
        for rows in self.rows:
            inside = False
            for (ax, ay), (bx, by) in rows.get(int(y // self.band), ()):
                if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
                    inside = not inside
            if inside:
                return True
        limit = self.buffer ** 2
        for (ax, ay), (bx, by) in self.near.get((int(x // self.band), int(y // self.band)), ()):
            dx, dy = bx - ax, by - ay
            length = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / length)) if length else 0.0
            if (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 <= limit:
                return True
        return False

    def contains(self, x, y):
        key = (int(x // self.cell), int(y // self.cell))
        hit = self.cache.get(key)
        if hit is None:
            hit = self.cache[key] = self._test((key[0] + 0.5) * self.cell, (key[1] + 0.5) * self.cell)
        return hit
