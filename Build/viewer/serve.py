"""Static file server with HTTP Range support (videos need it to loop and seek in Chrome).
  python3 viewer/serve.py [port] [directory]      default: 8770, viewer/venue
"""
import http.server, os, re, sys, functools

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
ROOT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'venue')


class Handler(http.server.SimpleHTTPRequestHandler):
	extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
		'.js': 'text/javascript', '.mjs': 'text/javascript', '.glb': 'model/gltf-binary',
		'.exr': 'application/octet-stream', '.mp4': 'video/mp4'}

	def end_headers(self):
		self.send_header('Accept-Ranges', 'bytes')
		self.send_header('Cache-Control', 'no-cache')
		super().end_headers()

	def translate_path(self, path):
		# /study/... = the web studies in reference/ (the viewer embeds mycelium-3d.html)
		if path.startswith('/study/'):
			ref = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'reference')
			return os.path.join(ref, os.path.normpath(path.split('?', 1)[0][len('/study/'):]).lstrip('./'))
		return super().translate_path(path)

	def send_head(self):
		rng = self.headers.get('Range')
		path = self.translate_path(self.path)
		if not rng or not os.path.isfile(path):
			return super().send_head()
		size = os.path.getsize(path)
		m = re.match(r'bytes=(\d*)-(\d*)', rng)
		if not m:
			return super().send_head()
		if m.group(1):
			start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
		else:                                   # suffix range: last N bytes
			start = max(0, size - int(m.group(2))); end = size - 1
		end = min(end, size - 1)
		if start > end:
			self.send_error(416); return None
		f = open(path, 'rb'); f.seek(start)
		self.send_response(206)
		self.send_header('Content-Type', self.guess_type(path))
		self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
		self.send_header('Content-Length', str(end - start + 1))
		self.end_headers()
		self._left = end - start + 1
		return f

	def copyfile(self, src, dst):
		left = getattr(self, '_left', None)
		if left is None:
			return super().copyfile(src, dst)
		try:
			while left > 0:
				b = src.read(min(1 << 16, left))
				if not b: break
				dst.write(b); left -= len(b)
		except (BrokenPipeError, ConnectionResetError):
			pass
		self._left = None

	def log_message(self, *a):
		pass


if __name__ == '__main__':
	http.server.ThreadingHTTPServer.allow_reuse_address = True
	srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Handler, directory=ROOT))
	print('serving %s on http://localhost:%d' % (ROOT, PORT), flush=True)
	srv.serve_forever()
