"""Разбор страницы выдачи Avito: карточки объявлений и вид самой страницы."""

import re
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup, Tag

from . import config
from .models import Listing

# Контейнер результатов поиска по выбранному региону. Объявления из других
# регионов Avito выводит на той же странице, но за пределами контейнера,
# поэтому регион фильтруется структурно: берём только то, что внутри.
SERP_SELECTOR = '[data-marker="catalog-serp"]'
ITEM_SELECTOR = '[data-marker="item"]'
TITLE_SELECTOR = '[data-marker="item-title"]'
PRICE_META_SELECTOR = 'meta[itemprop="price"]'
PRICE_TEXT_SELECTOR = '[data-marker="item-price"]'
LOCATION_SELECTOR = '[data-marker="item-location"]'
PARAMS_SELECTOR = '[data-marker="item-sp-params"]'

CONDITION_NEW = "Новое"
CONDITION_USED = "Б/у"
CONDITION_VALUES = (CONDITION_NEW, CONDITION_USED)

# Пробелы в цене — неразрывные, обычный и узкий.
NON_DIGITS = re.compile(r"[^\d]")
DIGITS = re.compile(r"\d+")


@dataclass(frozen=True)
class ParsedPage:
    """Результат разбора страницы.

    is_search_page равно False, когда контейнера выдачи на странице нет:
    так выглядит заглушка антибота или страница с ошибкой. Пустой список
    объявлений при is_search_page равном True — это выдача без результатов.
    """

    is_search_page: bool
    listings: list[Listing]


def parse_price(text: str | None) -> int | None:
    """Целое число рублей из текста цены или None, если числа в нём нет."""
    if not text:
        return None
    match = DIGITS.search(NON_DIGITS.sub("", text) or "")
    return int(match.group()) if match else None


def _clean_url(href: str) -> str:
    """Абсолютная ссылка без служебных параметров показа выдачи."""
    absolute = urljoin(config.BASE_URL, href)
    parts = urlsplit(absolute)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def _text(card: Tag, selector: str) -> str:
    element = card.select_one(selector)
    return element.get_text(strip=True) if element else ""


def _parse_condition(card: Tag) -> str | None:
    """Состояние из бейджа карточки.

    Бейдж ищется по тексту, а не по data-marker: у Avito в маркере зашит
    числовой идентификатор параметра, свой для каждой категории.
    """
    for element in card.select("div, span, p"):
        value = element.get_text(strip=True)
        if value in CONDITION_VALUES:
            return value
    return None


def _parse_price(card: Tag) -> int | None:
    """Цена из машиночитаемого атрибута, при его отсутствии — из текста."""
    meta = card.select_one(PRICE_META_SELECTOR)
    if meta and meta.get("content"):
        price = parse_price(meta["content"])
        if price is not None:
            return price
    return parse_price(_text(card, PRICE_TEXT_SELECTOR))


def _parse_card(card: Tag) -> Listing | None:
    """Объявление из карточки или None, если это не карточка объявления."""
    item_id = card.get("data-item-id")
    link = card.select_one(f"a{TITLE_SELECTOR}")
    if not item_id or not link or not link.get("href"):
        return None

    return Listing(
        item_id=str(item_id),
        title=link.get_text(strip=True),
        price=_parse_price(card),
        location=_text(card, LOCATION_SELECTOR),
        condition=_parse_condition(card),
        url=_clean_url(link["href"]),
        sp_params=_text(card, PARAMS_SELECTOR),
    )


def parse_page(html: str) -> ParsedPage:
    """Разобрать страницу выдачи."""
    soup = BeautifulSoup(html, "lxml")
    serp = soup.select_one(SERP_SELECTOR)
    if serp is None:
        return ParsedPage(is_search_page=False, listings=[])

    listings = [
        listing
        for listing in (_parse_card(card) for card in serp.select(ITEM_SELECTOR))
        if listing is not None
    ]
    return ParsedPage(is_search_page=True, listings=listings)
