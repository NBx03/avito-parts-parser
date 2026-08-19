"""Модели данных: объявление из выдачи и строка итоговой таблицы."""

from dataclasses import dataclass
from enum import Enum


class RowStatus(str, Enum):
    """Статус строки в итоговой таблице."""

    OK = "ок"
    NOT_FOUND = "не найдено"
    ERROR = "ошибка"


@dataclass(frozen=True)
class Listing:
    """Объявление, как оно прочитано со страницы выдачи, до фильтрации.

    Цена равна None, если она не указана или указана текстом («Договорная»).
    Состояние равно None, если в карточке выдачи оно не показано.
    Поле sp_params — параметры товара из карточки, куда Avito выводит
    OEM-номер; по нему проверяется совпадение с искомым артикулом.
    """

    item_id: str
    title: str
    price: int | None
    location: str
    condition: str | None
    url: str
    sp_params: str = ""


@dataclass(frozen=True)
class ResultRow:
    """Строка итоговой таблицы: объявление, «не найдено» или «ошибка»."""

    article: str
    query: str
    status: RowStatus
    title: str
    price: int | None
    location: str
    condition: str
    url: str
    price_rank: int | None
    checked_at: str
    note: str
