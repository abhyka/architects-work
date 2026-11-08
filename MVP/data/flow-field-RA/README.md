# Flow field dataset (sample)

`flow-field-RA.toe` uses images from this dataset to drive a flow field from images and data, in a style resembling the work of Refik Anadol.

`images_sample/` holds 300 of the 13,605 training images, picked evenly across the sorted file list (99 MB). The full set is 4.25 GB, too large for this repository, so it is not included.

## Full dataset

- **Local copy:** `C:\Users\abhya\Downloads\archive(1)\train\images`
- **Contents:** an animal image set with 54 classes in YOLO layout, with `train` (13,605), `valid` (1,748) and `test` (1,717) images. Classes are listed in `data.yaml` in the archive.
- **Source and licence:** not recorded in the archive. Add the download link and licence here.

## Running the project

This sample does not change the path that `flow-field-RA.toe` reads from, and 300 images will not reproduce the full set's result. On another computer, download the full dataset and point the project at it.
