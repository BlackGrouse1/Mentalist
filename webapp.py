import csv
import hashlib
import json
from typing import Literal

import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from llm.local import analyze, models
from search.records import ROOT, investigate
from search.summary import summarize

router = APIRouter()


@router.get("/")
def home():
    return FileResponse(ROOT / "frontend/index.html")


@router.get("/logo.png")
def logo():
    return FileResponse(ROOT / "images/logo.png")


class Query(BaseModel):
    mode: Literal["name", "username"]
    value: str = Field(min_length=1, max_length=120)
    demo: bool = False
    source: Literal["all", "profiles", "athletes", "olympiads"] = "all"


@router.post("/records")
def records(query: Query):
    try:
        result = investigate(ROOT / ("examples" if query.demo else "private"),
                             source=query.source, **{query.mode: query.value})
    except (ValueError, OSError, csv.Error) as exc:
        raise HTTPException(422, str(exc)) from exc
    for node in result["nodes"]:
        node["has_avatar"] = bool(node.get("digest"))
        for field in ("html", "avatar", "digest", "pixels"):
            node.pop(field, None)
    result["revision"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    return result


@router.get("/models")
def local_models():
    try:
        return {"models": models()}
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(503, "Ollama недоступна. Запустите её и обновите список.") from exc


class OnlineRecord(BaseModel):
    site: str = Field(max_length=100)
    description: str = Field(default="", max_length=1000)
    url: str = Field(max_length=2048)
    image_ref: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")


class Review(Query):
    revision: str | None = None
    matches: list[OnlineRecord] = Field(default_factory=list, max_length=500)
    exclude: set[str] = Field(default_factory=set, max_length=700)


def selected(query):
    graph = records(query)
    if query.revision and query.revision != graph["revision"]:
        raise HTTPException(409, "Записи изменились. Повторите поиск, чтобы обновить граф.")
    if query.matches and (query.mode != "username" or query.demo):
        raise HTTPException(422, "Онлайн-результаты доступны только для поиска по нику")
    for index, item in enumerate(query.matches):
        graph["nodes"].append(dict(id=f"web{index}", source="Sherlock", online=True,
                                   username=query.value.lstrip("@"), name="", **item.model_dump()))
    graph["nodes"] = [n for n in graph["nodes"] if n["id"] not in query.exclude]
    graph["edges"] = [edge for edge in graph["edges"]
                      if not query.exclude.intersection((edge["from"], edge["to"]))]
    return graph


@router.post("/review")
def review(query: Review):
    graph = selected(query)
    return summarize(graph["nodes"], graph["edges"])


class Analysis(Review):
    model: str = Field(pattern=r"^[a-zA-Z0-9_./:-]{1,100}$")
    question: str = Field(max_length=500, default="")


@router.post("/analysis")
def analysis(query: Analysis):
    graph = selected(query)
    try:
        return {"answer": analyze(graph, query.model, query.question)}
    except requests.RequestException as exc:
        raise HTTPException(503, "Проверьте Ollama и название модели.") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
