#!/usr/bin/env python3

"""
Author : Rob J Oliver Jr <roliver2389@gmail.com>
Date   : 2021-07-27
Updated: 2026-12-30
Purpose: Detect overlapping pixel intensities within separate channels, specifically for dextran (red) and stained blood vessels (green).
Formats: Multichannel .tif/.tiff images (any case). Thresholds on a 0-255 intensity scale.
"""

import argparse
import os
import sys
from datetime import date
import cv2
import numpy as np
import pandas as pd


# --------------------------------------------------
def get_args(argv=None):
    """Get command-line arguments"""

    parser = argparse.ArgumentParser(
        description="Detect overlapping pixel intensities within separate channels, specifically for dextran (red) and stained blood vessels (green).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "-p",
        "--path",
        metavar="filepath",
        help="Folder of images to analyze; the spreadsheet is saved here",
        type=dir_path,
        default=os.getcwd(),
    )

    parser.add_argument(
        "-d",
        "--dthresh",
        help="Minimum red intensity (0-255) for a dextran-positive pixel",
        metavar="dthresh",
        type=intensity,
        default=25,
    )

    parser.add_argument(
        "-v",
        "--vthresh",
        help="Minimum green intensity (0-255) for a vessel-positive pixel",
        metavar="vthresh",
        type=intensity,
        default=15,
    )

    return parser.parse_args(argv)


# --------------------------------------------------
def dir_path(path):
    """Get and validate filepath"""
    if os.path.isdir(path):
        return path
    else:
        raise argparse.ArgumentTypeError(f"readable_dir:{path} is not a valid path")


# --------------------------------------------------
def intensity(value):
    """Thresholds must be whole numbers from 0-255"""
    if value.isdigit() and int(value) <= 255:
        return int(value)
    else:
        raise argparse.ArgumentTypeError(f"{value} is not a whole number from 0-255")


# --------------------------------------------------
def list_tifs(filepath):
    """Find .tif/.tiff files in filepath, sorted by name"""
    tif_files = []
    for filename in os.listdir(filepath):
        is_file = os.path.isfile(os.path.join(filepath, filename))
        if is_file and filename.lower().endswith((".tif", ".tiff")):
            tif_files.append(filename)

    return sorted(tif_files)


# --------------------------------------------------
def load_channels(tif_path):
    """Split an image into vessel (green) and dextran (red) channels.

    cv2 reads images as BGR, so blue is the first channel and is not used.
    """
    read_tif = cv2.imread(tif_path)
    if read_tif is None:
        sys.exit("Error: could not read " + tif_path + " as an image")
    blue_channel, vessel_img, dextran_img = cv2.split(read_tif)
    return vessel_img, dextran_img


# --------------------------------------------------
def measure(vessel_img, dextran_img, dextran_thresh, vessel_thresh):
    """Out/in vessel ratio, dextran pixel count and vessel pixel count for one image.

    A pixel is positive when it is at or above the threshold for its channel.
    """
    dextran_pix = dextran_img >= dextran_thresh
    vessel_pix = vessel_img >= vessel_thresh

    pixels_in_vessel = int(np.count_nonzero(dextran_pix & vessel_pix))
    pixels_out_vessel = int(np.count_nonzero(dextran_pix & ~vessel_pix))
    total_dex_pix_count = pixels_in_vessel + pixels_out_vessel
    total_vessel_pix_count = int(np.count_nonzero(vessel_pix))

    # no dextran pixels means the ratio is undefined: NaN, a blank cell in Excel
    if total_dex_pix_count == 0:
        out_in_vessel_ratio = float("nan")
    else:
        out_in_vessel_ratio = (pixels_out_vessel) / (total_dex_pix_count) * 100

    return out_in_vessel_ratio, total_dex_pix_count, total_vessel_pix_count


# --------------------------------------------------
def analyze(filepath, dextran_thresh, vessel_thresh):
    """Results for every image in filepath, one row per image"""

    sample_id = []
    group_id = []
    out_in_vessel_ratio_list = []
    total_dex_pix = []
    total_vessel_pix = []

    for filename in list_tifs(filepath):
        tif_path = os.path.abspath(os.path.join(filepath, filename))
        vessel_img, dextran_img = load_channels(tif_path)
        out_in_vessel_ratio, total_dex_pix_count, total_vessel_pix_count = measure(
            vessel_img, dextran_img, dextran_thresh, vessel_thresh
        )
        if total_dex_pix_count == 0:
            print(
                f"Warning: {filename} has no dextran pixels >= {dextran_thresh}; ratio left blank",
                file=sys.stderr,
            )

        sample_id.append(filename)
        if "PAE" in filename.upper():
            group_id.append("PAE")
        else:
            group_id.append("SAC")
        out_in_vessel_ratio_list.append(out_in_vessel_ratio)
        total_dex_pix.append(total_dex_pix_count)
        total_vessel_pix.append(total_vessel_pix_count)

    data_tuples = list(
        zip(
            sample_id,
            group_id,
            out_in_vessel_ratio_list,
            total_dex_pix,
            total_vessel_pix,
        )
    )
    return pd.DataFrame(
        data_tuples,
        columns=["sample_id", "Group", "out_in_vessel_ratio", "dex_pix", "vessel_pix"],
    )


# --------------------------------------------------
def main(argv=None):
    """Analyze the images in filepath and save the results there"""

    args = get_args(argv)
    filepath = args.path
    dextran_thresh = args.dthresh
    vessel_thresh = args.vthresh

    out_in_vessel_ratio_df = analyze(filepath, dextran_thresh, vessel_thresh)

    today = date.today()
    run_id = today.strftime("%d%b%Y")
    # thresholds go in the filename so every spreadsheet records its own settings
    output_name = (
        str(run_id)
        + "_d"
        + str(dextran_thresh)
        + "_v"
        + str(vessel_thresh)
        + "_DextranRatio.xlsx"
    )
    output_path = os.path.join(filepath, output_name)
    with pd.ExcelWriter(output_path) as writer:
        out_in_vessel_ratio_df.to_excel(writer, sheet_name=str(run_id))

    print("Analysis complete")
    print(output_name + " saved to: " + str(filepath))


# --------------------------------------------------
if __name__ == "__main__":
    main()
