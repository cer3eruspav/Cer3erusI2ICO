# Image to ICO Converter

A Windows utility for converting supported single-frame images into multi-resolution `.ico` files. It is part of the **DAD (Drag and Drop)** tool series by **CER3ERUS TECH**.

Convert supported images (`.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.tiff`, `.jfif`, `.gif`, `.avif`, `.heic`, `.jxl`, `.svg`, `.tga`, `.psd`, `.dds`, or extensionless image files) by dropping them onto the program shortcut or batch script.

---

## Features

- **Batch processing**: Drag and drop one or more supported images onto `Cer3erusI2ICO.bat` or its shortcut.
- **ImageMagick CLI Engine (`magick`)**: Uses **ImageMagick 7 Q16-HDRI** for image processing, EXIF orientation, broad format support, and Lanczos downsampling.
- **Portable ImageMagick setup**: Detects an existing `magick` installation. If none is available, `magick_engine.py` downloads and extracts **ImageMagick Portable Q16-HDRI** into `_tools/ImageMagick/` on first launch; this does not require an Administrator prompt.
- **Pillow fallback**: If ImageMagick cannot be set up, the program uses `Pillow` where the input format is supported.
- **Multi-Resolution Icon (No Upscaling)**: Generates a Windows `.ico` with standard sizes up to `256x256` without upscaling smaller sources:
  - `256x256` (High-DPI / Large Icons)
  - `128x128`
  - `64x64`
  - `48x48` (Windows Desktop standard)
  - `32x32` (File Explorer standard)
  - `16x16` (Taskbar / Title bar standard)
- **Transparency Preservation**: Retains full alpha channel transparency and centers non-square images on a transparent canvas.
- **Duplicate-Safe Output Names**: Never replaces an existing output file. If `photo.ico` already exists, the next result is saved as `photo (1).ico`, then `photo (2).ico`, and so on.
- **Verified source cleanup**: Removes a single-frame source only after the output is verified by `magick identify` and `Pillow`. Animated or multi-page images are skipped because one `.ico` cannot preserve all their frames or pages.
- **Batch Processing**: Supports dragging and converting multiple files simultaneously.

---

## Requirements

- **Operating System**: Windows 10 / Windows 11
- **Python**: Python 3.10+
- **CLI Engine**: **ImageMagick CLI (`magick`)** — detected automatically if installed, or auto-downloaded as Portable Q16-HDRI on first run
- **Library**: `Pillow` (installed automatically if missing)
- **Internet connection**: Required on first launch if ImageMagick Portable or a Python dependency needs to be downloaded

---

## Setup and use

1. Extract the complete program folder to a writable location and keep its files together.
2. Run `Shortcut Creator for Distribution.vbs` to create `Cer3erusI2ICO.lnk`, then copy that shortcut into the folder containing the images.
3. Drag one or more supported images onto `Cer3erusI2ICO.lnk`. You can also drop them directly onto `Cer3erusI2ICO.bat`.
4. On first launch, missing Python packages are installed and ImageMagick Portable is downloaded if no usable ImageMagick installation is found. This setup requires an internet connection when those files are missing.
5. The `.ico` files are saved beside their source images. Existing files are not overwritten; a numbered name is used. A source image is deleted only after its output passes verification.

> **Image handling:** The converter creates icon sizes no larger than the source dimensions and uses Lanczos filtering when resizing. Animated and multi-page inputs are not converted.

---

## Switch to Thai

To switch to Thai, copy the files inside `ThaiVersion` into the program folder and overwrite matching files. The language files use the same conversion engine and processing behavior; only user-facing messages change. The existing shortcut continues to work because it targets the root launcher.

## Author & Organization

- **Organization**: CER3ERUS TECH
- **Project**: DAD (Drag and Drop Tool Suite)

## Contact

For project questions, contact [cer3eruspav@gmail.com](mailto:cer3eruspav@gmail.com).

## Voluntary Support

If you find this project useful, you may optionally support its development with TUSD on the TRON network. Support is entirely voluntary and does not provide additional features or change the project's usage terms.

**TUSD (TRON) address:** `TQSPCZAYQGe5pAbMMLtoDpS2gyQMWvXuQW`

![TUSD on TRON donation QR code](TUSD-TRON-QR.png)
