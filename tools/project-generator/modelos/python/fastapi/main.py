from fastapi import FastAPI

app = FastAPI(title="Example API")


@app.get("/")
def hello() -> dict[str, str]:
    return {"message": "Hello, world!"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
