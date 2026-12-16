# 拾帧 · 视频解析

Windows 双击 start.cmd。也可以使用 Python 3.11+ 和 Node 22+，执行以下命令。

    python -m pip install -U "yt-dlp[default]"
    python app.py

打开 http://127.0.0.1:8765/ ，粘贴单条公开视频链接或分享文字。选择格式预览或复制临时直链。仅处理有权使用的内容。

通过 yt-dlp 自动匹配站点。YouTube 使用系统 HTTPS 代理设置，其他平台直连。抖音等平台可能要求登录或验证。部分资源有防盗链、地区限制或音画分离，浏览器无法直接播放所有格式。

仅供个人本机使用，请勿转发端口到公网。需要 Python 后端，GitHub Pages 无法单独运行。