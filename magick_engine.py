"""
Shared ImageMagick CLI Engine for DAD Image Converters
Part of the DAD (Drag and Drop) tool suite by CER3ERUS TECH.

Features:
- Detects system-installed ImageMagick (PATH or standard Windows install folders).
- Automatically downloads and extracts official ImageMagick Portable Q16-HDRI (.7z)
  into a local `_tools/ImageMagick` folder on first run (no Admin/UAC prompt required).
- Uses Windows built-in `tar.exe` (bsdtar/libarchive) to extract the portable archive.
- Provides image inspection, collision-safe unique output path resolution,
  and output verification helpers.
"""

from __future__ import annotations

import glob
import json
import os
import platform
import shutil
import subprocess
import urllib.request

GITHUB_LATEST_RELEASE_API = "https://api.github.com/repos/ImageMagick/ImageMagick/releases/latest"
FALLBACK_VERSION = "7.1.2-36"
FALLBACK_DOWNLOAD_URLS = {
    "x64": (
        f"https://github.com/ImageMagick/ImageMagick/releases/download/"
        f"{FALLBACK_VERSION}/ImageMagick-{FALLBACK_VERSION}-portable-Q16-HDRI-x64.7z"
    ),
    "x86": (
        f"https://github.com/ImageMagick/ImageMagick/releases/download/"
        f"{FALLBACK_VERSION}/ImageMagick-{FALLBACK_VERSION}-portable-Q16-HDRI-x86.7z"
    ),
    "arm64": (
        f"https://github.com/ImageMagick/ImageMagick/releases/download/"
        f"{FALLBACK_VERSION}/ImageMagick-{FALLBACK_VERSION}-portable-Q16-HDRI-arm64.7z"
    ),
}

_MESSAGES = {
    "en": {
        "missing": "[*] ImageMagick CLI was not found on this system.",
        "fetching": "[*] Resolving latest ImageMagick Portable Q16-HDRI release...",
        "downloading": "[*] Downloading ImageMagick Portable ({arch}) — ~11 MB, one-time setup...",
        "progress": "\r[*] Downloading: {pct:5.1f}% ({done:.1f} / {total:.1f} MB)",
        "extracting": "[*] Extracting ImageMagick Portable to {dest}...",
        "ready": "[+] ImageMagick CLI is ready: {path}",
        "fail_fallback": "[!] Could not set up ImageMagick Portable ({err}). Falling back to Pillow.",
    },
    "th": {
        "missing": "[*] ไม่พบ ImageMagick CLI ในเครื่องนี้",
        "fetching": "[*] กำลังค้นหา ImageMagick Portable Q16-HDRI เวอร์ชันล่าสุด...",
        "downloading": "[*] กำลังดาวน์โหลด ImageMagick Portable ({arch}) ขนาด ~11 MB (ติดตั้งครั้งเดียว)...",
        "progress": "\r[*] กำลังดาวน์โหลด: {pct:5.1f}% ({done:.1f} / {total:.1f} MB)",
        "extracting": "[*] กำลังแตกไฟล์ ImageMagick Portable ไปที่ {dest}...",
        "ready": "[+] ImageMagick CLI พร้อมใช้งานแล้ว: {path}",
        "fail_fallback": "[!] ไม่สามารถติดตั้ง ImageMagick Portable ได้ ({err}) — สลับไปใช้ Pillow แทน",
    },
}


def _detect_arch() -> str:
    machine = platform.machine().lower()
    if "arm" in machine or "aarch64" in machine:
        return "arm64"
    if "64" in machine or platform.architecture()[0] == "64bit":
        return "x64"
    return "x86"


def _verify_magick_binary(magick_exe: str) -> bool:
    if not magick_exe or not os.path.isfile(magick_exe):
        return False
    try:
        res = subprocess.run(
            [magick_exe, "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return res.returncode == 0 and "ImageMagick" in res.stdout
    except Exception:
        return False


def find_existing_magick(app_dir: str | None = None) -> str | None:
    """Searches PATH, standard install directories, and local portable folders for magick.exe."""
    path_magick = shutil.which("magick")
    if path_magick and _verify_magick_binary(path_magick):
        return path_magick

    search_roots = []
    if app_dir:
        norm_app = os.path.abspath(app_dir)
        search_roots.append(os.path.join(norm_app, "_tools", "ImageMagick", "magick.exe"))
        parent_app = os.path.dirname(norm_app)
        search_roots.append(os.path.join(parent_app, "_tools", "ImageMagick", "magick.exe"))

    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    program_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")

    glob_patterns = [
        os.path.join(program_files, "ImageMagick-*", "magick.exe"),
        os.path.join(program_files_x86, "ImageMagick-*", "magick.exe"),
    ]

    for pattern in glob_patterns:
        matches = sorted(glob.glob(pattern), reverse=True)
        search_roots.extend(matches)

    for candidate in search_roots:
        if _verify_magick_binary(candidate):
            return candidate

    return None


def _resolve_portable_download_url(arch: str) -> str:
    target_suffix = f"portable-Q16-HDRI-{arch}.7z"
    try:
        req = urllib.request.Request(
            GITHUB_LATEST_RELEASE_API,
            headers={"User-Agent": "CER3ERUS-DAD-Updater"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            release = json.loads(resp.read().decode("utf-8"))
        for asset in release.get("assets", []):
            name = asset.get("name", "")
            if name.endswith(target_suffix):
                url = asset.get("browser_download_url")
                if url:
                    return url
    except Exception:
        pass
    return FALLBACK_DOWNLOAD_URLS.get(arch, FALLBACK_DOWNLOAD_URLS["x64"])


def _download_with_progress(url: str, dest_path: str, progress_fmt: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "CER3ERUS-DAD-Updater"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        total_bytes = int(resp.headers.get("Content-Length", "0") or 0)
        downloaded = 0
        chunk_size = 65536
        with open(dest_path, "wb") as out_file:
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                out_file.write(chunk)
                downloaded += len(chunk)
                if total_bytes > 0:
                    pct = (downloaded / total_bytes) * 100.0
                    print(
                        progress_fmt.format(
                            pct=pct,
                            done=downloaded / (1024 * 1024),
                            total=total_bytes / (1024 * 1024),
                        ),
                        end="",
                        flush=True,
                    )
    if total_bytes > 0:
        print()


def ensure_magick(
    app_dir: str | None = None,
    lang: str = "en",
    auto_download: bool = True,
) -> str | None:
    """
    Returns path to a working `magick.exe`.
    If not installed on the system, downloads and extracts official ImageMagick Portable
    Q16-HDRI into `<app_dir>/_tools/ImageMagick` without requiring Administrator privileges.
    Returns `None` if unavailable and download fails.
    """
    msg = _MESSAGES.get(lang, _MESSAGES["en"])

    existing = find_existing_magick(app_dir)
    if existing:
        return existing

    if not auto_download:
        return None

    base_dir = os.path.abspath(app_dir) if app_dir else os.path.dirname(os.path.abspath(__file__))
    tools_dir = os.path.join(base_dir, "_tools")
    target_dir = os.path.join(tools_dir, "ImageMagick")
    tmp_dir = os.path.join(tools_dir, "_tmp")
    archive_path = os.path.join(tmp_dir, "imagemagick_portable.7z")

    print(msg["missing"])
    print(msg["fetching"])
    arch = _detect_arch()
    url = _resolve_portable_download_url(arch)

    try:
        os.makedirs(tmp_dir, exist_ok=True)
        os.makedirs(target_dir, exist_ok=True)

        print(msg["downloading"].format(arch=arch))
        _download_with_progress(url, archive_path, msg["progress"])

        print(msg["extracting"].format(dest=target_dir))
        tar_exe = shutil.which("tar") or os.path.join(
            os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe"
        )
        if not os.path.isfile(tar_exe):
            raise FileNotFoundError("Windows built-in tar.exe was not found to extract .7z archive.")

        res = subprocess.run(
            [tar_exe, "-xf", archive_path, "-C", target_dir],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or f"tar exited with code {res.returncode}")

        magick_exe = os.path.join(target_dir, "magick.exe")
        if not _verify_magick_binary(magick_exe):
            raise RuntimeError("Extracted magick.exe failed verification.")

        print(msg["ready"].format(path=magick_exe))
        return magick_exe

    except Exception as err:
        print(msg["fail_fallback"].format(err=err))
        shutil.rmtree(target_dir, ignore_errors=True)
        return None
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def format_input_spec(image_path: str, first_frame: bool = True) -> str:
    """Formats an input path for ImageMagick, selecting frame 0 safely when no brackets exist."""
    if first_frame and "[" not in image_path and "]" not in image_path:
        return f"{image_path}[0]"
    return image_path


def get_image_info(magick_exe: str, image_path: str) -> tuple[int, int, str, str] | None:
    """
    Inspects an image using `magick identify`.
    Returns `(width, height, colorspace, format_name)` or `None` if unreadable.
    """
    try:
        res = subprocess.run(
            [
                magick_exe,
                "identify",
                "-format",
                "%w\t%h\t%[colorspace]\t%m",
                format_input_spec(image_path, first_frame=True),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode != 0:
            return None
        lines = [line for line in res.stdout.strip().splitlines() if line.strip()]
        if not lines:
            return None
        parts = lines[0].split("\t")
        if len(parts) < 4:
            return None
        return int(parts[0]), int(parts[1]), parts[2].strip(), parts[3].strip().upper()
    except Exception:
        return None


def get_image_frame_count(magick_exe: str, image_path: str) -> int | None:
    """Returns the number of frames/pages in an image, or None when it cannot be determined."""
    try:
        res = subprocess.run(
            [
                magick_exe,
                "identify",
                "-ping",
                "-format",
                "%n\n",
                image_path,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode != 0:
            return None
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        return int(lines[0]) if lines else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def get_unique_output_path(source_path: str, extension: str) -> str:
    """Builds a non-colliding output path (`name.ext`, `name (1).ext`, ...)."""
    base_dir = os.path.dirname(os.path.abspath(source_path))
    file_name = os.path.splitext(os.path.basename(source_path))[0]
    suffix = 0

    while True:
        numbered_name = file_name if suffix == 0 else f"{file_name} ({suffix})"
        candidate = os.path.join(base_dir, f"{numbered_name}{extension}")
        if not os.path.exists(candidate):
            return candidate
        suffix += 1


def verify_output_with_magick(
    magick_exe: str,
    output_path: str,
    expected_format: str,
    expected_size: tuple[int, int] | None = None,
) -> tuple[bool, str | None]:
    """
    Verifies that `output_path` exists, is non-empty, matches `expected_format`,
    and optionally matches `expected_size`.
    Returns `(is_valid, error_message)`.
    """
    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        return False, f"Converted output was not found or is empty: {output_path}"

    info = get_image_info(magick_exe, output_path)
    if info is None:
        return False, f"ImageMagick could not read converted output: {output_path}"

    width, height, _colorspace, fmt = info
    exp = expected_format.upper()
    valid_formats = {"ICO", "ICON"} if exp == "ICO" else {exp}
    if fmt not in valid_formats:
        return False, f"Unexpected output format for {output_path}: {fmt}"

    if expected_size is not None and (width, height) != expected_size:
        return False, (
            f"Output dimensions changed for {output_path}: "
            f"expected {expected_size}, got {(width, height)}"
        )

    return True, None
