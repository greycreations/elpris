from contextlib import contextmanager, closing
import csv, io, grid
import sqlite3,json,re,html,sys,datetime,urllib.request,threading,time,os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=Path(__file__).resolve().parent
url='https://www.kollaelpris.se/sv/fast-elpris'
catalog=json.loads((root/'suppliers.json').read_text(encoding='utf8'))

def enrich(row, profile=None):
    if len(row)>6:
        return row
    company,_,label=row[3].partition(' ·')
    entry=catalog.get(company,{})
    origin=entry.get('origin','Ej verifierat')
    link=entry.get('url',profile or url)
    source=entry.get('source',link)
    if label:
        source=url
        origin='Ej verifierat'
        for keyword,value in [('bra miljöval','Bra Miljöval'),('förnybar','Förnybar'),
                              ('fossilfri','Fossilfri'),('återvunnen','Återvunnen')]:
            if label.strip().lower().startswith(keyword):
                origin=value
                break
    return row+[origin,link,source]

def history():
    with db() as c:
        for day,stamp,raw,error in c.execute('select * from log order by day desc'):
            yield day,stamp,[enrich(r) for r in json.loads(raw or '[]')],error

def export_csv():
    buf=io.StringIO(newline='')
    writer=csv.writer(buf,delimiter=';')
    writer.writerow(['Loggdatum','Uppdatering','Elområde','kWh/år','Bindning år','Leverantör / produkt',
                     'Öre/kWh','Kr/år','Ursprung','Avtalslänk','Ursprungskälla','Fel'])
    def safe(x):
        if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@')):
            return "'"+x
        return x
    for day,stamp,rows,error in history():
        if error:
            writer.writerow([day]+['']*10+[safe(error)])
        for area,kwh,term,name,price,cost,origin,link,source in rows:
            writer.writerow([day,safe(stamp),area,kwh,term,safe(name),str(price).replace('.',','),
                             cost,origin,link,source if origin!='Ej verifierat' else '',''])
    return buf.getvalue().encode('utf-8-sig')

@contextmanager
def db():
    c=sqlite3.connect(storage/'priser.sqlite',timeout=40)
    c.execute('create table if not exists log(day text primary key,stamp text,offers text,error text)')
    with closing(c), c:
        yield c
def parse(s):
    stamp=re.search(r'Priserna uppdaterades ([^<]+)',s)[1]
    result=[]
    for group in s.split('data-fp-list="')[1:]:
        area,kwh=group.split('"')[0].split('|')
        for y,table in re.findall(r'<h3>Fast pris ([123]) år i '+area+r'</h3>.*?<tbody>(.*?)</tbody>',group,re.S):
            for row in re.findall('<tr>(.*?)</tr>',table,re.S):
                name,price,cost=re.findall('<td[^>]*>(.*?)</td>',row,re.S)
                slug=re.search(r'/sv/elhandlare/([a-z0-9-]+)',name)
                profile='https://www.kollaelpris.se/sv/elhandlare/'+slug[1] if slug else url
                name=html.unescape(re.sub('<[^>]*>','',name))
                cost=int(''.join(cost.split('<')[0].split()))
                price=float(price.split('<')[0].replace(',','.'))
                if abs(price*int(kwh)/100-cost)>12: raise ValueError('Avvikande pris')
                result.append(enrich([area,int(kwh),int(y),name,price,cost],profile))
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
        elif self.path=='/grid':
            data=json.dumps(grid.payload(storage)).encode()
            typ='application/json'
        elif self.path=='/data':
            data=json.dumps(list(history())).encode()
            typ='application/json'
        elif self.path=='/priser.csv':
            data=export_csv()
            typ='text/csv'
        else: return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',typ+'; charset=utf-8')
        if typ=='text/csv':
            self.send_header('Content-Disposition','attachment; filename="elkollen.csv"')
        self.send_header('Content-Length',str(len(data)))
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
        threading.Thread(target=grid.refresh,args=(storage,),daemon=True).start()
        threading.Thread(target=schedule,daemon=True).start()
        print('Elkollen körs på port 8764. Nästa dagliga kontroll kl. 18.30 lokal tid.')
        server.serve_forever()
