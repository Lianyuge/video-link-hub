"""Python 3.11+ | pip install -U "yt-dlp[default]" | python app.py"""
import os, sys, pathlib, json, re, socket, ipaddress, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
sys.path.insert(0,str(pathlib.Path(__file__).parent/'.deps'))
import yt_dlp
from urllib.request import getproxies
container = os.getenv('VIDEO_CONTAINER') == '1'
proxy = os.getenv('YOUTUBE_PROXY') or getproxies().get('https','')
gateway = urlsplit(proxy)

# Apply to redirects and secondary media lookups too.
resolve = socket.getaddrinfo
def public_dns(*args, **kwargs):
    if gateway.hostname and (container or gateway.hostname == '127.0.0.1') and args[:2] == (gateway.hostname,gateway.port):
        return resolve(*args, **kwargs)
    answers = resolve(*args, **kwargs)
    for item in answers:
        ip = ipaddress.ip_address(item[4][0])
        if not ip.is_global or ip.is_multicast:
            raise OSError("Non-public destination")
    return answers

slots = threading.BoundedSemaphore(3)
def parse(text):
    match = re.search(r'https?://[^\s<>"，。！？【】]+', text, re.I)
    if not match:
        raise ValueError
    url = match[0].rstrip('.,);）')
    parts = urlsplit(url)
    if not parts.hostname or parts.username or parts.port not in (None,80,443):
        raise ValueError
    opts = dict(quiet=True, no_warnings=True, noplaylist=True, playlistend=1,
                proxy='', socket_timeout=12, retries=1, extractor_retries=1,
                cachedir=False, js_runtimes={'node':{},'deno':{}})
    if parts.hostname in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be','music.youtube.com'):
        opts['proxy'] = proxy
    with yt_dlp.YoutubeDL(opts) as engine:
        info = engine.extract_info(url, download=False)
        if 'entries' in info:
            info = next(iter(info['entries']))
        rows = []
        for f in reversed(info.get('formats') or [info]):
            link = f.get('url','')
            if not link.startswith(('https://','http://')) or f.get('has_drm'):
                continue
            kind = '音频' if f.get('vcodec')=='none' else '无声' if f.get('acodec')=='none' else '视频'
            if kind=='音频' and f.get('acodec')=='none':
                continue
            label = ' · '.join(filter(None,[kind, str(f['height'])+'p' if f.get('height') else '',
                       f.get('ext'), f.get('protocol'), f.get('format_id')]))
            rows.append([label,link])
        rows.sort(key=lambda row: not row[0].startswith('视频'))
        if not rows:
            raise RuntimeError
        return dict(title=info.get('title'),meta='  /  '.join(filter(None,
            [info.get('extractor'),info.get('uploader'),info.get('duration_string')])),rows=rows)

class Handler(BaseHTTPRequestHandler):
    def reply(self,data,status=200):
        html = isinstance(data,str)
        body = (data if html else json.dumps(data)).encode()
        self.send_response(status)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != '/':
            return self.send_error(404)
        self.reply(PAGE)

    def do_POST(self):
        if self.path!='/parse' or (not container and self.headers.get('Host')!='127.0.0.1:8765') or self.headers.get('X-Parse')!='1':
            return self.send_error(403)
        if not slots.acquire(False):
            return self.reply({'error':'任务较多，请稍后重试'},429)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=8192:
                raise ValueError
            self.reply(parse(self.rfile.read(size).decode()))
        except ValueError:
            self.reply({'error':'请粘贴包含 http 或 https 地址的分享内容'},400)
        except Exception as e:
            msg='该站点可能不支持此链接，或网络不可达。请尝试单条视频的完整地址。'
            if re.search('cookie|login|sign in',str(e),re.I):
                msg='平台要求登录或验证，无法匿名解析这条视频。'
            self.reply({'error':msg},422)
        finally:
            slots.release()

PAGE="""<!doctype html><html lang="zh-CN"><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>拾帧 · 视频解析</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#192039;background:radial-gradient(ellipse at 50% 28%,#e4e5ff,transparent 55%),#f7f8fc;font:15px system-ui;min-height:100vh}
header,form,nav{display:flex;align-items:center;gap:10px}header{padding:26px 6%;font-size:21px;font-weight:800}
b,button,a{border-radius:12px;background:#5745ee;color:white;padding:14px 21px;border:0;cursor:pointer;font:bold 15px system-ui;text-decoration:none}
b{padding:8px 11px;cursor:default}small{margin-left:auto;color:#656c83;font:13px system-ui}
main{width:min(760px,92%);margin:10vh auto;text-align:center}h1{font-size:clamp(32px,6vw,56px);letter-spacing:-1px;margin:14px 0}em{color:#5745ee;font-style:normal}
p,footer{color:#667088;line-height:1.8}form,section{background:white;border-radius:21px;padding:12px;box-shadow:0 14px 48px #4440a31a;margin:34px 0 22px}
input,select{font:16px system-ui;border:none;min-width:0;flex:1;padding:14px;background:white;color:inherit}
button:hover,a:hover{filter:brightness(.92)}button:disabled{opacity:.6}.lite,select{background:#f1f2ff;color:#5144ce;border-radius:12px}
section{text-align:left;padding:24px;overflow-wrap:anywhere}h2{margin:0;font-size:21px}video{width:100%;max-height:390px;background:#101225;border-radius:14px;margin:18px 0 0}
footer{margin:60px 0;font-size:13px}#status{color:#5943cc;margin:20px}
@media(max-width:620px){form,nav{flex-wrap:wrap}input,select{flex-basis:100%}button,a{flex:1;text-align:center;padding:13px 8px}main{margin-top:6vh}}
</style>
<header><b>▶</b> 拾帧 <small>●　私人解析</small></header>
<main><em>VIDEO LINK HUB</em><h1>贴入链接，<em>解析视频</em></h1>
<p>复制视频网址或整段分享文案，自动识别平台和可用画质</p>
<form><input type=search required aria-label="视频地址" placeholder="粘贴视频链接或分享文案…"><button type=button class=lite id=pasteBtn>粘贴</button><button id=go>开始解析 →</button></form>
<small>YouTube　·　抖音　·　哔哩哔哩　·　TikTok　·　Vimeo　·　更多平台</small>
<div id=status role=status></div>
<section hidden><h2></h2><p></p><nav><select aria-label="媒体格式"></select><button class=lite id=copyBtn>复制直链</button><a target=_blank rel=noreferrer>打开资源 ↗</a></nav>
<video controls preload=none playsinline></video><small>直链有时效。部分格式需要专用播放器或原站授权。</small></section>
<footer>仅解析你有权使用的公开内容 · 服务不保存解析历史</footer></main>
<script>
const $=s=>document.querySelector(s),input=$('input'),panel=$('section'),select=$('select'),video=$('video'),say=t=>$('#status').textContent=t
$('#pasteBtn').onclick=async()=>{try{input.value=await navigator.clipboard.readText();say('')}catch{say('请长按输入框或按 Ctrl+V 粘贴链接')}input.focus()}
$('#copyBtn').onclick=async()=>{try{await navigator.clipboard.writeText(select.value);say('直链已复制')}catch{window.prompt('请长按或按 Ctrl+C 复制直链',select.value)}}
select.onchange=()=>{video.src=$('a').href=select.value;say('')}
video.onerror=()=>{if(!panel.hidden)say('浏览器无法播放此格式，请切换画质或打开资源')}
$('form').onsubmit=async e=>{
 e.preventDefault()
 if($('#go').disabled)return
 panel.hidden=true;video.pause();$('#go').disabled=true;say('正在读取视频信息…')
 try{
 const r=await fetch('/parse',{method:'POST',headers:{'X-Parse':'1'},body:input.value,signal:AbortSignal.timeout(90000)})
 const d=await r.json()
 if(d.error)return say(d.error)
 $('h2').textContent=d.title;$('section p').textContent=d.meta
 select.replaceChildren(...d.rows.map(([label,url])=>new Option(label,url)))
 select.onchange();panel.hidden=false
 }catch{say('请求超时或解析服务不可用，请重试')}finally{$('#go').disabled=false}
}
</script></html>"""

if __name__=='__main__':
    server=ThreadingHTTPServer(('0.0.0.0' if container else '127.0.0.1',8765),Handler)
    socket.getaddrinfo=public_dns
    if not container:
        webbrowser.open('http://127.0.0.1:8765/')
    server.serve_forever()
