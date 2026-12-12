"""Windows SQLite 备份导入测试。"""

from datetime import date, datetime

import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import NoSuchTableError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    Base,
    CaptchaRecord,
    EmailCode,
    Permission,
    RefreshToken,
    Resource,
    RolePermission,
    StudentDailyLearningStats,
    User,
)
from scripts.import_sqlite import copy_tables, import_sqlite


@pytest.mark.parametrize("legacy", [True, False])
def test_copy_tables_preserves_business_data_without_auth_state(tmp_path, legacy):
    path = tmp_path / "本地备份 windows.db"
    source = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(source)
    timestamp = datetime(2026, 5, 8, 12, 30)
    with Session(source) as session:
        session.add_all([
            User(id=15, username="student", email="s@example.com", password_hash="test"),
            Permission(id=1, name="子", code="child", parent_id=2),
            Permission(id=2, name="父", code="parent"),
            RolePermission(role="student", permission_id=1),
            Resource(
                course_id=1, chapter_id=2, title="课件", file_name="课件.pdf",
                file_url="http://localhost:8000/uploads/test.pdf", is_free=True, created_at=timestamp,
            ),
            StudentDailyLearningStats(user_id=15, stat_date=date(2026, 5, 8)),
            RefreshToken(token="old", user_id=15, expires_at=timestamp),
            EmailCode(email="s@example.com", code="test", expires_at=timestamp),
            CaptchaRecord(captcha_key="key", captcha_text="test", image_base64="", expires_at=timestamp),
        ])
        session.commit()
    if legacy:
        with source.begin() as conn:
            conn.exec_driver_sql("ALTER TABLE resources DROP COLUMN file_name")

    backup = path.read_bytes()
    with create_engine("sqlite://").begin() as target:
        target.exec_driver_sql("PRAGMA foreign_keys=ON")
        assert copy_tables(path, target) == 6
        assert target.execute(select(User.id, User.password_hash)).one() == (15, "test")
        assert target.scalar(select(Permission.parent_id).where(Permission.id == 1)) == 2
        assert target.scalar(select(RolePermission.permission_id)) == 1
        assert target.scalar(select(StudentDailyLearningStats.stat_date)) == timestamp.date()
        resource = target.execute(Resource.__table__.select()).one()
        assert resource.file_name == (None if legacy else "课件.pdf")
        assert resource.file_url == "/uploads/test.pdf"
        assert resource.created_at == timestamp
        assert resource.is_free is True
        for model in (RefreshToken, EmailCode, CaptchaRecord):
            assert target.scalar(select(model.id)) is None
    assert path.read_bytes() == backup


def test_import_rejects_non_postgres_target(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_url", "sqlite:///:memory:")
    with pytest.raises(RuntimeError, match="postgresql"):
        import_sqlite(tmp_path / "windows-local.db")


def test_copy_tables_refuses_existing_tables(tmp_path):
    with create_engine("sqlite://").begin() as target:
        User.__table__.create(target)
        with pytest.raises(RuntimeError, match="已有表"):
            copy_tables(tmp_path / "windows-local.db", target)
        assert inspect(target).get_table_names() == ["users"]


def test_incomplete_backup_rolls_back_schema(tmp_path):
    path = tmp_path / "incomplete.db"
    with create_engine(f"sqlite:///{path}").begin() as source:
        Base.metadata.create_all(source)
        Resource.__table__.drop(source)

    engine = create_engine("sqlite://")
    with pytest.raises(NoSuchTableError), engine.begin() as target:
        target.exec_driver_sql("BEGIN")
        copy_tables(path, target)
    assert inspect(engine).get_table_names() == []
