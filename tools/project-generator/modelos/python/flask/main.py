from flask import Flask

app = Flask(__name__)


@app.get("/")
def hello() -> dict[str, str]:
    return {"message": "Hello, world!"}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
