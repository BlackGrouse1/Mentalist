from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins= ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.post("/check")
async def check():
    return JSONResponse(status_code=200, content={"status": "working"})

if __name__ == "__main__":
    uvicorn.run("main:app", reload=True, host="localhost", port=3000)