"""在应用首次启动前，将只读的 Windows SQLite 备份导入空 PostgreSQL。"""

import argparse
from pathlib import Path
import sys

from sqlalchemy import Connection, create_engine, func, inspect, make_url, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.models import Base
from scripts.migrate_strip_upload_prefix import (
    JSON_LIST_TARGETS,
    SCALAR_TARGETS,
    strip_origin,
    transform_json_list,
)


UPLOAD_FIELDS = {
    table: (column, strip_origin) for table, _, column in SCALAR_TARGETS
}
UPLOAD_FIELDS.update({
    table: (column, transform_json_list) for table, _, column in JSON_LIST_TARGETS
})


def copy_tables(source_path: Path, target: Connection) -> int:
    if inspect(target).get_table_names():
        raise RuntimeError("目标数据库已有表，请在应用首次启动前导入到空数据库。")

    source_engine = create_engine(
        f"sqlite:///{source_path.resolve().as_uri()}?mode=ro&uri=true", poolclass=NullPool
    )
    total = 0
    with source_engine.connect() as source:
        source.exec_driver_sql("BEGIN")
        Base.metadata.create_all(target, checkfirst=False)
        for table in Base.metadata.sorted_tables:
            if table.name in {"refresh_tokens", "captcha_records", "email_codes"}:
                continue

            query = table.select()
            if table.name == "resources":
                columns = inspect(source).get_columns(table.name)
                if "file_name" not in {column["name"] for column in columns}:
                    query = select(*(column for column in table.c if column.name != "file_name"))

            rows = source.execute(query).mappings()
            if table.name == "permissions":
                # 同一条 INSERT 内处理父子权限，避免依赖 SQLite 行顺序。
                permissions = [dict(row) for row in rows]
                if permissions:
                    target.execute(table.insert().values(permissions))
                    total += len(permissions)
                continue

            upload_field = UPLOAD_FIELDS.get(table.name)
            for batch in rows.partitions(500):
                if upload_field:
                    column, normalize = upload_field
                    batch = [{**row, column: normalize(row[column])} for row in batch]
                target.execute(table.insert(), batch)
                total += len(batch)
    return total


def import_sqlite(source_path: Path) -> int:
    url = make_url(settings.async_database_url)
    if url.drivername != "postgresql+psycopg":
        raise RuntimeError("请将目标数据库配置为 postgresql+psycopg。")
    if not source_path.is_file():
        raise RuntimeError(f"找不到 SQLite 备份文件 {source_path}")

    engine = create_engine(url, hide_parameters=True, poolclass=NullPool)
    with engine.begin() as target:
        target.exec_driver_sql("SET LOCAL TIME ZONE 'UTC'")
        total = copy_tables(source_path, target)
        for table in Base.metadata.sorted_tables:
            sequence = func.pg_get_serial_sequence(table.name, "id")
            target.execute(select(func.setval(sequence, func.max(table.c.id))))
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="SQLite 备份文件路径")
    args = parser.parse_args()
    try:
        count = import_sqlite(args.source)
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from None
    except (SQLAlchemyError, ValueError) as exc:
        raise SystemExit(f"导入失败（{type(exc).__name__}），请检查数据库连接和备份格式。") from None
    print(f"已导入 {count} 条记录，未迁移登录令牌及验证码。")
