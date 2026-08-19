"""Формирование поискового запроса и адреса выдачи Avito."""

from urllib.parse import urlencode

from . import config


def build_query(article: str) -> str:
    """Строка поиска по артикулу.

    Наименование товара в запрос не добавляется: артикул однозначен,
    а лишние слова подмешивают в выдачу другие артикулы.
    """
    return article.strip()


def build_search_url(article: str) -> str:
    """Адрес выдачи: регион и категория в пути, фильтры и сортировка в параметрах."""
    params = {
        "q": build_query(article),
        **config.CONDITION_PARAM,
        **config.SORT_PARAM,
    }
    path = f"{config.BASE_URL}/{config.REGION_SLUG}/{config.CATEGORY_SLUG}"
    return f"{path}?{urlencode(params)}"
