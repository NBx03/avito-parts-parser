"""Запись итоговой таблицы в xlsx."""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from .models import ResultRow, RowStatus

# Столбцы в порядке из задания; статус и примечание добавлены в конец,
# чтобы не смещать перечисленные там поля.
COLUMNS: tuple[tuple[str, str, int], ...] = (
    ("Искомый артикул", "article", 18),
    ("Поисковый запрос", "query", 18),
    ("Заголовок", "title", 52),
    ("Цена", "price", 12),
    ("Город или регион", "location", 22),
    ("Состояние", "condition", 26),
    ("Ссылка на объявление", "url", 62),
    ("Место по цене", "price_rank", 14),
    ("Дата и время проверки", "checked_at", 22),
    ("Статус", "status", 14),
    ("Примечание", "note", 34),
)

PRICE_FORMAT = "# ##0"


def write_xlsx(rows: list[ResultRow], path: str | Path) -> Path:
    """Записать строки в книгу Excel: одна строка на одно объявление."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Объявления"

    for column_index, (header, _, width) in enumerate(COLUMNS, start=1):
        cell = sheet.cell(row=1, column=column_index, value=header)
        cell.font = Font(bold=True)
        sheet.column_dimensions[get_column_letter(column_index)].width = width

    for row_index, row in enumerate(rows, start=2):
        for column_index, (_, field, _) in enumerate(COLUMNS, start=1):
            value = getattr(row, field)
            if isinstance(value, RowStatus):
                value = value.value
            cell = sheet.cell(row=row_index, column=column_index, value=value)
            if field == "price" and value is not None:
                cell.number_format = PRICE_FORMAT

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    output_path = Path(path)
    workbook.save(output_path)
    return output_path
