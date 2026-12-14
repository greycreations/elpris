import sqlite3,json,re,html,sys,datetime,urllib.request,threading,time,os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=Path(__file__).resolve().parent
url='https://www.kollaelpris.se/sv/fast-elpris'
def db():
    c=sqlite3.connect(storage/'priser.sqlite',timeout=40)
    c.execute('create table if not exists log(day text primary key,stamp text,offers text,error text)')
    return c
def parse(s):
    stamp=re.search(r'Priserna uppdaterades ([^<]+)',s)[1]
    result=[]
    for group in s.split('data-fp-list="')[1:]:
        area,kwh=group.split('"')[0].split('|')
        for y,table in re.findall(r'<h3>Fast pris ([123]) år i '+area+r'</h3>.*?<tbody>(.*?)</tbody>',group,re.S):
            for row in re.findall('<tr>(.*?)</tr>',table,re.S):
                name,price,cost=re.findall('<td[^>]*>(.*?)</td>',row,re.S)
                name=html.unescape(re.sub('<[^>]*>','',name))
                cost=int(''.join(cost.split('<')[0].split()))
                price=float(price.split('<')[0].replace(',','.'))
                if abs(price*int(kwh)/100-cost)>12: raise ValueError('Avvikande pris')
                result.append([area,int(kwh),int(y),name,price,cost])
    if len(set(tuple(r[:3]) for r in result))!=36: raise ValueError('Ofullständig prislista')
    return stamp,result
def collect():
    day=datetime.date.today().isoformat()
    with db() as c:
        c.execute('begin immediate')
        if c.execute('select 1 from log where day=? and error is null',(day,)).fetchone(): return
        try:
            with urllib.request.urlopen(url,timeout=25) as f: stamp,rows=parse(f.read().decode())
            print(day,stamp,len(rows),'prisrader')
            c.execute('insert or replace into log values(?,?,?,null)',(day,stamp,json.dumps(rows)))
        except Exception as e:
            c.execute('insert or replace into log values(?,null,null,?)',(day,str(e)))
            c.commit()
            raise
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        if sys.stderr: super().log_message(*args)
    def do_GET(self):
        if self.path=='/health':
            with db() as c: c.execute('select day from log limit 1').fetchone()
            self.send_response(204)
            self.end_headers()
            return
        if self.path=='/':
            data=(root/'app.html').read_bytes()
            typ='text/html'
        elif self.path=='/data':
            with db() as c:
                data=json.dumps([[d,t,json.loads(r or '[]'),e] for d,t,r,e in c.execute('select * from log order by day desc')]).encode()
            typ='application/json'
        else: return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',typ+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)

storage=Path(os.environ.get('DATA_DIR','/data'))
def initialize():
    storage.mkdir(exist_ok=True,parents=True)
    with db() as c:
        c.execute('select 1')

def due(now):
    with db() as c:
        latest=c.execute('select max(day) from log where error is null').fetchone()[0]
    return latest!=now.date().isoformat() and (not latest or now.time()>=datetime.time(18,30) or latest<(now.date()-datetime.timedelta(days=1)).isoformat())

def schedule():
    while True:
        try:
            if due(datetime.datetime.now()): collect()
            time.sleep(30)
        except Exception as exc:
            print('Prisinsamling misslyckades, försöker igen om 30 minuter:',exc,file=sys.stderr)
            time.sleep(1800)

if __name__=='__main__':
    initialize()
    if '--daily' in sys.argv:
        collect()
    else:
        server=ThreadingHTTPServer(('0.0.0.0',8764),Handler)
        threading.Thread(target=schedule,daemon=True).start()
        print('Elkollen körs på port 8764. Nästa dagliga kontroll kl. 18.30 lokal tid.')
        server.serve_forever()

