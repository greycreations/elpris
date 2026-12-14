# Elkollen

Jämför ditt eget elhandelspris med fasta avtal från [Kollaelpris](https://www.kollaelpris.se/sv/fast-elpris). Upp till fem alternativ per kombination av elområde, bindningstid och årsvolym. För tim- och kvartspris anger du ditt förbrukningsvägda snitt. Kalkylen förutsätter oförändrat snittpris.

## Ubuntu med Docker och Compose

    git clone https://github.com/greycreations/elpris.git
    cd elpris
    docker compose up -d --build
    docker compose ps

Öppna http://127.0.0.1:8764 på servern. För åtkomst från en annan dator i ett betrott hemnät, ange Ubuntu-maskinens LAN-adress i filen .env i projektmappen. Exempel med en fiktiv adress:

    BIND_IP=192.168.1.50
    PORT=8764

Kör sedan docker compose up -d och öppna http://192.168.1.50:8764 från datorn med rätt adress. Appen saknar inloggning och TLS. Exponera den inte på internet. Alternativt behåll standardinställningen och kör en SSH-tunnel från klienten:

    ssh -L 18764:127.0.0.1:8764 användare@server

Öppna då http://127.0.0.1:18764 på klienten.

## Drift

Första hämtningen sker vid tom databas. Därefter körs kontrollen kl. 18.30 svensk tid, med nya försök var 30:e minut vid fel. En lyckad hämtning per kalenderdag. Om en hel dag saknas hämtas aktuella priser vid nästa start. Historiska luckor fylls inte i. Källans sidstruktur kan ändras. Kontrollera källans datum i appen och ladda om sidan för färska priser.

SQLite ligger i den namngivna volymen priser under /data. Behåll mappnamnet och volymen vid uppdateringar. docker compose down -v raderar historiken. Profilen sparas separat i webbläsaren per adress. Inga uppgifter från en tidigare Windows-installation importeras automatiskt.

    docker compose logs --tail 30 elkollen
    docker compose exec elkollen python el.py --daily

Hälsokontrollen testar webbservern och databasen. Kontrollera insamlingsfel i loggen. Containern startar om automatiskt när Docker startar om, förutsatt att den inte stoppats manuellt.

Uppdatera med:

    git pull --ff-only
    docker compose up -d --build
