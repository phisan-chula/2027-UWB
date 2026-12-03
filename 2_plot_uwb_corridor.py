#!/usr/bin/env python3
"""3D Matplotlib Visualizer for DWM3001C UWB U-Corridor Network (OOP + pandas)."""

import argparse
from pathlib import Path
from typing import Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401


class UWBCorridorPlotter:
    """Loads U-corridor CSVs via pandas and renders a 3D network plot."""

    def __init__(
        self,
        anchor_csv: Path,
        obs_csv: Path,
        leg1: float = 110.0,
        turn_len: float = 20.0,
        leg2: float = 110.0,
        width: float = 2.0,
        height: float = 2.4,
    ) -> None:
        self.anchor_csv = anchor_csv
        self.obs_csv = obs_csv
        self.leg1, self.turn_len, self.leg2 = leg1, turn_len, leg2
        self.width, self.height = width, height
        self.anchors_df = pd.DataFrame()
        self.obs_df = pd.DataFrame()

    def load_data(self) -> None:
        self.anchors_df = pd.read_csv(self.anchor_csv).set_index("anchor_id")
        self.obs_df = pd.read_csv(self.obs_csv)

    def _corridor_poly(self) -> np.ndarray:
        hw, L1, T, x3 = self.width / 2.0, self.leg1, self.turn_len, self.leg1 - self.leg2
        return np.array([
            [0.0, -hw], [L1 + hw, -hw], [L1 + hw, T + hw], [x3, T + hw],
            [x3, T - hw], [L1 - hw, T - hw], [L1 - hw, hw], [0.0, hw], [0.0, -hw],
        ])

    def _draw_corridor(self, ax: Axes3D, poly: np.ndarray) -> None:
        H = self.height
        ax.plot(poly[:, 0], poly[:, 1], np.zeros(len(poly)), color="gray", ls="--", lw=0.8, alpha=0.5)
        ax.plot(poly[:, 0], poly[:, 1], np.full(len(poly), H), color="gray", ls="-", lw=0.8, alpha=0.55)
        for x, y in poly[:-1]:
            ax.plot([x, x], [y, y], [0.0, H], color="gray", ls=":", lw=0.7, alpha=0.45)

    def _draw_links(self, ax: Axes3D) -> None:
        a_from = self.anchors_df.loc[self.obs_df["from_id"], ["x_m", "y_m", "z_m"]].to_numpy()
        a_to = self.anchors_df.loc[self.obs_df["to_id"], ["x_m", "y_m", "z_m"]].to_numpy()
        for i, (p1, p2) in enumerate(zip(a_from, a_to)):
            ax.plot(
                [p1[0], p2[0]], [p1[1], p2[1]], [p1[2], p2[2]],
                color="#2ca02c", lw=0.9, alpha=0.55,
                label="Observation Link" if i == 0 else None,
            )

    def _draw_anchors(self, ax: Axes3D) -> None:
        for side, color, label in (("L", "#d62728", "Anchor Left (L)"), ("R", "#1f77b4", "Anchor Right (R)")):
            sub = self.anchors_df[self.anchors_df["side"] == side]
            if not sub.empty:
                ax.scatter(sub["x_m"], sub["y_m"], sub["z_m"], c=color, marker="^", s=55, depthshade=False, label=label)
        for aid, r in self.anchors_df.iterrows():
            ax.text(r["x_m"], r["y_m"], r["z_m"] + 0.18, aid, fontsize=7, fontweight="bold", ha="center")

    def plot(
        self,
        out_prefix: Path,
        elev: float = 28.0,
        azim: float = -60.0,
        grid_expand: float = 0.50,
        box_aspect: Tuple[float, float, float] = (10.0, 4.0, 1.8),
        equal_aspect: bool = False,
        show: bool = False,
    ) -> None:
        if self.anchors_df.empty:
            self.load_data()

        fig = plt.figure(figsize=(14, 8), dpi=150)
        ax = fig.add_subplot(111, projection="3d")
        poly = self._corridor_poly()

        self._draw_corridor(ax, poly)
        self._draw_links(ax)
        self._draw_anchors(ax)

        # Configure 3D grid and expand limits by grid_expand (default +50%)
        ax.grid(True)
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis._axinfo["grid"].update(color=(0.72, 0.72, 0.72, 0.75), linestyle=":", linewidth=0.7)

        x_min, x_max = poly[:, 0].min(), poly[:, 0].max()
        y_min, y_max = poly[:, 1].min(), poly[:, 1].max()
        px, py, pz = (x_max - x_min) * grid_expand / 2, (y_max - y_min) * grid_expand / 2, self.height * grid_expand / 2
        ax.set_xlim(x_min - px, x_max + px)
        ax.set_ylim(y_min - py, y_max + py)
        ax.set_zlim(-pz, self.height + pz)

        if equal_aspect:
            ax.set_box_aspect((
                abs(np.diff(ax.get_xlim())[0]),
                abs(np.diff(ax.get_ylim())[0]),
                abs(np.diff(ax.get_zlim())[0]),
            ))
        else:
            ax.set_box_aspect(box_aspect)

        ax.set(xlabel="X (m)", ylabel="Y (m)", zlabel="Z (m)")
        tag = " [1:1:1 Equal Aspect]" if equal_aspect else ""
        ax.set_title(f"DWM3001C UWB U-Corridor ({len(self.anchors_df)} Anchors, {len(self.obs_df)} Links){tag}", pad=14)
        ax.view_init(elev=elev, azim=azim)
        ax.legend(loc="upper right")
        plt.tight_layout()

        out_prefix.parent.mkdir(parents=True, exist_ok=True)
        for ext in (".png", ".svg"):
            p = out_prefix.with_suffix(ext)
            fig.savefig(p, dpi=300, bbox_inches="tight")
            print(f"[INFO] Saved plot : {p}")

        if show:
            plt.show()
        plt.close(fig)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Plot 3D UWB U-corridor network.")
    p.add_argument("--indir", type=Path, default=Path("./RESULT"))
    p.add_argument("--leg1", type=float, default=110.0)
    p.add_argument("--turn-len", type=float, default=20.0)
    p.add_argument("--leg2", type=float, default=110.0)
    p.add_argument("--width", type=float, default=2.0)
    p.add_argument("--height", type=float, default=2.4)
    p.add_argument("--grid-expand", type=float, default=0.50)
    p.add_argument("--elev", type=float, default=28.0)
    p.add_argument("--azim", type=float, default=-60.0)
    p.add_argument("--equal-aspect", action="store_true")
    p.add_argument("--show", action="store_true")
    return p.parse_args()


def main() -> None:
    a = parse_args()
    plotter = UWBCorridorPlotter(
        a.indir / "anchor_coord.csv", a.indir / "observation.csv",
        a.leg1, a.turn_len, a.leg2, a.width, a.height,
    )
    plotter.plot(a.indir / "uwb_u_corridor_3d", a.elev, a.azim, a.grid_expand, equal_aspect=a.equal_aspect, show=a.show)


if __name__ == "__main__":
    main()
