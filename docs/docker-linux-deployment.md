# Linux Docker 部署、数据迁移与备份

本版本从当前单机/局域网代码演进，保留 Windows 版本。一个 Linux amd64 应用容器提供网页、API 与课程资源，不需要独立前端服务、Nginx、MySQL 或 Redis。

## 交付边界

- GitHub 构建阶段下载并安装全部运行依赖，包括 Python、Linux 运行库、Python 包、前端及 PDF 预览字符映射/字体。
- 镜像启动时不运行 pip/npm/apt，也不下载应用组件。服务器只需 Docker Engine 和 Compose 插件。
- 应用镜像不含真实数据库、课程、账号数据或密钥。数据由服务器本地数据盘挂载，不能使用 NFS/SMB 保存 SQLite WAL 数据库。
- 不操作防火墙，不做课程扫描、修复、迁移副本完整性/数量/大小/哈希校验或并发压测。
- 镜像构建/发布不等于运行验证。以 [发布记录](docker-image-release.json) 和 [AI 测试交接](docker-linux-test-handoff.md) 为准。

## 版本与首次配置

从 GitHub 检出 `codex/docker-linux-deploy`；正式测试必须使用发布记录对应的源码提交及镜像摘要。镜像为 `ghcr.io/jack120233/learning-platform`，不是 Windows 安装包。

```bash
git clone --branch codex/docker-linux-deploy https://github.com/jack120233/learning-platform.git
cd learning-platform
cp docker/.env.example .env
```

编辑 `.env`：将 `APP_IMAGE` 替换为发布记录中的 `image@digest`，将 `DATA_ROOT` 改为真实数据盘目录；填写持久化的 `JWT_SECRET_KEY`。可用 `openssl rand -hex 32` 生成一次密钥，后续重启/升级保持不变。不提交实际 `.env`。

数据盘布局：

```text
/srv/learning-platform/
  data/windows-classroom.db
  data/.sqlite-bootstrap.json
  uploads/                    原有完整资源目录，不重命名
  logs/
```

## 从现有 Windows 版本导出

先停止源平台，防止导出数据库后课程和记录仍被修改。源库可以是开发目录的 `windows-local.db`，也可以是已使用便携版中的 `windows-classroom.db`；必须选择实际承载业务数据的那一份，不能混用两份数据库。

在源仓库根目录，使用现有 Python 环境执行（示例为 PowerShell，目的目录必须尚不存在）：

```powershell
& '.\project_code\.venv\Scripts\python.exe' docker/export-database.py '实际使用的数据库完整路径' '.tmp\docker-export\data'
```

此工具只做 SQLite backup 并复制旁边的 `.sqlite-bootstrap.json`，不运行完整性检查、不重新初始化、不覆盖已有导出目录。
把导出的 `data` 和同一源平台的完整 `uploads` 复制到 Linux 数据盘。不要只复制视频，不要改变层级或文件名。通过已有文件传输方式完成即可，不额外生成校验清单。

## 目录权限与启动

确认 `DATA_ROOT` 对应的是准备好的应用专用目录，不是整块数据盘根目录。数据库已导入后，以 `/srv/learning-platform` 为例：

```bash
sudo mkdir -p /srv/learning-platform/logs
# 明确只对这个应用的数据副本授权；不要把路径替换为 / 或整个共享数据盘。
sudo chown -R 10001:10001 /srv/learning-platform/data /srv/learning-platform/uploads /srv/learning-platform/logs
docker compose config --quiet
docker compose pull app
docker compose up -d --pull never
docker compose ps
docker compose logs --tail=100 app
```

Compose 不会静默创建缺失的宿主机挂载目录。启动检查要求已有数据库、清单和可写目录；缺失就退出，不创建演示库。不要运行 reset/seed/init 脚本来绕过错误，先纠正挂载。

浏览器访问 `http://服务器IP:8000/login`，端口可通过 `APP_PORT` 修改。服务器不需要图形界面，也不需要保持登录会话。
`restart: unless-stopped` 负责进程退出或 Docker 重启后的恢复；健康检查失败只标记 unhealthy，不意味着 Docker 会自动重启容器。

## 离线导入

在有镜像的联网机器上设置明确的 SHA 标签，拉取并导出；镜像名及标签取发布记录，不使用 latest：

```bash
IMAGE_TAG=ghcr.io/jack120233/learning-platform:sha-替换为发布源码完整提交
docker pull --platform linux/amd64 "$IMAGE_TAG"
docker save -o learning-platform-amd64.tar "$IMAGE_TAG"
```

将 tar 文件、对应源码/Compose 和业务数据拷到目标服务器：

```bash
docker load -i learning-platform-amd64.tar
# .env 的 APP_IMAGE 设置为刚导入的精确 SHA 标签；save/load 后不依赖仓库摘要映射。
docker compose config --quiet
docker compose up -d --pull never
```

运行无需下载基础镜像、Python 包、Node 包或应用组件。Docker 与 Compose 本身须提前准备好。

## 备份、更新与回退

备份时先 `docker compose stop app`，再复制完整 `data`（包括可能存在的 WAL/SHM）、`uploads` 和 `.env` 到独立备份位置。不要在运行中只复制主数据库文件。完成后 `docker compose start app`。

更新前备份，记录旧 `APP_IMAGE`，修改为新版本/摘要后运行 `docker compose pull app` 和 `docker compose up -d --pull never`。数据盘不变。
无数据库结构变更时可以把 `APP_IMAGE` 改回旧版本再重建容器；如果版本涉及结构变化，必须先明确恢复方案，不把换旧镜像当作数据库回退。

停止使用 `docker compose stop app` 或 `docker compose down`，禁止为排错删除数据、运行清理脚本或执行 `down -v`。程序不自动升级、重置或修复现有数据库。

## GitHub 发布

- 分支推送发布 `sha-完整提交`；PR 只检查和构建；`docker-vMAJOR.MINOR.PATCH` 标签额外发布版本及 latest；也可手动构建。
- 工作流 `Linux Docker Image` 在 Ubuntu runner 构建，执行源码测试和 Compose 解析，不启动最终镜像。
- `docker-image-release` artifact 包含镜像摘要、源码提交和运行链接，应回填仓库发布记录再交接测试。
- GHCR 首次创建包可能默认私有，需在包设置中设为 Public，并确认匿名读取；不公开真实数据。
- 只变更文档不会重新触发镜像构建；交接文档可以晚于镜像源码提交，以发布记录为准。
