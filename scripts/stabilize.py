"""Стабілізація за оптичним потоком: поворот + масштаб + зсув.

Одна шаблонна зона бачить лише паралельний зсув, тому нахил і «дихання»
камери лишалися в кадрі. Тут рух рахується за сотнями точок (LK-потік),
із них — часткове афінне перетворення (поворот, масштаб, зсув), і вже
траєкторія згладжується. Запас під корекцію більший, бо поворот з'їдає кути.
"""
import cv2, numpy as np, subprocess as sp

SRC, OUT, W, H = "src.mp4", "stab.mp4", 1080, 1920
MARGIN = 60          # запас під корекцію, px у вихідних 720
WIN = 61             # вікно згладжування, кадрів (~2 с): прибирає тремтіння,
                     # лишає повільний дрейф — повний фікс з'їв би чверть кадру

c = cv2.VideoCapture(SRC)
ok, prev = c.read()
pg = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
frames = [prev]
steps = [np.array([0.0, 0.0, 0.0])]          # dx, dy, кут
while True:
    ok, f = c.read()
    if not ok:
        break
    frames.append(f)
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    p0 = cv2.goodFeaturesToTrack(pg, maxCorners=600, qualityLevel=0.01,
                                 minDistance=12, blockSize=7)
    d = steps[-1] * 0.0
    if p0 is not None and len(p0) > 12:
        p1, st, _ = cv2.calcOpticalFlowPyrLK(pg, g, p0, None,
                                             winSize=(21, 21), maxLevel=3)
        if p1 is not None:
            a, b = p0[st == 1], p1[st == 1]
            if len(a) > 12:
                m, _ = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC,
                                                   ransacReprojThreshold=3)
                if m is not None:
                    d = np.array([m[0, 2], m[1, 2], np.arctan2(m[1, 0], m[0, 0])])
    steps.append(d)
    pg = g
c.release()

traj = np.cumsum(np.array(steps), axis=0)
k = np.ones(WIN) / WIN
pad = lambda a: np.concatenate([np.full(WIN // 2, a[0]), a, np.full(WIN // 2, a[-1])])
smooth = np.stack([np.convolve(pad(traj[:, i]), k, "valid") for i in range(3)], 1)
fix = smooth - traj
fix[:, :2] = np.clip(fix[:, :2], -MARGIN, MARGIN)
fix[:, 2] = np.clip(fix[:, 2], -0.025, 0.025)
print(f"корекція: X {fix[:,0].min():.0f}…{fix[:,0].max():.0f} px · "
      f"Y {fix[:,1].min():.0f}…{fix[:,1].max():.0f} px · "
      f"кут {np.degrees(fix[:,2]).min():.2f}…{np.degrees(fix[:,2]).max():.2f}°")

h, w = frames[0].shape[:2]
cw, ch = w - 2 * MARGIN, h - 2 * MARGIN
p = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
              "-s", f"{W}x{H}", "-r", "30000/1001", "-i", "-",
              "-c:v", "libx264", "-preset", "medium", "-crf", "16",
              "-pix_fmt", "yuv420p", OUT], stdin=sp.PIPE)
cx, cy = w / 2, h / 2
for f, (dx, dy, ang) in zip(frames, fix):
    ca, sa = np.cos(ang), np.sin(ang)
    M = np.float32([[ca, -sa, (1 - ca) * cx + sa * cy + dx],
                    [sa,  ca, -sa * cx + (1 - ca) * cy + dy]])
    s = cv2.warpAffine(f, M, (w, h), flags=cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)
    out = cv2.resize(s[MARGIN:MARGIN + ch, MARGIN:MARGIN + cw], (W, H),
                     interpolation=cv2.INTER_LANCZOS4)
    p.stdin.write(out.tobytes())
p.stdin.close(); p.wait()
print(f"{len(frames)} кадрів → {OUT}")
