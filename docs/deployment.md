# 单机部署与排查

在项目根目录运行 docker compose up --build -d --wait。浏览器访问 http://127.0.0.1:18086/ ，接口健康检查 http://127.0.0.1:18086/healthz 。返回 ok 表示应用可打开本地 SQLite 并读取记录表。

| 目的 | 命令 |
|---|---|
| 核对配置 | docker compose config -q |
| 查看状态 | docker compose ps |
| 查看日志 | docker compose logs --tail 100 tracelens |
| 修改代码后更新 | docker compose up --build -d --wait |
| 停止并保留历史卷 | docker compose down |

前端在 Node 阶段从源码构建，运行容器使用 Python 3.11 和 UID 10001。只有 /app/local 持久化到项目专属的 history 卷。容器以只读根文件系统运行，临时文件写入 /tmp。若历史记录为空，先检查是否使用相同的 Compose 项目名以及是否曾切换本地运行和 Docker 运行。

18086 被占用时，在 .env 中自行设置 TRACELENS_PORT=18087。仅向本机回环地址开放。这个项目没有实现多用户认证，按个人工作台使用。直接运行 Python 的默认端口是 18084。

CI 只会在 GitHub 的临时环境中建库、写入运费示例、重建容器并复查记录，最后移除该临时卷。本机正常停止命令保留卷。
