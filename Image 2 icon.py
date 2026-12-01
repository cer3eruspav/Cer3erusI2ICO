"""
Image to ICO Converter
Part of the DAD (Drag and Drop) tool suite by CER3ERUS TECH.
Converts input images into multi-resolution Windows icon (.ico) files.
Primary engine: ImageMagick CLI (Q16-HDRI, Portable auto-install on first run).
Fallback engine: Pillow (automatically installed on first launch).
"""

import os
import subprocess
import sys

REQUIRED_PACKAGES = ["Pillow"]


def ensure_dependencies():
    """Checks and automatically installs missing libraries on first run."""
    missing = []
    for pkg in REQUIRED_PACKAGES:
        try:
            __import__("PIL")
        except ImportError:
            missing.append(pkg)

    if missing:
        print("==================================================")
        print("    Image to ICO - Initial Setup                  ")
        print("==================================================")
        print(f"[*] Missing required libraries: {', '.join(missing)}")
        print("[*] Installing missing libraries via pip, please wait...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
            print("[+] All dependencies installed successfully!\n")
        except Exception as e:
            print(f"[!] Warning: Failed to install dependencies automatically: {e}")
            print("[!] Please run 'pip install -r requirements.txt' manually.\n")


ensure_dependencies()

from PIL import Image
import magick_engine

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SUPPORTED_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif",
    ".jfif", ".gif", ".avif", ".heic", ".heif", ".jxl", ".svg",
    ".tga", ".psd", ".dds",
)
ICON_RESOLUTIONS = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]


def is_supported_image(file_path: str, magick_exe: str | None) -> bool:
    """Checks whether a file is an existing supported image format."""
    if not os.path.isfile(file_path):
        return False
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".ico":
        return False
    if magick_exe:
        frame_count = magick_engine.get_image_frame_count(magick_exe, file_path)
        if frame_count is not None:
            return frame_count == 1
    try:
        with Image.open(file_path) as image:
            return getattr(image, "n_frames", 1) == 1
    except Exception:
        return magick_exe is None and ext in SUPPORTED_EXTENSIONS


def _select_icon_sizes(width: int, height: int) -> list[int]:
    """Selects standard icon sizes up to source dimensions to avoid blurry upscaling."""
    max_dim = max(width, height)
    sizes = [s for s in (256, 128, 64, 48, 32, 16) if s <= max_dim]
    if not sizes:
        sizes = [max(16, min(256, max_dim))]
    return sizes


def convert_to_ico_with_magick(image_path: str, magick_exe: str) -> str | None:
    """Converts an image to multi-resolution ICO via ImageMagick CLI (Lanczos Q16-HDRI)."""
    info = magick_engine.get_image_info(magick_exe, image_path)
    if info is None:
        return None

    width, height, colorspace, _fmt = info
    target_sizes = _select_icon_sizes(width, height)
    output_path = magick_engine.get_unique_output_path(image_path, ".ico")

    cmd = [
        magick_exe,
        "-background", "none",
        magick_engine.format_input_spec(image_path, first_frame=True),
        "-auto-orient",
    ]
    if colorspace.upper() not in ("SRGB", "RGB", "GRAY"):
        cmd.extend(["-colorspace", "sRGB"])

    cmd.extend([
        "-gravity", "center",
        "-filter", "Lanczos",
        "-define", f"icon:auto-resize={','.join(map(str, target_sizes))}",
        output_path,
    ])

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            if os.path.exists(output_path):
                os.remove(output_path)
            raise RuntimeError(res.stderr.strip() or f"magick exited with code {res.returncode}")

        print(f"[CREATED] {os.path.basename(output_path)} (ImageMagick Q16-HDRI, sizes {target_sizes})")
        return output_path
    except Exception as e:
        print(f"[WARNING] ImageMagick conversion failed for {os.path.basename(image_path)}: {e}")
        return None


def save_to_unique_path(image, image_path: str, extension: str, image_format: str, **save_options) -> str:
    """Saves an image without replacing an existing file, adding numbered suffixes as needed."""
    base_dir = os.path.dirname(image_path)
    file_name = os.path.splitext(os.path.basename(image_path))[0]
    suffix = 0

    while True:
        numbered_name = file_name if suffix == 0 else f"{file_name} ({suffix})"
        output_path = os.path.join(base_dir, f"{numbered_name}{extension}")

        try:
            with open(output_path, "xb") as output_file:
                try:
                    image.save(output_file, format=image_format, **save_options)
                except Exception:
                    output_file.close()
                    os.remove(output_path)
                    raise
            return output_path
        except FileExistsError:
            suffix += 1


def convert_to_ico_with_pillow(image_path: str) -> str | None:
    """Fallback ICO converter using Pillow."""
    try:
        with Image.open(image_path) as img:
            if img.mode != "RGBA":
                img = img.convert("RGBA")

            max_dim = max(img.size)
            filtered_sizes = [sz for sz in ICON_RESOLUTIONS if sz[0] <= max_dim]
            if not filtered_sizes:
                filtered_sizes = [(min(256, max_dim), min(256, max_dim))]

            output_path = save_to_unique_path(
                img,
                image_path,
                ".ico",
                "ICO",
                sizes=filtered_sizes,
            )
            print(f"[CREATED] {os.path.basename(output_path)} (Pillow fallback)")
            return output_path
    except Exception as e:
        print(f"[ERROR] Failed to convert {image_path}: {e}")
        return None


def verify_output_file(output_path: str, expected_format: str, magick_exe: str | None = None) -> bool:
    """Checks that the output exists and can be opened as the expected image format."""
    if not os.path.isfile(output_path):
        print(f"[ERROR] Converted output was not found: {output_path}")
        return False

    if magick_exe:
        ok, err = magick_engine.verify_output_with_magick(magick_exe, output_path, expected_format)
        if not ok:
            print(f"[ERROR] {err}")
            return False

    try:
        with Image.open(output_path) as output_image:
            if output_image.format != expected_format:
                print(f"[ERROR] Unexpected output format for {output_path}: {output_image.format}")
                return False
            output_image.verify()
        return True
    except Exception as e:
        print(f"[ERROR] Converted output could not be verified: {output_path}: {e}")
        return False


def main():
    if len(sys.argv) < 2:
        print("Please drag and drop image file(s) onto this script or its shortcut.")
        return

    magick_exe = magick_engine.ensure_magick(APP_DIR, lang="en")
    if magick_exe:
        print(f"[ENGINE] ImageMagick CLI: {magick_exe}")
    else:
        print("[ENGINE] Pillow fallback mode")

    input_files = [
        f for f in sys.argv[1:]
        if is_supported_image(f, magick_exe)
    ]

    if not input_files:
        print("[ERROR]: No supported image files found.")
        return

    for img_file in input_files:
        output_path = None
        if magick_exe:
            output_path = convert_to_ico_with_magick(img_file, magick_exe)
        if output_path is None:
            output_path = convert_to_ico_with_pillow(img_file)

        if output_path and verify_output_file(output_path, "ICO", magick_exe):
            try:
                os.remove(img_file)
                print(f"[CLEANUP] Deleted original file: {os.path.basename(img_file)}")
            except Exception as e:
                print(f"[WARNING] Could not delete original file {img_file}: {e}")
        else:
            print(f"[WARNING] Original file was kept because the converted output was not verified: {os.path.basename(img_file)}")

    print("\nProcessing finished. Review the messages above for conversion or cleanup warnings.")


if __name__ == "__main__":
    main()
