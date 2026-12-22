# ==========================================
# BITTRADO IMAGE GENERATOR
# ==========================================

import os

from PIL import Image, ImageDraw, ImageFont


IMAGE_DIRECTORY = "generated_images"


def get_font(size):

    font_paths = [
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]

    for path in font_paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue

    return ImageFont.load_default()


def create_market_graphic(
    title,
    category="MARKET UPDATE",
    subtitle="BITTRADO"
):

    os.makedirs(IMAGE_DIRECTORY, exist_ok=True)

    width = 1200
    height = 675

    image = Image.new(
        "RGB",
        (width, height),
        "#101010"
    )

    draw = ImageDraw.Draw(image)

    # Background design
    draw.rectangle(
        (0, 0, width, 18),
        fill="#C62828"
    )

    draw.rectangle(
        (0, 540, width, height),
        fill="#191919"
    )

    # Brand
    draw.text(
        (70, 65),
        "BITTRADO",
        font=get_font(55),
        fill="#FFFFFF"
    )

    draw.text(
        (70, 165),
        category.upper(),
        font=get_font(30),
        fill="#D32F2F"
    )

    # News title
    max_width = 1050
    words = title.split()
    lines = []
    current_line = ""

    for word in words:

        test_line = (
            f"{current_line} {word}".strip()
        )

        if draw.textbbox(
            (0, 0),
            test_line,
            font=get_font(42)
        )[2] <= max_width:

            current_line = test_line

        else:

            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    y = 270

    for line in lines[:4]:

        draw.text(
            (70, y),
            line,
            font=get_font(42),
            fill="#FFFFFF"
        )

        y += 65

    draw.text(
        (70, 580),
        subtitle,
        font=get_font(28),
        fill="#BDBDBD"
    )

    image_path = os.path.join(
        IMAGE_DIRECTORY,
        "market_update.png"
    )

    image.save(image_path, quality=95)

    return image_path
