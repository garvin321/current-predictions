"""Ambil uo/vo Copernicus Marine untuk grid titik di Selat Madura -> docs/data/latest.json.

Dijalankan GitHub Actions (kredensial dari Secrets) atau manual di laptop.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "data" / "latest.json"
DATASET = os.environ.get("CMEMS_DATASET_ID", "cmems_mod_glo_phy_anfc_merged-uv_PT1H-i")
LAT0, LAT1, LON0, LON1, STEP = -8.5, -6.5, 112.0, 114.5, 0.25
DAYS = int(os.environ.get("HISTORY_DAYS", "90"))
SCALE = 10000  # simpan sebagai bilangan bulat (0,0001 m/s) agar berkas kecil


def build_payload(ds, generated: str, step: float = STEP, max_missing: float = 0.05) -> dict:
    """Dataset xarray (uo, vo) -> dict JSON: deret per jam di titik grid yang berada di laut."""
    if "depth" in ds.dims:
        ds = ds.isel(depth=0)
    times = pd.DatetimeIndex(ds["time"].values).round("h")
    ds = ds.assign_coords(time=times).isel(time=~times.duplicated()).load()
    grid = pd.date_range(times.min(), times.max(), freq="h")
    pts = []
    for lat in np.arange(LAT0, LAT1 + 1e-9, step):
        for lon in np.arange(LON0, LON1 + 1e-9, step):
            sel = ds[["uo", "vo"]].sel(latitude=lat, longitude=lon, method="nearest")
            if abs(float(sel["latitude"]) - lat) > 0.05 or abs(float(sel["longitude"]) - lon) > 0.05:
                continue
            df = sel.to_dataframe()[["uo", "vo"]].reindex(grid)
            miss = float(df.isna().any(axis=1).mean())
            if miss >= 1.0 or miss > max_missing:  # darat atau data terlalu bolong
                continue
            df = df.interpolate(method="time", limit=3, limit_area="inside").ffill().bfill()
            pts.append({"lat": round(float(sel["latitude"]), 4), "lon": round(float(sel["longitude"]), 4),
                        "u": np.round(df["uo"].to_numpy() * SCALE).astype(int).tolist(),
                        "v": np.round(df["vo"].to_numpy() * SCALE).astype(int).tolist()})
    return {"generated": generated, "demo": False, "start": grid[0].strftime("%Y-%m-%d %H:%M"),
            "n": len(grid), "scale": SCALE, "pts": pts}


def main() -> None:
    if not (os.environ.get("COPERNICUSMARINE_SERVICE_USERNAME") and os.environ.get("COPERNICUSMARINE_SERVICE_PASSWORD")):
        sys.exit("Kredensial Copernicus belum diset (Secrets / environment variable).")
    import copernicusmarine
    import xarray as xr

    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    fmt = "%Y-%m-%dT%H:%M:%S"
    with tempfile.TemporaryDirectory() as tmp:
        copernicusmarine.subset(
            dataset_id=DATASET, variables=["uo", "vo"],
            minimum_longitude=LON0 - 0.05, maximum_longitude=LON1 + 0.05,
            minimum_latitude=LAT0 - 0.05, maximum_latitude=LAT1 + 0.05,
            start_datetime=(now - timedelta(days=DAYS)).strftime(fmt), end_datetime=now.strftime(fmt),
            output_directory=tmp, output_filename="uv.nc",
        )
        with xr.open_dataset(Path(tmp) / "uv.nc") as ds:
            payload = build_payload(ds, now.strftime("%Y-%m-%d %H:%M"))
    if len(payload["pts"]) < 10:
        sys.exit(f"Terlalu sedikit titik valid ({len(payload['pts'])}); data tidak ditimpa.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, separators=(",", ":")))
    print(f"OK: {len(payload['pts'])} titik, {payload['n']} jam, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
