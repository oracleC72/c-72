# 拆图上线：把单文件版拆成 index.html + assets/img 独立图片文件
# 用法：python 拆图上线.py ..\本机版本\C-72自助馆_v4.00.html <线上目录> [参数]
#
# 默认「增量」：assets/img 里已经有同名图（sha1 一致）就复用，不重写、不重传。
# 也就是说图片只上传一次，之后只改代码的更新不会再把 700 多张图重传一遍。
#   --rebuild   强制全部重编码重写（改了压缩参数/换了 Pillow 版本时才需要）
#   --prune     顺手删掉本次没引用到的旧图（配合 --rebuild 用来清历史残留）
#   --portrait / --landscape / --q   竖版宽、横版宽、WebP 质量
#
# 和 压缩上线.py 的区别：那边把图继续焊在 HTML 里（单文件、但 33MB）,
# 这边把每张图写成独立文件，HTML 只留 assets/img/xxx.webp 这样的路径。
# 好处：首屏只下几 MB，滚动到哪张拉哪张，二次访问走单文件缓存。

import re, base64, io, os, sys, hashlib
from PIL import Image

opts = {'icon': 170, 'portrait': 600, 'landscape': 760, 'q': 80,
        'rebuild': False, 'prune': False}
pos = []
i = 1
argv = sys.argv
while i < len(argv):
    a = argv[i]
    if a == '--rebuild':
        opts['rebuild'] = True
    elif a == '--prune':
        opts['prune'] = True
    elif a in ('--icon', '--portrait', '--landscape', '--q'):
        opts[a[2:]] = int(argv[i + 1]); i += 1
    elif a.startswith('--'):
        print('未知参数', a); sys.exit(1)
    else:
        pos.append(a)
    i += 1

if len(pos) < 2:
    print("用法：python 拆图上线.py <源文件.html> <线上目录> [--rebuild --prune --portrait 520 --landscape 640 --q 74]")
    sys.exit(1)

SRC, ROOT = pos[0], pos[1]
OUT_HTML = os.path.join(ROOT, "index.html")
ASSET_DIR = os.path.join(ROOT, "assets", "img")
REL_PREFIX = "assets/img/"

raw = open(SRC, "rb").read().decode("utf-8")
pat = re.compile(r"data:image/([a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=]+)")

EXT = {"jpeg": "jpg", "jpg": "jpg", "png": "png", "gif": "gif", "webp": "webp", "svg+xml": "svg"}


def target_width(w, h):
    # 方形图＝图标，页面最大显示 86px
    if abs(w - h) <= 2 and w <= 400:
        return opts['icon']
    # 竖版海报：弹窗侧栏最大 380px 宽
    if h > w:
        return opts['portrait']
    # 横版海报 / banner
    return opts['landscape']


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
            im.save(buf, "WEBP", quality=opts['q'], method=6)
            cand = buf.getvalue()
            if len(cand) < len(data):
                return "webp", cand
    return EXT.get(low, "bin"), data


os.makedirs(ASSET_DIR, exist_ok=True)

mapping = {}      # 原 base64 -> assets/img/xxx
files = {}        # 文件名 -> 字节数
created = reused = 0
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
        if (not opts['rebuild']) and os.path.exists(p):
            reused += 1          # 老图已在库里，原样留着，不再写一遍
            files[name] = os.path.getsize(p)
        else:
            with open(p, "wb") as fh:
                fh.write(out)
            created += 1
            files[name] = len(out)
    mapping[b64] = REL_PREFIX + name


def repl(m):
    path = mapping.get(m.group(2))
    return path if path else m.group(0)


new_html = pat.sub(repl, raw)
open(OUT_HTML, "wb").write(new_html.encode("utf-8"))

pruned = 0
if opts['prune']:
    keep = set(files)
    for f in os.listdir(ASSET_DIR):
        if f.endswith((".webp", ".jpg", ".png", ".gif", ".svg", ".bin")) and f not in keep:
            os.remove(os.path.join(ASSET_DIR, f))
            pruned += 1

left = new_html.count("data:image/")
print(f"唯一图 {len(files)} 张（WebP {conv}，原样 {kept}）｜新写入 {created}｜复用 {reused}｜清理 {pruned}")
print(f"图片共 {sum(files.values())/1048576:.1f} MB（源 base64 {before/1048576:.1f} MB）")
print(f"index.html {len(new_html.encode('utf-8'))/1048576:.2f} MB")
print(f"剩余内嵌图 {left} 处")
if created == 0 and pruned == 0:
    print("这次没有新图要传：图片库没变，只有 index.html 会更新。")
