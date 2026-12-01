"""
Image to ICO Converter (ฉบับภาษาไทย)
ส่วนหนึ่งของชุดเครื่องมือ DAD (Drag and Drop) โดย CER3ERUS TECH
แปลงไฟล์รูปภาพเป็นไฟล์ไอคอน Windows (.ico) หลายขนาดความละเอียด
เอนจินหลัก: ImageMagick CLI (Q16-HDRI, ดาวน์โหลดแบบ Portable อัตโนมัติเมื่อใช้งานครั้งแรก)
เอนจินสำรอง: Pillow (ติดตั้งอัตโนมัติในการรันครั้งแรก)
"""

import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DIR = (
    os.path.dirname(SCRIPT_DIR)
    if os.path.basename(SCRIPT_DIR).lower() == "thaiversion"
    else SCRIPT_DIR
)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

REQUIRED_PACKAGES = ["Pillow"]


def ensure_dependencies():
    """ตรวจสอบและติดตั้งไลบรารีที่จำเป็นอัตโนมัติในการรันครั้งแรก"""
    missing = []
    for pkg in REQUIRED_PACKAGES:
        try:
            __import__("PIL")
        except ImportError:
            missing.append(pkg)

    if missing:
        print("==================================================")
        print("    Image to ICO - ตั้งค่าเริ่มต้นอัตโนมัติ       ")
        print("==================================================")
        print(f"[*] ตรวจพบว่ายังไม่ได้ติดตั้งไลบรารี: {', '.join(missing)}")
        print("[*] กำลังดาวน์โหลดและติดตั้งผ่าน pip โปรดรอสักครู่...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
            print("[+] ติดตั้งไลบรารีสำเร็จเรียบร้อยแล้ว!\n")
        except Exception as e:
            print(f"[!] คำเตือน: ไม่สามารถติดตั้งไลบรารีอัตโนมัติได้: {e}")
            print("[!] กรุณาสั่ง 'pip install -r requirements.txt' ด้วยตนเอง\n")


ensure_dependencies()

from PIL import Image
import magick_engine

SUPPORTED_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif",
    ".jfif", ".gif", ".avif", ".heic", ".heif", ".jxl", ".svg",
    ".tga", ".psd", ".dds",
)
ICON_RESOLUTIONS = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]


def is_supported_image(file_path: str, magick_exe: str | None) -> bool:
    """ตรวจสอบว่าไฟล์เป็นรูปภาพที่รองรับหรือไม่"""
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
    """เลือกขนาดไอคอนมาตรฐานที่ไม่เกินขนาดภาพต้นฉบับ เพื่อไม่ให้ภาพแตกจากการขยาย"""
    max_dim = max(width, height)
    sizes = [s for s in (256, 128, 64, 48, 32, 16) if s <= max_dim]
    if not sizes:
        sizes = [max(16, min(256, max_dim))]
    return sizes


def convert_to_ico_with_magick(image_path: str, magick_exe: str) -> str | None:
    """แปลงภาพเป็นไฟล์ .ico หลายความละเอียดด้วย ImageMagick CLI (Lanczos Q16-HDRI)"""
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

        print(f"[สำเร็จ] สร้างไฟล์: {os.path.basename(output_path)} (ImageMagick Q16-HDRI, ขนาด {target_sizes})")
        return output_path
    except Exception as e:
        print(f"[คำเตือน] แปลงด้วย ImageMagick ไม่สำเร็จสำหรับ {os.path.basename(image_path)}: {e}")
        return None


def save_to_unique_path(image, image_path: str, extension: str, image_format: str, **save_options) -> str:
    """บันทึกรูปภาพโดยไม่เขียนทับไฟล์เดิม หากซ้ำจะเติมตัวเลขต่อท้ายชื่อไฟล์"""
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
    """ระบบสำรองในการแปลงไฟล์ .ico ด้วย Pillow"""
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
            print(f"[สำเร็จ] สร้างไฟล์: {os.path.basename(output_path)} (Pillow สำรอง)")
            return output_path
    except Exception as e:
        print(f"[ข้อผิดพลาด] แปลงไฟล์ {image_path} ไม่สำเร็จ: {e}")
        return None


def verify_output_file(output_path: str, expected_format: str, magick_exe: str | None = None) -> bool:
    """ตรวจสอบว่าไฟล์ผลลัพธ์ถูกสร้างและเปิดอ่านเป็น .ico ได้จริง"""
    if not os.path.isfile(output_path):
        print(f"[ข้อผิดพลาด] ไม่พบไฟล์ผลลัพธ์: {output_path}")
        return False

    if magick_exe:
        ok, err = magick_engine.verify_output_with_magick(magick_exe, output_path, expected_format)
        if not ok:
            print(f"[ข้อผิดพลาด] {err}")
            return False

    try:
        with Image.open(output_path) as output_image:
            if output_image.format != expected_format:
                print(f"[ข้อผิดพลาด] รูปแบบไฟล์ไม่ถูกต้องสำหรับ {output_path}: {output_image.format}")
                return False
            output_image.verify()
        return True
    except Exception as e:
        print(f"[ข้อผิดพลาด] ไม่สามารถตรวจสอบไฟล์ผลลัพธ์ {output_path}: {e}")
        return False


def main():
    if len(sys.argv) < 2:
        print("กรุณาลากไฟล์รูปภาพมาวางบน Shortcut หรือตัว Script นี้ค่ะ")
        return

    magick_exe = magick_engine.ensure_magick(APP_DIR, lang="th")
    if magick_exe:
        print(f"[เอนจิน] ImageMagick CLI: {magick_exe}")
    else:
        print("[เอนจิน] โหมดสำรอง Pillow")

    input_files = [
        f for f in sys.argv[1:]
        if is_supported_image(f, magick_exe)
    ]

    if not input_files:
        print("[ข้อผิดพลาด]: ไม่พบไฟล์รูปภาพที่รองรับ")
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
                print(f"[ลบไฟล์ต้นฉบับ] ลบไฟล์เดิมเรียบร้อย: {os.path.basename(img_file)}")
            except Exception as e:
                print(f"[คำเตือน] ไม่สามารถลบไฟล์ต้นฉบับ {img_file}: {e}")
        else:
            print(f"[คำเตือน] ยังคงเก็บไฟล์ต้นฉบับไว้เนื่องจากผลลัพธ์ไม่ผ่านการตรวจสอบ: {os.path.basename(img_file)}")

    print("\nการแปลงไฟล์และเคลียร์ไฟล์ต้นฉบับเสร็จสิ้นแล้ว!")


if __name__ == "__main__":
    main()
