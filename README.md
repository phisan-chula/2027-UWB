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
