# Elkollen

Jämför ditt eget elhandelspris med fasta avtal från [Kollaelpris](https://www.kollaelpris.se/sv/fast-elpris). Upp till fem alternativ per kombination av elområde, bindningstid och årsvolym. För tim- och kvartspris anger du ditt förbrukningsvägda snitt. Kalkylen förutsätter oförändrat snittpris.

## Ubuntu med Docker och Compose

### Installation med bara docker-compose.yml

Skapa en mapp för appen eller återanvänd din befintliga projektmapp. Kör i den mappen:

    curl -fsSL https://raw.githubusercontent.com/greycreations/elpris/main/docker-compose.yml -o docker-compose.yml
    sudo docker compose up -d --build --wait
    sudo docker compose ps

Docker hämtar Dockerfile och appen från main i GitHub vid bygget. Det kräver internetåtkomst. Om du redan har en egen Compose-fil, säkerhetskopiera den innan du ersätter den. Behåll mappnamn, projektnamn och .env så att samma volym och port används.

Om du ser felet "failed to read dockerfile" kör du sannolikt den gamla filen med build: . eller har BUILD_CONTEXT satt till en lokal mapp. Kontrollera med sudo docker compose config. För installation med bara YAML-filen ska build.context peka på GitHub. Om flera Compose-filer finns, välj den nya uttryckligen med sudo docker compose -f docker-compose.yml up -d --build --wait.

### Bygg från en lokal klon

    git clone https://github.com/greycreations/elpris.git
    cd elpris
    sudo env BUILD_CONTEXT=. docker compose up -d --build --wait

Använd samma BUILD_CONTEXT=. vid varje lokalt bygge för att inkludera egna kodändringar.

### Öppna appen

Öppna http://127.0.0.1:8764 på servern. För åtkomst från en annan dator i ett betrott hemnät, ange Ubuntu-maskinens LAN-adress i filen .env i projektmappen. Exempel med en fiktiv adress:

    BIND_IP=192.168.1.50
    PORT=8764

Kör sedan docker compose up -d och öppna http://192.168.1.50:8764 från datorn med rätt adress. Appen saknar inloggning och TLS. Exponera den inte på internet. Alternativt behåll standardinställningen och kör en SSH-tunnel från klienten:

    ssh -L 18764:127.0.0.1:8764 användare@server

Öppna då http://127.0.0.1:18764 på klienten.

## Drift

Första hämtningen sker vid tom databas. Därefter körs kontrollen kl. 18.30 svensk tid, med nya försök var 30:e minut vid fel. En lyckad hämtning per kalenderdag. Om en hel dag saknas hämtas aktuella priser vid nästa start. Historiska luckor fylls inte i. Källans sidstruktur kan ändras. Kontrollera källans datum i appen. Sidan läser automatiskt om prisloggen.

SQLite ligger i den namngivna volymen priser under /data. Behåll mappnamnet och volymen vid uppdateringar. docker compose down -v raderar historiken. Profilen sparas separat i webbläsaren per adress. Inga uppgifter från en tidigare Windows-installation importeras automatiskt.

    docker compose logs --tail 30 elkollen
    docker compose exec elkollen python el.py --daily

Hälsokontrollen testar webbservern och databasen. Kontrollera insamlingsfel i loggen. Containern startar om automatiskt när Docker startar om, förutsatt att den inte stoppats manuellt.

Uppdatera appen med den fristående Compose-filen:

    sudo docker compose up -d --build --wait

För en lokal klon, kör git pull --ff-only och bygg sedan med BUILD_CONTEXT=. enligt ovan.

## Jämförelse och historik

Klicka på en kolumnrubrik för att sortera. Klicka igen för att vända ordningen. Lägsta årskostnad är markerad oavsett sortering. Leverantör och ursprung filtrerar både tabellen och diagrammet. Varje matchande avtal räknas en gång per dag, även när samma bolag erbjuder flera bindningstider. Diagrammet visar lägsta pris, aritmetiskt medelvärde och högsta pris i urvalet. Priserna representerar endast källans topplistor. Ett avtals frånvaro betyder inte att det har upphört.

CSV-knappen hämtar hela historiken inklusive eventuella fel, utan aktiva filter. Filen använder UTF-8 med BOM, semikolon och decimalkomma. Egna profiluppgifter ligger kvar i webbläsaren. Sidan hämtar om loggen var femte minut.

Leverantörslänkar och uppgifter om grundprodukten i suppliers.json granskades 2026-12-14. Dessa uppdateras manuellt. Produktens uttryckliga beteckning hos Kollaelpris har företräde. Förnybar el och fossilfri el är separata kategorier i filtret. Bra Miljöval kräver uttrycklig märkning. Okänt ursprung innebär inte att elen saknar miljöegenskaper. Kontrollera alltid tillval och pris på avtalssidan. För nya bolag utan katalogpost används källans bolagssida om den finns.

Nya prisrader sparar kategorin och länkarna vid insamling. Äldre sexfältsposter läses utan att ändras och kompletteras från aktuell katalog vid visning och export. Det är ingen verifiering av historiska avtalsvillkor. Behåll volymen vid uppgradering.

Kör lokala regressionstester med python -m unittest. De använder en tillfällig SQLite-databas.

## Årsförbrukning, elnät och kostnadsfördelning

Ange din förbrukning i hela kWh. Vid 2 000, 5 000 och 20 000 kWh visas källans priser. För andra volymer används de två närmaste tillgängliga årskostnaderna för samma leverantör, produkttext, elområde, ursprung och bindningstid. En linjär modell uppskattar rörligt pris och fast avgift. Med en enda observation eller orimlig lutning/negativ avgift används närmaste jämförpris. Leverantörens billigaste produkt kan skilja mellan nivåerna. Kalkylen blir särskilt osäker utanför intervallet. CSV innehåller alltid ursprungliga observationer.

Välj kommun, nätägare och huvudsäkring. Markera Räkna med i årskostnaden. Härryda och 16 A är startvärden. Kontrollera alltid fakturan. Förslagen bygger på geografiska överlapp mellan kommuner och nätområden i [Natomraden_250526](https://services2.arcgis.com/L8WLzcxhwLqd80Jx/ArcGIS/rest/services/Natomraden_250526/FeatureServer), med små gränsöverlapp bortfiltrerade. Båstad, Eslöv och Eskilstuna har manuellt kompletterade förslag. Områden kan saknas eller sakna bostadskunder. Elområde väljs separat.

Automatisk hämtning av enkla säkringstariffer från Härryda Energi, Lerum Nät, Mölndal Energi Nät och Vattenfall Eldistribution sker vid start och dagligen. Källor finns i grid.py och länkas i appen. Senaste prislista sparas i /data/grid.json. Vid fel visas eventuell sparad tariff och hämtningen upprepas varje timme. För andra bolag, tariffmodeller och säkringar väljer du Egna avgifter. Avgifter i profilen är inklusive moms. Höglast, effekt och tidsdifferentiering beräknas inte automatiskt.

Årskostnaden använder samma aktuella nätavgifter och skatt även när ett äldre elhandelsdatum visas. Skattesatser för hushåll 2026 och 2027 inklusive eventuell nedsättning enligt [Skatteverket](https://www.skatteverket.se/elskatt) kan justeras. För andra år anges skatt manuellt. Cirkeldiagrammet separerar moms från övriga delar och avser ditt eget avtal.

## Förbrukning per månad

Öppna Förbrukning per månad och välj de senaste tolv avslutade månaderna eller ett kalenderår. Under Fyll i eller granska månadsvärden anger du köpt el i kWh inklusive elbilens laddning och därav hur mycket som var hemmaladdning. Tomt är okänt, noll är ett registrerat värde. Månaderna delas mellan vyerna och sparas i webbläsaren per adress. Exportera separat CSV för att behålla en kopia.

Mätvärden går före uppskattningar. För saknade månader avsätts först den laddning som redan angivits för dem. Resten av årsförbrukningen fördelas efter antalet kalenderdagar i dessa månader. Uppskattningarna använder den aktuella årsvolymen även för äldre perioder, utan klimatmodell. När alla tolv totaler finns kan du kopiera summan avrundad till hela kWh till avtalsjämförelsen. Ändringar av månadsvärden kräver ett nytt klick för att påverka jämförelsen.
