from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from search.profiles import lookup, platforms
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from webapp import ROOT, router
from fastapi.responses import JSONResponse

import uvicorn

app = FastAPI()

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.include_router(router)
app.mount("/ui", StaticFiles(directory=ROOT / "frontend"), name="ui")

@app.post("/check")
async def check():
    return JSONResponse(status_code=200, content={"status": "working"})

class SearchRequest(BaseModel):
    username: str = Field(pattern=r"^@?[\w.-]{1,64}$")


search_lock = Lock()


@app.get("/sites")
def sites():
    items = platforms()
    return {"total": len(items), "sites": items}


@app.post("/search")
def search(body: SearchRequest):
    username = body.username.removeprefix("@")
    if not username.strip("."):
        raise HTTPException(422, "Некорректный ник")
    if not search_lock.acquire(blocking=False):
        raise HTTPException(429, "Поиск уже выполняется")
    try:
        return lookup(username)
    finally:
        search_lock.release()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--username")
    group.add_argument("--sites", action="store_true")
    args = parser.parse_args()
    if args.sites:
        for item in platforms():
            print(item["site"], item["url"])
    elif args.username is not None:
        try:
            result = search(SearchRequest(username=args.username))
        except (ValueError, HTTPException):
            parser.error("Некорректный ник")
        print("Совпадений по нику:", result["match_count"])
        for match in result["matches"]:
            print(match["site"], match["url"])
        print("Проверены:", ", ".join(result["checked"]))
        print("Ошибки:", ", ".join(e["site"] for e in result["errors"]))
        print("Пропущены:", ", ".join(result["skipped"]))
    else:
        uvicorn.run("main:app", reload=True, host="localhost", port=3000)
