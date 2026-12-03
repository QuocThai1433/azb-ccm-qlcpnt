"""Tạo 4 ảnh minh hoạ mẫu cho ảnh đại diện dự án (03/12/2026), chỉ dùng thư viện chuẩn của Python (không cần Pillow).

Chạy:  .venv\\Scripts\\python -X utf8 scripts\\tao_anh_mau_du_an.py
Ra:    docs/mau/anh-du-an/*.png  (1600 x 800, tỷ lệ 2:1; khoảng 50-150 KB mỗi ảnh)

Đây là tranh vẽ phẳng do chương trình tự vẽ, không phải ảnh chụp công trình thật; dùng để xem thử giao diện và làm ảnh tạm.
Muốn dùng ảnh thật thì tải ảnh của dự án lên ở ô "Ảnh đại diện" (tạo dự án hoặc trang Thông tin dự án).
"""
import math
import random
import struct
import zlib
from pathlib import Path

W, H = 1600, 800
OUT = Path(__file__).resolve().parent.parent / "docs" / "mau" / "anh-du-an"


class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(H)]

    def px(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = x * 3
            r = self.rows[y]
            r[i], r[i + 1], r[i + 2] = c

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = max(0, int(x0)), min(W, int(x1))
        if x1 <= x0:
            return
        chunk = bytes(c) * (x1 - x0)
        for y in range(max(0, int(y0)), min(H, int(y1))):
            self.rows[y][x0 * 3:x1 * 3] = chunk

    def grad(self, y0, y1, c0, c1):
        for y in range(max(0, y0), min(H, y1)):
            k = (y - y0) / max(1, y1 - y0 - 1)
            self.rows[y][:] = bytes(int(c0[j] + (c1[j] - c0[j]) * k) for j in range(3)) * W

    def blend(self, x, y, c, a):
        if 0 <= x < W and 0 <= y < H:
            i = x * 3
            r = self.rows[y]
            for j in range(3):
                r[i + j] = int(r[i + j] * (1 - a) + c[j] * a)

    def glow(self, cx, cy, radius, c, strength):
        for y in range(max(0, cy - radius), min(H, cy + radius)):
            dy = y - cy
            span = int(math.sqrt(max(0, radius * radius - dy * dy)))
            for x in range(max(0, cx - span), min(W, cx + span)):
                d = math.hypot(x - cx, dy) / radius
                self.blend(x, y, c, strength * (1 - d) ** 2)

    def circle(self, cx, cy, r, c):
        for y in range(int(cy - r), int(cy + r) + 1):
            span = int(math.sqrt(max(0, r * r - (y - cy) ** 2)))
            self.rect(cx - span, y, cx + span + 1, y + 1, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
            xs = []
            for k in range(len(pts)):
                (xa, ya), (xb, yb) = pts[k], pts[(k + 1) % len(pts)]
                if (ya <= y < yb) or (yb <= y < ya):
                    xs.append(xa + (y - ya) * (xb - xa) / (yb - ya))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self.rect(a, y, b + 1, y + 1, c)

    def line(self, x0, y0, x1, y1, t, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
        for s in range(n + 1):
            x, y = x0 + (x1 - x0) * s / n, y0 + (y1 - y0) * s / n
            self.rect(x - t / 2, y - t / 2, x + t / 2 + 1, y + t / 2 + 1, c)

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(r) for r in self.rows)
        def chunk(tag, data):
            body = tag + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
        path.write_bytes(png)


def mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def windows(cv, x0, y0, x1, y1, cw, ch, gap, lit, dark, rnd, p=0.55):
    y = y0 + gap
    while y + ch < y1:
        x = x0 + gap
        while x + cw < x1:
            cv.rect(x, y, x + cw, y + ch, lit if rnd.random() < p else dark)
            x += cw + gap
        y += ch + gap


def skyline(cv, base, rnd, color, hmin, hmax, wmin, wmax):
    x = -20
    while x < W:
        w = rnd.randint(wmin, wmax)
        h = rnd.randint(hmin, hmax)
        cv.rect(x, base - h, x + w, base + 2, color)
        x += w + rnd.randint(0, 6)


def toa_nha_mau():
    """MAU01: tháp kính lúc hoàng hôn."""
    rnd = random.Random(1)
    cv = Canvas()
    cv.grad(0, 560, (16, 30, 70), (240, 130, 70))
    for _ in range(70):
        cv.px(rnd.randint(0, W), rnd.randint(0, 260), (230, 235, 255))
    cv.glow(1180, 520, 360, (255, 190, 110), 0.55)
    skyline(cv, 640, rnd, (44, 62, 108), 120, 300, 40, 90)
    skyline(cv, 680, rnd, (28, 42, 80), 80, 220, 50, 110)
    cv.rect(0, 640, W, H, (18, 28, 52))
    # tháp chính
    tx0, tx1, ty0 = 560, 860, 90
    cv.rect(tx0, ty0, tx1, 680, (30, 70, 140))
    cv.rect(tx0 + 120, ty0 - 60, tx1 - 120, ty0, (36, 82, 160))
    cv.rect(tx0 + 145, ty0 - 120, tx1 - 145, ty0 - 60, (46, 100, 184))
    cv.rect(tx0 + 148, ty0 - 190, tx0 + 154, ty0 - 120, (230, 235, 245))
    cv.rect(tx0 - 30, 420, tx0, 680, (24, 56, 112))
    cv.rect(tx1, 360, tx1 + 40, 680, (24, 56, 112))
    for x in range(tx0, tx1, 30):
        cv.rect(x, ty0, x + 3, 680, (22, 52, 108))
    windows(cv, tx0 + 6, ty0 + 6, tx1 - 6, 676, 16, 20, 10, (255, 214, 130), (60, 98, 170), rnd, 0.45)
    windows(cv, tx0 - 26, 426, tx0 - 4, 676, 12, 16, 8, (255, 214, 130), (50, 84, 150), rnd, 0.4)
    windows(cv, tx1 + 4, 366, tx1 + 36, 676, 12, 16, 8, (255, 214, 130), (50, 84, 150), rnd, 0.4)
    cv.rect(0, 660, W, 700, (12, 20, 40))
    return cv


def cao_oc_a1():
    """HN-03: hai toà cao tầng đang xây và cần cẩu lúc bình minh."""
    rnd = random.Random(3)
    cv = Canvas()
    cv.grad(0, 600, (36, 90, 130), (255, 214, 160))
    cv.glow(400, 560, 420, (255, 236, 190), 0.7)
    skyline(cv, 650, rnd, (120, 150, 180), 90, 260, 40, 100)
    skyline(cv, 690, rnd, (70, 96, 130), 60, 180, 50, 120)
    cv.rect(0, 680, W, H, (40, 52, 72))
    for tx0, tx1, ty0, c in ((700, 940, 140, (36, 92, 160)), (990, 1190, 260, (46, 108, 182))):
        cv.rect(tx0, ty0, tx1, 690, c)
        windows(cv, tx0 + 4, ty0 + 4, tx1 - 4, 686, 14, 18, 9, (200, 228, 250), mix(c, (10, 30, 70), 0.35), rnd, 0.5)
    # phần đang xây: khung thép chưa ốp kính
    cv.rect(990, 180, 1190, 260, (70, 80, 96))
    for x in range(990, 1191, 40):
        cv.line(x, 180, x, 260, 5, (200, 120, 60))
    cv.line(990, 180, 1190, 180, 5, (200, 120, 60))
    cv.line(990, 220, 1190, 220, 4, (200, 120, 60))
    # cần cẩu tháp
    steel, orange = (60, 66, 80), (240, 122, 32)
    cv.rect(1260, 90, 1282, 690, steel)
    for y in range(110, 690, 40):
        cv.line(1260, y, 1282, y + 40, 4, steel)
        cv.line(1282, y, 1260, y + 40, 4, steel)
    cv.rect(1176, 90, 1500, 106, orange)
    cv.line(1271, 40, 1176, 90, 5, steel)
    cv.line(1271, 40, 1500, 90, 5, steel)
    cv.rect(1262, 24, 1280, 90, steel)
    cv.rect(1500, 90, 1530, 130, steel)
    cv.line(1210, 106, 1210, 300, 3, (30, 30, 40))
    cv.rect(1196, 300, 1224, 330, orange)
    cv.rect(0, 690, W, 716, (24, 34, 52))
    return cv


def nha_may_b():
    """DN-04: nhà máy mái răng cưa, ống khói và khói trời quang."""
    rnd = random.Random(5)
    cv = Canvas()
    cv.grad(0, 600, (110, 176, 232), (214, 236, 250))
    cv.circle(1380, 150, 70, (255, 244, 200))
    cv.glow(1380, 150, 260, (255, 244, 200), 0.35)
    skyline(cv, 600, rnd, (176, 200, 224), 60, 140, 60, 140)
    cv.rect(0, 600, W, H, (98, 138, 92))
    cv.rect(0, 660, W, H, (74, 80, 92))
    cv.rect(0, 700, W, 704, (240, 240, 240))
    wall, roof, dark = (210, 216, 226), (66, 104, 156), (60, 76, 104)
    cv.rect(180, 400, 1180, 660, wall)
    for k in range(5):                       # mái răng cưa
        x0 = 180 + k * 200
        cv.poly([(x0, 400), (x0, 330), (x0 + 200, 400)], roof)
        cv.poly([(x0, 330), (x0 + 28, 330), (x0 + 28, 400), (x0, 400)], (150, 190, 232))
    cv.rect(180, 396, 1180, 408, dark)
    for k in range(4):                       # cửa cuốn
        cv.rect(250 + k * 230, 540, 390 + k * 230, 660, (88, 104, 134))
        for y in range(546, 660, 12):
            cv.rect(250 + k * 230, y, 390 + k * 230, y + 3, (70, 84, 112))
    for x in range(200, 1160, 60):
        cv.rect(x, 440, x + 36, 480, (150, 190, 232))
    for cx in (1230, 1300):                  # ống khói
        cv.rect(cx, 230, cx + 46, 660, (150, 90, 74))
        for y in range(250, 640, 60):
            cv.rect(cx, y, cx + 46, y + 14, (230, 230, 230))
    cv.rect(1180, 520, 1360, 660, (176, 184, 198))
    for i, (px, py, r) in enumerate([(1250, 200, 34), (1290, 150, 46), (1340, 100, 58), (1410, 60, 68)]):
        cv.glow(px, py, int(r * 1.6), (255, 255, 255), 0.5)
    return cv


def xuong_moi():
    """VISION: xưởng khung thép đang dựng, giàn giáo và nắng chiều."""
    rnd = random.Random(7)
    cv = Canvas()
    cv.grad(0, 620, (72, 140, 200), (255, 226, 170))
    cv.glow(1420, 470, 400, (255, 240, 200), 0.6)
    skyline(cv, 640, rnd, (150, 176, 200), 40, 110, 70, 160)
    cv.rect(0, 620, W, H, (176, 150, 112))
    cv.rect(0, 700, W, H, (132, 112, 84))
    steel, orange, sheet = (74, 82, 98), (240, 122, 32), (178, 196, 214)
    base, top, bays = 700, 360, 6
    x0, bw = 160, 190
    cv.rect(x0 + 5 * bw - 4, top + 40, x0 + 6 * bw + 4, base, sheet)           # đã lợp tôn một nhịp
    for k in range(bays + 1):                                                  # cột
        cv.rect(x0 + k * bw - 7, top, x0 + k * bw + 7, base, steel)
    for k in range(bays):                                                      # kèo dạng dốc, giằng
        xa, xb = x0 + k * bw, x0 + (k + 1) * bw
        cv.line(xa, top, (xa + xb) // 2, top - 70, 8, steel)
        cv.line((xa + xb) // 2, top - 70, xb, top, 8, steel)
        cv.line(xa, top + 150, xb, top + 40, 4, orange)
        cv.line(xa, top + 40, xb, top + 150, 4, orange)
        cv.rect(xa, top + 40, xb, top + 48, steel)
    cv.rect(x0 - 7, top - 4, x0 + bays * bw + 7, top + 6, steel)
    for gx in range(x0 + 6 * bw + 40, x0 + 6 * bw + 260, 70):                  # giàn giáo
        cv.rect(gx, 480, gx + 6, base, (200, 200, 208))
    for gy in (480, 560, 640):
        cv.rect(x0 + 6 * bw + 40, gy, x0 + 6 * bw + 250, gy + 7, (216, 216, 224))
    for gx in range(x0 + 6 * bw + 40, x0 + 6 * bw + 220, 70):
        cv.line(gx, 480, gx + 70, 560, 4, (200, 200, 208))
    cv.rect(x0 + 6 * bw + 90, 600, x0 + 6 * bw + 150, 700, orange)             # container công trường
    cv.rect(100, 700, 150, 740, (232, 232, 240))
    for x in range(60, W, 90):                                                 # hàng rào
        cv.rect(x, 740, x + 6, 790, (96, 80, 60))
    cv.rect(60, 752, W - 40, 760, (96, 80, 60))
    return cv


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in (("mau01-toa-nha-mau", toa_nha_mau), ("hn03-cao-oc-a1", cao_oc_a1), ("dn04-nha-may-b", nha_may_b), ("vision-xuong-moi", xuong_moi)):
        path = OUT / f"{name}.png"
        make().save(path)
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
