"""通过公开路由验证课程搜索及首页推荐。"""

from datetime import datetime

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.api.v1.courses import router
from app.core.dependencies import get_db
from app.models import Base, Category, Course, Tag, User
from app.models.course import CourseTag

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    app = FastAPI()
    app.include_router(router)
    async with AsyncSession(engine) as db:
        app.dependency_overrides[get_db] = lambda: db
        db.add_all([
            User(id=1, username="陈老师", email="teacher@example.org", password_hash="unused"),
            Category(id=1, name="软件开发", slug="dev"),
            Tag(id=1, name="编程基础", slug="intro"),
            CourseTag(course_id=1, tag_id=1),
            Course(id=1, teacher_id=1, category_id=1, title="Python 入门", subtitle="首个程序",
                   summary="数据分析", description="绘制图表", author="张老师", status="published",
                   published_at=datetime(2025, 1, 1), student_count=20),
            Course(id=2, teacher_id=1, category_id=1, title="Python 进阶", status="published",
                   published_at=datetime(2025, 2, 1), student_count=10),
            Course(id=3, teacher_id=1, title=r"Python 100%_练习\题", status="published",
                   summary="独立实践", student_count=20),
            Course(id=4, teacher_id=1, title="Python", status="draft", rating=5),
            Course(id=5, teacher_id=1, title="Python", status="archived", rating=5),
        ])
        await db.commit()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            yield http
    await engine.dispose()


@pytest.mark.parametrize("keyword", ["入门", "首个", "分析", "绘制", "张老", "基础", " PYTHON  基础\t"])
async def test_search_fields(client, keyword):
    response = await client.get("/courses/search", params={"keyword": keyword})
    data = response.json()["data"]
    assert data["total"] == 1
    assert data["items"][0]["id"] == 1


@pytest.mark.parametrize("keyword", ["%", "_", "\\"])
async def test_literal_characters(client, keyword):
    response = await client.get("/courses/search", params={"keyword": keyword})
    assert [item["id"] for item in response.json()["data"]["items"]] == [3]


@pytest.mark.parametrize("sort_by, expected", [
    ("published_at", [2, 1]), ("student_count", [1, 2]), ("title", [2, 1]),
])
async def test_combined_search(client, sort_by, expected):
    params = {"keyword": "python", "category_id": 1, "sort_by": sort_by}
    response = await client.get("/courses/search", params=params)
    assert [item["id"] for item in response.json()["data"]["items"]] == expected


@pytest.mark.parametrize("keyword, expected", [("开发", [2, 1]), ("  ", [2, 1, 3]), ("pyth", [2, 1, 3])])
async def test_public_results(client, keyword, expected):
    response = await client.get("/courses/search", params={"keyword": keyword})
    assert [item["id"] for item in response.json()["data"]["items"]] == expected


async def test_homepage(client):
    response = await client.get("/courses/homepage", params={"limit": 2})
    items = response.json()["data"]
    assert [item["id"] for item in items] == [1, 3]
    assert items[0]["summary"] == "数据分析"
    assert items[0]["category_id"] == 1
    assert [item["teacher_name"] for item in items] == ["张老师", "陈老师"]
