# 拆图上线：把单文件版拆成 index.html + assets/img 独立图片文件
# 用法：python 拆图上线.py ..\本机版本\C-72自助馆_v4.00.html <线上目录>
#
# 和 压缩上线.py 的区别：那边把图继续焊在 HTML 里（单文件、但 33MB）,
# 这边把每张图写成独立文件，HTML 只留 assets/img/xxx.webp 这样的路径。
# 好处：首屏只下几 MB，滚动到哪张拉哪张，二次访问走单文件缓存；
# 图片压缩参数和 压缩上线.py 完全一致，视觉不变。

import re, base64, io, os, sys, hashlib
from PIL import Image

if len(sys.argv) < 3:
    print("用法：python 拆图上线.py <源文件.html> <线上目录>")
    sys.exit(1)
SRC, ROOT = sys.argv[1], sys.argv[2]
OUT_HTML = os.path.join(ROOT, "index.html")
ASSET_DIR = os.path.join(ROOT, "assets", "img")
REL_PREFIX = "assets/img/"

raw = open(SRC, "rb").read().decode("utf-8")
pat = re.compile(r"data:image/([a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=]+)")

EXT = {"jpeg": "jpg", "jpg": "jpg", "png": "png", "gif": "gif", "webp": "webp", "svg+xml": "svg"}


def target_width(w, h):
    # 方形图＝图标，页面最大显示 86px
    if abs(w - h) <= 2 and w <= 400:
        return 170
    # 竖版海报：弹窗侧栏最大 380px 宽
    if h > w:
        return 600
    # 横版海报 / banner
    return 760


def encode(mime, data):
    """JPEG 转 WebP，其它格式原样。返回 (扩展名, 字节)。"""
    low = mime.lower()
    if low in ("jpeg", "jpg", "mpo"):
        try:
            im = Image.open(io.BytesIO(data))
            im.load()
        except Exception:
            im = None
        if im is not None:
            w, h = im.size
            tw = target_width(w, h)
            if w > tw:
                im = im.resize((tw, int(round(h * tw / w))), Image.LANCZOS)
            if im.mode != "RGB":
                im = im.convert("RGB")
            buf = io.BytesIO()
            im.save(buf, "WEBP", quality=80, method=6)
            cand = buf.getvalue()
            if len(cand) < len(data):
                return "webp", cand
    return EXT.get(low, "bin"), data


# 先清目录（只清我们自己生成的图片），再全部写一遍
os.makedirs(ASSET_DIR, exist_ok=True)
for f in os.listdir(ASSET_DIR):
    if f.endswith((".webp", ".jpg", ".png", ".gif", ".svg", ".bin")):
        os.remove(os.path.join(ASSET_DIR, f))

mapping = {}          # 原 base64 -> assets/img/xxx
files = {}            # 文件名 -> 字节数
before = after = conv = kept = 0

for mime, b64 in pat.findall(raw):
    if b64 in mapping:
        continue
    data = base64.b64decode(b64)
    before += len(data)
    ext, out = encode(mime, data)
    after += len(out)
    if ext == "webp":
        conv += 1
    else:
        kept += 1
    name = hashlib.sha1(out).hexdigest()[:10] + "." + ext
    p = os.path.join(ASSET_DIR, name)
    if name not in files:
        with open(p, "wb") as fh:
            fh.write(out)
        files[name] = len(out)
    mapping[b64] = REL_PREFIX + name


def repl(m):
    path = mapping.get(m.group(2))
    return path if path else m.group(0)


new_html = pat.sub(repl, raw)
open(OUT_HTML, "wb").write(new_html.encode("utf-8"))

left = new_html.count("data:image/")
print(f"唯一图 {len(files)} 张（WebP {conv}，原样 {kept}），引用处 {len(pat.findall(raw))}")
print(f"图片共 {sum(files.values())/1048576:.1f} MB")
print(f"index.html {len(new_html.encode('utf-8'))/1048576:.2f} MB")
print(f"剩余内嵌图 {left} 处")
