"""使用 TEST_POSTGRESQL_URL 指向可创建临时 schema 的 PostgreSQL 测试库。"""

import os
from uuid import uuid4

import pytest
from pydantic import SecretStr
from sqlalchemy import create_engine, func, insert, select
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from app.config import settings
from app.core.runtime import initialize_database_schema, reset_local_state
from app.core.security import verify_password
from app.models import Base, Category, Permission, Resource, RolePermission, User
from scripts.import_sqlite import import_sqlite


@pytest.fixture
def postgres_url(monkeypatch):
    url = os.getenv("TEST_POSTGRESQL_URL")
    if not url:
        pytest.skip("未配置 TEST_POSTGRESQL_URL")
    engine = create_engine(url)
    schema = f"test_{uuid4().hex}"
    with engine.begin() as conn:
        conn.execute(CreateSchema(schema))
    try:
        scoped = engine.url.update_query_dict({"options": f"-csearch_path={schema}"})
        monkeypatch.setattr(settings, "database_url", scoped.render_as_string(hide_password=False))
        yield scoped
    finally:
        with engine.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))
        engine.dispose()


@pytest.mark.asyncio
async def test_fresh_postgresql_and_restart(postgres_url, monkeypatch):
    engine = create_async_engine(postgres_url)
    monkeypatch.setattr(settings, "initial_admin_email", "admin@example.org")
    monkeypatch.setattr(settings, "initial_admin_password", SecretStr(""))
    with pytest.raises(RuntimeError, match="INITIAL_ADMIN_PASSWORD"):
        async with engine.begin() as conn:
            await initialize_database_schema(conn)
    password = "test-password-for-first-start"
    monkeypatch.setattr(settings, "initial_admin_password", SecretStr(password))
    async with engine.begin() as conn:
        await initialize_database_schema(conn)
        await conn.execute(
            RolePermission.__table__.delete().where(
                RolePermission.role == "teacher", RolePermission.permission_id == 23
            )
        )

    monkeypatch.setattr(settings, "initial_admin_password", SecretStr(""))
    async with engine.begin() as conn:
        await initialize_database_schema(conn)
        admin = (await conn.execute(select(User.email, User.role, User.password_hash))).one()
        assert admin.email == "admin@example.org" and admin.role == "admin"
        assert verify_password(password, admin.password_hash)
        assert await conn.scalar(select(func.count(Category.id))) == 6
        assert await conn.scalar(select(func.count(Permission.id))) == 19
        assert await conn.scalar(select(func.count(RolePermission.id))) == 32
    await engine.dispose()
    with pytest.raises(RuntimeError, match="SQLite"):
        reset_local_state()


def test_postgresql_import_and_sequence(postgres_url, tmp_path):
    path = tmp_path / "windows-local.db"
    source = create_engine(f"sqlite:///{path}")
    with source.begin() as conn:
        Base.metadata.create_all(conn)
        conn.execute(insert(User).values(id=11, username="old", email="old@example.org", password_hash="original"))
        conn.execute(insert(Resource).values(
            id=19, course_id=1, chapter_id=1, title="视频", file_size=5 * 1024**3,
            file_url="http://localhost:8000/uploads/lesson.mp4",
        ))
    source.dispose()
    assert import_sqlite(path) == 2
    with pytest.raises(RuntimeError, match="已有表"):
        import_sqlite(path)
    engine = create_engine(postgres_url)
    with engine.begin() as conn:
        resource = conn.execute(select(Resource.file_url, Resource.file_size)).one()
        assert resource == ("/uploads/lesson.mp4", 5 * 1024**3)
        user = conn.execute(select(User.password_hash, User.created_at)).one()
        assert user.password_hash == "original" and user.created_at.tzinfo is not None
        result = conn.execute(insert(User).values(username="new", email="new@example.org", password_hash="new"))
        assert result.inserted_primary_key == (12,)
    engine.dispose()
