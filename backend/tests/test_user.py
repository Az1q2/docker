import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from user_backend.__main__ import app
from user_backend.db import Database
from user_backend.db.initdb import initdb
from user_backend.models.user import User

client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Создаёт таблицы в БД перед запуском тестов."""
    initdb()


@pytest.fixture()
def seeded_users():
    """Очищает таблицу пользователей и добавляет двух тестовых пользователей."""
    with Database() as db:
        db.execute(delete(User))
        ivan = User(name="Ivan Ivanov", age=25, male=True)
        petr = User(name="Petr Petrov", age=30, male=True)
        db.add_all([ivan, petr])
        db.flush()
        users = [
            {"id": ivan.id, "name": ivan.name, "age": ivan.age, "male": ivan.male},
            {"id": petr.id, "name": petr.name, "age": petr.age, "male": petr.male},
        ]
    return users


def test_get_existed_user(seeded_users):
    """Получение существующего пользователя."""
    target = seeded_users[0]
    response = client.get(f"/api/v1/users/{target['id']}")
    assert response.status_code == 200
    assert response.json() == target


def test_get_unexisted_user(seeded_users):
    """Получение несуществующего пользователя."""
    response = client.get("/api/v1/users/999999")
    assert response.status_code == 404


def test_get_users(seeded_users):
    """Получение списка всех пользователей."""
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert response.json() == seeded_users


def test_create_user(seeded_users):
    """Создание нового пользователя."""
    payload = {"name": "Anna Smirnova", "age": 22, "male": False}
    response = client.post("/api/v1/users/", json=payload)
    assert response.status_code == 201
    user_id = response.json()
    assert isinstance(user_id, int)

    check = client.get(f"/api/v1/users/{user_id}")
    assert check.status_code == 200
    assert check.json() == {"id": user_id, **payload}


def test_update_user(seeded_users):
    """Обновление данных существующего пользователя."""
    target = seeded_users[0]
    response = client.put(
        f"/api/v1/users/{target['id']}",
        json={"name": "Ivan Updated", "age": 26},
    )
    assert response.status_code == 204

    check = client.get(f"/api/v1/users/{target['id']}")
    assert check.status_code == 200
    assert check.json() == {
        "id": target["id"],
        "name": "Ivan Updated",
        "age": 26,
        "male": target["male"],
    }


def test_update_unexisted_user(seeded_users):
    """Обновление несуществующего пользователя."""
    response = client.put("/api/v1/users/999999", json={"name": "Ghost"})
    assert response.status_code == 404


def test_delete_user(seeded_users):
    """Удаление существующего пользователя."""
    target = seeded_users[1]
    response = client.delete("/api/v1/users", params={"user_id": target["id"]})
    assert response.status_code == 204

    check = client.get(f"/api/v1/users/{target['id']}")
    assert check.status_code == 404


def test_delete_unexisted_user(seeded_users):
    """Удаление несуществующего пользователя."""
    response = client.delete("/api/v1/users", params={"user_id": 999999})
    assert response.status_code == 404
