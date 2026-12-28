"""Фикстуры тестов бэкенда.

Тесты с базой удаляют схемы auth и public, сбрасывают историю операций.
Фикстура guard проверяет только WALLET_ALLOW_DESTRUCTIVE_TESTS.
В заданиях курса явно установите 0 до запуска pytest. Значение 1
допустимо лишь с отдельной одноразовой базой для DATABASE_URL и
READONLY_DATABASE_URL и новыми временными путями OPERATION_VIEW_PATH
и CREDENTIALS_OUT. Сам guard адреса и пути не проверяет.

Флаг спрашивает только фикстура `guard`, а её тянут за собой фикстуры базы.
Тесты, которые базы не касаются, идут без флага и без Postgres.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

TEST_COHORT_SIZE = 3


@pytest.fixture(scope="session")
def guard() -> None:
    if os.getenv("WALLET_ALLOW_DESTRUCTIVE_TESTS") != "1":
        pytest.skip(
            "Разрушительные тесты выключены. Условия изоляции базы и файлов "
            "см. в начале tests/conftest.py и в корневом README.md."
        )


@pytest.fixture(scope="session")
def credentials(guard):
    from tools.seed_demo import seed

    return seed(TEST_COHORT_SIZE)


@pytest.fixture(scope="session")
def client(credentials):
    from fastapi.testclient import TestClient

    from wallet.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture()
def student(credentials):
    """Первый демо-аккаунт из набора."""
    return credentials[0]


@pytest.fixture()
def token(client, student) -> str:
    response = client.post(
        "/api/auth/login", json={"login": student.login, "password": student.password}
    )
    assert response.status_code == 200, response.text
    return response.json()["token"]


@pytest.fixture()
def headers(token) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def db(guard):
    from wallet.db import engine

    with engine.begin() as conn:
        yield conn
