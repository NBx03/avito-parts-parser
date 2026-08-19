"""Получение HTML страницы выдачи: из сети или из локального файла."""

from dataclasses import dataclass
from pathlib import Path

import requests

from . import config


@dataclass(frozen=True)
class FetchResult:
    """Либо HTML страницы, либо причина, по которой его не удалось получить."""

    html: str | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.html is not None


def fetch_url(url: str, timeout: int = config.REQUEST_TIMEOUT) -> FetchResult:
    """Загрузить страницу выдачи из сети.

    Повторных попыток нет: коды 429 и 403 означают, что Avito ограничил
    доступ, и повтор был бы давлением на защиту.
    """
    try:
        response = requests.get(url, headers=config.HTTP_HEADERS, timeout=timeout)
    except requests.Timeout:
        return FetchResult(error=f"таймаут запроса ({timeout} с)")
    except requests.RequestException as exc:
        return FetchResult(error=f"сетевая ошибка: {type(exc).__name__}")

    if response.status_code != 200:
        return FetchResult(error=f"HTTP {response.status_code}")

    return FetchResult(html=response.text)


def read_file(path: str | Path) -> FetchResult:
    """Прочитать сохранённую страницу выдачи с диска."""
    file_path = Path(path)
    try:
        return FetchResult(html=file_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return FetchResult(error=f"файл не найден: {file_path}")
    except OSError as exc:
        return FetchResult(error=f"ошибка чтения файла: {type(exc).__name__}")
