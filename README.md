# Microvessel Permeability Index

[![CI](https://github.com/rjoliver33/Microvessel-Permeability-Index/actions/workflows/ci.yml/badge.svg)](https://github.com/rjoliver33/Microvessel-Permeability-Index/actions/workflows/ci.yml)

Microvessel Permeability Index is a Python program for the analysis of .tif microscopy images to determine the level of colocalization between dextran (red channel) and microvessels (green channel). It was designed for the analysis of unpublished data (Perales G, Oliver RJ, Gardiner AS. In Prep). This README will be updated with the published manuscript when available. Please cite this manuscript if you use this program for your own peer reviewed manuscripts.

## Method

For each `.tif` or `.tiff` image in the input folder:

- a pixel is **dextran-positive** if its red value is `>= dthresh`
- a pixel is **vessel-positive** if its green value is `>= vthresh`
- `out_in_vessel_ratio` is the percentage of dextran-positive pixels that are not vessel-positive

Images are read with OpenCV as 8-bit BGR (`cv2.imread` defaults), so thresholds are on a 0-255 scale.

## Installation

```
pip install .
```

Requires Python 3.9+, NumPy, OpenCV, pandas and openpyxl. `requirements.txt` pins the versions used to check 2.0.0.

## Usage

```
python microvessel_permeability_index.py -p /path/to/images -d 45 -v 10
```

After `pip install .` the same program is also available as `microvessel-permeability-index`.

| Argument | Default | Description |
|---|---|---|
| `-p`, `--path` | current directory | Folder of images to analyze; the spreadsheet is saved here |
| `-d`, `--dthresh` | 25 | Minimum red value (0-255) for a dextran-positive pixel |
| `-v`, `--vthresh` | 15 | Minimum green value (0-255) for a vessel-positive pixel |

## Output

`<ddMonYYYY>_d<dthresh>_v<vthresh>_DextranRatio.xlsx` (e.g. `30Dec2026_d45_v10_DextranRatio.xlsx`) is written to the image folder (`--path`), with one row per image, sorted by file name:

| Column | Description |
|---|---|
| `sample_id` | Image file name |
| `Group` | `PAE` if the file name contains "PAE" (any case), otherwise `SAC` |
| `out_in_vessel_ratio` | Percent of dextran-positive pixels outside vessels; blank if the image has no dextran-positive pixels |
| `dex_pix` | Number of dextran-positive pixels |
| `vessel_pix` | Number of vessel-positive pixels |

`dex_pix` and `vessel_pix` are raw pixel counts, so they scale with image resolution; `out_in_vessel_ratio` does not.

## Tests

```
pip install -e ".[dev]"
pytest
```

## Changes in 2.0.0

The calculation is unchanged: for the same image and thresholds, `out_in_vessel_ratio`, `dex_pix` and `vessel_pix` are identical to 1.0.0. Pixel counting is now vectorized with NumPy, and these edge cases changed:

- The spreadsheet is saved in `--path` instead of the current working directory, and its name includes the thresholds.
- `.tiff` and upper-case extensions (`.TIF`) are read.
- An image with no dextran-positive pixels gets a blank ratio and a warning instead of stopping the run.
- Rows are sorted by file name.
- "PAE" is matched in any case.
- Thresholds outside 0-255, a missing `--path` and unreadable images stop the run with a clear error.

## License
[GNU GPLv3](https://choosealicense.com/licenses/gpl-3.0/)
