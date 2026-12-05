# AI planer dostupnosti sadržaja: početna provera izvodljivosti

Datum provere: 4. decembar 2026.
Stanje OSM baze: 4. decembar 2026, između 11:45 i 12:07 UTC.
Popisni podaci: Popis 2022, kritični momenat 30. septembar 2022.

Svi brojevi u ovom izveštaju potiču iz preuzetih podataka i skripti u folderu projekta. Gde je broj procena modela, to je izričito navedeno.

## 1. Radno okruženje

1. Folder `E:\AI planer` je bio prazan. Napravljena je struktura `data/raw/osm`, `data/raw/census`, `data/raw/rgz`, `data/interim`, `docs` i `scripts`.
2. Sirovi OSM podaci su preuzeti u `data/raw/osm` (oko 67 MB JSON fajlova), a popisna mreža u `data/raw/census`.
3. Obrada je urađena u Pythonu (GeoPandas, Shapely, NetworkX). ArcGIS Pro nije korišćen i ne mogu da proverim nivo licence odavde.
4. Sajtovi RZS, RGZ i data.gov.rs nisu dostupni iz komandne linije, pa je mreža ćelija preuzeta preko javnog servisa GeoCensus portala u pregledaču. Excel tabele RZS još nisu preuzete.

## 2. Demografski podaci i granice

### 2.1 Statistička naselja

1. Borča i Ovča su posebna statistička naselja. Prema RZS podacima (preko citypopulation.de, potrebno potvrditi iz RZS tabele), Borča ima 51.862, Ovča 3.494, Padinska Skela 8.519, Kovilovo 760 i Dunavac 391 stanovnika.
2. Krnjača, Kotež i Reva nisu posebna naselja. Pripadaju naselju „Beograd (Palilula)” (matični broj 791075), koje obuhvata i desnu obalu (Karaburma, Višnjica, Hadžipopovac i druge).
3. To naselje ima 70,3 km², od čega 49,9 km² na levoj obali (mesne zajednice Dunavski venac, Kotež i Bara reva). Zbog toga zvanični zbir naselja ne može da se koristi kao početna jedinica za Krnjaču i Kotež.

### 2.2 Mreža ćelija 1 km²

1. RZS GeoCensus portal (pokrenut 3.9.2025) objavljuje broj stanovnika, broj domaćinstava i broj stanova po ćeliji 1 km². Portal ima javni ArcGIS REST servis sa mogućnošću upita, pa su podaci preuzeti bez ručnog prepisivanja.
2. Ćelije su u standardnoj evropskoj mreži (EPSG:3035, oznaka GRD_ID), pa se geometrija tačno rekonstruiše iz oznake ćelije.
3. Levu obalu dodiruje 125 ćelija. Za broj stanovnika 7 ćelija ima oznaku poverljivosti (C) i nema vrednost.
4. Mreža nema starosne grupe. Starost postoji samo po naseljima.
5. Uslovi RZS dozvoljavaju preuzimanje i korišćenje podataka uz obavezno navođenje RZS kao izvora i jasno označavanje svake izmene ili preračuna.

### 2.3 Provera usklađenosti mreže i naselja

Raspodela stanovnika svake ćelije na stambene OSM zgrade prema površini osnove, pa zbir po naseljima:

| Jedinica | Zbir iz mreže i OSM zgrada | Zvanično naselje | Razlika |
|---|---|---|---|
| Borča | 52.118 | 51.862 | 0,5% više |
| Ovča | 3.392 | 3.494 | 2,9% manje |
| Kovilovo | 758 | 760 | zanemarljiva |
| Padinska Skela | 7.164 | 8.519 | preuzimanje zgrada nije pokrilo severni deo |
| Krnjača, Kotež, Reva | 30.054 | ne postoji | samo procena modela |

Zaključak: mreža 1 km² je najmanja jedinica sa zvaničnim brojem i geometrijom, a zbirovi naselja mogu da služe kao druga kontrola. Ova provera je gruba (samo površina osnove, bez spratnosti), ali pokazuje da se izvori međusobno slažu.

### 2.4 Posebni slučajevi

1. Ćelija `N2484000E5141000` ima 448 stanovnika, 0 domaćinstava i 0 stanova. U njoj se nalazi Kazneno popravni zavod Padinska Skela (OSM). To je kolektivno stanovništvo i ne sme da se rasporedi na kuće niti da se računa kao potražnja za vrtiće ili škole.
2. Ćelije koje presecaju Dunav ili granicu opštine (24 naseljene ćelije delimično leže na levoj obali) zahtevaju zgrade iz cele ćelije. Trenutno preuzimanje zgrada ne pokriva ceo južni deo tih ćelija.
3. Popis je iz 2022, a OSM zgrade iz decembra 2026. Zgrade izgrađene posle popisa dobiće deo stanovnika iz 2022. To je ograničenje koje mora biti vidljivo u aplikaciji.

## 3. Pokrivenost OSM podacima

### 3.1 Zgrade

Jezgro obuhvata (Borča, Ovča, Krnjača, Kotež, Reva) ima 27.822 zgrade. Cela leva obala u preuzetom obuhvatu ima 29.674 zgrade.

1. Vrednosti oznake `building`: house 74,2%, yes 20,1%, apartments 3,8%, commercial 0,7%, industrial 0,4%.
2. Udeo neodređenih zgrada (`building=yes`) se jako razlikuje po delovima: Borča 5,6%, Krnjača, Kotež i Reva 17,1%, Ovča 85,5%, Padinska Skela 92,8%. Za Ovču i Padinsku Skelu klasifikacija mora da se oslanja na pravila (adresa, veličina, namena zemljišta, položaj u dvorištu).
3. Spratnost (`building:levels`) postoji za samo 510 zgrada (1,7%). Kod višeporodičnih zgrada (apartments, 1.132 objekta) spratnost je upisana za 14,3%. Ovo je najveća slabost za raspodelu stanovništva.
4. Geometrijske greške: 0. Parovi zgrada sa preklapanjem većim od 10%: 0. Delovi zgrada (`building:part`): 2.
5. Zgrade manje od 40 m²: Borča 8,1%, Ovča 14,6%, Padinska Skela 13,7%. Među njima su verovatno pomoćni objekti u dvorištima.
6. Adresu ima 64% zgrada u Borči, 66% u Krnjači, Kotežu i Revi i 53% u Ovči. Od 2.747 samostalnih adresnih tačaka na levoj obali, 705 je dalje od 15 m od bilo koje mapirane zgrade. To su kandidati za nemapirane zgrade, ali nisu dokaz.
7. Gustina kao kontrola: u ćelijama koje su cele na levoj obali i imaju bar 100 stanovnika, medijana je 20,8 stanovnika na 1.000 m² osnove, a raspon od 7,7 do 84. Krajnje vrednosti treba ručno pregledati.

### 3.2 Sadržaji (jezgro obuhvata, OSM bez provere)

Broj je za jezgro obuhvata, a udeli popunjenih atributa za celu levu obalu.

| Kategorija | Broj u OSM | Napomena o kvalitetu |
|---|---|---|
| Predškolske ustanove | 10 | 73% ima naziv; operater i kapacitet ne postoje |
| Škole (osnovne i jedna srednja) | 7 | srednja škola nije označena kao srednja (pogrešna klasifikacija po tagovima) |
| Zdravstvo, opšte (domovi zdravlja, stanice, ambulante, privatne ordinacije) | 10 | „Ambulanta Kotež” postoji i kao tačka i kao poligon |
| Stomatolozi | 4 | |
| Apoteke | 24 | radno vreme za 76%, operater za 16% |
| Supermarketi | 15 | |
| Prodavnice mešovite robe | 34 | |
| Specijalizovana prehrana (pekare, mesare, piljarnice, pijace) | 30 | |
| Pošte | 8 | potpuni atributi, uključujući operatera |
| Biblioteke | 3 unosa | isti naziv mreže biblioteka; treba utvrditi da li su ogranci ili duplikati |
| Parkovi | 13 | naziv ima 7% |
| Igrališta | 10 | |
| Sportski objekti i tereni | 13 i 51 | |

1. Javni ili privatni karakter (`operator:type`) praktično ne postoji, osim kod pošta. Kapacitet ne postoji ni za jednu kategoriju.
2. Primer nepotpunosti: u novinskim izvorima se pominju vrtići „Maštaonica” (Borča) i „Srna” (Ovča). Nijedan se ne pojavljuje pod tim nazivom u OSM podacima. Vrtiće zato obavezno proveravamo zvaničnim spiskovima.
3. Ulazi u parkove i komplekse su retko mapirani, pa parkove ostavljamo za drugu fazu.

### 3.3 Mreža

1. Dužina puteva koji dodiruju levu obalu: poljski putevi (track) 397 km, stambene ulice 337 km, servisni putevi 142 km, magistralni putevi 78 km, staze (path) 66 km, nekategorisani 54 km, pešačke staze 28 km.
2. U pešačkom grafu 99,4% čvorova leve obale pripada jednoj povezanoj celini. Izolovano je 172 čvora i 10,8 km mreže. Te delove označavamo upozorenjem, ne kao nedostatak usluge.
3. Trotoari su tagovani na 1,5% puteva. Pešačko kretanje zato modelujemo po osovinama ulica, uz isključenje autoputeva i puteva sa zabranom za pešake. To je dokumentovana pretpostavka.
4. Pančevački most ima posebne pešačke staze, a Pupinov most biciklističke staze sa dozvolom za pešake. Postoji i 49 km planiranih puteva i 18 km puteva u izgradnji, koji ne ulaze u postojeću mrežu (mogu biti poseban scenario).
5. Javni prevoz ne modelujemo jer nemamo mrežu linija i red vožnje.

## 4. Predlog obuhvata

1. Jezgro (prikaz, potražnja, pokazatelji): naselje Borča, naselje Ovča i levoobalni deo naselja Beograd (Palilula), tj. Krnjača, Kotež i Reva. Prema modelu, oko 85.600 stanovnika (52.118 + 3.392 + 30.054).
2. Analitički pojas (mreža i postojeći sadržaji): cela leva obala Palilule i desna obala u pojasu oko Pančevačkog i Pupinovog mosta. Sadržaji van jezgra ulaze u proračun dostupnosti, ali se ne prikazuju kao deo obuhvata.
3. Padinska Skela i Kovilovo: predlažem ih kao proširenje u drugoj fazi. Prostorno su odvojeni, pretežno seoski, sa institucionalnim stanovništvom i slabijim tagovima zgrada.

## 5. Početne kategorije za razvoj

Arhitektura je višekategorijska od početka. Za prvu potpunu obradu predlažem šest kategorija različite prirode:

1. Predškolske ustanove (javne i privatne odvojeno).
2. Osnovne škole.
3. Primarna zdravstvena zaštita (javne zdravstvene stanice i ambulante; privatne ordinacije kao poseban sloj).
4. Apoteke.
5. Prodavnice svakodnevnog snabdevanja (supermarketi i mešovita roba; komercijalni cilj odvojen od društvenog).
6. Pošte (dobro opisane u OSM, korisne kao kontrolni primer).

Druga faza: parkovi i igrališta (posle mapiranja ulaza), sport, biblioteke i kultura, srednje škole.

Predlog taksonomije za svaki sadržaj: funkcija (kategorija i potkategorija), vlasništvo (javno, privatno, nepoznato), način pristupa (opšti, uz upis ili članstvo, nepoznato), nivo provere (samo OSM, potvrđeno zvaničnim spiskom, ručno provereno) i izvor.

## 6. Šta je pouzdano, šta aproksimiramo, šta dopunjujemo

### Pouzdano

1. Broj stanovnika, domaćinstava i stanova po ćeliji 1 km² (zvanično, Popis 2022).
2. Zbirovi i starosna struktura za naselja Borča i Ovča (zvanično, posle preuzimanja tabela).
3. Topologija pešačke mreže (povezanost, mostovi), uz navedena upozorenja.
4. Granice naselja i mesnih zajednica (OSM kopija RGZ registra).

### Aproksimiramo

1. Raspored stanovnika unutar ćelije (po zgradama, sa težinama i više varijanti).
2. Spratnost za oko 98% zgrada (pravila po tipu i veličini, sa rasponima i oznakom pouzdanosti).
3. Starosne grupe unutar ćelije (pretpostavka ravnomernog udela naselja). Za Krnjaču i Kotež starosna struktura naselja Beograd (Palilula) meša obe obale, pa pravimo varijante.
4. Pešačku udaljenost po osovinama ulica.

### Dopunjujemo

1. Zvanične spiskove vrtića (javni vrtići Palilule i spisak verifikovanih privatnih ustanova Ministarstva prosvete), škola i jedinica Doma zdravlja Palilula.
2. Spratnost višeporodičnih zgrada (vizuelna provera počev od zgrada sa najvećim uticajem).
3. Excel tabele RZS po naseljima (ukupno, starost i pol, stanovi).
4. Po potrebi Adresni registar RGZ za otkrivanje nemapiranih zgrada.

## 7. Tehničko rešenje

1. Priprema i analiza: Python skripte u GitHub repozitorijumu (GeoPandas, NetworkX ili OSMnx). Rezultat je ponovljiv i ne zavisi od ArcGIS ekstenzija.
2. ArcGIS Pro: vizuelna kontrola kvaliteta, ručna dopuna spratnosti i kartografski prikazi za predavanje. Network Analyst nije potreban; ako postoji u licenci, može da posluži za proveru rezultata.
3. Unapred izračunato: stanovništvo po zgradama u više varijanti, agregacija u heksagone ili kvadrate 100 m, udaljenost svake tačke potražnje do najbližeg sadržaja po kategoriji i retka matrica udaljenosti od kandidatskih tačaka do tačaka potražnje do najvećeg praga.
4. Na zahtev, u pregledaču: pokrivenost za izabrani prag, ponderisana udaljenost, percentili, zajednički efekat više kandidata uz korekciju preklapanja, osetljivost na varijante. Ovo se računa u milisekundama iz unapred izračunatih matrica, bez troška servera.
5. Veb aplikacija: statična stranica (MapLibre GL JS ili ArcGIS Maps SDK for JavaScript) na GitHub Pages.
6. AI asistent: mala serverska funkcija čuva OpenAI ključ. Model dobija definisane alate (izbor kategorije, prag, analiza pokrivenosti, predlog k lokacija, poređenje lokacija, pregled označene zone, objašnjenje promene). Alati se izvršavaju nad aktivnim scenarijem u pregledaču, a model dobija samo strukturisan rezultat.
7. Kontrola troška: ograničenje zahteva po korisniku i dnevni limit, ograničenje dužine odgovora, keš za primere sa predavanja, tvrdo ograničenje budžeta u OpenAI projektu i demo režim sa snimljenim odgovorima kada se budžet potroši. Javni rad bez ograničenja nije moguć u budžetu od 10 do 20 dolara.

## 8. Faze razvoja

1. Faza 1, stanovništvo: dopuna zgrada za ceo obuhvat ćelija, klasifikacija zgrada, spratnost, raspodela u najmanje tri varijante. Provera: zbir svake ćelije sačuvan, nestambene zgrade bez stanovnika, odstupanje od zbirova naselja prijavljeno.
2. Faza 2, sadržaji: taksonomija, poređenje sa zvaničnim spiskovima, uklanjanje duplikata, pristupne tačke. Provera: tabela uparivanja OSM i zvaničnih spiskova sa nivoom provere.
3. Faza 3, dostupnost: pešački graf, pragovi po kategoriji (izvor ili oznaka „ilustrativno”), pokazatelji i zajednički pregled više kategorija. Provera: uzorak putanja ručno pregledan, izolovani delovi označeni.
4. Faza 4, kandidati i SDSS: generisanje kandidata na mreži, matrica, pohlepni izbor sa korekcijom preklapanja, stabilnost kroz varijante. Provera: zajednički efekat nije zbir pojedinačnih.
5. Faza 5, veb aplikacija: karta, paneli, kartice kandidata, izvoz scenarija.
6. Faza 6, AI asistent: alati, serverska funkcija, ograničenja, testovi da AI koristi rezultate aktivnog scenarija.
7. Faza 7, metodološke provere i materijal za predavanje (GIS, PSS, SDSS, DMAIC kroz demo).

## 9. Otvorena pitanja

1. Nivo ArcGIS Pro licence i ekstenzije (ArcGIS Pro, podešavanja, Licensing). Ne blokira rad jer rešenje ne zavisi od ekstenzija.
2. Preuzimanje tri Excel tabele RZS (linkovi su u `docs/izvori_podataka.csv`) u `data/raw/census`.
3. Potvrda obuhvata: jezgro bez Padinske Skele u prvoj fazi.
4. Način kretanja u prvoj verziji: predlažem samo pešačenje, a automobil kasnije kao poseban scenario.

## 10. Izvori

1. RZS, GeoCensus portal i javni servis mreže ćelija: https://geocensus.stat.gov.rs
2. RZS, Excel tabele Popisa 2022: https://popis2022.stat.gov.rs/en-us/rezultati/excel
3. RZS, uslovi korišćenja: https://www.stat.gov.rs/sr-latn/copyright/
4. OpenStreetMap saradnici, ODbL: https://www.openstreetmap.org/copyright
5. RGZ, Adresni registar: https://data.gov.rs/sr/datasets/adresni-registar/
6. Ministarstvo prosvete, verifikovane privatne predškolske ustanove (stanje do 20.8.2025): https://prosveta.gov.rs/wp-content/uploads/2025/09/Za-sajt-Verifikovane-predskolske-ustanove-25.09.2025.-2.pdf
