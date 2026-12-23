"""Reproduce the 070 perspective and private frame comparisons, offline.

Python 3, numpy, opencv-python, Pillow and scipy. Original images are only read.
The clock angle of a G28 transition is NOT identifiable from these inputs.
Pinhole coordinates (u,v) after an in-plane rotation of the image. Lengths
are in units of one pulley radius. Z denotes depth away from the camera.
Ring at axial station w and radius R:
  X=T+R*sin(h); Y=B+w*cos(t)+R*sin(t)*cos(h); D=Z+w*sin(t)-R*cos(t)*cos(h)
  u=X/D, v=Y/D. h=0 is the point on the circumference closest in depth.
Use the near solution for exposed ribs and test both for the 8636 blue dot.
"""

import argparse
import csv
import hashlib
import io
import json
import math
from itertools import product
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import brentq
from verify_4326_marks_and_phase import SAMPLES, blue_centres

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-12-22"
ALBUM = ROOT / "02_Stazene_podklady/JRD_Rapid_136_MPI_2008"


def imagepath(i):
    if i < 100:
        return ALBUM / "fotky" / f"{i:03}.jpg"
    (file,) = (ROOT / ".codex-attachments").rglob(f"{i}.jpg")
    return file


def im(n):
    with Image.open(imagepath(n)) as image:
        a = np.array(image.convert("L"), dtype=np.float32)
    return np.rot90(a) if n in (8622, 8636) else a


from scipy.optimize import least_squares


def edge_sample(a):
    anchors = np.array(
        [
            [
                715,
                760,
                800,
                860,
                920,
                980,
                1040,
                1100,
                1150,
                1230,
                1300,
                1400,
                1490,
                1550,
            ],
            [837, 847, 857, 865, 871, 876, 879, 882, 882, 883, 882, 878, 871, 863],
            [870, 882, 891, 901, 908, 913, 917, 919, 920, 920, 919, 914, 907, 897],
            [902, 916, 927, 938, 945, 950, 953, 956, 957, 957, 956, 951, 944, 931],
            [934, 951, 962, 972, 980, 984, 990, 992, 993, 994, 992, 986, 980, 969],
        ]
    )
    out = []
    for j in range(4):
        for x in range([715, 715, 766, 835][j], 1551, 6):
            y = round(np.interp(x, anchors[0], anchors[j + 1]))
            line = a[:, x - 5 : x + 6].mean(1)
            g = -np.gradient(cv2.GaussianBlur(line[None, :], (0, 0), 1.6)[0])
            i = np.argmax(g[y - 6 : y + 7]) + y - 6
            if g[i] < 1.4 or abs(i - y) == 6:
                continue
            delta = (g[i - 1] - g[i + 1]) / (
                2 * (g[i - 1] - 2 * g[i] + g[i + 1]) + 1e-8
            )
            out.append([x, i + delta, j])
    return np.array(out).T


def persp(pts, p, cam):
    x, y = pts[:2]
    f, cx, cy, k = cam
    r, t, _T, _B, _Z, _d = p[:6]
    ca, sa = np.cos(r), np.sin(r)
    A, S = np.cos(t), np.sin(t)
    X, Y = (x - cx) / f, (y - cy) / f
    u = 1 + k * (X**2 + Y**2)
    return (X * ca + Y * sa) * u, (-X * sa + Y * ca) * u, A, S


def arcres(p, pts, cam):
    x, y, A, S = persp(pts, p, cam)
    _r, _t, T, B, Z, d = p[:6]
    U = Z + pts[2] * d * S
    V = B + pts[2] * d * A
    b = np.arctan(x * A)
    z = (x * U - T) * np.cos(b)
    angle = np.arcsin(np.clip(z, -0.999999, 0.999999)) - b
    cs = np.cos(angle)
    residual = (y - (V + S * cs) / (U - A * cs)) * cam[0]
    return np.r_[residual, cam[0] * np.maximum(abs(z) - 0.999999, 0) * 0.3]


def invray(pts, p, cam, radius):
    x, y, A, S = persp(pts, p, cam)
    _t, _v, T, B, Z, _d = p[:6]
    k = x / (A - y * S)
    b = np.arctan(k)
    z = ((Z * A - B * S) * k - T) * np.cos(b) / radius
    theta = np.arcsin(z) - b
    w = (y * Z - B - radius * (S + A * y) * np.cos(theta)) / (A - S * y)
    return np.rad2deg(theta), w


def personal(n):
    im0 = im(n)
    if n == 8622:
        anchors = np.array(
            [
                [340, 420, 480, 535, 575, 633, 688, 742, 797, 850, 908, 961, 997],
                [431, 392, 366, 345, 330, 311, 294, 278, 265, 253, 242, 236, 234],
                [462, 423, 397, 376, 362, 342, 324, 309, 294, 281, 269, 262, 259],
                [493, 453, 428, 407, 393, 374, 356, 340, 325, 312, 298, 290, 286],
                [524, 485, 460, 440, 425, 405, 388, 371, 355, 342, 328, 318, 313],
            ]
        )
    else:
        anchors = np.array(
            [
                [111, 165, 208, 250, 300, 340, 399, 449, 520, 549],
                [501, 506, 510, 514, 520, 525, 534, 541, 555, 561],
                [534, 540, 543, 548, 554, 558, 568, 575, 587, 593],
                [569, 574, 579, 583, 588, 593, 601, 609, 621, 627],
                [603, 607, 613, 616, 623, 628, 635, 642, 653, 658],
            ]
        )
    out = []
    for j in range(4):
        for x in range(anchors[0, 0], anchors[0, -1], 5):
            y = round(np.interp(x, anchors[0], anchors[j + 1]))
            line = im0[:, x - 3 : x + 4].mean(1)
            g = cv2.GaussianBlur(line[None, :], (0, 0), 1.2)[0]
            i = np.argmax(g[y - 5 : y + 6]) + y - 5
            if abs(i - y) == 5:
                continue
            delta = (g[i - 1] - g[i + 1]) / (
                2 * (g[i - 1] - 2 * g[i] + g[i + 1]) + 1e-8
            )
            out.append([x, i + delta, j])
    return np.array(out).T


def fit2(pts, cam, n):
    p0 = {
        8622: [-0.33, -0.25, 0, 0.33, 2.4, 0.064],
        8636: [0.15, -0.06, 0, 0.2, 2.35, 0.064],
        70: [0.04, 0.1, 0.25, 0.07, 4.7, 0.063],
    }[n]

    def err(p):
        return arcres(p, pts, cam)

    sol = least_squares(
        err,
        p0,
        bounds=([-0.72, -0.8, -1.7, -1.0, 1.22, 0.025], [0.7, 0.7, 1.7, 1.5, 9, 0.16]),
        loss="soft_l1",
        f_scale=0.6,
        max_nfev=300,
    )
    assert sol.success
    p = sol.x
    return (
        p,
        np.sqrt((sol.fun[: len(pts[0])] ** 2).mean()),
        np.percentile(abs(sol.fun[: len(pts[0])]), 95),
    )


def proj(p, c, radius, ax, th):
    f, cx, cy, k = c
    r, t, T, B, Z, _d = p
    ca, sa = np.cos(r), np.sin(r)
    A, S = np.cos(t), np.sin(t)
    D = Z + ax * S - radius * A * np.cos(th)
    x = (T + radius * np.sin(th)) / D
    y = (B + ax * A + radius * S * np.cos(th)) / D
    xr = x * ca - y * sa
    yr = x * sa + y * ca
    scale = 1.0
    for _ in range(10):
        scale = 1 / (1 + k * scale**2 * (xr**2 + yr**2))
    return np.array([cx + f * xr * scale, cy + f * yr * scale])


def ends(p, c):
    q = np.linspace(-2, 2, 500)
    return np.array(
        [proj(p, c, 1.0, 2 * p[-1], q)[0].min(), proj(p, c, 1.0, 3 * p[-1], q)[0].max()]
    )


def dark(n):
    x = np.array(
        {
            70: [1148, 1099, 1048, 1004, 949],
            8622: [630, 593, 554, 520, 481],
            8636: [316, 271, 224, 184, 138],
        }[n],
        float,
    )
    tx, ty, tilt = {
        70: (1155, 750, 0.033),
        8622: (635, 237, -0.34),
        8636: (320, 450, 0.105),
    }[n]
    return np.vstack([x, ty + (x - tx) * tilt])


def calibrate(points, p, c, grades=5.0):
    # estimate radius of gauge via equal 5deg hypothesis
    X = np.arange(points.shape[1], dtype=float)

    def err(r):
        t, _ = invray(points, p, c, r[0])
        return t - t.mean() + grades * (X - X.mean())

    fit = least_squares(err, [1], bounds=([0.6], [1.45]))
    R = fit.x[0]
    t, _w = invray(points, p, c, R)
    return R, t, np.std(t + X * grades)


def test(pts, n, cam):
    p, rm, p95 = fit2(pts, cam, n)
    m = dark(n)
    R, _t, s = calibrate(m, p, cam)
    # estimate angle at 0 from other four and neighbor
    J, u, err = calibrate(m[:, 1:], p, cam)
    other = invray(m[:, :1], p, cam, J)[0][0]
    resid = float(np.mean(u + np.arange(1, 5) * 5) - other)
    return p, rm, p95, R, s, J, err, resid


def elapsed(p, c, tick=1155.27, gauge=1, notch=1088.0, rim=1.0, gy=750.0, ny=807.0):
    th, _w = invray(np.array([[tick, notch], [gy, ny]]), p, c, np.array([gauge, rim]))
    return float(th[0] - th[1])


def raybranches(p, c, x=250.72, y=694, radius=0.9):
    x, y, A, S = persp(np.array([x, y]), p, c)
    q = x / (A - y * S)
    s = ((p[4] * A - p[3] * S) * q - p[2]) / np.hypot(1, q) / radius
    theta = np.array([np.arcsin(s), np.pi - np.arcsin(s)]) - np.arctan(q)
    z = (y * p[4] - p[3] - radius * (S + A * y) * np.cos(theta)) / (A - S * y)
    return np.rad2deg(theta), z / p[-1]


def rect(rim, points, fx, cx=280, cy=640):
    (x, y), (d1, d2), deg = cv2.fitEllipse(np.float32(rim))
    w = np.deg2rad(deg)
    U = np.array([[np.cos(w), -np.sin(w)], [np.sin(w), np.cos(w)]])
    H = U @ np.diag([4 / d1**2, 4 / d2**2]) @ U.T
    Z = np.array([[fx, 0, cx - x], [0, fx, cy - y], [0, 0, 1.0]])
    C = (
        Z.T
        @ np.block([[H, np.zeros((2, 1))], [np.zeros((1, 2)), -np.ones((1, 1))]])
        @ Z
    )
    vals, V = np.linalg.eigh(C)
    e3, e2, e1 = V.T
    l3, l2, l1 = vals
    assert l3 < 0 < l2 <= l1
    out = []
    for sign in (-1, 1):
        t = e1 * np.sqrt((l2 - l3) / (l1 - l3)) + sign * e3 * np.sqrt(
            (l1 - l2) / (l1 - l3)
        )
        n = np.cross(t, e2)
        n = n * np.sign(n[2])
        Q = np.column_stack([t, np.cross(n, t)])
        center = -Q.T @ C @ n / l2
        R = np.sqrt(np.dot(center, center) - n.T @ C @ n / l2)
        coef = np.column_stack(
            [(np.array(points) - [cx, cy]) / fx, np.ones(len(points))]
        )
        loc = ((coef / (coef @ n)[:, None]) @ Q - center) / R
        rot = np.rad2deg(np.arctan2(loc[:, 1], loc[:, 0]))
        out.append(
            (
                (rot[1] - rot[0]) % 360,
                (rot[2] - rot[3]) % 360,
                (rot[1] - rot[2]) % 360,
                np.linalg.norm(loc, axis=1),
                n,
            )
        )
    return out


STUDS = {
    "8633": [(131, 299), (117, 428)],
    "8634": [(120, 414), (101, 537)],
    "8635": [(132, 410), (116, 533)],
}


def range3(nums):
    return [round(float(x), 4) for x in np.percentile(nums, [0, 50, 100])]


def xfor(theta, p, c, rad, yy):
    def equation(x):
        return invray([float(x), yy], p, c, rad)[0] - theta

    return brentq(equation, 970, 1240)


def band_test(im0, pts, c):
    # Repeat the fit using adjacent intensity features on the same grooves.
    # These are sensitivity tests, not independent observations of the angle.
    sm = cv2.GaussianBlur(im0, (11, 1), 2.0)
    alts = {
        key: [] for key in ("brightest", "upper_gradient", "darkest", "wider_gradient")
    }
    for x, y, j in pts.T:
        profile = cv2.GaussianBlur(sm[:, int(x)][None, :], (0, 0), 1.2)[0]
        derivative = np.gradient(profile)
        for tag, signal, low, high in [
            ("brightest", profile, -11, 0),
            ("upper_gradient", derivative, -19, -2),
            ("darkest", -profile, 1, 12),
            ("wider_gradient", derivative, -26, -2),
        ]:
            a, b = int(y + low), int(y + high)
            v = a + int(np.argmax(signal[a:b]))
            alts[tag].append([x, v, j])
    result = {}
    for tag, data in alts.items():
        p, e, _, rg, _gr, _, _, _ = test(np.array(data).T, 70, c)
        result[tag] = {
            "rms": e,
            "sides": ends(p, c),
            "angle": elapsed(p, c, 1155.27, rg),
        }
    return result


def jrd():
    with Image.open(imagepath(70)) as im0:
        eq = float(im0.getexif().get_ifd(34665)[41989])
        assert im0.size == (2048, 1536) and eq == 37
    f = eq * math.hypot(2048, 1536) / math.hypot(36, 24)
    cam = (f, 1024.0, 768.0, 0.0)
    pts = edge_sample(im(70))
    p, rm, p95, R, s, _J, _err, resid = test(pts, 70, cam)
    # Check the model on the opposite half of interleaved samples.
    even = pts[:, ::2]
    trained = fit2(even, cam, 70)[0]
    valid = pts[:, 1::2]
    cross = np.sqrt(np.mean(arcres(trained, valid, cam)[: valid.shape[1]] ** 2))
    # Round trip check of math at the 5 rib locations.
    gauge = dark(70)
    theta, w = invray(gauge, p, cam, R)
    assert np.allclose(
        proj(p, cam, R, w, np.deg2rad(theta)), gauge, atol=0.00001, rtol=0
    )
    raw = json.loads((OUT / "JRD_odecet_070_071.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(imagepath(70).read_bytes()).hexdigest() == raw["sha256"]["70"]
    crest = raw["scale_070"]["ribs_x"][0][1]
    notch = raw["scale_070"]["notch_x"][1]
    delta = elapsed(p, cam, crest, R, notch)
    zero = invray([crest, 750.0], p, cam, R)[0]
    pred = [xfor(zero - h, p, cam, 1, 807.0) for h in (0, 6)]
    # No use of the notch or its expected angle in the fit of arcs or gauge.
    assert abs(xfor(zero - delta, p, cam, 1, 807.0) - notch) < 1.0e-6
    # Tests at alternate landmarks and at uncalibrated focal lengths, principal
    # points and radial corrections. No selection by the resulting angle.
    trials = []
    full_cams = list(
        product(
            [1900.0, f, 2500.0],
            [972.0, 1024.0, 1076.0],
            [730.0, 768.0, 806.0],
            [-0.35, 0.0, 0.35],
        )
    )
    for c in full_cams:
        cfit, e, _r95, rg, gr, _, _, _ = test(pts, 70, c)
        m0 = elapsed(cfit, c, crest, rg, notch)
        # Expose roof-to-shadow ambiguity and tolerances on both radii.
        case = [
            elapsed(cfit, c, x, r0, n, r1, gy, ny)
            for x, r0, n, r1, gy, ny in product(
                (1147.0, crest, 1163.0),
                (0.85, 1.0, 1.15),
                (1086.0, 1088.0, 1090.0),
                (0.95, 1.0, 1.05),
                (745.0, 755.0),
                (805.0, 810.0),
            )
        ]
        # Separate dark-to-dark edge convention from the original bright ridge.
        trials.append([*c, e, *ends(cfit, c), rg, gr, m0, min(case), max(case)])
    test_rows = []
    for xlo, xhi, omit in [
        (700, 1560, -1),
        (700, 1560, 3),
        (700, 1560, 0),
        (780, 1500, -1),
        (820, 1450, -1),
    ]:
        sub = pts[:, (pts[0] > xlo) & (pts[0] < xhi) & (pts[2] != omit)]
        alt, e, _, rg, gr, _, _, _ = test(sub, 70, cam)
        test_rows.append(
            [
                xlo,
                xhi,
                omit,
                e,
                *ends(alt, cam),
                rg,
                gr,
                elapsed(alt, cam, crest, rg, notch),
            ]
        )
    # Axial position is a nuisance. Check the notch on the other side of rim.
    angles, stations = raybranches(p, cam, notch, 807, 1.0)
    assert abs(zero - angles[0] - delta) < 1e-6
    result = {
        "camera": cam,
        "fit": p,
        "N": pts.shape[1],
        "rms": rm,
        "p95": p95,
        "rms_odd": cross,
        "apparent_sides": ends(p, cam),
        "gauge_radius": R,
        "gauge_rms": s,
        "gauge_angles": theta,
        "prediction_without_right_rib_deg": resid,
        "crest": crest,
        "notch": notch,
        "angle_image": delta,
        "angle_same_radius": elapsed(p, cam, crest, 1.0, notch),
        "angle_dark_rib": elapsed(p, cam, gauge[0, 0], R, notch),
        "adjacent_as_zero": elapsed(p, cam, raw["scale_070"]["ribs_x"][1][1], R, notch),
        "x_expected_0_6": pred,
        "dx_minus_point": np.array(pred) - notch,
        "sweep": {
            "cameras": len(trials),
            "simple_deg": range3([r[-3] for r in trials]),
            "extended_minmax": [min(r[-2] for r in trials), max(r[-1] for r in trials)],
            "nominal_side_span": range3([r[6] - r[5] for r in trials]),
        },
        "partial_columns": [
            "x_min",
            "x_max",
            "omitted_ring",
            "rms",
            "left_x",
            "right_x",
            "gauge_R",
            "gauge_rms",
            "degrees",
        ],
        "partial": test_rows,
        "band_test": band_test(im(70), pts, cam),
        "notch_stations": stations,
        "angle_G28": None,
    }
    return result, trials, cam, p


def side(n, base_cam, base_p):
    pts = personal(n)
    report = []
    base = dark(70)
    _rr, _theta, _ = calibrate(base, base_p, base_cam)
    # Do not train the transfer on the rightmost rib. The origin of the pitch
    # system is arbitrary. This tests matching of landmarks, not a 0 degree label.
    br, bt, _ = calibrate(base[:, 1:], base_p, base_cam)
    values = []
    if n == 8636:
        with Image.open(imagepath(n)) as m:
            red, green, blue = np.rot90(np.array(m, dtype=int)).transpose(2, 0, 1)
        mask = ((blue - red) > 55) & ((blue - green) > 10) & (blue > 135)
        _, _, stats, cents = cv2.connectedComponentsWithStats(mask.astype("uint8"))
        ((px, py),) = [
            pt
            for st, pt in zip(stats, cents)
            if 100 < st[-1] and 195 < pt[0] < 320 and 668 < pt[1] < 720
        ]
    for f in [800.0, 1100.0, 1450.0, 1800.0, 2000.0, 2250.0]:
        cam = (f, *((640, 280) if n == 8622 else (280, 640)), 0.0)
        p, rm, _p95, R, s, J, _err, resid = test(pts, n, cam)
        m = dark(n)
        u = invray(m, p, cam, J)[0]
        aa, bb = np.polyfit(u[1:], bt, 1)
        pred = xfor(aa * u[0] + bb, base_p, base_cam, br, 750.0)
        # Simpler 1-D affine test between observed shadow positions, independent
        # of the camera model and the size of one division.
        A, B = np.polyfit(m[0, 1:], base[0, 1:], 1)
        report.append(
            {
                "f": f,
                "fit": p,
                "arc_rmse": rm,
                "gauge_radius": R,
                "gauge_rmse": s,
                "regular_tick_diff_deg": resid,
                "predicted_shadow_on_070": pred,
            }
        )
        if n == 8636:
            z0 = invray(m, p, cam, R)[0][0]
            for rad in (0.85, 0.91, 0.97):
                a, z = raybranches(p, cam, px, py, rad)
                trans = proj(p, cam, rad, z * p[-1], np.radians(a))
                assert np.max(np.abs(trans - np.array([[px], [py]]))) < 0.0001
                values.append([f, rad, *((a - z0) % 360), *z])
    result = {
        "pixels": m,
        "N": pts.shape[1],
        "cameras": report,
        "shadow_prediction": range3([r["predicted_shadow_on_070"] for r in report]),
        "affine_prediction": float(A * m[0, 0] + B),
    }
    if n == 8636:
        result.update(
            blue=[px, py],
            blue_hypothetical_near_far_deg=[[v for v in x] for x in values],
            near=range3([r[2] for r in values]),
            far=range3([r[3] for r in values]),
        )
    return result


def front():
    result = {}
    for id, (o, p, q, rim) in SAMPLES.items():
        cent = blue_centres(id, [p, q])["centers"]
        trials = []
        for fx, pair in product([800.0, 1100.0, 1450.0, 1800.0, 2000.0, 2250.0], cent):
            for rot, stud, paint, radii, normal in rect(rim, pair + STUDS[id], fx):
                trials.append([rot, stud, paint, *radii])
        t = np.array(trials)
        result[id] = {
            "angle_coplanar": range3(t[:, 0]),
            "fixed_radius": range3(t[:, 3]),
            "mobile_radius": range3(t[:, 4]),
            "blue": cent[1],
            "ellipse": cv2.fitEllipse(np.float32(rim)),
        }
    return result


def standard(obj):
    if isinstance(obj, dict):
        return {str(k): standard(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray)):
        return [standard(x) for x in obj]
    if isinstance(obj, (float, np.floating)):
        return round(float(obj), 6)
    if isinstance(obj, np.integer):
        return int(obj)
    return obj


def main():
    if not __debug__:
        raise RuntimeError("No -O")
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    baseline, trials, c, p = jrd()
    data = {
        "sources": {
            n: hashlib.sha256(imagepath(n).read_bytes()).hexdigest()
            for n in (70, 71, 8622, 8633, 8634, 8635, 8636)
        },
        "070": baseline,
        "front": front(),
        "8622": side(8622, c, p),
        "8636": side(8636, c, p),
    }
    data = standard(data)
    details = (
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode()
    stream = io.StringIO(newline="")
    wr = csv.writer(stream, delimiter=";", lineterminator="\r\n")
    wr.writerow(
        [
            "f_px",
            "cx",
            "cy",
            "k",
            "RMSE_px",
            "obrys_L_px",
            "obrys_P_px",
            "R_stupnice",
            "RMSE_zeber_deg",
            "odhad_070",
            "min_rozsireny",
            "max_rozsireny",
        ]
    )
    for row in standard(trials):
        wr.writerow([str(v).replace(".", ",") for v in row])
    for file, content in [
        ("JRD_perspektiva.json", details),
        ("JRD_citlivost.csv", stream.getvalue().encode("utf-8-sig")),
    ]:
        path = OUT / file
        if args.check:
            assert path.read_bytes() == content, path.name
        else:
            path.write_bytes(content)
    print("070:", data["070"]["angle_image"], data["070"]["sweep"])
    print(
        "Cross-check:",
        data["8622"]["shadow_prediction"],
        data["8636"]["shadow_prediction"],
    )
    print("G28: not measured")


if __name__ == "__main__":
    main()
