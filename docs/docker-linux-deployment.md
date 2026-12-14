# Linux 部署、迁移与恢复

从本分支源码或解压后的部署包根目录操作。需要 Docker Engine、支持 `--wait` 的 Compose v2、OpenSSL 和 tar。首次构建需联网拉取基础镜像及 npm、Python 依赖。默认按服务器架构构建，支持 Linux ARM64 和 amd64。旧版 `docker-image-release.json` 中的 SQLite 镜像不能用于本版。

应用以 UID 10001 运行，使用一个 Uvicorn 进程和内存缓存。前端、API、PDF 预览资源和上传文件同源。PostgreSQL 17 只在 Compose 网络内提供服务，应用使用普通数据库角色 `learning`。项目名默认为 `learning-platform-pg`，命名卷 `pgdata`、`uploads` 分别保存数据库和课件。日志用 `docker compose logs` 查看。

## 选择一种初始化方式

### A. 全新安装

将示例邮箱换成管理员邮箱。脚本在当前目录创建权限为 600 的 `.env`，各项密码和 JWT 密钥独立随机生成。文件已存在时脚本会退出。也可以按 [配置模板](../docker/.env.example) 手工填写。

```bash
sh docker/init-env.sh admin@example.org
docker compose up -d --build --wait
docker compose ps
curl -fsS http://127.0.0.1:8000/api/v1/health
```

空库首启会在一个事务里建表，写入默认权限、6 个分类、11 个标签和一位管理员。使用 `.env` 中的 `INITIAL_ADMIN_EMAIL` 与 `INITIAL_ADMIN_PASSWORD` 登录。手工设置的初始密码需为 12 至 50 位。首次登录后修改密码并从 `.env` 中删除这两行，执行 `docker compose up -d --wait` 更新容器。已有库重启不会改密码或重置角色权限。教师可自行注册，由管理员审核。

### B. 迁移 Windows 单机版

在首次启动应用前操作。请停止源平台并保留原安装目录。选取正在使用的数据库和对应的整个 `uploads`，不要混用不同安装目录的文件。

在 Windows 上用 Python 3 导出一致的 SQLite 备份。下例的源路径按实际位置修改，目标目录须尚不存在。

```powershell
python docker/export-database.py 'D:\LearningPlatform\data\windows-local.db' 'D:\transfer\data'
```

导出文件沿用旧工具的名称 `data/windows-classroom.db`。将它和原 `uploads` 目录复制到 Linux 的私有目录，例如 `$HOME/transfer`。已有停机备份也可直接使用，按实际文件名调整输入路径。PostgreSQL 导入不依赖 SQLite 初始化清单。

```bash
set -e -o pipefail
sh docker/init-env.sh
docker compose build app
docker compose up -d --wait db
docker compose run --rm --no-deps -T app sh -c \
  'cat > /tmp/windows.db && python scripts/import_sqlite.py /tmp/windows.db' \
  < "$HOME/transfer/data/windows-classroom.db"
tar -C "$HOME/transfer/uploads" -cf - . | \
  docker compose run --rm --no-deps -T app tar -C /runtime/uploads -xf -
docker compose up -d --wait
```

导入仅接受空目标库。脚本按单机版表结构读取账号、密码哈希、权限、课程、资源、学习进度和统计等数据，兼容没有 `resources.file_name` 的版本。它保留主键并接续自增序列，按 UTC 处理无时区时间，将历史绝对地址中的 `/uploads/` 路径转为本站路径。刷新令牌和验证码不迁移，用户需重新登录。导入失败时 PostgreSQL 事务回滚，源文件保持不变。若库已导入成功但上传目录复制失败，只需补齐文件再启动应用。迁移后请更换仍在使用的演示账号密码。

## 访问与验收

默认使用 `127.0.0.1:8000`。远程测试时在自己的电脑执行以下命令，再打开 [登录页](http://127.0.0.1:18000/login)。

```bash
ssh -N -L 18000:127.0.0.1:8000 用户@服务器
```

局域网部署可在 `.env` 中将 `APP_BIND` 改为服务器的内网 IP，用 `APP_PORT` 修改端口，然后运行 `docker compose up -d --wait`。对外提供服务建议保留回环监听，用 HTTPS 反向代理转发整个站点，并允许所需的上传大小和超时时间。

若反向代理使用子路径（如 `/learning/`），在 `.env` 中设置 `VITE_BASE_PATH=/learning/` 并重新构建应用。网关需将 `/learning` 重定向至 `/learning/`，转发时去掉 `/learning` 前缀。网页、API、上传文件和 PDF 资源都经该子路径访问。

检查 `docker compose ps` 两个服务均为 healthy，健康接口会实际查询数据库。用管理员检查用户及权限，用老师上传并发布课程，用学生打开课件并保存进度。执行 `docker compose up -d --force-recreate --wait` 后再次确认进度和文件。排查启动失败可运行 `docker compose logs --tail=100 app db`。

## 备份、恢复与更新

升级前暂停应用写入，保留数据库、上传文件和密钥。以下备份命令在 Bash 中执行。

```bash
set -e
umask 077
backup="$HOME/learning-backup-$(date +%Y%m%d-%H%M%S)"
mkdir "$backup"
docker compose stop app
docker compose exec -T db pg_dump -U learning -d learning_platform -Fc > "$backup/platform.dump"
docker compose run --rm -T --no-deps app tar -C /runtime/uploads -cf - . > "$backup/uploads.tar"
cp .env "$backup/"
docker compose start app
```

恢复到同版本的全新部署目录和空卷。将 `backup` 指向实际备份目录，在新目录里执行 `cp "$backup/.env" .env`。若同机已有实例，请先在新目录的 `.env` 中设置不同的 `COMPOSE_PROJECT_NAME`、`APP_PORT` 和 `APP_IMAGE`，避免操作原实例。

```bash
set -e
docker compose build app
docker compose up -d --wait db
docker compose exec -T db pg_restore -U learning -d learning_platform \
  --no-owner --no-privileges --exit-on-error < "$backup/platform.dump"
docker compose run --rm -T --no-deps app tar -C /runtime/uploads -xf - < "$backup/uploads.tar"
docker compose up -d --wait
```

更新源码后用 `docker compose up -d --build --wait` 重建应用。保持项目名、卷、数据库凭据和 JWT 密钥不变。变更数据库密码需同步修改 PostgreSQL 角色，单独编辑 `.env` 不会修改已有数据库。后续如有表结构变化，请按对应版本说明升级。普通 `docker compose down` 保留卷，`down -v` 会删除数据。

## 离线部署

在相同 CPU 架构的联网机器上准备本版源码、`.env` 和镜像。执行 `docker compose build app`、`docker compose pull db`，然后运行 `docker save -o learning-platform.tar learning-platform:postgres-local postgres:17-bookworm`。如果设置过 `APP_IMAGE`，将命令中的应用镜像名换成该值。

将镜像 tar、`compose.yaml`、`docker/init-postgres.sql` 和 `docker/init-env.sh` 复制到目标机，保留目录结构。运行 `docker load -i learning-platform.tar`，按上文选择初始化方式，跳过构建步骤，启动时使用 `docker compose up -d --no-build --pull never --wait`。
