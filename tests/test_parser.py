"""Проверки разбора страницы и отбора объявлений на тестовых страницах."""

from pathlib import Path

import pytest

from avito_parser.models import Listing
from avito_parser.parse import parse_page, parse_price
from avito_parser.select import matches_article, select_cheapest

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
ARTICLE = "223112R020"


def load(name: str):
    return parse_page((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2\u00a0643\u00a0\u20bd", 2643),
        ("2\u202f100\u202f\u20bd", 2100),
        ("от 1 500 \u20bd", 1500),
        ("Договорная", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_price(text, expected):
    assert parse_price(text) == expected


def test_blocked_page_is_not_search_page():
    page = load("blocked.html")
    assert page.is_search_page is False


def test_empty_search_page_has_no_listings():
    page = load("serp_empty.html")
    assert page.is_search_page is True
    assert page.listings == []


def test_listings_from_other_regions_are_not_parsed():
    """Карточки вне контейнера выдачи относятся к другим регионам."""
    page = load(f"serp_{ARTICLE}.html")
    assert len(page.listings) == 10
    assert all("sankt-peterburg" not in listing.url for listing in page.listings)


def test_missing_fields_do_not_break_parsing():
    page = load(f"serp_{ARTICLE}.html")
    by_id = {listing.item_id: listing for listing in page.listings}
    assert by_id["1000000005"].price is None      # цена «Договорная»
    assert by_id["1000000007"].condition is None  # бейдж состояния отсутствует
    assert by_id["1000000008"].location == ""     # город не указан


def test_selection_keeps_five_cheapest_in_ascending_order():
    page = load(f"serp_{ARTICLE}.html")
    chosen = select_cheapest(page.listings, ARTICLE)
    assert [listing.price for listing in chosen] == [2100, 2643, 2900, 3200, 5900]


def test_selection_drops_used_bait_and_priceless_listings():
    page = load(f"serp_{ARTICLE}.html")
    ids = {listing.item_id for listing in select_cheapest(page.listings, ARTICLE)}
    assert "1000000004" not in ids  # состояние «Б/у»
    assert "1000000003" not in ids  # чужой артикул в параметрах
    assert "1000000005" not in ids  # цена не числом


def test_duplicate_listing_appears_once():
    page = load(f"serp_{ARTICLE}.html")
    ids = [listing.item_id for listing in select_cheapest(page.listings, ARTICLE)]
    assert ids.count("1000000001") == 1


def test_fewer_than_five_suitable_listings_are_all_kept():
    page = load("serp_233002F700.html")
    chosen = select_cheapest(page.listings, "233002F700")
    assert [listing.price for listing in chosen] == [38000, 42500]


def listing_with(title: str, sp_params: str = "") -> Listing:
    return Listing(
        item_id="1",
        title=title,
        price=1000,
        location="Москва",
        condition=None,
        url="https://www.avito.ru/moskva/zapchasti_i_aksessuary/obyavlenie_1",
        sp_params=sp_params,
    )


@pytest.mark.parametrize(
    "title",
    ["Прокладка 22311-2R020", "Прокладка '223112r020", "прокладка гбц 223112 R020"],
)
def test_article_matches_despite_separators_and_case(title):
    assert matches_article(listing_with(title), ARTICLE)


def test_listing_with_other_article_does_not_match():
    assert not matches_article(
        listing_with("Автозапчасти на KIA carnival KA4", sp_params="55121R0000"), ARTICLE
    )
