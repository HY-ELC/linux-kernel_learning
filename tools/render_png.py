"""将白底 HTML 矢量原理图渲染为 2 倍视网膜超清 PNG 并自动裁切底部留白。

用法：
    python E:\嵌入式Linux学习\blog\tools\render_png.py <input.html> <output.png> [width=1400] [max_height=3600]
"""
import os
import sys
import shutil
import subprocess
from PIL import Image

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser():
    for path in CHROME_CANDIDATES:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("未找到本机 Chrome 或 Edge 浏览器。")


def render_html_to_png(src_html: str, dst_png: str, width: int = 1400, max_height: int = 3600, scale: int = 2):
    browser = find_browser()
    # 使用 E 盘纯 ASCII 临时目录，避开中文路径与 C 盘写入限制
    tmp_dir = r"E:\_blog_render_tmp"
    os.makedirs(tmp_dir, exist_ok=True)
    t_html = os.path.join(tmp_dir, "diagram.html")
    t_png = os.path.join(tmp_dir, "diagram.png")

    try:
        shutil.copyfile(src_html, t_html)
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-sandbox",
            f"--force-device-scale-factor={scale}",
            f"--window-size={width},{max_height}",
            f"--screenshot={t_png}",
            "file:///" + t_html.replace("\\", "/"),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if not os.path.exists(t_png):
            raise RuntimeError(f"渲染失败 (rc={res.returncode}): {res.stderr}")

        im = Image.open(t_png)
        rgb = im.convert("RGB")
        w, h = rgb.size

        # 白底图片：从下往上找第一行非纯白（R/G/B 任一通道 < 248）的内容边界
        last_y = h - 1
        for y in range(h - 1, 0, -1):
            row = [rgb.getpixel((x, y)) for x in range(40, w - 40, 8)]
            if any(r < 248 or g < 248 or b < 248 for (r, g, b) in row):
                last_y = y
                break

        pad = 36 * scale
        final_h = min(h, last_y + pad)
        cropped = im.crop((0, 0, w, final_h))
        os.makedirs(os.path.dirname(os.path.abspath(dst_png)), exist_ok=True)
        cropped.save(dst_png, optimize=True)
        print(f"OK: {dst_png} ({cropped.size[0]}x{cropped.size[1]}, {os.path.getsize(dst_png) / 1024:.1f} KB)")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python render_png.py <input.html> <output.png> [width] [max_height]")
        sys.exit(1)
    w_arg = int(sys.argv[3]) if len(sys.argv) > 3 else 1400
    h_arg = int(sys.argv[4]) if len(sys.argv) > 4 else 3600
    render_html_to_png(sys.argv[1], sys.argv[2], width=w_arg, max_height=h_arg)
