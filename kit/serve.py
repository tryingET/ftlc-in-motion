"""Preview the public reading set only; test deployment against the same set of bytes."""

import mimetypes
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from .collect import NoRedirect
from .common import SITE, need, safe, sha

PREFIX = urlsplit(SITE).path
MIME = {'.mp4': 'video/mp4', '.vtt': 'text/vtt', '.js': 'text/javascript',
        '.h': 'text/plain', '.cpp': 'text/plain', '.c': 'text/plain', '.tsv': 'text/tab-separated-values'}


def urls(names):
    paths = {name: name for name in names if name != '.nojekyll'}
    for name in names:
        if name == 'index.html' or name.endswith('/index.html'):
            paths[name.removesuffix('index.html')] = name
    return paths


def server(root, names, port):
    routes = {PREFIX + url: name for url, name in urls(names).items()}

    class Reader(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            name = routes.get(urlsplit(self.path).path)
            if name is None:
                return self.send_error(404)
            try:
                path = safe(root, name)
                data = path.read_bytes()
            except (OSError, ValueError):
                return self.send_error(404)
            mime = MIME.get(path.suffix) or mimetypes.guess_type(name)[0] or 'application/octet-stream'
            if 'Range' in self.headers and path.suffix == '.mp4':
                hit = re.fullmatch(r'bytes=([0-9]+)-([0-9]*)', self.headers['Range'])
                if not hit:
                    return self.send_error(416)
                start, stop = int(hit[1]), min(int(hit[2]) + 1, len(data)) if hit[2] else len(data)
                if start >= stop:
                    return self.send_error(416)
                self.send_response(206)
                self.send_header('Content-Range', f'bytes {start}-{stop-1}/{len(data)}')
                data = data[start:stop]
            else:
                self.send_response(200)
            if path.suffix == '.mp4':
                self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Content-Type', mime)
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            if self.command == 'GET':
                self.wfile.write(data)

    return ThreadingHTTPServer(('127.0.0.1', port), Reader)


def preview(root, names, port, start='archive/'):
    with server(root, names, port) as httpd:
        print(f'http://127.0.0.1:{httpd.server_port}{PREFIX}{start}  (Ctrl-C to stop)', flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


def verify(root, names, url=SITE):
    expected = {'.mp4': {'video/mp4'}, '.vtt': {'text/vtt'}, '.css': {'text/css'}, '.html': {'text/html'},
                '.js': {'text/javascript', 'application/javascript'}, '.json': {'application/json'}}
    paths = urls(names)
    opener = build_opener(NoRedirect)
    headers = {'User-Agent': 'FTLC-in-Motion/1', 'Cache-Control': 'no-cache', 'Accept-Encoding': 'identity'}
    for route, name in sorted(paths.items()):
        path = safe(root, name)
        digest = sha(path.read_bytes())
        address = url + route
        req = Request(address, headers=headers)
        with opener.open(req, timeout=30) as reply:
            need(reply.geturl() == address and reply.status == 200, f'{route}: redirect or error')
            mime = reply.headers.get_content_type()
            need(mime in expected.get(path.suffix, {mime}), f'{route}: {mime}')
            need(sha(reply.read(path.stat().st_size + 1)) == digest, f'{address}: different bytes')
        print(f'{digest}  {address}', flush=True)
    for movie in sorted(name for name in names if name.endswith('.mp4')):
        req = Request(url+movie, headers={**headers, 'Range': 'bytes=1-16'})
        with opener.open(req, timeout=30) as reply:
            local = safe(root, movie).read_bytes()
            need(reply.status == 206 and reply.headers['Content-Range'] == f'bytes 1-16/{len(local)}'
                 and reply.read(17) == local[1:17], f'{movie}: video range mismatch')
    print(f'{len(paths)} matching URLs and video seeking. .nojekyll checked in Git only.')
