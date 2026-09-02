"""图片验证码：Pillow 生成 + 内存缓存，一次性使用，不区分大小写。"""
import io
import random
import string
import time

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from app.core.config import settings

# 内存验证码缓存：{code: expire_ts}
_store = {}

_CHARS = string.ascii_uppercase + string.digits


def _random_code(length=None):
    length = length or settings.CAPTCHA_LENGTH
    return "".join(random.choice(_CHARS) for _ in range(length))


def make_code(length=None):
    """生成验证码文本并缓存。返回验证码文本。"""
    code = _random_code(length)
    _store[code.upper()] = time.time() + settings.CAPTCHA_EXPIRE_SECONDS
    return code


def check_code(input_code: str) -> bool:
    """校验验证码（一次使用，不区分大小写）。"""
    if not input_code:
        return False
    # 测试环境固定验证码
    if settings.FIXED_CAPTCHA:
        if input_code.strip().lower() == settings.FIXED_CAPTCHA.lower():
            return True
        return False

    key = input_code.strip().upper()
    now = time.time()
    expire_ts = _store.get(key)
    _store.pop(key, None)  # 一次性使用
    if expire_ts is None:
        return False
    if expire_ts < now:
        return False
    return True


def _get_font(size):
    candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/verdana.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def generate_image(code: str) -> bytes:
    """根据验证码文本生成 PNG 图片字节。"""
    width, height = settings.CAPTCHA_WIDTH, settings.CAPTCHA_HEIGHT
    image = Image.new("RGB", (width, height), (245, 246, 247))
    draw = ImageDraw.Draw(image)
    font = _get_font(26)

    # 背景噪点线
    for _ in range(6):
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        draw.line((x1, y1, x2, y2), fill=(230, 230, 235), width=2)

    x = 12
    for ch in code:
        color = (random.randint(60, 160), random.randint(60, 160), random.randint(60, 160))
        draw.text((x, 6), ch, font=font, fill=color)
        x += random.randint(24, 28)

    # 噪点
    for _ in range(80):
        draw.point(
            (random.randint(0, width), random.randint(0, height)),
            fill=(random.randint(120, 200),) * 3,
        )

    image = image.filter(ImageFilter.SMOOTH)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def gc():
    """清理过期验证码。"""
    now = time.time()
    for key in list(_store.keys()):
        if _store[key] < now:
            _store.pop(key, None)
