"""Отбор объявлений: фильтры, дедупликация, сортировка, пятёрка дешёвых."""

import re

from . import config
from .models import Listing
from .parse import CONDITION_USED

NON_ALPHANUMERIC = re.compile(r"[^0-9A-ZА-Я]")

# Продавцы пишут артикул то латиницей, то кириллицей: «223112Р020» и
# «223112R020» на вид одинаковы. Приводим похожие буквы к латинице.
HOMOGLYPHS = str.maketrans("АВЕКМНОРСТХУ", "ABEKMHOPCTXY")


def normalize(value: str) -> str:
    """Строка без разделителей и регистра, с латинскими буквами вместо похожих."""
    return NON_ALPHANUMERIC.sub("", value.upper()).translate(HOMOGLYPHS)


def matches_article(listing: Listing, article: str) -> bool:
    """Встречается ли артикул в заголовке или в параметрах товара."""
    haystack = normalize(f"{listing.title} {listing.sp_params}")
    return normalize(article) in haystack


def is_new(listing: Listing) -> bool:
    """Новое ли объявление.

    Отбрасываются только явно бывшие в употреблении. Если состояние в
    карточке не показано, объявление остаётся: выдача запрошена с фильтром
    по новым, а бейдж состояния Avito выводит не везде.
    """
    return listing.condition != CONDITION_USED


def is_suitable(listing: Listing, article: str) -> bool:
    """Проходит ли объявление все условия отбора."""
    if listing.price is None:
        return False
    if not is_new(listing):
        return False
    if config.REQUIRE_ARTICLE_MATCH and not matches_article(listing, article):
        return False
    return True


def deduplicate(listings: list[Listing]) -> list[Listing]:
    """Убрать повторы одного объявления, сохранив порядок."""
    seen: set[str] = set()
    unique = []
    for listing in listings:
        if listing.item_id in seen:
            continue
        seen.add(listing.item_id)
        unique.append(listing)
    return unique


def select_cheapest(
    listings: list[Listing], article: str, top_n: int = config.TOP_N
) -> list[Listing]:
    """Самые дешёвые подходящие объявления по артикулу, от меньшей цены к большей."""
    suitable = [listing for listing in listings if is_suitable(listing, article)]
    suitable.sort(key=lambda listing: listing.price)
    return deduplicate(suitable)[:top_n]
