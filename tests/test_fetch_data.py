import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fetch_data as fd


def make_ds(hours=100, drop=()):
    t = pd.date_range("2026-01-01", periods=hours, freq="h").delete(list(drop))
    lat = np.arange(-104, -76) / 12.0
    lon = np.arange(1342, 1377) / 12.0
    u = 0.05 * np.sin(np.arange(len(t)) / 6)[:, None, None, None] * np.ones((len(t), 1, len(lat), len(lon)))
    v = 0.5 * u
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    land = (la > -7.0) & (lo < 112.8)  # pojok barat laut = darat
    u[:, :, land] = np.nan; v[:, :, land] = np.nan
    return xr.Dataset({"uo": (("time", "depth", "latitude", "longitude"), u), "vo": (("time", "depth", "latitude", "longitude"), v)},
                      coords={"time": t.to_numpy(), "depth": [0.49], "latitude": lat, "longitude": lon})


def test_points_land_gaps_and_encoding():
    p = fd.build_payload(make_ds(drop=[40, 41]), "x")
    coords = {(q["lat"], q["lon"]) for q in p["pts"]}
    assert (-7.5, 113.0) in coords                       # titik asal ada
    assert (-6.5, 112.0) not in coords                   # darat dibuang
    assert p["n"] == 100 and all(len(q["u"]) == 100 == len(q["v"]) for q in p["pts"])
    q = next(q for q in p["pts"] if (q["lat"], q["lon"]) == (-7.5, 113.0))
    assert all(isinstance(x, int) for x in q["u"]) and abs(q["u"][40]) <= 500   # celah 2 jam terisi
    assert p["start"] == "2026-01-01 00:00" and p["scale"] == 10000 and p["demo"] is False


def test_too_many_gaps_dropped():
    ds = make_ds()
    ds["uo"][:, :, ds.latitude.values.tolist().index(-7.5), :] = np.nan  # satu baris lintang kosong
    p = fd.build_payload(ds, "x")
    assert all(q["lat"] != -7.5 for q in p["pts"])
