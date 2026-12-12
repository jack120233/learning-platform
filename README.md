# 在线学习平台 · Linux 部署版

基于已验证的 Windows 单机版 `future/windows-local`，沿用其后续 Docker 分支的前端打包、文件上传和课程功能。Linux 版使用 Docker Compose，应用容器同时提供网页、API 和课件，PostgreSQL 17 独立保存业务数据。

## 全新安装

在仓库根目录执行以下命令，将邮箱改成管理员的登录邮箱。服务器需安装 Docker Engine、Compose v2 和 OpenSSL。

```bash
sh docker/init-env.sh admin@example.org
docker compose up -d --build --wait
```

初始密码保存在根目录 `.env` 的 `INITIAL_ADMIN_PASSWORD`。默认仅监听本机，可用 `ssh -N -L 18000:127.0.0.1:8000 用户@服务器` 转发后访问 [登录页](http://127.0.0.1:18000/login)。

**从 Windows 迁移请跳过上述步骤。** 先将 SQLite 备份导入空 PostgreSQL，复制同一份安装目录中的 uploads，再启动应用。详见 [Linux 部署、迁移、备份与恢复](docs/docker-linux-deployment.md)。

Windows 单机版仍使用本地 SQLite，其部署说明位于对应 Windows 分支的 `docs/windows-deployment-index.md`。
