"""Точка входа: обход артикулов, сборка строк таблицы, запись файла."""

import argparse
import time
from datetime import datetime
from pathlib import Path

from . import config
from .export import write_xlsx
from .fetch import FetchResult, fetch_url, read_file
from .models import ResultRow, RowStatus
from .parse import parse_page
from .query import build_query, build_search_url
from .select import select_cheapest

PAGE_NOT_RECOGNIZED = "страница выдачи не распознана"
NOTHING_FOUND = "выдача пуста"
NOTHING_SUITABLE = "подходящих объявлений нет"


def checked_at_now() -> str:
    """Момент проверки с часовым поясом."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _status_row(article: str, status: RowStatus, checked_at: str, note: str) -> ResultRow:
    """Строка о том, что объявлений по артикулу нет или страница недоступна."""
    return ResultRow(
        article=article,
        query=build_query(article),
        status=status,
        title="",
        price=None,
        location="",
        condition="",
        url="",
        price_rank=None,
        checked_at=checked_at,
        note=note,
    )


def _listing_row(article: str, listing, rank: int, checked_at: str) -> ResultRow:
    return ResultRow(
        article=article,
        query=build_query(article),
        status=RowStatus.OK,
        title=listing.title,
        price=listing.price,
        location=listing.location,
        condition=listing.condition or config.CONDITION_UNKNOWN,
        url=listing.url,
        price_rank=rank,
        checked_at=checked_at,
        note="",
    )


def rows_for_article(article: str, source: FetchResult) -> list[ResultRow]:
    """Строки таблицы по одному артикулу."""
    checked_at = checked_at_now()

    if not source.ok:
        return [_status_row(article, RowStatus.ERROR, checked_at, source.error)]

    page = parse_page(source.html)
    if not page.is_search_page:
        return [_status_row(article, RowStatus.ERROR, checked_at, PAGE_NOT_RECOGNIZED)]

    if not page.listings:
        return [_status_row(article, RowStatus.NOT_FOUND, checked_at, NOTHING_FOUND)]

    chosen = select_cheapest(page.listings, article)
    if not chosen:
        return [_status_row(article, RowStatus.NOT_FOUND, checked_at, NOTHING_SUITABLE)]

    return [
        _listing_row(article, listing, rank, checked_at)
        for rank, listing in enumerate(chosen, start=1)
    ]


def load_page(article: str, live: bool, fixtures_dir: Path) -> FetchResult:
    """Страница выдачи по артикулу: из сети или из сохранённого файла."""
    if live:
        return fetch_url(build_search_url(article))
    return read_file(fixtures_dir / f"serp_{article}.html")


def run(live: bool, fixtures_dir: Path, output: Path) -> list[ResultRow]:
    rows: list[ResultRow] = []
    articles = list(config.ARTICLES)

    for number, article in enumerate(articles):
        if live and number:
            time.sleep(config.REQUEST_DELAY)

        source = load_page(article, live, fixtures_dir)
        article_rows = rows_for_article(article, source)
        rows.extend(article_rows)

        first = article_rows[0]
        if first.status is RowStatus.OK:
            print(f"{article}: отобрано объявлений — {len(article_rows)}")
        else:
            print(f"{article}: {first.status.value} — {first.note}")

    write_xlsx(rows, output)
    print(f"Записано строк: {len(rows)} → {output}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Поиск объявлений Avito по артикулам и выгрузка таблицы."
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="запрашивать Avito по сети вместо разбора сохранённых страниц",
    )
    parser.add_argument(
        "--fixtures",
        type=Path,
        default=Path(config.FIXTURES_DIR),
        help="каталог с сохранёнными страницами выдачи",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(config.OUTPUT_PATH),
        help="файл с результатом",
    )
    arguments = parser.parse_args()
    run(live=arguments.live, fixtures_dir=arguments.fixtures, output=arguments.output)
