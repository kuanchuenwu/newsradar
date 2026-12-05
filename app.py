"""Small classroom web server. Run one instance; no third-party dependencies."""
import base64, hmac, html, os, secrets, threading, time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
import agent

DEMO=os.getenv('DEMO_MODE','0')=='1'
DATA=os.getenv('DATA_PATH','data/newsradar-demo.sqlite3' if DEMO else 'data/newsradar.sqlite3')
PASSWORD=os.getenv('APP_PASSWORD','')
HOST=os.getenv('HOST','127.0.0.1')
PORT=int(os.getenv('PORT','8000'))
TOKEN=secrets.token_urlsafe(32)
CSS=(Path(__file__).parent/'style.css').read_text()

def esc(value): return html.escape(str(value),quote=True)
def stamp(value):
    return datetime.fromtimestamp(value,timezone.utc).strftime('%b %d, %H:%M UTC') if value else '—'

def form(action,mid=None,label=None,kind=''):
    return f'<form method="post" action="/control"><input type="hidden" name="csrf" value="{TOKEN}"><input type="hidden" name="id" value="{mid}"><button class="{kind}" name="action" value="{action}">{esc(label or action)}</button></form>'

def dashboard(message=''):
    with agent.db(DATA) as c:
        monitors=c.execute('SELECT * FROM monitors ORDER BY id').fetchall()
        articles=c.execute('SELECT a.*,m.topic FROM articles a JOIN monitors m ON m.id=a.monitor_id ORDER BY a.found DESC,a.title LIMIT 100').fetchall()
        runs=c.execute('SELECT r.*,m.topic FROM runs r JOIN monitors m ON m.id=r.monitor_id ORDER BY r.id DESC LIMIT 15').fetchall()
    mode='SYNTHETIC DEMO • no live news' if DEMO else ('AI-enabled • optional headline notes' if os.getenv('OPENAI_API_KEY') and os.getenv('OPENAI_MODEL') else 'LIVE RSS • no AI key required')
    options=''.join(f'<option value="{n}" {"selected" if n==15 else ""}>{n} minutes</option>' for n in agent.INTERVALS)
    cards=[]
    for m in monitors:
        status='Active' if m['active'] else 'Paused'
        cards.append(f'''<article class="monitor"><div class="eyebrow">{status} · every {m['minutes']} min</div><h3>{esc(m['topic'])}</h3><p>{esc(m['status'])}</p><div class="times">Last: {stamp(m['last_run'])}<br>Next: {stamp(m['next_run']) if m['active'] else 'Paused'}</div><div class="actions">{form('check',m['id'],'Check now')}{form('pause' if m['active'] else 'resume',m['id'],'Pause' if m['active'] else 'Resume')}{form('delete',m['id'],'Delete','danger')}</div></article>''')
    stories=[]
    for a in articles:
        title=esc(a['title']); url=agent.safe_url(a['url'])
        link=f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{title} ↗</a>' if url else title
        stories.append(f'<article class="story"><div class="eyebrow">{esc(a["topic"])} · {esc(a["source"])}</div><h3>{link}</h3><p>{esc(a["note"])}</p><small>Published: {esc(a["published"])} · Discovered: {stamp(a["found"])}</small></article>')
    logs=''.join(f'<tr><td>{stamp(r["checked"])}</td><td>{esc(r["topic"])}</td><td>{r["new_count"]}</td><td>{esc(r["status"])}</td></tr>' for r in runs)
    notice=f'<p class="notice" role="status">{esc(message[:200])}</p>' if message else ''
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>NewsRadar | Agentic AI Lab</title><link rel="stylesheet" href="/style.css"></head><body><header><div class="wrap mast"><div><div class="eyebrow">AGENTIC AI / CLASSROOM LAB</div><h1>News<span>Radar</span></h1><p>Your autonomous news-monitoring agent.</p></div><div class="mode">{mode}</div></div></header><main class="wrap">{notice}<section class="panel"><h2>01 / Define a mission</h2><form class="mission" method="post" action="/add"><input type="hidden" name="csrf" value="{TOKEN}"><label>Topic<input required maxlength="120" name="topic" placeholder="e.g. quantum computing"></label><label>Frequency<select name="minutes">{options}</select></label><button class="primary">Start monitoring</button></form><small>Checks start within one scheduler tick when idle. A check may take longer if other topics are queued.</small></section><div class="metrics"><div><strong>{len(monitors)}</strong><span>Monitors</span></div><div><strong>{sum(m['active'] for m in monitors)}</strong><span>Active missions</span></div><div><strong>{len(articles)}</strong><span>Latest items shown</span></div><div><a class="refresh" href="/">Refresh ↻</a><span>Times shown in UTC</span></div></div><section><h2>02 / Monitor missions</h2><div class="cards">{''.join(cards) or '<p class="empty">Add your first topic above.</p>'}</div></section><section><h2>03 / Discoveries</h2><div class="stories">{''.join(stories) or '<p class="empty">No discoveries yet. Refresh after a check completes.</p>'}</div></section><section><h2>04 / Agent activity log</h2><div class="tablewrap"><table><thead><tr><th>Checked (UTC)</th><th>Topic</th><th>New</th><th>Outcome</th></tr></thead><tbody>{logs or '<tr><td colspan="4">No runs yet.</td></tr>'}</tbody></table></div></section><footer>Teaching prototype · shared single-user dashboard · headlines are not verified reporting. AI notes, if enabled, are based on headlines only. No full articles are fetched.</footer></main></body></html>'''

class Handler(BaseHTTPRequestHandler):
    def authorized(self):
        if not PASSWORD: return True
        auth=self.headers.get('Authorization','')
        expected='Basic '+base64.b64encode(('student:'+PASSWORD).encode()).decode()
        if hmac.compare_digest(auth.encode(),expected.encode()): return True
        self.send_response(401); self.send_header('WWW-Authenticate','Basic realm="NewsRadar", charset="UTF-8"'); self.end_headers(); return False
    def send_content(self,body,ctype='text/html; charset=utf-8',status=200):
        data=body.encode(); self.send_response(status); self.send_header('Content-Type',ctype)
        self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        p=urlparse(self.path)
        if p.path=='/health': return self.send_content('ok','text/plain')
        if not self.authorized(): return
        if p.path=='/': return self.send_content(dashboard(parse_qs(p.query).get('message',[''])[0]))
        if p.path=='/style.css': return self.send_content(CSS,'text/css; charset=utf-8')
        self.send_content('Not found','text/plain',404)
    def do_POST(self):
        if not self.authorized(): return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=4096: raise ValueError('Invalid request size.')
            fields=parse_qs(self.rfile.read(size).decode(),keep_blank_values=True,max_num_fields=10)
            def field(k): return fields.get(k,[''])[0]
            if not hmac.compare_digest(field('csrf').encode(),TOKEN.encode()): return self.send_content('Invalid form token; refresh the page.','text/plain',403)
            if self.path=='/add': agent.add_monitor(DATA,field('topic'),int(field('minutes'))); msg='Mission added. Refresh shortly.'
            elif self.path=='/control': agent.control(DATA,int(field('id')),field('action')); msg='Mission updated.'
            else: return self.send_content('Not found','text/plain',404)
        except (ValueError,UnicodeError) as e: msg=str(e)
        self.send_response(303); self.send_header('Location','/?'+urlencode({'message':msg})); self.end_headers()

if __name__=='__main__':
    if HOST not in ('127.0.0.1','localhost','::1') and (len(PASSWORD)<12): raise SystemExit('Set APP_PASSWORD to at least 12 characters for non-local hosting.')
    agent.init(DATA); stop=threading.Event(); server=ThreadingHTTPServer((HOST,PORT),Handler)
    threading.Thread(target=agent.scheduler,args=(DATA,stop,DEMO),daemon=True).start()
    print(f'NewsRadar running on {HOST}:{PORT}; demo={DEMO}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: stop.set(); server.server_close()
