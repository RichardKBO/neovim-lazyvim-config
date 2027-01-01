from main import app


def test_home() -> None:
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Hello, world!"}
