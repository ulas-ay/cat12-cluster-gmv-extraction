# Participant-Level GMV Extraction from a Significant VBM Cluster

This repository contains the Python script used to extract participant-level gray matter volume (GMV) values from a significant cluster identified in a CAT12 voxel-based morphometry (VBM) analysis.

The script was developed to improve transparency and reproducibility of the participant-level GMV extraction procedure used in subsequent statistical analyses.

## Overview

The script `extract_cluster_gmv.py` extracts the mean gray matter value within a binary cluster mask for each participant.

It is intended for use with CAT12 gray matter images that have been:

* modulated,
* spatially normalized, and
* spatially smoothed.

In the present study, 6-mm Gaussian-smoothed CAT12 gray matter images (`s6mwp1*.nii`) were used.

For each participant, the script:

1. Loads the binary NIfTI mask corresponding to the significant VBM cluster.
2. Loads the participant's CAT12 gray matter image.
3. Verifies that the mask and participant image have identical image dimensions.
4. Verifies that the affine transformations of the mask and participant image match, ensuring that both images are in the same spatial coordinate system.
5. Extracts all voxel values falling within the binary mask.
6. Removes non-finite values (`NaN` or `Inf`), if present.
7. Calculates the mean GMV value across all valid voxels within the cluster.
8. Saves the participant-level results to an Excel or CSV file.

The resulting mean cluster GMV value represents the participant-specific average of the modulated gray matter values within the significant VBM cluster.

## Requirements

The script requires Python 3.8 or later and the following Python packages:

```bash
pip install numpy pandas nibabel openpyxl
```

`openpyxl` is required only when saving the output as an Excel (`.xlsx`) file.

## Input Data

### Binary cluster mask

The cluster mask should be provided as a NIfTI file:

```text
.nii
```

or

```text
.nii.gz
```

All voxels with values greater than zero are considered part of the mask.

### CAT12 gray matter images

The script recursively searches the specified image directory for participant-level CAT12 images.

By default, it searches for:

```text
s6mwp1*.nii*
```

For example:

```text
s6mwp1SUB001.nii
s6mwp1SUB002.nii
s6mwp1SUB003.nii
```

The filename pattern can be modified using the `--pattern` argument.

## Usage

Basic usage:

```bash
python extract_cluster_gmv.py \
    --mask /path/to/results_binary_mask.nii \
    --images-root /path/to/cat12_directory \
    --output cluster_gmv_values.xlsx
```

Example directory structure:

```text
cat12_directory/
├── SUB001/
│   └── mri/
│       └── s6mwp1SUB001.nii
├── SUB002/
│   └── mri/
│       └── s6mwp1SUB002.nii
└── SUB003/
    └── mri/
        └── s6mwp1SUB003.nii
```

The script searches all subdirectories under `--images-root`, so the participant images do not need to be stored in a single directory.

## Command-Line Arguments

### `--mask`

Path to the binary NIfTI mask defining the VBM cluster.

Example:

```bash
--mask /path/to/results_binary_mask.nii
```

### `--images-root`

Root directory containing participant CAT12 images.

The directory is searched recursively.

Example:

```bash
--images-root /path/to/cat12_directory
```

### `--output`

Path of the output file.

Both Excel and CSV formats are supported:

```bash
--output cluster_gmv_values.xlsx
```

or

```bash
--output cluster_gmv_values.csv
```

### `--pattern`

Optional filename pattern used to identify participant images.

Default:

```text
s6mwp1*.nii*
```

Example:

```bash
--pattern "s8mwp1*.nii*"
```

### `--prefix`

Optional filename prefix removed when deriving participant IDs.

Default:

```text
s6mwp1
```

For example:

```text
s6mwp1SUB001.nii
```

is recorded as:

```text
SUB001
```

## Output

The output file contains the following columns:

| Column                   | Description                                                            |
| ------------------------ | ---------------------------------------------------------------------- |
| `subject_id`             | Participant identifier derived from the CAT12 image filename           |
| `image_path`             | Path to the participant's CAT12 image                                  |
| `mean_gmv`               | Mean modulated gray matter value across voxels within the cluster mask |
| `voxel_count_in_mask`    | Total number of voxels contained in the binary mask                    |
| `valid_voxel_count_used` | Number of finite voxel values included in the participant-level mean   |
| `status`                 | Processing status for the participant                                  |

A successful extraction is indicated by:

```text
status = ok
```

## Image Compatibility Checks

Before GMV extraction, the script verifies that each participant image and the binary cluster mask have:

* identical image dimensions, and
* matching affine transformation matrices.

The affine matrices are compared using a numerical tolerance of `1 × 10⁻⁴`.

If either condition is not satisfied, extraction is not performed for that participant and the error is recorded in the output file.

The script does not automatically resample participant images or masks.

## Calculation of Participant-Level GMV

For each participant, all voxel values corresponding to voxels greater than zero in the binary mask are extracted from the CAT12 gray matter image.

Non-finite values are excluded, and the arithmetic mean of the remaining voxel values is calculated.

Thus, the extracted measure represents the **mean modulated gray matter value across the entire significant VBM cluster**, rather than the value at the peak voxel.

This participant-level cluster measure can subsequently be used in correlation, regression, generalized additive model, or other statistical analyses.

## Reproducibility

No participant-specific file paths or participant identifiers are hard-coded in the script. Input paths are supplied through command-line arguments, allowing the same extraction procedure to be applied to independently organized datasets.

The script performs only participant-level value extraction from an already defined binary cluster mask. Statistical identification and thresholding of the VBM cluster should therefore be performed separately before running this script.

## Script

The extraction procedure is implemented in:

```text
extract_cluster_gmv.py
```
