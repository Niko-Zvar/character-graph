"""FastAPI-приложение: веб-страница и API."""

import base64
import logging
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from character_graph.analyzer import Graph, analyze, parse_characters
from character_graph.graph import draw_graph
from character_graph.schemas import (
    MAX_TEXT_LENGTH,
    AnalyzeRequest,
    AnalyzeResponse,
    Link,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent
EXAMPLES_DIR = BASE_DIR / "examples"
templates = Jinja2Templates(directory=BASE_DIR / "templates")

MAX_FILE_SIZE = MAX_TEXT_LENGTH * 2

DEFAULT_FORM = {
    "text": (EXAMPLES_DIR / "tale.txt").read_text(encoding="utf-8"),
    "characters": (EXAMPLES_DIR / "characters.txt").read_text(
        encoding="utf-8"
    ),
    "window": "sentence",
    "min_mentions": 1,
    "min_links": 1,
    "top": None,
}

ERRORS = {
    ("text", "string_too_short"): "Введите текст или загрузите TXT-файл",
    ("text", "value_error"): "Введите текст или загрузите TXT-файл",
    ("text", "string_too_long"): "Текст слишком длинный",
    ("characters", "too_short"): "Укажите хотя бы одного персонажа",
}

app = FastAPI(
    title="Character Graph",
    description="Граф персонажей: кто с кем появляется в одном фрагменте.",
    version="1.0.0",
)


def read_upload(file: UploadFile) -> str:
    """Читает TXT-файл в кодировке UTF-8 или Windows-1251."""

    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise ValueError("Файл слишком большой")
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        logger.info("Файл %s не в UTF-8, читаем как cp1251", file.filename)
    try:
        return content.decode("cp1251")
    except UnicodeDecodeError as error:
        raise ValueError(
            "Не удалось прочитать файл. "
            "Поддерживаемые кодировки: UTF-8 и Windows-1251"
        ) from error


def prepare_request(form: dict, file: UploadFile | None) -> AnalyzeRequest:
    """Собирает и проверяет запрос из данных."""

    if file is not None and file.filename:
        form["text"] = read_upload(file)
    data = {**form, "characters": parse_characters(form["characters"])}
    try:
        return AnalyzeRequest(**data)
    except ValidationError as error:
        first = error.errors()[0]
        key = (first["loc"][0], first["type"])
        raise ValueError(ERRORS.get(key, first["msg"])) from error


def run_analysis(request: AnalyzeRequest, source: str) -> Graph:
    """Логирует запрос и запускает анализ."""

    logger.info(
        "Запрос %s: %d символов, %d персонажей, окно %s",
        source,
        len(request.text),
        len(request.characters),
        request.window,
    )
    return analyze(**request.model_dump())


def to_response(result: Graph) -> AnalyzeResponse:
    """Переводит результат анализа в формат ответа API."""

    links = [
        Link(source=source, target=target, weight=weight)
        for (source, target), weight in result.links.items()
    ]
    return AnalyzeResponse(
        fragments=result.fragments,
        characters=result.mentions,
        links=links,
    )


@app.get("/")
def index(request: Request) -> HTMLResponse:
    """Главная страница: форма, заполненная примером."""

    return templates.TemplateResponse(
        request, "index.html", {"form": DEFAULT_FORM}
    )


@app.post("/")
def build_graph_page(
    request: Request,
    text: Annotated[str, Form()] = "",
    characters: Annotated[str, Form()] = "",
    window: Annotated[Literal["sentence", "paragraph"], Form()] = "sentence",
    min_mentions: Annotated[int, Form(ge=1)] = 1,
    min_links: Annotated[int, Form(ge=1)] = 1,
    top: Annotated[int | None, Form(ge=1)] = None,
    file: Annotated[UploadFile | None, File()] = None,
) -> HTMLResponse:
    """Обрабатывает форму и показывает граф с таблицами."""

    form = {
        "text": text,
        "characters": characters,
        "window": window,
        "min_mentions": min_mentions,
        "min_links": min_links,
        "top": top,
    }

    try:
        analyze_request = prepare_request(form, file)
    except ValueError as error:
        logger.warning("Некорректный ввод: %s", error)
        return templates.TemplateResponse(
            request,
            "index.html",
            {"form": form, "error": str(error)},
            status_code=400,
        )

    result = run_analysis(analyze_request, "со страницы")
    context = {"form": form, "result": result}
    if result.mentions:
        image = draw_graph(result)
        context["image"] = base64.b64encode(image).decode("ascii")
    return templates.TemplateResponse(request, "index.html", context)


@app.get("/health")
def health() -> dict[str, str]:
    """Проверка, что сервис запущен."""

    return {"status": "ok"}


@app.post("/api/analyze")
def api_analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    """Возвращает граф персонажей в формате JSON."""

    logger.info(
        "Запрос к API: %d символов, %d персонажей",
        len(request.text),
        len(request.characters),
    )
    return to_response(run_analysis(request, "к API"))
