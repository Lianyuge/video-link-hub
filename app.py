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
def douyin(url):
    import requests
    with requests.Session() as session:
        session.trust_env = False
        session.headers['User-Agent'] = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) '
            'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        if urlsplit(url).hostname == 'v.douyin.com':
            with session.get(url, stream=True, timeout=8) as response:
                url = response.url
        match = re.search(r'/(?:video|note)/(\d+)', urlsplit(url).path)
        if not match:
            return
        page = session.get('https://www.iesdouyin.com/share/video/'+match[1]+'/', timeout=10)
        marker = re.search(r'window\._ROUTER_DATA\s*=\s*', page.text)
        if not marker:
            return
        data = json.JSONDecoder().raw_decode(page.text[marker.end():])[0]
        for block in data['loaderData'].values():
            items = (block or {}).get('videoInfoRes',{}).get('item_list',[])
            for item in items:
                video = item.get('video') or {}
                links = (video.get('play_addr') or {}).get('url_list',[])
                rows = [['视频 · MP4 · 线路 '+str(i),link] for i,link in enumerate(links,1)
                        if link.startswith('https://')]
                if rows:
                    shared = rows[0][1]
                    rows = []
                    if urlsplit(shared).hostname == 'aweme.snssdk.com' and '/playwm/' in shared:
                        normal = shared.replace('/playwm/', '/play/')
                        for quality in ('1080p','720p'):
                            source = re.sub(r'([?&]ratio=)[^&]+', lambda m: m[1]+quality, normal)
                            try:
                                with session.get(source, stream=True, timeout=6) as media:
                                    if not media.ok or not media.url.startswith('https://'):
                                        continue
                                    head = next(media.iter_content(65536), b'')
                                    if b'ftyp' not in head[:40]:
                                        continue
                                    label = '高清优先' if quality=='1080p' else '标准'
                                    # MP4 track header ends with two 16.16 fixed-point dimensions.
                                    for box in re.finditer(b'tkhd', head):
                                        start = box.start()-4
                                        size = int.from_bytes(head[start:start+4], 'big')
                                        end = start+size
                                        if size not in (92,104) or end>len(head):
                                            continue
                                        w = int.from_bytes(head[end-8:end-6],'big')
                                        h = int.from_bytes(head[end-4:end-2],'big')
                                        if w and h:
                                            label = f'{w}×{h}'
                                            break
                                    if not any(label == row[0].split(' · ')[1] for row in rows):
                                        rows.append(['视频 · '+label+' · MP4', media.url])
                            except requests.RequestException:
                                continue
                    rows.append(['分享版 · 可能含平台水印', shared])
                    return dict(title=item.get('desc') or '抖音视频',
                                meta='抖音 / '+item.get('author',{}).get('nickname',''),rows=rows)

def parse(text):
    text = text.replace(r'\:', ':').replace(r'\/', '/')
    match = re.search(r'https?://[^\s<>"，。！？【】]+', text, re.I)
    if not match:
        raise ValueError
    url = match[0].rstrip('.,);）')
    parts = urlsplit(url)
    if not parts.hostname or parts.username or parts.port not in (None,80,443):
        raise ValueError
    if parts.hostname in ('v.douyin.com','www.douyin.com','douyin.com','www.iesdouyin.com'):
        import requests
        try:
            result = douyin(url)
            if result:
                return result
        except (requests.RequestException, KeyError, ValueError, TypeError, AttributeError):
            pass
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
    pages_origin = 'https://lianyuge.github.io'

    def do_OPTIONS(self):
        if (self.path != '/parse' or self.headers.get('Host') != '127.0.0.1:8765'
                or self.headers.get('Origin') != self.pages_origin
                or self.headers.get('Access-Control-Request-Method') != 'POST'):
            return self.send_error(403)
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', self.pages_origin)
        self.send_header('Access-Control-Allow-Methods', 'POST')
        self.send_header('Access-Control-Allow-Headers', 'X-Parse, Content-Type')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.end_headers()

    def reply(self,data,status=200):
        html = isinstance(data,str)
        body = (data if html else json.dumps(data)).encode()
        self.send_response(status)
        if self.path == '/parse' and self.headers.get('Origin') == self.pages_origin:
            self.send_header('Access-Control-Allow-Origin', self.pages_origin)
            self.send_header('Vary', 'Origin')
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
        if self.headers.get('Origin') not in (None, self.pages_origin, 'http://127.0.0.1:8765'):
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
