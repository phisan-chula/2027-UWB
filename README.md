# Self-Calibrating UWB Anchor Networks for Navigation in Long Corridors and Open-Traverse Configurations

**Author:** Associate Professor Dr.-Ing. Phisan Santitamnont  
Chulalongkorn University, Bangkok, Thailand

Simulation and 2D geodetic network adjustment of Ultra-Wideband (UWB) anchors installed along a U-shaped underground corridor using inter-anchor distance observations.

## Introduction

Reliable positioning in GNSS-denied underground corridors requires an accurately calibrated Ultra-Wideband (UWB) anchor network. This research investigates geodetic self-calibration using inter-anchor ranging and gyro azimuth observations, with particular emphasis on weak network geometry and uncertainty propagation in long corridors and open traverses.

<p align="center">
  <a href="Surveying%20Gyro%20Instrument%20Comparison.png"><img src="Surveying%20Gyro%20Instrument%20Comparison.png" width="45%" alt="Surveying gyro instrument comparison"></a>
  <a href="RESULT/uwb_u_corridor_3d.png"><img src="RESULT/uwb_u_corridor_3d.png" width="45%" alt="3D visualization of the UWB underground corridor"></a>
</p>

<p align="center"><em>Gyro surveying instruments (left) and UWB corridor network (right). Click either image to view it at full size.</em></p>


The network is adjusted using weighted nonlinear least squares, assuming a UWB ranging standard deviation of 0.20 m and a gyro azimuth standard deviation of 60″.

## Network Adjustment Results

![UWB Anchor Network – Four Solutions](RESULT/anchor_net_4_solutions.svg)

## Comparison of Four Solutions

| Solution | Network constraints | Max. 1σ semi-major axis |
|---|---|---:|
| 1. Free Network | No fixed anchors | 13.978 m |
| 2. Fixed A01 | Fixed A01L and A01R | 27.555 m |
| 3. Fixed A01 and A15 | Fixed anchors at both ends | 5.364 m |
| 4. Fixed A01 + Gyro | Fixed A01L/R with three gyro azimuth observations | 5.884 m |

- **Top-left:** Free network adjustment with weak transverse geometry.
- **Top-right:** Single-end control, showing substantial uncertainty propagation along the U-shaped corridor.
- **Bottom-left:** Both-end control, significantly improving network precision.
- **Bottom-right:** Gyro-assisted adjustment, improving network geometry without requiring fixed coordinates at the far end.

Green lines represent observed UWB distances, blue dots represent free anchors, red triangles represent fixed anchors, and orange ellipses represent 1σ positional uncertainty at true scale (×1).

## Conclusion

UWB inter-anchor ranging alone provides weak transverse positioning precision in elongated underground corridors. Additional surveyed control points or independent gyro azimuth observations significantly improve network precision.

Gyro-assisted adjustment is particularly promising for underground network extensions where end-point control is unavailable.

The error ellipses represent estimated precision, not independently validated positioning accuracy.

### Upcoming Research: Joint Adjustment of UWB Anchor Networks and Mobile Tag Trajectories

The next phase will integrate anchor-to-anchor ranging with additional tag-to-anchor ranging observations collected along a stop-and-go mobile UWB tag trajectory. The permanent anchor coordinates and temporary tag positions will be estimated simultaneously through weighted least-squares network adjustment.

The objective is to investigate whether mobile tag observations improve network redundancy, geometric strength and anchor coordinate precision, particularly in the transverse direction of elongated underground corridors. The potential benefits of different trajectories and supplementary gyro or odometry constraints will be evaluated against the existing anchor-only solutions.

![Self-calibration and joint adjustment of UWB anchor networks using stop-and-go mobile tags](Self-calibrating%20of%20UWB%20ranging%20network%20and%20Joint%20anchor%20from%20stop%26go%20UWB%20tags.png)

### Proposed Extension: Dual-UWB Tags with a Levelled Fixed Baseline

A rigid **1.000 m dual-UWB measurement bar**, equipped with two UWB tags and a central spirit level, is proposed for stop-and-go data acquisition and joint adjustment of the underground anchor network. At each stop, the operator levels the bar and collects repeated ranges from both tags to the surrounding anchors. The bar is then moved to the next observation station, with different horizontal orientations where practical.

<p align="center">
  <a href="Level_fixed_baseline_UWB.png"><img src="Level_fixed_baseline_UWB.png" width="95%" alt="Stop-and-go dual-UWB fixed-baseline ranging scheme"></a>
</p>
<p align="center"><em>Figure: Dual-tag stop-and-go ranging scheme. Red lines highlight tag-to-anchor observations at the current stop, green lines represent inter-anchor ranges, and the purple trajectory connects successive observation stations.</em></p>

<p align="center">
  <a href="Precision%20UWB%20Bar%20with%20Center%20Level.png"><img src="Precision%20UWB%20Bar%20with%20Center%20Level.png" width="85%" alt="Rigid 1.000 m dual-UWB tag measurement bar with central spirit level"></a>
</p>
<p align="center"><em>Figure: Proposed 1.000 m rigid dual-UWB measurement bar with a central spirit level.</em></p>

#### Geometric constraints and joint network adjustment

Let $`\mathbf{a}_i`$ denote anchor $`i`$, and $`\mathbf{t}_{k,j}`$ denote tag $`j`$ at stop $`k`$, where $`j=1,2`$. The following geometric models supplement the inter-anchor observations:

| Observation | Geometric Model |
|---|---|
| Tag-to-anchor range | $`r_{ki,j}=\lVert\mathbf{a}_i-\mathbf{t}_{k,j}\rVert_2+\varepsilon_{ki,j}`$ |
| Fixed baseline length | $`\lVert\mathbf{t}_{k,2}-\mathbf{t}_{k,1}\rVert_2=L_0\approx1.000\,\mathrm{m}`$ |
| Levelled baseline (3D extension) | $`z_{k,2}-z_{k,1}\approx0\,\mathrm{m}`$ |

Here, $`\lVert\cdot\rVert_2`$ denotes the Euclidean norm, $`\varepsilon_{ki,j}`$ the ranging error, and $`L_0`$ the independently calibrated baseline length.

The baseline and levelling conditions should be introduced as weighted pseudo-observations using uncertainties derived from physical calibration, rather than assuming a perfectly rigid and horizontal bar. The calibrated baseline must refer to the effective antenna reference points, not merely the separation between tag housings. In 2D adjustment, the baseline provides a horizontal distance constraint; in 3D, the spirit level supplies an additional relative-height constraint.

The dual-tag concept is intended to improve observation redundancy, strengthen local network geometry, support range-bias detection and provide an independent geometric consistency check. For field verification, the reconstructed baseline length may be compared with its calibrated value using a solution in which that constraint is withheld. Anchor-only, single-tag and constrained dual-tag solutions will be compared using residuals, coordinate covariance, error ellipses and independently surveyed checkpoints.

The baseline does not independently establish absolute azimuth or the coordinate datum. Surveyed control and/or gyro azimuth observations remain necessary where absolute orientation and long-distance accuracy are required. The proposed improvement must be quantified through simulation and field testing; no accuracy improvement is claimed at this stage.

