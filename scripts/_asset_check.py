import os
import struct

SRC = r"d:\cr\92.商城\02根据设计稿生成的UI示意图和静态资源\shop_project\images"
DST = r"d:\cr\92shopsystem\app\static\img"


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", head[16:24])
    return w, h


for sub in ["products", "goods", "banners", "icons"]:
    sdir = os.path.join(SRC, sub)
    ddir = os.path.join(DST, sub)
    sfiles = sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []
    dfiles = sorted(os.listdir(ddir)) if os.path.isdir(ddir) else []
    missing = [f for f in sfiles if f not in dfiles]
    extra = [f for f in dfiles if f not in sfiles]
    print(f"[{sub}] src={len(sfiles)} dst={len(dfiles)} missing={missing} extra={len(extra)}")

print("\n== sizes ==")
for sub, f in [("banners", "banner1.png"), ("banners", "banner2.png"), ("banners", "banner3.png"),
               ("products", "phone_01.png"), ("products", "phone_11.png"),
               ("products", "accessory_01.png"), ("goods", "phone1.png"), ("goods", "tv.png")]:
    p = os.path.join(DST, sub, f)
    if os.path.exists(p):
        print(sub, f, png_size(p), os.path.getsize(p) // 1024, "KB")
    else:
        print("MISSING", p)
