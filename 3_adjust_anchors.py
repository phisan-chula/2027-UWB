#!/usr/bin/env python3
"""
3_adjust.py - 2D UWB Corridor Network Adjustment (OOP + lmfit + GeoDataFrame).

Reads:
  - ./RESULT/anchor_coord.csv  (initial / true coordinates)
  - ./RESULT/observation.csv   (inter-anchor distance observations)

Runs 4 L2-norm weighted least-squares solutions:
  1) Free network (inner-constraint pseudoinverse covariance)
  2) Fixed A01L, A01R
  3) Fixed A01L, A01R, A15L, A15R
  4) Fixed A01L, A01R + Gyro azimuths (+/- 60" uncertainty):
       A05L -> A06L, A10L -> A11L, A14L -> A15L

Writes adjusted anchor coordinates, precision, and error ellipses (a, b, theta)
to CSV files in --outdir (default ./RESULT).
"""

import argparse
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import geopandas as gpd
import lmfit
import numpy as np
import pandas as pd
from shapely.geometry import Point

DEFAULT_GYRO_PAIRS = ["A05L:A06L", "A10L:A11L", "A14L:A15L"]


@dataclass
class AdjustConfig:
    indir: Path = Path("./RESULT")
    outdir: Path = Path("./RESULT")
    std_dist: float = 0.20
    std_gyro_arcsec: float = 60.0
    gyro_pairs: List[str] = field(default_factory=lambda: list(DEFAULT_GYRO_PAIRS))
    seed: int = 42
    save_gpkg: bool = False


class UWBNetworkAdjuster:
    """Performs 2D L2-norm geodetic adjustment of a UWB anchor network."""

    def __init__(self, cfg: AdjustConfig) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)
        self.anchors_gdf: gpd.GeoDataFrame = gpd.GeoDataFrame()
        self.obs_df: pd.DataFrame = pd.DataFrame()

    def load_data(self) -> None:
        """Load initial anchor coordinates as a GeoDataFrame and observations as a DataFrame."""
        anc_df = pd.read_csv(self.cfg.indir / "anchor_coord.csv")
        geom = [Point(x, y, z) for x, y, z in zip(anc_df["x_m"], anc_df["y_m"], anc_df["z_m"])]
        self.anchors_gdf = gpd.GeoDataFrame(anc_df, geometry=geom)
        self.obs_df = pd.read_csv(self.cfg.indir / "observation.csv")

    @staticmethod
    def _azimuth(x1: float, y1: float, x2: float, y2: float) -> float:
        """Surveying azimuth in radians from +Y (North) clockwise toward +X (East)."""
        return math.atan2(x2 - x1, y2 - y1) % (2.0 * math.pi)

    @staticmethod
    def _wrap_angle(diff: float) -> float:
        """Wrap angle difference to [-pi, pi]."""
        return (diff + math.pi) % (2.0 * math.pi) - math.pi

    def _simulate_gyro_obs(self, pairs: List[str]) -> List[Tuple[str, str, float, float]]:
        """Compute true azimuth from initial coordinates and apply +/- std_gyro_arcsec noise."""
        sigma_rad = math.radians(self.cfg.std_gyro_arcsec / 3600.0)
        lut = self.anchors_gdf.set_index("anchor_id")
        gyro_obs = []

        for pair in pairs:
            f_id, t_id = [s.strip() for s in pair.split(":")]
            if f_id == t_id:
                raise ValueError(f"Invalid gyro pair '{pair}': from_id and to_id must differ.")
            x1, y1 = float(lut.loc[f_id, "x_m"]), float(lut.loc[f_id, "y_m"])
            x2, y2 = float(lut.loc[t_id, "x_m"]), float(lut.loc[t_id, "y_m"])

            true_az = self._azimuth(x1, y1, x2, y2)
            noise = float(self.rng.normal(0.0, sigma_rad))
            obs_az = (true_az + noise) % (2.0 * math.pi)
            gyro_obs.append((f_id, t_id, obs_az, sigma_rad))

            print(
                f"  [GYRO] {f_id} -> {t_id} | "
                f"true={math.degrees(true_az):.4f} deg | "
                f"obs={math.degrees(obs_az):.4f} deg | "
                f"noise={math.degrees(noise) * 3600:+.1f}\""
            )
        return gyro_obs

    def _build_params(self, fixed_ids: List[str]) -> lmfit.Parameters:
        """Initialize lmfit.Parameters from anchor_coord.csv."""
        params = lmfit.Parameters()
        fixed_set = set(fixed_ids)
        for _, row in self.anchors_gdf.iterrows():
            aid = row["anchor_id"]
            vary = aid not in fixed_set
            params.add(f"x_{aid}", value=float(row["x_m"]), vary=vary)
            params.add(f"y_{aid}", value=float(row["y_m"]), vary=vary)
        return params

    def _residuals(
        self,
        params: lmfit.Parameters,
        gyro_obs: List[Tuple[str, str, float, float]],
    ) -> np.ndarray:
        """Standardized residual vector (v_i / sigma_i) for L2-norm minimization."""
        vals = params.valuesdict()
        inv_sd = 1.0 / self.cfg.std_dist

        res = [
            (math.hypot(vals[f"x_{t}"] - vals[f"x_{f}"], vals[f"y_{t}"] - vals[f"y_{f}"]) - d) * inv_sd
            for f, t, d in zip(self.obs_df["from_id"], self.obs_df["to_id"], self.obs_df["obs_dist_m"])
        ]

        for f_id, t_id, az_obs, sigma_az in gyro_obs:
            az_calc = self._azimuth(
                vals[f"x_{f_id}"], vals[f"y_{f_id}"], vals[f"x_{t_id}"], vals[f"y_{t_id}"]
            )
            res.append(self._wrap_angle(az_calc - az_obs) / sigma_az)

        return np.asarray(res, dtype=float)

    def _analytical_covariance(
        self,
        result: lmfit.minimizer.MinimizerResult,
        gyro_obs: List[Tuple[str, str, float, float]],
        is_free_network: bool,
    ) -> Tuple[np.ndarray, Dict[str, int], float, int]:
        """Build exact analytical standardized Jacobian J = P^(1/2) A and Sigma_xx = s0^2 * (J^T J)^+."""
        vals = result.params.valuesdict()
        free_keys = [k for k, p in result.params.items() if p.vary]
        col_idx = {k: i for i, k in enumerate(free_keys)}

        n_dist = len(self.obs_df)
        n_obs = n_dist + len(gyro_obs)
        J = np.zeros((n_obs, len(free_keys)), dtype=float)

        # Distance observation partials
        inv_sd = 1.0 / self.cfg.std_dist
        for r_idx, (f_id, t_id) in enumerate(zip(self.obs_df["from_id"], self.obs_df["to_id"])):
            dx = vals[f"x_{t_id}"] - vals[f"x_{f_id}"]
            dy = vals[f"y_{t_id}"] - vals[f"y_{f_id}"]
            d = max(math.hypot(dx, dy), 1e-12)
            ux, uy = (dx / d) * inv_sd, (dy / d) * inv_sd

            if f"x_{t_id}" in col_idx:
                J[r_idx, col_idx[f"x_{t_id}"]] = ux
                J[r_idx, col_idx[f"y_{t_id}"]] = uy
            if f"x_{f_id}" in col_idx:
                J[r_idx, col_idx[f"x_{f_id}"]] = -ux
                J[r_idx, col_idx[f"y_{f_id}"]] = -uy

        # Gyro azimuth partials: alpha = atan2(dx, dy)
        for g_idx, (f_id, t_id, _, sigma_az) in enumerate(gyro_obs):
            r_idx = n_dist + g_idx
            dx = vals[f"x_{t_id}"] - vals[f"x_{f_id}"]
            dy = vals[f"y_{t_id}"] - vals[f"y_{f_id}"]
            d2 = max(dx * dx + dy * dy, 1e-12)
            ax, ay = (dy / d2) / sigma_az, (-dx / d2) / sigma_az

            if f"x_{t_id}" in col_idx:
                J[r_idx, col_idx[f"x_{t_id}"]] = ax
                J[r_idx, col_idx[f"y_{t_id}"]] = ay
            if f"x_{f_id}" in col_idx:
                J[r_idx, col_idx[f"x_{f_id}"]] = -ax
                J[r_idx, col_idx[f"y_{f_id}"]] = -ay

        N = J.T @ J
        rank = int(np.linalg.matrix_rank(N))
        dof = max(1, n_obs - rank)
        s0 = math.sqrt(float(np.sum(result.residual ** 2)) / dof)

        Qxx = np.linalg.pinv(N, rcond=1e-10 if is_free_network else 1e-12)
        return (s0 ** 2) * Qxx, col_idx, s0, dof

    @staticmethod
    def _error_ellipse(cov2x2: np.ndarray) -> Tuple[float, float, float]:
        """Return 1-sigma error ellipse (a_m, b_m, theta_deg CCW from +X)."""
        eigvals, eigvecs = np.linalg.eigh(cov2x2)
        idx = np.argsort(eigvals)[::-1]
        a = math.sqrt(max(0.0, float(eigvals[idx[0]])))
        b = math.sqrt(max(0.0, float(eigvals[idx[1]])))
        v1 = eigvecs[:, idx[0]]
        theta_deg = math.degrees(math.atan2(float(v1[1]), float(v1[0]))) % 180.0
        return a, b, theta_deg

    def run_solution(
        self,
        sol_name: str,
        fixed_ids: List[str],
        gyro_pairs: Optional[List[str]] = None,
    ) -> Tuple[gpd.GeoDataFrame, Dict[str, float]]:
        """Run one adjustment scenario, save CSV (and optional GPKG), and return stats."""
        print(f"\n[RUN] {sol_name} | fixed={fixed_ids if fixed_ids else 'NONE (Free Network)'}")
        gyro_obs = self._simulate_gyro_obs(gyro_pairs) if gyro_pairs else []
        params = self._build_params(fixed_ids)

        result = lmfit.minimize(self._residuals, params, args=(gyro_obs,), method="leastsq")
        Sigma_xx, col_idx, s0, dof = self._analytical_covariance(result, gyro_obs, len(fixed_ids) == 0)

        vals = result.params.valuesdict()
        fixed_set = set(fixed_ids)
        rows, geoms = [], []

        for _, r in self.anchors_gdf.iterrows():
            aid = r["anchor_id"]
            x_adj, y_adj, z_val = float(vals[f"x_{aid}"]), float(vals[f"y_{aid}"]), float(r["z_m"])
            dx, dy = x_adj - float(r["x_m"]), y_adj - float(r["y_m"])

            if aid in fixed_set:
                sx = sy = a = b = theta = 0.0
            else:
                ix, iy = col_idx[f"x_{aid}"], col_idx[f"y_{aid}"]
                cov2 = Sigma_xx[np.ix_([ix, iy], [ix, iy])]
                sx = math.sqrt(max(0.0, float(cov2[0, 0])))
                sy = math.sqrt(max(0.0, float(cov2[1, 1])))
                a, b, theta = self._error_ellipse(cov2)

            rows.append({
                "anchor_id": aid,
                "segment": r["segment"],
                "side": r["side"],
                "status": "FIXED" if aid in fixed_set else "FREE",
                "x_adj_m": x_adj,
                "y_adj_m": y_adj,
                "z_m": z_val,
                "dx_m": dx,
                "dy_m": dy,
                "sx_m": sx,
                "sy_m": sy,
                "a_m": a,
                "b_m": b,
                "theta_deg": theta,
            })
            geoms.append(Point(x_adj, y_adj, z_val))

        sol_gdf = gpd.GeoDataFrame(rows, geometry=geoms)
        self.cfg.outdir.mkdir(parents=True, exist_ok=True)
        out_csv = self.cfg.outdir / f"{sol_name}.csv"
        sol_gdf.drop(columns="geometry").to_csv(out_csv, index=False, float_format="%.4f")

        if self.cfg.save_gpkg:
            sol_gdf.to_file(self.cfg.outdir / f"{sol_name}.gpkg", driver="GPKG")

        rmse_xy = float(np.sqrt(np.mean(sol_gdf["dx_m"] ** 2 + sol_gdf["dy_m"] ** 2)))
        max_a = float(sol_gdf["a_m"].max())
        mean_a = float(sol_gdf.loc[sol_gdf["status"] == "FREE", "a_m"].mean())

        print(f"  [OK] s0={s0:.4f} | dof={dof} | RMSE_xy={rmse_xy:.4f} m | max_a={max_a:.4f} m -> {out_csv}")
        return sol_gdf, {
            "solution": sol_name,
            "n_obs": len(self.obs_df) + len(gyro_obs),
            "dof": dof,
            "s0": s0,
            "rmse_xy_m": rmse_xy,
            "mean_a_m": mean_a,
            "max_a_m": max_a,
        }


def parse_args() -> AdjustConfig:
    p = argparse.ArgumentParser(description="2D L2-norm UWB corridor network adjustment (4 solutions).")
    p.add_argument("--indir", type=Path, default=Path("./RESULT"), help="Input directory (default: ./RESULT)")
    p.add_argument("--outdir", type=Path, default=Path("./RESULT"), help="Output directory (default: ./RESULT)")
    p.add_argument("--std-dist", type=float, default=0.20, help="Distance std dev in m (default: 0.20)")
    p.add_argument("--std-gyro-arcsec", type=float, default=60.0, help="Gyro azimuth std dev in arcsec (default: 60.0)")
    p.add_argument(
        "--gyro-pairs",
        nargs="+",
        default=list(DEFAULT_GYRO_PAIRS),
        help="Gyro azimuth anchor pairs as FROM:TO (default: A05L:A06L A10L:A11L A14L:A15L)",
    )
    p.add_argument("--seed", type=int, default=42, help="Random seed for gyro noise (default: 42)")
    p.add_argument("--save-gpkg", action="store_true", help="Also export each solution as a GeoPackage (.gpkg)")
    return AdjustConfig(**vars(p.parse_args()))


def main() -> None:
    cfg = parse_args()
    adj = UWBNetworkAdjuster(cfg)
    adj.load_data()

    scenarios = [
        ("sol1_free_network", [], None),
        ("sol2_fix_A01", ["A01L", "A01R"], None),
        ("sol3_fix_A01_A15", ["A01L", "A01R", "A15L", "A15R"], None),
        ("sol4_fix_A01_gyro", ["A01L", "A01R"], cfg.gyro_pairs),
    ]

    summaries = [adj.run_solution(name, fixed, gyro)[1] for name, fixed, gyro in scenarios]

    summary_df = pd.DataFrame(summaries)
    summary_csv = cfg.outdir / "summary_4_solutions.csv"
    summary_df.to_csv(summary_csv, index=False, float_format="%.4f")

    print("\n=== Summary of 4 Solutions ===")
    print(summary_df.to_string(index=False))
    print(f"\n[INFO] Saved summary -> {summary_csv}")


if __name__ == "__main__":
    main()
