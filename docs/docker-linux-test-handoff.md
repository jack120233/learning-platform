> 此文档仅记录旧版 SQLite 镜像的测试交接。当前 PostgreSQL 版请使用 [Linux 部署与迁移说明](docker-linux-deployment.md)。

# 给后续 AI：Linux Docker 运行测试交接

## 任务、状态与禁止事项

你接手的是学习平台 Docker 版的 Linux 运行测试，不是重新设计或重写项目。
本交接文档及部署文件在 GitHub 分支 `codex/docker-linux-deploy`。准确版本以旁边的 [docker-image-release.json](docker-image-release.json) 为准。

**交付状态：镜像已发布，待 Linux 环境测试。**

首次发布记录（2026-10-23）：
- 源码提交：`ad6ffdb6f3a5d8ea4fc63a9ba42fc68a59e6622c`
- 镜像标签：`ghcr.io/jack120233/learning-platform:sha-ad6ffdb6f3a5d8ea4fc63a9ba42fc68a59e6622c`
- 固定镜像：`ghcr.io/jack120233/learning-platform@sha256:5347b7adf10fa12460a5fd295e51ffd8be57a02b4403e158d9a612c871c8e3dc`
- [成功的 GitHub 构建](https://github.com/jack120233/learning-platform/actions/runs/39974669109)
- [公开 GHCR 包](https://github.com/jack120233/learning-platform/pkgs/container/learning-platform)

已实现完整运行镜像、Compose、离线 PDF 资源和发布工作流。GitHub 通过8项启动检查源码测试、33项后端测试、Compose语法检查、镜像构建和依赖检查；本机另外通过15项控制面板回归测试。
未登录浏览器可见 Public 包，匿名 GHCR manifest/config 读取成功，确认目标为 Linux/amd64 和 UID/GID 10001:10001；**未执行 Docker pull 或运行最终镜像**。构建/发布成功不代表已通过 Linux 测试，离线和网页功能仍需你验证。
若发布记录仍为 `implementation-in-progress-not-published`、缺少摘要或工作流未成功，请记录“发布阻塞”，不要臆造版本。

约束：
- 不操作防火墙，不自动调整系统网络或重启服务器。
- 不使用生产数据原件做写入测试；优先使用独立目录和用户提供的数据副本。
- 不重置数据库，不运行 reset/seed/init，不删除课程，不扫描修复课程资源。
- 不做迁移副本完整性、文件数量/大小/哈希比对。
- 不做并发、压力或课堂容量测试，只验收单用户正常功能。
- 未获得数据、测试账号、Docker 权限或服务器权限时写明阻塞，不伪造演示数据充当真实验收。
- 不在报告、GitHub 或日志摘录中泄露密码、令牌或密钥。

## 1. 确定环境和准确版本

```bash
uname -s
uname -m
docker version
docker compose version
git clone --branch codex/docker-linux-deploy https://github.com/jack120233/learning-platform.git
cd learning-platform
cat docs/docker-image-release.json
```

预期 Linux、x86_64、Docker daemon 可连接且 Compose 可用。服务器不用安装 Python/Node。不要安装应用依赖来补救镜像缺陷。
记录镜像发布的 `source_commit`、`digest`、`tags`、`workflow_run`。最新分支可能多了交接记录提交：保存好记录后，用 `git checkout --detach <source_commit>` 对齐被测源码/Compose；交接文档可从原分支阅读。
在线测试使用 `image@digest`，离线测试使用已导入的精确 SHA 标签，不使用 latest。确认构建工作流成功，但将 runtime_tested=false 视为尚未测试而不是失败。

## 2. 准备独立测试数据

用户需提供实际业务数据库、旁边的 `.sqlite-bootstrap.json`、完整 uploads 及测试账号。
详见 [部署与迁移说明](docker-linux-deployment.md)。数据库、课程必须来自同一套源平台，名称及层级保持不变。
推荐测试根目录 `/srv/learning-platform-test`：

```text
data/windows-classroom.db
data/.sqlite-bootstrap.json
uploads/...
logs/
```

先确认用户允许对这份副本做登录、进度和上传写入。不存在数据副本时停止相关功能测试，不自动复制/修改生产路径。
授权前确认目录是该应用的测试副本，然后仅对明确路径授权：

```bash
sudo mkdir -p /srv/learning-platform-test/logs
sudo chown -R 10001:10001 /srv/learning-platform-test/data /srv/learning-platform-test/uploads /srv/learning-platform-test/logs
cp docker/.env.example .env
```

编辑 `.env`，首次发布可直接使用：

```dotenv
APP_IMAGE=ghcr.io/jack120233/learning-platform@sha256:5347b7adf10fa12460a5fd295e51ffd8be57a02b4403e158d9a612c871c8e3dc
DATA_ROOT=/srv/learning-platform-test
APP_PORT=8000
JWT_SECRET_KEY=替换为用户提供或一次性生成的持久测试密钥
```

端口占用时改为空闲测试端口，密钥不可使用示例文字。不要提交 `.env`。

## 3. 启动、页面与数据库功能

```bash
docker compose -p learning-platform-test config --quiet
docker compose -p learning-platform-test pull app
docker compose -p learning-platform-test up -d --pull never
docker compose -p learning-platform-test ps
docker compose -p learning-platform-test logs --tail=100 app
curl --fail http://127.0.0.1:8000/api/v1/health
curl --fail http://127.0.0.1:8000/api/v1/categories
curl --fail -o /dev/null http://127.0.0.1:8000/login
```

如修改了 APP_PORT，同步替换文档中的 8000。预期容器运行且最终 healthy，接口/网页返回200，日志无 pip/npm/apt/下载组件行为。分类接口用于真实数据库查询，不能只看不访问数据库的 health。
浏览器用用户提供的测试账号验证：登录、课程列表、章节、学习进度保存/刷新后保留、上传测试附件、PDF/DOCX/PPTX 中已有格式的本地预览。
不要把“缺少测试账号/对应文件”写成通过，应标为阻塞或未覆盖。对已有课程资源问题只记录，不修复数据。

## 4. 单用户视频和远端访问

通过正常课程页面播放一段已有视频，确认可暂停、继续、拖动进度；浏览器 Network 中分段请求正常。
必要时仅对已确定的视频相对路径发一个 Range 请求：

```bash
curl -sS -D - -H 'Range: bytes=0-1023' -o /dev/null 'http://127.0.0.1:8000/uploads/实际视频相对路径'
```

预期206和对应 Content-Range；不要对占位路径执行，不扫描目录寻找全部视频，不循环发请求。
在另一台电脑访问 `http://服务器IP:8000/login`，复验页面、登录和单用户播放。连接不通先报告路由/端口/现有系统规则等证据，不自动操作防火墙。

## 5. 无互联网出口和持久化

镜像已拉取后，在用户提供的无互联网出口测试环境中执行 `up -d --pull never` 并复验启动和正常页面。
不得为了测试而擅自更改主机防火墙或断开远程管理连接；没有这种环境就标记此项阻塞。
浏览器禁用缓存/使用新浏览器上下文访问，检查 JS/CSS、PDF 字符映射、字体/worker 均不从外部 CDN 下载。后端无出口不等于浏览器离线，需分别记录。
如果使用离线镜像，按部署文档 save/load，APP_IMAGE 设为已导入 SHA 标签；导入后不再拉取。

在测试账号下保存学习进度和一个无敏感信息的附件，记下可识别的测试操作，再执行：

```bash
docker compose -p learning-platform-test down
docker compose -p learning-platform-test up -d --pull never
```

重新登录确认上述测试记录仍在。不要执行 down -v，不删除挂载目录。

## 6. 缺失数据与权限失败

不要重命名或删除真实副本中的数据库来制造故障。创建独立临时测试目录，使用独立 Compose 项目名和空闲端口：
- data/uploads/logs 目录存在但缺少数据库，预期 startup blocked，不生成数据库。
- 放入临时数据库占位文件但缺少初始化清单，预期 startup blocked，不生成清单。
- 临时挂载目录不可写，预期出现 UID/GID 10001:10001 权限提示，不进入业务服务。

失败案例使用一次性启动而不是 restart 循环：
```bash
# 先为此终端设置 DATA_ROOT=临时目录、APP_PORT=另一空闲端口。
docker compose -p learning-platform-negative run --rm --no-deps app
```
预期非零退出；不要初始化空库来绕过检查。负面测试不使用业务数据库内容，不执行完整性检查。

## 7. 停止、升级与回退

完成后停止自己的测试项目，不影响其他容器：`docker compose -p learning-platform-test stop app`。
保留用户的数据副本与测试证据，不执行自动清理。
升级前停止并备份整个 data/uploads 和 .env；无结构变化时可改回旧镜像重建。涉及数据库结构变化先单独明确恢复方案，不能只回退镜像。

## 8. 报告模板

测试结果写入新的 Markdown 报告，用户授权后再提交 GitHub。记录：

```text
测试日期、执行环境/发行版、CPU架构、Docker/Compose版本：
源码提交、镜像SHA标签、镜像摘要、GitHub构建链接：
数据来源说明（不含敏感信息）、测试端口：
项目 | 通过/失败/阻塞/未覆盖 | 证据与错误摘要
启动及无运行期依赖安装 |
网页及真实数据库查询 |
登录、课程、进度 |
上传及本地预览 |
单用户视频播放、拖动 |
另一台电脑访问 |
无互联网出口、浏览器无CDN |
容器重建后数据保留 |
缺失数据/权限失败保护 |
结论：仅全部必需项有证据后标为已验证，否则明确未完成项。
```

需要修复时记录问题、修改提交和新镜像摘要；复验修复镜像，不把旧镜像测试结论套用到新版本。严禁声称已验证多人并发能力。
