# SpatialIQ: dostupnost sadržaja na levoj obali Dunava

Nastavni demo za prostorno planiranje: interaktivna karta dostupnosti javnih i komercijalnih sadržaja za Borču, Ovču, Krnjaču, Kotež i Revu (Beograd, opština Palilula), sa predlogom novih lokacija i AI asistentom koji tumači rezultate aplikacije.

Aplikacija: https://mimicgoran.github.io/SpatialIQ/

## Šta radi

1. Za 26 vrsta sadržaja računa mrežnu udaljenost (pešice) ili vreme vožnje (automobil) od svake stambene zgrade do najbližeg sadržaja.
2. Pokazuje koliko ljudi ciljne grupe je u okviru izabranog praga, a koliko van njega.
3. Predlaže nove lokacije (pohlepni izbor sa korekcijom preklapanja) ili ocenjuje lokacije koje korisnik postavi klikom, i prikazuje stanje pre i posle.
4. Asistent prevodi pitanje u parametre, pokreće iste funkcije kao panel i objašnjava rezultat. Ne računa i ne izmišlja brojeve ni lokacije.

## Važna ograničenja

1. Stanovništvo po zgradama je modelovana procena: Popis 2022 (mreža 1 km²) raspoređen na OSM zgrade prema površini, etažama i stambenom udelu.
2. Sadržaji potiču iz OpenStreetMapa i nisu potvrđeni zvaničnim spiskovima. Nedostatak u OSM nije dokaz da sadržaj ne postoji.
3. Pragovi i brzine vožnje su ilustrativni. Javni prevoz i kapacitet ustanova nisu modelovani.
4. Predložena lokacija je analitička tačka za dalje ispitivanje, a ne potvrda slobodne parcele, vlasništva ili dozvole gradnje.

## Struktura

1. `app/`: veb aplikacija (statična stranica, MapLibre GL JS, pripremljeni podaci u `app/data`). `python app/build.py` pravi `index.html` iz `index.src.html`, `core.js`, `ai.src.js`, `ai_rules.txt` i `ai_tools.json`, kao i `server/worker.js`.
2. `server/`: serverska funkcija za asistenta (Cloudflare Workers, OpenAI Responses API) sa ograničenjem zahteva i dnevne potrošnje. Uputstvo: `server/README.md`.
3. `scripts/`: Python skripte za pripremu podataka (OSM, popis, raspodela stanovništva, mreže, dostupnost).
4. `docs/`: izveštaj izvodljivosti, metodologija i opis aplikacije.
5. `tests/`: testovi alata asistenta, serverske funkcije i prikaza.

## Izvori podataka

1. © OpenStreetMap saradnici, licenca ODbL: https://www.openstreetmap.org/copyright
2. Republički zavod za statistiku, Popis stanovništva, domaćinstava i stanova 2022 (mreža 1 km² i tabele po naseljima). Podaci su preračunati; raspodela na zgrade je procena autora, a ne podatak RZS.
3. MapLibre GL JS, licenca BSD-3-Clause.
