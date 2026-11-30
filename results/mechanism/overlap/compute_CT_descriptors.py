#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Charge-transfer descriptors from EXISTING NTO cube files (no QC job is re-run).

Reads the S1 natural-transition-orbital hole/electron cubes already produced by the v3
audit (ORCA 6.0.1 `DoNTO`, PBE0/def2-TZVP//TD-PBE0/def2-SVP S1 geometry) and evaluates
Multiwfn-style hole-electron descriptors on the cube grid:

    rho_hole(r) = |phi_hole(r)|^2 ,  rho_elec(r) = |phi_elec(r)|^2   (grid-normalised)

    S_he  = INT sqrt( rho_hole(r) * rho_elec(r) ) dr        (Multiwfn "Sr" overlap index)
    D_CT  = | <r>_elec - <r>_hole |                          (Multiwfn "D" index, Angstrom)
    sigma_h, sigma_e = RMS spatial extent of each density    (Angstrom)
    H_CT  = 0.5 * (sigma_h + sigma_e)                        (Multiwfn "H" index, Angstrom)
    t_CT  = D_CT - H_CT                                      (Multiwfn "t" index; t>0 means
                                                              hole/electron are separated
                                                              beyond their own spread)

METHOD CAVEATS (must accompany any reported value):
  1. Single-NTO-pair approximation. Multiwfn builds rho_hole/rho_elec by summing over ALL
     configuration pairs; here only the DOMINANT NTO pair is used. This is quantitative
     only insofar as that pair dominates: the pair singular value n is carried into the
     output as `nto_singular_value` (0.85-0.9996 for the S1 states in this set), and
     `nto_completeness_pct` = 100*n states explicitly how much of the excitation the
     descriptor covers. Values are intended for RELATIVE ranking across this set.
  2. Grid resolution is the ORCA default 40x40x40 used for the plotting cubes, coarser
     than a dedicated Multiwfn descriptor grid. `norm_hole`/`norm_elec` report the raw
     grid integral of each density before normalisation; deviation from 1.0 quantifies
     grid truncation/coarseness for that molecule.
  3. Descriptors are evaluated at the S1 optimised geometry only.

Nothing here modifies or re-derives any energy, SOC, lambda, or rate: it is post-analysis
of existing cube files. Parse failures are reported, never guessed.

Usage:
    python3 analysis/compute_CT_descriptors.py            # all molecules in nto_summary.csv
    python3 analysis/compute_CT_descriptors.py Hz_NH23    # one molecule
Output:
    results/revised_marcus_report/tables/ct_descriptors.csv
"""
import csv
import os
import sys

import numpy as np

BOHR_TO_ANG = 0.529177210903
HERE = "/home/nudt_cleng/ybsi/excited_state_dynamics"
V3 = f"{HERE}/excited_state_dynamics_v3_state_analysis"
OUTDIR = f"{HERE}/results/revised_marcus_report/tables"


def read_cube(path):
    """-> (origin[3], step[3,3], grid[nx,ny,nz]) in Angstrom. Handles the negative-NAtoms
    cube variant (ORCA writes an extra 'NVal MO...' line after the atom block)."""
    with open(path) as f:
        lines = f.readlines()
    head = lines[2].split()
    natoms_field = int(head[0])
    has_mo_line = natoms_field < 0
    natoms = abs(natoms_field)
    origin = np.array(list(map(float, head[1:4]))) * BOHR_TO_ANG
    n, vec = [], []
    for i in range(3):
        p = lines[3 + i].split()
        n.append(int(p[0]))
        vec.append(np.array(list(map(float, p[1:4]))) * BOHR_TO_ANG)
    n = np.array(n)
    vec = np.array(vec)
    start = 6 + natoms + (1 if has_mo_line else 0)
    data = np.fromstring(" ".join(lines[start:]), sep=" ")
    if data.size != n.prod():
        raise ValueError(f"{path}: expected {n.prod()} grid points, found {data.size}")
    return origin, vec, data.reshape(n)


def grid_coords(origin, vec, shape):
    """Cartesian coordinate of every grid point -> (N,3)."""
    idx = np.indices(shape).reshape(3, -1).T          # (N,3) integer indices
    return origin + idx @ vec


def descriptors(hole_cube, elec_cube):
    o1, v1, g1 = read_cube(hole_cube)
    o2, v2, g2 = read_cube(elec_cube)
    if g1.shape != g2.shape or not np.allclose(o1, o2, atol=1e-6) or not np.allclose(v1, v2, atol=1e-6):
        raise ValueError("hole/electron cubes are not on the same grid")

    dV = abs(np.linalg.det(v1))                        # Angstrom^3 per voxel
    rho_h = g1.ravel() ** 2
    rho_e = g2.ravel() ** 2
    norm_h = rho_h.sum() * dV
    norm_e = rho_e.sum() * dV
    if norm_h <= 0 or norm_e <= 0:
        raise ValueError("zero-norm density on grid")
    rho_h = rho_h / norm_h                             # normalised densities (1/Angstrom^3)
    rho_e = rho_e / norm_e

    xyz = grid_coords(o1, v1, g1.shape)
    cen_h = (rho_h[:, None] * xyz).sum(axis=0) * dV
    cen_e = (rho_e[:, None] * xyz).sum(axis=0) * dV
    d_ct = float(np.linalg.norm(cen_e - cen_h))

    var_h = (rho_h * ((xyz - cen_h) ** 2).sum(axis=1)).sum() * dV
    var_e = (rho_e * ((xyz - cen_e) ** 2).sum(axis=1)).sum() * dV
    sigma_h, sigma_e = float(np.sqrt(var_h)), float(np.sqrt(var_e))

    s_he = float(np.sqrt(rho_h * rho_e).sum() * dV)    # Multiwfn Sr index
    h_ct = 0.5 * (sigma_h + sigma_e)
    return dict(S_he=s_he, D_CT=d_ct, sigma_hole=sigma_h, sigma_elec=sigma_e,
                H_CT=h_ct, t_CT=d_ct - h_ct,
                norm_hole=float(norm_h), norm_elec=float(norm_e),
                grid=f"{g1.shape[0]}x{g1.shape[1]}x{g1.shape[2]}")


def main(only=None):
    os.makedirs(OUTDIR, exist_ok=True)
    nto = [r for r in csv.DictReader(open(f"{V3}/nto_summary.csv"))
           if r["status"] == "OK" and r["state"] == "S1"
           and r["geometry"] == "S1geom" and r["nto_pair"] == "1"]
    rows = []
    for r in nto:
        mol = r["molecule"]
        if only and mol != only:
            continue
        h, e = r["nto_orbitals"].split(" ")[0].split("/")
        d = f"{V3}/{mol}/soc_nto_S1geom"
        hc, ec = f"{d}/soc_nto.s1.{h}.cube", f"{d}/soc_nto.s1.{e}.cube"
        if not (os.path.exists(hc) and os.path.exists(ec)):
            rows.append([mol, "", "", "", "", "", "", "", "", "",
                         "FAIL: NTO cube file missing", hc])
            print(f"FAIL {mol}: missing cube", file=sys.stderr)
            continue
        try:
            dsc = descriptors(hc, ec)
        except Exception as exc:                       # never guess a value
            rows.append([mol, "", "", "", "", "", "", "", "", "",
                         f"FAIL: {exc}", hc])
            print(f"FAIL {mol}: {exc}", file=sys.stderr)
            continue
        n = float(r["singular_value_n"])
        rows.append([mol, f"{n:.4f}", f"{100*n:.1f}",
                     f"{dsc['S_he']:.4f}", f"{dsc['D_CT']:.3f}",
                     f"{dsc['sigma_hole']:.3f}", f"{dsc['sigma_elec']:.3f}",
                     f"{dsc['H_CT']:.3f}", f"{dsc['t_CT']:.3f}",
                     dsc["grid"],
                     f"OK (norm_hole={dsc['norm_hole']:.3f}, norm_elec={dsc['norm_elec']:.3f})",
                     hc])
        print(f"{mol:24s} n={n:.4f}  S_he={dsc['S_he']:.4f}  D_CT={dsc['D_CT']:.3f} A  "
              f"H={dsc['H_CT']:.3f}  t={dsc['t_CT']:+.3f}")

    out = f"{OUTDIR}/ct_descriptors.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["molecule", "nto_singular_value", "nto_completeness_pct",
                    "S_he", "D_CT_Angstrom", "sigma_hole_Angstrom", "sigma_elec_Angstrom",
                    "H_CT_Angstrom", "t_CT_Angstrom", "grid", "status", "source_cube"])
        w.writerows(rows)
    print("\nwrote", out, f"({len(rows)} rows)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
