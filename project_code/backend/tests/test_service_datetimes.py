"""学习会话和登录锁定在两种数据库时间表示下的行为。"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, Mock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AccountLockedException
from app.models import Course, LearningSession, Resource, User
from app.schemas.auth import LoginRequest
from app.schemas.learning import LearningSessionRequest
from app.services.auth_service import AuthService
from app.services.learning_service import LearningService


@pytest.mark.asyncio
@pytest.mark.parametrize("tz", [None, timezone.utc])
async def test_locked_login_returns_remaining_time(tz, monkeypatch):
    until = datetime.now(timezone.utc) + timedelta(minutes=10, seconds=30)
    user = User(locked_until=until.replace(tzinfo=tz))
    service = AuthService()
    monkeypatch.setattr(service, "_get_user_by_email_or_phone", AsyncMock(return_value=user))

    with pytest.raises(AccountLockedException, match="请10分钟后再试"):
        await service.login(AsyncMock(), LoginRequest(username="user@example.org", password="test"))


@pytest.mark.asyncio
@pytest.mark.parametrize("tz", [None, timezone.utc])
async def test_session_retry_compares_instants_across_offsets(tz):
    db = AsyncMock(spec=AsyncSession)
    db.get.side_effect = [
        Resource(id=1, course_id=2, type="video", duration=300),
        Course(id=2, status="published"),
    ]
    session = LearningSession(
        user_id=3,
        resource_id=1,
        ended_at=datetime(2026, 5, 1, 0, 2, tzinfo=tz),
        effective_duration_seconds=120,
        end_reason="leave_page",
    )
    db.execute.return_value = Mock(scalar_one_or_none=Mock(return_value=session))
    request = LearningSessionRequest(
        session_id="retry",
        resource_id=1,
        started_at="2026-05-01T08:00:00+08:00",
        ended_at="2026-05-01T00:03:00Z",
        effective_duration_seconds=200,
        end_reason="beacon",
    )

    result = await LearningService().save_session(db, user_id=3, data=request)

    assert result["effective_duration_seconds"] == 180
    assert session.ended_at == datetime(2026, 5, 1, 0, 3, tzinfo=timezone.utc)
    assert session.end_reason == "beacon"
