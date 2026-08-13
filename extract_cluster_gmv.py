#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Extract participant-level mean gray matter volume (GMV) values from a
binary cluster mask and CAT12 VBM gray matter images.

The script was designed for modulated, spatially normalized, and smoothed
CAT12 gray matter images (e.g., s6mwp1*.nii).

For each participant, the script:
    1. Loads the binary cluster mask.
    2. Verifies that the participant image and mask have identical
       dimensions and affine transformations.
    3. Extracts voxel values within the mask.
    4. Removes non-finite values (NaN/Inf), if present.
    5. Calculates the mean GMV value across all valid voxels in the mask.
    6. Saves participant-level results to an Excel or CSV file.

Example
-------
python extract_cluster_gmv.py \
    --mask results_binary_mask.nii \
    --images-root /path/to/cat12_directory \
    --output cluster_gmv_values.xlsx

By default, participant images are identified recursively using:
    s6mwp1*.nii*

Requirements
------------
Python >= 3.8
numpy
pandas
nibabel
openpyxl  # required only for Excel output
"""

from argparse import ArgumentParser
from pathlib import Path

import nibabel as nib
import numpy as np
import pandas as pd


def parse_arguments():
    """Parse command-line arguments."""
    parser = ArgumentParser(
        description=(
            "Extract mean GMV values from a binary cluster mask "
            "for CAT12 VBM images."
        )
    )

    parser.add_argument(
        "--mask",
        required=True,
        type=Path,
        help="Path to the binary NIfTI cluster mask (.nii or .nii.gz).",
    )

    parser.add_argument(
        "--images-root",
        required=True,
        type=Path,
        help=(
            "Root directory containing participant CAT12 images. "
            "The directory is searched recursively."
        ),
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Output file (.xlsx or .csv).",
    )

    parser.add_argument(
        "--pattern",
        default="s6mwp1*.nii*",
        help=(
            "Filename pattern used to identify participant images "
            "(default: s6mwp1*.nii*)."
        ),
    )

    parser.add_argument(
        "--prefix",
        default="s6mwp1",
        help=(
            "Filename prefix removed when deriving participant IDs "
            "(default: s6mwp1)."
        ),
    )

    return parser.parse_args()


def remove_nifti_extension(filename):
    """Remove .nii or .nii.gz extension from a filename."""
    if filename.endswith(".nii.gz"):
        return filename[:-7]
    if filename.endswith(".nii"):
        return filename[:-4]
    return Path(filename).stem


def extract_subject_id(image_path, prefix="s6mwp1"):
    """
    Derive participant ID from the CAT12 image filename.

    Examples
    --------
    s6mwp1SUB001.nii    -> SUB001
    s6mwp1SUB002.nii.gz -> SUB002
    """
    stem = remove_nifti_extension(image_path.name)

    if prefix and stem.startswith(prefix):
        return stem[len(prefix):]

    return stem


def load_mask(mask_path):
    """
    Load the cluster mask and convert all values > 0 to a Boolean mask.

    Returns
    -------
    mask_img : nibabel image
        Loaded NIfTI mask image.
    mask_bool : numpy.ndarray
        Boolean array indicating voxels within the mask.
    voxel_count : int
        Number of voxels contained in the mask.
    """
    if not mask_path.exists():
        raise FileNotFoundError(f"Mask not found: {mask_path}")

    mask_img = nib.load(str(mask_path))
    mask_data = mask_img.get_fdata()

    mask_bool = mask_data > 0
    voxel_count = int(np.count_nonzero(mask_bool))

    if voxel_count == 0:
        raise ValueError(
            f"The supplied mask contains no voxels greater than zero: "
            f"{mask_path}"
        )

    return mask_img, mask_bool, voxel_count


def check_compatibility(mask_img, participant_img, participant_path):
    """
    Confirm that the mask and participant image are in the same image space.

    Compatibility is assessed using image dimensions and affine matrices.
    """
    if mask_img.shape != participant_img.shape:
        raise ValueError(
            f"Shape mismatch for {participant_path}. "
            f"Mask shape: {mask_img.shape}; "
            f"participant image shape: {participant_img.shape}."
        )

    if not np.allclose(
        mask_img.affine,
        participant_img.affine,
        atol=1e-4,
    ):
        raise ValueError(
            f"Affine mismatch for {participant_path}. "
            "Mask and participant image are not in the same image space."
        )


def extract_mean_gmv(participant_path, mask_img, mask_bool):
    """
    Calculate mean GMV within the cluster mask for one participant.

    Non-finite values (NaN or Inf) are excluded before averaging.

    Returns
    -------
    mean_gmv : float
        Mean GMV value across valid voxels within the mask.
    valid_voxel_count : int
        Number of finite voxels used in the calculation.
    """
    participant_img = nib.load(str(participant_path))

    check_compatibility(
        mask_img,
        participant_img,
        participant_path,
    )

    participant_data = participant_img.get_fdata()

    values = participant_data[mask_bool]
    values = values[np.isfinite(values)]

    if values.size == 0:
        return np.nan, 0

    mean_gmv = float(np.mean(values))
    valid_voxel_count = int(values.size)

    return mean_gmv, valid_voxel_count


def save_results(dataframe, output_path):
    """Save results as either Excel or CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    suffix = output_path.suffix.lower()

    if suffix == ".xlsx":
        dataframe.to_excel(output_path, index=False)

    elif suffix == ".csv":
        dataframe.to_csv(output_path, index=False)

    else:
        raise ValueError(
            "Output file must have a .xlsx or .csv extension."
        )


def main():
    args = parse_arguments()

    if not args.images_root.exists():
        raise FileNotFoundError(
            f"Image directory not found: {args.images_root}"
        )

    print(f"[INFO] Loading mask: {args.mask}")

    mask_img, mask_bool, mask_voxel_count = load_mask(args.mask)

    print(
        f"[INFO] Number of voxels in mask: "
        f"{mask_voxel_count}"
    )

    image_paths = sorted(
        path
        for path in args.images_root.rglob(args.pattern)
        if path.is_file()
    )

    if not image_paths:
        raise FileNotFoundError(
            f"No participant images matching '{args.pattern}' "
            f"were found under {args.images_root}."
        )

    print(
        f"[INFO] Participant images found: "
        f"{len(image_paths)}"
    )

    rows = []

    for index, participant_path in enumerate(
        image_paths,
        start=1,
    ):
        subject_id = extract_subject_id(
            participant_path,
            args.prefix,
        )

        print(
            f"[{index:03d}/{len(image_paths):03d}] "
            f"Processing {subject_id}"
        )

        try:
            mean_gmv, valid_voxel_count = extract_mean_gmv(
                participant_path,
                mask_img,
                mask_bool,
            )

            rows.append(
                {
                    "subject_id": subject_id,
                    "image_path": str(participant_path),
                    "mean_gmv": mean_gmv,
                    "voxel_count_in_mask": mask_voxel_count,
                    "valid_voxel_count_used": valid_voxel_count,
                    "status": "ok",
                }
            )

        except Exception as error:
            print(
                f"[WARNING] Could not process "
                f"{subject_id}: {error}"
            )

            rows.append(
                {
                    "subject_id": subject_id,
                    "image_path": str(participant_path),
                    "mean_gmv": np.nan,
                    "voxel_count_in_mask": mask_voxel_count,
                    "valid_voxel_count_used": 0,
                    "status": f"error: {error}",
                }
            )

    results = pd.DataFrame(rows)

    save_results(results, args.output)

    successful = int((results["status"] == "ok").sum())
    failed = len(results) - successful

    print("\n[INFO] Extraction completed.")
    print(f"[INFO] Output saved to: {args.output}")
    print(f"[INFO] Total images: {len(results)}")
    print(f"[INFO] Successful: {successful}")
    print(f"[INFO] Failed: {failed}")


if __name__ == "__main__":
    main()