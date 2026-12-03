#!/usr/bin/env python3
"""DWM3001C UWB U-Shaped Corridor Simulator (OOP + pandas)."""

import argparse
import itertools
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd


@dataclass
class UCorridorConfig:
    leg1: float = 110.0
    turn_len: float = 20.0
    leg2: float = 110.0
    width: float = 2.0
    height: float = 2.4
    spacing: float = 20.0
    max_dist: float = 40.0
    std_dist: float = 0.20
    allow_nlos: bool = False
    outdir: Path = Path("./RESULT")
    seed: int = 42

    @property
    def total_length(self) -> float:
        return self.leg1 + self.turn_len + self.leg2


class UWBCorridorSimulator:
    """Generates U-corridor anchor coordinates and inter-anchor UWB observations."""

    def __init__(self, cfg: UCorridorConfig) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)
        self.anchors_df = pd.DataFrame()
        self.obs_df = pd.DataFrame()

    def _pair_coords(self, ch: float) -> Tuple[str, Tuple[float, float], Tuple[float, float]]:
        """Return (segment, (lx, ly), (rx, ry)) with mitered walls at both 90° corners."""
        c1, c2, hw = self.cfg.leg1, self.cfg.leg1 + self.cfg.turn_len, self.cfg.width / 2.0
        if abs(ch - c1) <= 1e-6:
            return "CORNER1", (c1 - hw, hw), (c1 + hw, -hw)
        if abs(ch - c2) <= 1e-6:
            return "CORNER2", (c1 - hw, self.cfg.turn_len - hw), (c1 + hw, self.cfg.turn_len + hw)
        if ch < c1:
            return "LEG1", (ch, hw), (ch, -hw)
        if ch < c2:
            s = ch - c1
            return "LEG2", (c1 - hw, s), (c1 + hw, s)
        x = c1 - (ch - c2)
        return "LEG3", (x, self.cfg.turn_len - hw), (x, self.cfg.turn_len + hw)

    def _has_los(self, x1: float, y1: float, x2: float, y2: float) -> bool:
        """Liang-Barsky 2D LOS check against the interior pillar between Leg 1 and Leg 3."""
        hw, eps = self.cfg.width / 2.0, 1e-6
        ox_max, oy_min, oy_max = self.cfg.leg1 - hw - eps, hw + eps, self.cfg.turn_len - hw - eps
        if oy_min >= oy_max:
            return True

        dx, dy = x2 - x1, y2 - y1
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, x1 + 1e9), (dx, ox_max - x1), (-dy, y1 - oy_min), (dy, oy_max - y1)):
            if abs(p) < 1e-12:
                if q < 0.0:
                    return True
            else:
                t = q / p
                if p < 0.0:
                    t0 = max(t0, t)
                else:
                    t1 = min(t1, t)
                if t0 > t1:
                    return True
        return False

    def generate_anchors(self) -> pd.DataFrame:
        c1, c2, total = self.cfg.leg1, self.cfg.leg1 + self.cfg.turn_len, self.cfg.total_length
        regular = np.arange(0.0, total + 1e-9, self.cfg.spacing)
        chainages = np.unique(np.round(np.concatenate([regular, [c1, c2, total]]), 6))

        rows = []
        for idx, ch in enumerate(chainages, start=1):
            seg, (lx, ly), (rx, ry) = self._pair_coords(float(ch))
            rows.append((f"A{idx:02d}L", ch, seg, "L", lx, ly, self.cfg.height))
            rows.append((f"A{idx:02d}R", ch, seg, "R", rx, ry, self.cfg.height))

        self.anchors_df = pd.DataFrame(
            rows, columns=["anchor_id", "chainage_m", "segment", "side", "x_m", "y_m", "z_m"]
        )
        return self.anchors_df

    def generate_observations(self) -> pd.DataFrame:
        if self.anchors_df.empty:
            self.generate_anchors()

        pts = self.anchors_df[["anchor_id", "x_m", "y_m", "z_m"]].to_numpy()
        rows = []
        for a, b in itertools.combinations(pts, 2):
            dist = float(np.linalg.norm(a[1:] - b[1:]))
            if dist > self.cfg.max_dist + 1e-9:
                continue
            if not self.cfg.allow_nlos and not self._has_los(a[1], a[2], b[1], b[2]):
                continue
            obs_d = max(0.0, dist + float(self.rng.normal(0.0, self.cfg.std_dist)))
            rows.append((a[0], b[0], obs_d))

        self.obs_df = pd.DataFrame(rows, columns=["from_id", "to_id", "obs_dist_m"])
        self.obs_df.insert(0, "obs_id", np.arange(1, len(self.obs_df) + 1))
        return self.obs_df

    def export_results(self) -> None:
        self.cfg.outdir.mkdir(parents=True, exist_ok=True)
        anchor_csv = self.cfg.outdir / "anchor_coord.csv"
        obs_csv = self.cfg.outdir / "observation.csv"

        self.anchors_df.to_csv(anchor_csv, index=False, float_format="%.3f")
        self.obs_df.to_csv(obs_csv, index=False, float_format="%.4f")

        mode = "NLOS allowed" if self.cfg.allow_nlos else "LOS-only"
        print(f"[INFO] Anchors      : {len(self.anchors_df)} -> {anchor_csv}")
        print(f"[INFO] Observations : {len(self.obs_df)} ({mode}, max={self.cfg.max_dist}m, std={self.cfg.std_dist}m) -> {obs_csv}")


def parse_args() -> UCorridorConfig:
    p = argparse.ArgumentParser(description="Simulate DWM3001C UWB U-corridor anchors and observations.")
    p.add_argument("--leg1", type=float, default=110.0)
    p.add_argument("--turn-len", type=float, default=20.0)
    p.add_argument("--leg2", type=float, default=110.0)
    p.add_argument("--width", type=float, default=2.0)
    p.add_argument("--height", type=float, default=2.4)
    p.add_argument("--spacing", type=float, default=20.0)
    p.add_argument("--max-dist", type=float, default=40.0)
    p.add_argument("--std-dist", type=float, default=0.20)
    p.add_argument("--allow-nlos", action="store_true")
    p.add_argument("--outdir", type=Path, default=Path("./RESULT"))
    p.add_argument("--seed", type=int, default=42)
    return UCorridorConfig(**vars(p.parse_args()))


def main() -> None:
    sim = UWBCorridorSimulator(parse_args())
    sim.generate_anchors()
    sim.generate_observations()
    sim.export_results()


if __name__ == "__main__":
    main()
