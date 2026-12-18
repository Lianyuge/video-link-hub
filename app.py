"""Python 3.11+ | pip install -U "yt-dlp[default]" | python app.py"""
import os, sys, pathlib, json, re, socket, ipaddress, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
sys.path.insert(0,str(pathlib.Path(__file__).parent/'.deps'))
import yt_dlp
from urllib.request import getproxies
proxy = os.getenv('YOUTUBE_PROXY') or getproxies().get('https','')
gateway = urlsplit(proxy)

# Apply to redirects and secondary media lookups too.
resolve = socket.getaddrinfo
def public_dns(*args, **kwargs):
    if gateway.hostname and gateway.hostname == '127.0.0.1' and args[:2] == (gateway.hostname,gateway.port):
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
    if parts.hostname in ('instagram.com','www.instagram.com','m.instagram.com','instagr.am','www.instagr.am'):
        opts['proxy'] = proxy
        post = re.fullmatch(r'/(?:[\w.]+/)?(reels?|p|tv)/([\w-]+)/?', parts.path)
        if post:
            kind, code = post.groups()
            url = f"https://www.instagram.com/{'reel' if kind == 'reels' else kind}/{code}/"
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
        if urlsplit(self.path).path not in ('/', '/index.html'):
            return self.send_error(404)
        self.reply(PAGE)

    def do_POST(self):
        if self.path!='/parse' or (self.headers.get('Host')!='127.0.0.1:8765') or self.headers.get('X-Parse')!='1':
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

PAGE = pathlib.Path(__file__).with_name('index.html').read_text(encoding='utf-8')

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    socket.getaddrinfo=public_dns
    webbrowser.open('http://127.0.0.1:8765/')
    server.serve_forever()
