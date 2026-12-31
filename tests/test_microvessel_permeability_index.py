"""
Author : Rob J Oliver Jr <roliver2389@gmail.com>
Date   : 2026-12-30
Purpose: Tests for microvessel_permeability_index.py. Images are built in each
         test so the expected counts can be worked out by hand.
"""

import math
from datetime import date
import cv2
import numpy as np
import openpyxl
import pytest
import microvessel_permeability_index as mpi

COLUMNS = ["sample_id", "Group", "out_in_vessel_ratio", "dex_pix", "vessel_pix"]

# 2x2 image, one pixel of each kind:
#   top left     dextran inside a vessel
#   top right    dextran outside a vessel
#   bottom left  vessel only
#   bottom right nothing
GREEN = [[200, 0], [200, 0]]
RED = [[200, 200], [0, 0]]
NO_DEXTRAN = [[0, 0], [0, 0]]


def write_tif(path, green, red):
    green = np.asarray(green, np.uint8)
    img = cv2.merge([np.zeros_like(green), green, np.asarray(red, np.uint8)])
    assert cv2.imwrite(str(path), img)


# --------------------------------------------------
def test_measure():
    assert mpi.measure(np.array(GREEN), np.array(RED), 25, 15) == (50.0, 2, 2)

    # a pixel exactly at the threshold counts as positive; swapping the two
    # thresholds would give (100.0, 3, 0) here
    green = np.array([[14, 15, 16]])
    red = np.array([[25, 25, 24]])
    assert mpi.measure(green, red, 25, 15) == (50.0, 2, 2)


def test_measure_ratio():
    red = np.full((1, 4), 200)
    assert mpi.measure(np.array([[200, 200, 200, 0]]), red, 25, 15) == (25.0, 4, 3)
    assert mpi.measure(np.zeros((1, 4)), red, 25, 15) == (100.0, 4, 0)

    ratio, dex_pix, vessel_pix = mpi.measure(np.array(GREEN), np.zeros((2, 2)), 25, 15)
    assert math.isnan(ratio)
    assert (dex_pix, vessel_pix) == (0, 2)


def test_list_tifs(tmp_path):
    for name in ["b.tif", "a.TIF", "c.tiff", "d.png", "notes.txt"]:
        (tmp_path / name).touch()
    (tmp_path / "subfolder.tif").mkdir()

    assert mpi.list_tifs(tmp_path) == ["a.TIF", "b.tif", "c.tiff"]


# --------------------------------------------------
def test_load_channels(tmp_path):
    write_tif(tmp_path / "x.tif", GREEN, RED)
    vessel, dextran = mpi.load_channels(str(tmp_path / "x.tif"))
    assert vessel.tolist() == GREEN
    assert dextran.tolist() == RED


def test_load_channels_unreadable(tmp_path):
    bad = tmp_path / "bad.tif"
    bad.write_text("not an image")
    with pytest.raises(SystemExit, match="could not read .*bad.tif"):
        mpi.load_channels(str(bad))


def test_analyze(tmp_path):
    write_tif(tmp_path / "SAC b.tif", GREEN, RED)
    write_tif(tmp_path / "PAE a.tiff", [[0, 0]], [[200, 200]])

    df = mpi.analyze(tmp_path, 25, 15)
    assert list(df.columns) == COLUMNS
    assert df.values.tolist() == [
        ["PAE a.tiff", "PAE", 100.0, 2, 0],
        ["SAC b.tif", "SAC", 50.0, 2, 2],
    ]


def test_analyze_groups(tmp_path):
    names = [
        "PAE 4-5-3 E16 3kda 40x.tif",
        "P0 4-17 pae 10kda 40x.tif",
        "SAC 4-16-1 E16 3kda 40x.tif",
        "4-11-2 E18 10kda 60x a_z0.tif",
    ]
    for name in names:
        write_tif(tmp_path / name, GREEN, RED)

    df = mpi.analyze(tmp_path, 25, 15).set_index("sample_id")
    assert df.loc[names, "Group"].tolist() == ["PAE", "PAE", "SAC", "SAC"]


def test_analyze_no_dextran(tmp_path, capsys):
    write_tif(tmp_path / "dark.tif", GREEN, NO_DEXTRAN)
    df = mpi.analyze(tmp_path, 25, 15)

    assert math.isnan(df.loc[0, "out_in_vessel_ratio"])
    assert df.loc[0, "dex_pix"] == 0
    assert df.loc[0, "vessel_pix"] == 2
    assert "dark.tif has no dextran pixels" in capsys.readouterr().err


# --------------------------------------------------
def test_main(tmp_path, monkeypatch, capsys):
    images = tmp_path / "images"
    images.mkdir()
    write_tif(images / "PAE a.tif", GREEN, RED)
    write_tif(images / "dark.tif", GREEN, NO_DEXTRAN)
    monkeypatch.chdir(tmp_path)

    mpi.main(["-p", str(images), "-d", "25", "-v", "15"])

    run_id = date.today().strftime("%d%b%Y")
    output_name = run_id + "_d25_v15_DextranRatio.xlsx"
    assert capsys.readouterr().out == (
        "Analysis complete\n" + output_name + " saved to: " + str(images) + "\n"
    )

    # saved with the images, not in the working directory
    assert not list(tmp_path.glob("*.xlsx"))
    sheet = openpyxl.load_workbook(images / output_name)[run_id]
    assert list(sheet.iter_rows(values_only=True)) == [
        (None, *COLUMNS),
        (0, "PAE a.tif", "PAE", 50.0, 2, 2),
        (1, "dark.tif", "SAC", None, 0, 2),
    ]


def test_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    args = mpi.get_args([])
    assert args.path == str(tmp_path)
    assert args.dthresh == 25
    assert args.vthresh == 15


@pytest.mark.parametrize("bad", ["-1", "256", "4.5", "x"])
def test_bad_threshold(bad, tmp_path, capsys):
    with pytest.raises(SystemExit):
        mpi.get_args(["-p", str(tmp_path), "-d", bad])
    assert "not a whole number from 0-255" in capsys.readouterr().err


def test_bad_path(tmp_path, capsys):
    with pytest.raises(SystemExit):
        mpi.get_args(["-p", str(tmp_path / "missing")])
    assert "is not a valid path" in capsys.readouterr().err
