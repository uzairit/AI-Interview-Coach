import pytest

from app.db.session import sqlalchemy_database_url


@pytest.mark.parametrize(
    ("database_url", "expected"),
    [
        (
            "postgres://user:pass@db.example.com:5432/app",
            "postgresql+psycopg://user:pass@db.example.com:5432/app",
        ),
        (
            "postgresql://user:pass@db.example.com:5432/app",
            "postgresql+psycopg://user:pass@db.example.com:5432/app",
        ),
        ("sqlite:///./ai_interview.db", "sqlite:///./ai_interview.db"),
    ],
)
def test_sqlalchemy_database_url_supports_postgresql_driver(database_url, expected):
    assert sqlalchemy_database_url(database_url) == expected
