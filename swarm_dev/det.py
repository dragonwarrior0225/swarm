"""Small CenterNet-style detector for Sentinel frames: model, targets, decoding, data loading.

Classes: 0 person (any thief), 1 dog, 2 vehicle, 3 bird. Output stride 4: a heatmap per class, box size as
log pixels, and the centre's sub-cell offset.
"""

from __future__ import annotations

import glob
import gzip
import os
import math
import pickle

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

CLASSES = ("thief", "dog", "truck", "bird")
STRIDE = 4


def cbr(i, o, k=3, s=1, d=1):
    return nn.Sequential(nn.Conv2d(i, o, k, s, padding=d * (k // 2), dilation=d, bias=False), nn.BatchNorm2d(o),
                         nn.ReLU(inplace=True))


class Net(nn.Module):
    def __init__(self, in_ch=1, n_cls=len(CLASSES), w=1.0):
        super().__init__()
        c = [int(round(x * w)) for x in (16, 24, 48, 64, 96)]
        self.s2 = nn.Sequential(cbr(in_ch, c[0], s=2))                  # /2
        self.s4 = nn.Sequential(cbr(c[0], c[1], s=2), cbr(c[1], c[1]))  # /4
        self.s8 = nn.Sequential(cbr(c[1], c[2], s=2), cbr(c[2], c[2]))  # /8
        self.s16 = nn.Sequential(cbr(c[2], c[3], s=2), cbr(c[3], c[3], d=2), cbr(c[3], c[3], d=4))  # /16
        self.s32 = nn.Sequential(cbr(c[3], c[4], s=2), cbr(c[4], c[4], d=2))  # /32: context for large objects
        self.f16 = cbr(c[3] + c[4], c[3], k=1)
        self.f8 = cbr(c[2] + c[3], c[2])
        self.f4 = cbr(c[1] + c[2], 32)
        self.hm = nn.Conv2d(32, n_cls, 1)
        self.wh = nn.Conv2d(32, 2, 1)
        self.off = nn.Conv2d(32, 2, 1)
        nn.init.constant_(self.hm.bias, -2.19)

    def forward(self, x):
        x = x - 0.5
        a4 = self.s4(self.s2(x))
        a8 = self.s8(a4)
        a16 = self.s16(a8)
        a32 = self.s32(a16)
        f16 = self.f16(torch.cat([a16, F.interpolate(a32, size=a16.shape[2:], mode="nearest")], 1))
        f8 = self.f8(torch.cat([a8, F.interpolate(f16, size=a8.shape[2:], mode="nearest")], 1))
        f4 = self.f4(torch.cat([a4, F.interpolate(f8, size=a4.shape[2:], mode="nearest")], 1))
        return torch.cat([self.hm(f4), self.wh(f4), self.off(f4)], 1)


def gaussian_radius(w, h):
    return max(0.0, 0.15 * math.sqrt(w * h) / STRIDE) + 0.6


def make_targets(boxes, H, W, n_cls=len(CLASSES)):
    """boxes: list of (cls, l, t, r, b) in pixels. Returns heatmap, wh, off, mask at stride 4."""
    h, w = H // STRIDE, W // STRIDE
    hm = np.zeros((n_cls, h, w), np.float32)
    wh = np.zeros((2, h, w), np.float32)
    off = np.zeros((2, h, w), np.float32)
    mask = np.zeros((h, w), np.float32)
    ys, xs = np.mgrid[0:h, 0:w]
    for c, l, t, r, b in boxes:
        bw, bh = r - l, b - t
        if bw < 2 or bh < 2:
            continue
        cx, cy = (l + r) / 2.0 / STRIDE, (t + b) / 2.0 / STRIDE
        ix, iy = int(cx), int(cy)
        if not (0 <= ix < w and 0 <= iy < h):
            continue
        sig = gaussian_radius(bw, bh)
        g = np.exp(-((xs - ix) ** 2 + (ys - iy) ** 2) / (2 * sig * sig))
        hm[c] = np.maximum(hm[c], g)
        wh[:, iy, ix] = (math.log(bw), math.log(bh))
        off[:, iy, ix] = (cx - ix, cy - iy)
        mask[iy, ix] = 1.0
    return hm, wh, off, mask


def focal(pred, gt):
    p = torch.sigmoid(pred).clamp(1e-4, 1 - 1e-4)
    pos = gt.eq(1).float()
    neg = 1 - pos
    pl = torch.log(p) * (1 - p) ** 2 * pos
    nl = torch.log(1 - p) * p ** 2 * (1 - gt) ** 4 * neg
    n = pos.sum().clamp(min=1)
    return -(pl.sum() + nl.sum()) / n


def loss_fn(out, hm, wh, off, mask):
    n_cls = hm.shape[1]
    l_hm = focal(out[:, :n_cls], hm)
    m = mask.unsqueeze(1)
    k = mask.sum().clamp(min=1)
    l_wh = (F.l1_loss(out[:, n_cls:n_cls + 2] * m, wh * m, reduction="sum")) / k
    l_off = (F.l1_loss(torch.sigmoid(out[:, n_cls + 2:]) * m, off * m, reduction="sum")) / k
    return l_hm + 0.5 * l_wh + l_off, (l_hm.item(), l_wh.item(), l_off.item())


def decode(out: np.ndarray, n_cls=len(CLASSES), thresh=0.2, topk=20):
    """out: (C, h, w) raw network output for one image. Returns list of (cls, score, l, t, r, b) in pixels."""
    hm = 1.0 / (1.0 + np.exp(-out[:n_cls]))
    # 3x3 max pooling for peaks
    pad = np.pad(hm, ((0, 0), (1, 1), (1, 1)), constant_values=0)
    mx = np.max(np.stack([pad[:, dy:dy + hm.shape[1], dx:dx + hm.shape[2]] for dy in range(3) for dx in range(3)]), 0)
    peaks = (hm == mx) & (hm >= thresh)
    cs, ys, xs = np.nonzero(peaks)
    sc = hm[cs, ys, xs]
    order = np.argsort(-sc)[:topk]
    res = []
    for i in order:
        c, y, x = cs[i], ys[i], xs[i]
        bw, bh = math.exp(out[n_cls, y, x]), math.exp(out[n_cls + 1, y, x])
        ox, oy = 1 / (1 + math.exp(-out[n_cls + 2, y, x])), 1 / (1 + math.exp(-out[n_cls + 3, y, x]))
        cx, cy = (x + ox) * STRIDE, (y + oy) * STRIDE
        res.append((int(c), float(sc[i]), cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))
    return res


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


class Frame(dict):
    """A recorded frame whose image is kept PNG-compressed in memory and decoded on each read (DET_PNG=1)."""

    def __getitem__(self, key):
        if key == "img" and dict.__contains__(self, "png"):
            import cv2
            img = cv2.imdecode(np.frombuffer(dict.__getitem__(self, "png"), np.uint8), cv2.IMREAD_UNCHANGED)
            img = img[..., ::-1].copy() if img.ndim == 3 and img.shape[2] == 3 else img
            return img.reshape(dict.__getitem__(self, "shape"))
        return dict.__getitem__(self, key)

    def get(self, key, default=None):
        return self[key] if key in self or (key == "img" and "png" in self) else default


def _pack(img):
    import cv2
    if os.environ.get("DET_PNG") != "1":
        return dict(img=img)
    enc = img[..., ::-1] if img.ndim == 3 and img.shape[2] == 3 else img
    return dict(png=cv2.imencode(".png", np.ascontiguousarray(enc), [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes(),
                shape=img.shape)


def load_frames(pattern, feed="thermal", image="feed", night=None, neg_keep=1.0, rng=None):
    """All frames of one feed from the recorded seeds: list of dict(img, boxes, seed, night, labels).
    night=True/False keeps only night/day seeds, skipping the rest while loading to save memory."""
    out = []
    files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})  # several patterns, comma separated
    for f in files:
        with gzip.open(f, "rb") as fh:
            d = pickle.load(fh)
        if night is not None and d["result"]["night"] != night:
            del d
            continue
        seed = d["result"]["seed"]
        for x in d["frames"]:
            if x["image"] != image or x["feed"] != feed:
                continue
            if neg_keep < 1.0 and not any(l[0] in ("thief", "dog") for l in x["labels"]) \
                    and (rng or np.random).random() > neg_keep:
                continue
            boxes = [(CLASSES.index(k), l, t, r, b) for (k, _i, l, t, r, b, _in) in x["labels"] if k in CLASSES]
            out.append(Frame(**_pack(x["img"]), boxes=boxes, seed=seed, night=d["result"]["night"], labels=x["labels"],
                             hag=x["hag"], src=f))
    return out
