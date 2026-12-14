import datetime
import gzip
import html
import json
import re
import time
import urllib.request
from pathlib import Path

TOWNS = json.loads(Path(__file__).with_name('towns.json').read_text(encoding='utf8'))
SOURCES = {
    'Härryda Energi AB': 'https://harrydaenergi.se/elnat/elnatspriser/',
    'Vattenfall Eldistribution AB': 'https://www.vattenfalleldistribution.se/abonnemang-och-avgifter/avtal-och-avgifter/elnatsavgifter/sakringsabonnemang-16-63a/',
    'Lerum Nät AB': 'https://www.lerumenergi.se/Elnat/Elnatsavgifter',
    'Mölndal Energi Nät AB': 'https://www.molndalenergi.se/privat/elnat/avgifter-ersattningar',
}
FUSES = ['16A','20A','25A','35A','50A','63A']


def plain(s):
    return ' '.join(html.unescape(re.sub('<[^>]*>', ' ', s)).split())


def number(s):
    return float(''.join(s.split()).replace(',', '.'))


def parse(owner, raw, year):
    if raw.startswith(b'\x1f\x8b'):
        raw = gzip.decompress(raw)
    s = raw.decode('utf8')
    text = plain(s)
    prices = {}
    if owner.startswith('Vattenfall'):
        part = text.split('Prislista Enkeltariff '+str(year))[1].split('Prislista')[0]
        prices = {a+'A': number(p) for a,p in re.findall(r'(\d+) A ([\d ]+) kr/år',part)}
        rate = number(re.search(r'Övrig tid ([\d,]+) öre/kWh',part)[1])
        valid = str(year)
    elif owner.startswith('Mölndal'):
        m = re.search(r'från (\d{4}-\d\d-\d\d) och är inklusive moms.{0,150}lgh 16 A 16 A 20 A 25 A 35 A Fast avgift kr/år ([\d ]+) Överföring öre/kWh ([\d, ]+) Energiskatt',text)
        valid = m[1]
        amounts = re.findall(r'\d{1,2} \d{3}',m[2])
        rates = m[3].split()
        if len(set(rates)) != 1 or len(rates)!=5 or len(amounts)!=5:
            raise ValueError('Ändrad tabell')
        prices = dict(zip(['16A lgh']+FUSES[:4],map(number,amounts)))
        rate = number(rates[0])
    else:
        lerum = owner.startswith('Lerum')
        rate = number(re.search(r'([\d,]+) öre/kWh inkl\. moms',text)[1])
        if lerum:
            valid = str(year)
            marker = 'Elnätsavgifter '+valid
            s = html.unescape(s)
            s = s[s.index('>'+marker):]
        else:
            valid = re.search(r'Nedan gäller från och med (\d{4}-\d\d-\d\d)',text)[1]
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',s.split('</table>')[0],re.S):
            cells = [plain(x) for x in re.findall('<td[^>]*>(.*?)</td>',row,re.S)]
            if len(cells)!=3: continue
            key = cells[0]+'A' if lerum else cells[0]
            if key not in FUSES+['16A lgh']: continue
            if abs(number(cells[1])*1.25-number(cells[2]))>1: raise ValueError('Moms')
            prices[key] = number(cells[2])
    if not set(FUSES[:4])<=prices.keys() or not 0<rate<200 or not all(100<v<100000 for v in prices.values()):
        raise ValueError('Ogiltiga nätpriser')
    if len(valid)==10 and datetime.date.fromisoformat(valid)>datetime.date.today():
        raise ValueError('Framtida tariff')
    return dict(fixed=prices, rate=rate, valid=valid, url=SOURCES[owner])


def refresh(storage):
    file = storage/'grid.json'
    while True:
        today = datetime.date.today()
        data = json.loads(file.read_text()) if file.exists() else {}
        for owner,url in SOURCES.items():
            previous = data.get(owner,{})
            if previous.get('date')==str(today): continue
            try:
                with urllib.request.urlopen(url,timeout=15) as page:
                    data[owner] = dict(parse(owner,page.read(),today.year),date=str(today))
            except Exception as exc:
                print('Kunde inte uppdatera nätpris',owner,exc)
                data[owner] = dict(previous,error=True,url=url)
            tmp = file.with_suffix('.tmp')
            tmp.write_text(json.dumps(data))
            tmp.replace(file)
        time.sleep(3600)


def payload(storage):
    file = storage/'grid.json'
    return dict(north=['Sorsele', 'Berg', 'Vännäs', 'Arvidsjaur', 'Krokom', 'Piteå', 'Åre', 'Boden', 'Haparanda', 'Bjurholm', 'Lycksele', 'Älvsbyn', 'Gällivare', 'Jokkmokk', 'Malå', 'Ragunda', 'Pajala', 'Skellefteå', 'Dorotea', 'Luleå', 'Nordmaling', 'Kiruna', 'Övertorneå', 'Norsjö', 'Vilhelmina', 'Härjedalen', 'Arjeplog', 'Storuman', 'Strömsund', 'Överkalix', 'Östersund', 'Åsele', 'Umeå', 'Robertsfors', 'Kalix', 'Vindeln', 'Bräcke', 'Sollefteå', 'Ånge', 'Örnsköldsvik', 'Ljusdal', 'Malung-Sälen', 'Mora', 'Orsa', 'Älvdalen', 'Torsby'],towns=TOWNS,prices=json.loads(file.read_text()) if file.exists() else {},
                year=datetime.date.today().year)
