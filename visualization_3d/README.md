# MRI Studio 3D | Visualization module

This module keeps 3D volume visualization independent from 2D SVM prediction. Its routes, volume processing, viewer, and example assets live together. The main application includes these routes without changing their public URLs.

Start the application from the project root using `run_project.bat` or the commands in the root `README.md`. Dependencies are declared once in the root `requirements.txt`.

```text
routes.py                    /viewer, /viewer.js, /demo, and /volume endpoints
volume.py                    NIfTI/DICOM parsing and response packing
templates/viewer.html        Viewer UI and responsive CSS
static/viewer.js             Rendering, rotation, and slice controls
assets/demo.bin              Synthetic illustrative volume
assets/examples/             Synthetic scan and mask fixtures
legacy/                      Preserved standalone viewer
```

## Demo sequence

1. Use the Transparency slider for a ghosted view. Toggle Show selected slice to hide the interior plane. The viewer opens with a synthetic brain and a fictional red region. Drag to rotate and use zoom and transparency. Red stays visible through tissue. Use the slice slider and plane menu to see depth.
2. Select 2D classification for the existing SVM V2 JPG/PNG workflow. The heatmap displays sensitivity to masking, not tumor boundaries. The 3D link always opens the separate fictional example. No scan-specific 3D position is inferred from a 2D image. The classifier has known errors, including missed tumors.
3. For a volume, open the upload panel and select a de-identified scan. To practice, choose `visualization_3d/assets/examples/example_scan.nii.gz` and `visualization_3d/assets/examples/example_mask.nii.gz` together. Select Open volume. These sample files are synthetic and have arbitrary geometry. For the scan alone, clear the mask field or reload the page and select just the scan.
4. A real scan shows its intensities, which can include skull and scalp. Red represents positive voxels of a supplied mask. No automatic segmentation model, diagnosis, anatomical region naming or brain extraction is included. Confirm the mask is for the same patient and scan. Matching coordinates alone cannot prove that. The section button jumps to the display section with most marked pixels in the selected plane.

## Inputs

One axis-aligned scalar NIfTI-1 (.nii or .nii.gz, millimeter units, qform or sform), or a ZIP containing exactly one regular series of single-frame monochrome MR DICOM images. No multiple sequences, enhanced multiframe, DICOM SEG, oblique or irregular stacks. Limits: 40 million voxels, maximum dimension 1024, 320 MB uncompressed per input, DICOM up to 1024 slices at 16 MB per slice. For other scans use appropriate imaging software to resample scan and segmentation to the same axis-aligned grid. Use nearest neighbor interpolation for labels.

Optional tumor mask: binary 0/1 NIfTI-1 on exactly the source scan grid with identical origin, direction, dimensions and spacing. A qualified reader can create or check a segment in 3D Slicer, export it to a labelmap using the scan as reference and save as NIfTI. No mask means no red marker or location claim. The volume in mL equals the original positive voxel count times the product of voxel spacings in mm divided by 1000. It measures only the provided mask. The preview uses max pooling up to 192 samples per axis and makes marked regions visible through tissue. Small structures may look larger. Do not measure using the preview.

## Local API and tests

GET `/viewer` loads the interactive 3D viewer. POST `/volume` accepts a scan and optional mask via multipart. GET `/demo` returns the synthetic example. The volume endpoints return a 4-byte little-endian JSON header length, JSON metadata, uint8 intensity grid in Z,Y,X order, followed by an optional uint8 mask. The viewer runs locally in JavaScript. Uploaded volume files use temporary storage.

Run the synthetic NIfTI and DICOM checks from the project root with `.\venv\Scripts\python.exe tests\check_volume.py`. Use only trusted, de-identified inputs.
