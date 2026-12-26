"""ENTRESSALA option B: regional-first cultural news, announcements and event coverage.
Pure validation/rendering only. Never schedules or publishes anything.
"""
import re
import unicodedata
from PIL import Image, ImageDraw, ImageOps

OPTION_B_FROM = "2026-11-23"
ALLOWED_SCOPES = ("regional", "brasil", "internacional")


def is_option_b_post(post):
    return str(post.get("publish_local_date", "")) >= OPTION_B_FROM


def slide_service(post, slide):
    services = post.get("service_items") or []
    if not services:
        raise ValueError("Verified service_items required for news-first publication")
    if len({s.get("kind") for s in services}) > 1 and "service_index" not in slide:
        raise ValueError("Mixed news/event carousel requires service_index on every slide")
    index = slide.get("service_index", 0)
    if isinstance(index, bool) or not isinstance(index, int) or not (0 <= index < len(services)):
        raise ValueError("Invalid service_index for editorial carousel")
    return services[index]


def validate_news_service(service, caption, post_id, factual_sources, url_validator):
    if service.get("verified") is not True:
        raise ValueError("News item must be independently verified: " + post_id)
    for key in ("when", "topic", "source_name", "source_url"):
        value = str(service.get(key) or "").strip()
        if len(value) < (15 if key in ("topic", "source_url") else 4):
            raise ValueError("News item missing verified " + key + ": " + post_id)
        if unicodedata.normalize("NFKC", value).casefold() not in unicodedata.normalize("NFKC", caption).casefold():
            raise ValueError("Caption omits news " + key + ": " + post_id)
    if not re.search(r"\b20\d{2}\b", str(service["when"])):
        raise ValueError("News must identify a real date/year: " + post_id)
    url_validator(service["source_url"])
    if service["source_url"] not in factual_sources:
        raise ValueError("News source_url missing from factual_sources: " + post_id)


def validate_option_b_post(post):
    if post.get("editorial_scope") not in ALLOWED_SCOPES:
        raise ValueError("Option B requires editorial_scope regional/brasil/internacional: " + post["id"])
    angle = str(post.get("editorial_angle") or "").strip()
    if len(angle) < 18 or len(angle.split()) < 4:
        raise ValueError("Option B requires a specific journalistic editorial_angle: " + post["id"])
    return True


def validate_option_b_slide(post, slide, number):
    service = slide_service(post, slide)
    kind = service["kind"]
    if len(str(slide.get("title") or "").strip()) < 14:
        raise ValueError("News-first cover must contain a concrete headline: " + post["id"])
    if not str(slide.get("eyebrow") or "").strip():
        raise ValueError("News-first image needs an editorial section label: " + post["id"])
    if kind == "news":
        for field in ("subject_label", "news_deck"):
            if not str(slide.get(field) or "").strip():
                raise ValueError("News image lacks " + field + ": " + post["id"])
    else:
        for field in ("venue_label", "ticket_label"):
            if not str(slide.get(field) or "").strip():
                raise ValueError("Visible " + ("VENUE" if field == "venue_label" else "TICKETS") +
                                 " is mandatory on every NEW slide: " + post["id"])
        if kind == "radar":
            date = unicodedata.normalize("NFKD", str(slide["date_label"]).upper()).encode(
                "ascii", "ignore").decode("ascii")
            tickets = unicodedata.normalize("NFKD", str(slide["ticket_label"]).upper()).encode(
                "ascii", "ignore").decode("ascii")
            if "DATAS A ANUNCIAR" not in date or "INGRESSOS AINDA NAO DIVULGADOS" not in tickets:
                raise ValueError("Radar image must show unannounced dates and tickets: " + post["id"])
    if not str(slide.get("link_label") or "").strip():
        raise ValueError("Verified source link label missing on news-first card: " + post["id"])
    return True


# Direcao de arte macia. Fundo cremoso, foto em forma organica, letra de cantos suaves, sem fio e sem preto.
PALETAS = (
    ((255, 241, 219), (255, 205, 176), (150, 42, 72), (90, 37, 64)),
    ((255, 244, 208), (255, 219, 150), (160, 62, 30), (84, 42, 38)),
    ((255, 244, 224), (176, 223, 230), (16, 104, 118), (20, 62, 74)),
    ((255, 240, 228), (246, 190, 196), (156, 40, 76), (86, 34, 60)),
)
MAR = ("RS", "TORRES", "XANGRI", "CAPAO", "CAPÃO", "TRAMANDA", "IMB", "ARROIO DO SAL", "ATLANTIDA", "ATLÂNTIDA", "PORTO ALEGRE")


def _one_line(draw, text, xy, get_font, color, max_width=950, size=30, min_size=20, bold=False, right=False):
    value = str(text).strip()
    if not value:
        raise ValueError("News-first visual has a blank service line")
    for sz in range(size, min_size - 1, -1):
        font = get_font("redonda_forte" if bold else "redonda", sz)
        bb = draw.textbbox((0, 0), value, font=font)
        if bb[2] - bb[0] <= max_width:
            x, y = xy
            draw.text((x - bb[2] if right else x, y), value, font=font, fill=color)
            return
    raise ValueError("News-first line cannot fit at readable size: " + value[:100])


def _headline_lines(draw, text, get_font, max_width=950, room=248):
    for sz in range(94, 51, -2):
        font = get_font("macia", sz)
        lines, current = [], ""
        for word in str(text).strip().split():
            trial = (current + " " + word).strip()
            if current and draw.textbbox((0, 0), trial, font=font)[2] > max_width:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)
        if len(lines) <= 3 and all(draw.textbbox((0, 0), l, font=font)[2] <= max_width for l in lines):
            if len(lines) * int(sz * 1.02) <= room:
                return font, lines
    raise ValueError("News-first headline too long to fit image: " + str(text)[:90])


def _organico(size, raios):
    """Mascara com quatro cantos de raios diferentes, desenhada em dobro para borda lisa."""
    w, h = size[0] * 2, size[1] * 2
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    tl, tr, br, bl = [2 * r for r in raios]
    d.polygon([(tl, 0), (w - tr, 0), (w, tr), (w, h - br), (w - br, h), (bl, h), (0, h - bl), (0, tl)], fill=255)
    for r, cx, cy, a0 in ((tl, tl, tl, 180), (tr, w - tr, tr, 270), (br, w - br, h - br, 0), (bl, bl, h - bl, 90)):
        d.pieslice((cx - r, cy - r, cx + r, cy + r), a0, a0 + 90, fill=255)
    return m.resize(size, Image.Resampling.LANCZOS)


def draw_news_first_card(photo, post, slide, number, total, get_font):
    """Foto autentica em forma organica, titulo grande e servico compacto."""
    service = slide_service(post, slide)
    kind = service["kind"]
    w, h = 1080, 1350
    chave = sum(map(ord, str(post["id"]))) + number
    praia = any(m in str(slide.get("city") or "").upper() for m in MAR)
    claro, fundo, forte, tinta = PALETAS[2] if praia else PALETAS[(0, 1, 3)[chave % 3]]
    im = Image.linear_gradient("L").resize((w, h))
    im = Image.composite(Image.new("RGB", (w, h), fundo), Image.new("RGB", (w, h), claro), im).convert("RGBA")
    if slide.get("asset_type") in ("web_photo", "press_photo"):
        # Foto de imprensa entra inteira, sem corte nem mascara.
        intact = ImageOps.contain(photo.convert("RGB"), (950, 485), Image.Resampling.LANCZOS)
        im.paste(intact, ((w - intact.width) // 2, 177 + (485 - intact.height) // 2))
    else:
        caixa = (970, 600)
        recorte = ImageOps.fit(photo.convert("RGB"), caixa, method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))
        raios = ((300, 90, 300, 90), (90, 300, 90, 300), (300, 300, 80, 80), (80, 80, 300, 80))[chave % 4]
        im.paste(recorte, (55, 122), _organico(caixa, raios))
    d = ImageDraw.Draw(im)
    logo = get_font("macia", 54)
    d.text((62, 34), "Entressala", font=logo, fill=tinta)
    d.text((62 + d.textlength("Entressala", font=logo), 34), ".", font=logo, fill=forte)
    olho = str(slide["eyebrow"]).strip() + ("  {}/{}".format(number, total) if total > 1 else "")
    _one_line(d, olho, (1018, 56), get_font, tinta, max_width=560, size=26, min_size=19, right=True)
    _one_line(d, "{} · {}".format(slide["date_label"], slide["city"]), (65, 740), get_font, forte, size=31, min_size=22, bold=True)
    font, lines = _headline_lines(d, slide["title"], get_font)
    cursor = 778
    for line in lines:
        d.text((62, cursor), line, font=font, fill=tinta)
        cursor += int(font.size * 1.02)
    sub_y = max(960, cursor + 16)
    if sub_y + 40 > 1088:
        raise ValueError("Headline/subtitle overlap with service area: " + post["id"])
    _one_line(d, slide["subtitle"], (65, sub_y), get_font, tinta, size=30, min_size=22)
    if kind == "news":
        rows = (str(slide["subject_label"]), str(slide["news_deck"]), str(slide["link_label"]))
    else:
        rows = (str(slide["venue_label"]), str(slide["ticket_label"]), str(slide["link_label"]))
    painel = Image.new("RGBA", (980, 158), (255, 252, 245, 178))
    im.paste(Image.alpha_composite(im.crop((50, 1092, 1030, 1250)), painel), (50, 1092), _organico((980, 158), (60, 60, 60, 60)))
    d = ImageDraw.Draw(im)
    _one_line(d, rows[0], (88, 1106), get_font, forte, max_width=905, size=30, min_size=20, bold=True)
    _one_line(d, rows[1], (88, 1149), get_font, tinta, max_width=905, size=28, min_size=20)
    _one_line(d, rows[2], (88, 1192), get_font, tinta, max_width=905, size=28, min_size=20)
    _one_line(d, slide["cta_label"] if number == total else "Deslize para ver mais", (65, 1262), get_font, forte, size=28, min_size=20, bold=True)
    label = "Arte" if slide.get("asset_type") == "official_poster" else "Foto"
    credit = "{} {}".format(label, slide.get("photographer") or "autoria não informada")
    if "ARQUIVO" in str(slide.get("context") or "").upper() or slide.get("is_archival"):
        credit += " · arquivo"
    _one_line(d, credit, (65, 1306), get_font, tinta, size=20, min_size=17)
    return im.convert("RGB")
