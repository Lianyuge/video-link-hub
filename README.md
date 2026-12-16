# 拾帧 · 视频解析

首页为 index.html，访问 / 或 /index.html 均可打开。直接双击 HTML 只能预览，实际解析需要同一站点的 POST /parse 接口。修改页面后请重新构建容器。

## NAS 上用 Docker Compose 运行

将项目解压到 NAS，在 Docker 的项目管理中选择包含 compose.yaml 的目录并构建启动，或在该目录执行

    docker compose up -d --build

手机或电脑连上家庭网络，用浏览器访问 http://NAS的局域网IP:8765/ 。例如 NAS 地址为 192.168.1.222 时，访问 http://192.168.1.222:8765/ 。网页和解析接口共用一个端口，无需挂载目录。

默认发布到所有网卡，没有登录验证。请在 NAS 防火墙中只允许家庭网段访问 TCP 8765，不做公网端口映射。可在项目目录创建 .env 指定 NAS 的局域网地址和端口，例如

    LAN_IP=192.168.1.222
    WEB_PORT=8765

NAS 需能访问目标平台。若 YouTube 需要代理，在 .env 设置 YOUTUBE_PROXY=http://代理的局域网IP:端口 ，然后重新执行 docker compose up -d 。容器中的 127.0.0.1 指向容器自身。其他平台默认直连。不要提交 .env。

查看状态用 docker compose ps，查看日志用 docker compose logs --tail=50，停止用 docker compose down。

局域网 HTTP 下浏览器可能限制剪贴板权限，可长按输入框粘贴，长按“打开资源”复制链接。

## Windows 本机运行

Windows 双击 start.cmd。也可以使用 Python 3.11+ 和 Node 22+，执行以下命令。

    python -m pip install -U "yt-dlp[default]"
    python app.py

打开 http://127.0.0.1:8765/ ，粘贴单条公开视频链接或分享文字。选择格式预览或复制临时直链。仅处理有权使用的内容。

通过 yt-dlp 自动匹配站点。YouTube 使用系统 HTTPS 代理设置，其他平台直连。抖音等平台可能要求登录或验证。部分资源有防盗链、地区限制或音画分离，浏览器无法直接播放所有格式。

仅供个人使用，请勿转发端口到公网。需要 Python 后端，GitHub Pages 无法单独运行。