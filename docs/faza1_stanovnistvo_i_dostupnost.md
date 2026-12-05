# Faza 1: stanovništvo, kategorije i prva analiza dostupnosti

Datum: 4. decembar 2026.
Stanje OSM baze: 4. decembar 2026, između 11:45 i 13:11 UTC.
Popisni podaci: Popis 2022, kritični momenat 30. septembar 2022.

Brojevi u ovom dokumentu su izlazi skripti iz foldera `scripts/faza1`. Procene modela su označene kao procene.

## 1. Dogovorene odluke

1. Načini kretanja u prvoj verziji: pešačenje (mrežna udaljenost u metrima) i automobil (vreme vožnje u minutima). Javni prevoz nije modelovan.
2. Kategorije: 26 kategorija u 7 domena (tabela u odeljku 6). Arhitektura je višekategorijska, a lista se proširuje dodavanjem reda u `taksonomija.csv` i pravila u `taxonomy.py`.
3. Nema ručne obrade u ArcGIS Pro. Svi podaci su preuzeti i obrađeni skriptama.

## 2. Automatski preuzeti izvori

1. RZS Portal otvorenih podataka: starost po petogodišnjim grupama, domaćinstva, prosečan broj članova, broj i korisna površina stanova, sve po naseljima. Zbir starosnih grupa se poklapa sa ukupnim brojem za svako naselje.
2. Zvanični zbir naselja „Beograd (Palilula)” je 113.883 stanovnika, za obe obale zajedno. Zato je početna jedinica za Krnjaču, Kotež i Revu ćelija 1 km², a ne naselje.
3. GHSL GHS-BUILT-H (JRC, CC BY 4.0, 100 m, epoha 2018): visine su preuzete, ali je korelacija sa poznatom OSM spratnošću samo 0,42. Zgrade sa 4 i 5 etaža imaju prosečnu GHSL visinu oko 6 m, jer je vrednost prosek ćelije od 100 m. GHSL se zato ne koristi za spratnost, već samo kao zabeležen pomoćni podatak.
4. Google 3D prikaz nije korišćen. Uslovi Map Tiles API ne dozvoljavaju izvlačenje geopodataka ni mašinsko tumačenje sadržaja.
5. OSM je dopunjen tako da pokrije sve ćelije mreže koje dodiruju levu obalu, a automobilska mreža i ključni sadržaji obuhvataju i šire okruženje (do Zemuna, centra grada i Pančeva).

## 3. Model stanovništva

### 3.1 Postupak

1. Početna jedinica: ćelija 1 km² RZS. Svaka zgrada pripada tačno jednoj ćeliji prema svojoj reprezentativnoj tački, pa nema duplog računanja zgrada koje seku granicu ćelije.
2. Klasifikacija zgrada na levoj obali: stambena 22.875, verovatno stambena 4.148 (neodređena zgrada, pravilo), pomoćna 1.650, nestambena 819, kolektivni smeštaj 20 objekata (kompleks zatvora).
3. Pravila za neodređene zgrade (`building=yes`): oznaka sadržaja na zgradi znači nestambenu; namena zemljišta (industrija, trgovina, groblje i slično) znači nestambenu; osnova manja od 25 m² znači pomoćnu; zgrada bez adrese manja od 80 m² na 20 m od zgrade sa adresom znači pomoćnu; osnova veća od 1.500 m² van stambene namene znači nestambenu; ostalo je verovatno stambeno.
4. Stambeni udeo: 1 za stambene zgrade; za zgradu sa sadržajem u prizemlju (etaže minus jedna) podeljeno sa etažama, a za porodične kuće sa sadržajem 0,5.
5. Etaže: OSM vrednost ako postoji (504 zgrade); višeporodične zgrade bez podatka dobijaju medijanu poznate OSM spratnosti višeporodičnih zgrada leve obale, 5 etaža (975 zgrada); kuće i neodređene zgrade 1,5 etaža (28.033 zgrade).

### 3.2 Tri varijante raspodele (scenariji osetljivosti)

1. V1, površina: težina je površina osnove stambene zgrade.
2. V2, osnovni model iz specifikacije: površina × etaže × stambeni udeo.
3. V3, kalibrisana na zvanični broj stanova: iz 120 ćelija sa poznatim brojem stanova ocenjeno je da kuća u proseku nosi 0,93 stana, a višeporodična zgrada 0,064 stana po m² osnove (pri 5 etaža). Težina zgrade je procenjeni broj stanova.

### 3.3 Provere

1. Zbir svake ćelije je očuvan u sve tri varijante (najveće odstupanje manje od 0,000001 stanovnika).
2. Nestambene i pomoćne zgrade nemaju stanovnike.
3. Ćelija sa 448 stanovnika, 0 domaćinstava i 0 stanova raspoređena je na objekte kazneno popravnog zavoda i isključena iz potražnje za decu.
4. Sedam poverljivih ćelija (oznaka C) ostalo je sa nepoznatim brojem stanovnika. To su seoske ćelije sa malo zgrada.
5. Jedna ćelija sa 18 stanovnika nema stambenu OSM zgradu. Stanovnici nisu raspoređeni, a ćelija je prijavljena kao nedostatak podataka.
6. Poređenje sa zvaničnim naseljima (zbir zgrada po naselju; razlika potiče od ćelija koje seku granicu naselja):

| Jedinica | V1 | V2 | V3 | Zvanično |
|---|---|---|---|---|
| Borča | 52.115 | 51.645 | 51.304 | 51.862 |
| Ovča | 3.397 | 3.463 | 3.534 | 3.494 |
| Krnjača, Kotež, Reva | 30.059 | 30.460 | 30.737 | nema |

7. Dijagnostika površine: kuće sa pravilom od 1,5 etaže već imaju više bruto površine od ukupne zvanične površine stanova Borče. Pravilo o spratnosti kuća zato precenjuje stambenu površinu. Zbog toga V3, oslonjena na zvanični broj stanova, služi kao glavna kontrola V2.
8. Oko 12.500 stanovnika (V2) nalazi se u zgradama koje su stambene samo po pravilu. To je glavni izvor nesigurnosti raspodele.
9. Popis je iz 2022, a zgrade iz 2026. Zgrade izgrađene posle popisa dobijaju deo stanovnika iz 2022. Model nije procena današnjeg stanovništva.

### 3.4 Ciljne grupe

Udeo grupe u zgradi jednak je udelu u naselju (ravnomeran udeo unutar naselja). Grupe se dobijaju linearnom podelom petogodišnjih grupa: deca 0 do 6 = (0 do 4) + 0,4 × (5 do 9); deca 7 do 14 = 0,6 × (5 do 9) + (10 do 14); mladi 15 do 18 = 0,8 × (15 do 19). Za Krnjaču i Kotež postoje dve varijante: struktura naselja Beograd (Palilula), koje meša obe obale, i struktura Borče. Broj dece nije broj dece koja traže mesto u vrtiću ili školi.

## 4. Mreže

1. Pešačka mreža: 192.062 čvora; 98,5% u najvećoj povezanoj celini. Isključeni su autoputevi, magistrale bez pešačkog pristupa, putevi u izgradnji i planirani putevi. Samo 2 zgrade sa stanovnicima vezuju se na izolovan deo mreže i označene su.
2. Automobilska mreža: 198.688 čvorova, jednosmerne ulice uvažene; 98,1% čvorova u najvećoj jako povezanoj celini.
3. Brzine za automobil su ilustrativne po klasi puta (na primer stambena ulica 25 km/h, magistralni put 50 km/h), bez gužve. Vreme ne uključuje pešačenje do vozila i parkiranje.
4. Pristup velikim kompleksima: čvorovi mreže do 25 m od granice poligona; tačka sadržaja vezuje se na najbliži čvor.

## 5. Sadržaji

1. Iz OSM je izdvojeno 10.367 sadržaja u 26 kategorija, a uklonjena su 72 duplikata (tačka unutar poligona iste kategorije ili isti naziv na manje od 100 m).
2. Vlasništvo je poznato samo za pošte i javne zdravstvene jedinice. Za ostale kategorije ostaje nepoznato, a ne podrazumeva se.
3. Nijedan sadržaj nije potvrđen zvaničnim spiskom. Nivo provere je „samo OSM”.
4. Primeri nepotpunosti: vrtići „Maštaonica” (Borča) i „Srna” (Ovča) pominju se u novinskim izvorima, ali ih nema u OSM. U jezgru nema nijednog kulturnog ni društvenog centra niti ustanove socijalne zaštite u OSM. Takve kategorije se prikazuju kao nedovoljno proverene, ne kao nedostatak usluge.

## 6. Prvi pokazatelji (jezgro, oko 85.600 stanovnika po modelu, varijanta V2)

Pragovi su ilustrativni dok se ne zamene vrednostima iz izvora. Udeo je deo ciljne grupe čija je mrežna udaljenost (pešice) ili vreme vožnje (automobil) do najbližeg sadržaja unutar praga. Raspon prikazuje promenu kroz varijante V1, V2 i V3.

| Kategorija | Ciljna grupa | U jezgru (OSM) | Pešice: prag | Udeo unutar (V2) | Raspon V1 do V3 | P90 pešice | Automobil: prag | Udeo unutar (V2) |
|---|---|---|---|---|---|---|---|---|
| Predškolske ustanove | 0 do 6 | 10 | 600 m | 36% | 32 do 39% | 3,1 km | 5 min | 88% |
| Osnovne škole | 7 do 14 | 6 | 1000 m | 53% | 50 do 55% | 2,6 km | 5 min | 90% |
| Srednje škole | 15 do 18 | 1 | 2000 m | 10% | 10 do 11% | 7,2 km | 15 min | 99% |
| Primarna zdravstvena zaštita (javna) | svi | 5 | 1000 m | 50% | 46 do 54% | 3,3 km | 10 min | 97% |
| Privatne ordinacije i poliklinike | svi | 7 | 1000 m | 42% | 40 do 44% | 3,2 km | 10 min | 97% |
| Stomatološke ordinacije | svi | 4 | 1000 m | 33% | 33 do 34% | 3,2 km | 10 min | 97% |
| Bolnice i klinike | svi | 0 | 3000 m | 1% | 1 do 1% | 7,8 km | 15 min | 99% |
| Apoteke | svi | 24 | 800 m | 47% | 46 do 49% | 2,5 km | 5 min | 90% |
| Biblioteke | svi | 3 | 1500 m | 53% | 52 do 54% | 3,2 km | 10 min | 98% |
| Kulturni i društveni centri | svi | 0 | 1500 m | 0% | 0 do 0% | 7,7 km | 10 min | 39% |
| Sportski objekti (sale, bazeni, centri) | svi | 13 | 1500 m | 51% | 51 do 51% | 3,1 km | 10 min | 99% |
| Otvoreni sportski tereni | 7 do 18 | 51 | 800 m | 63% | 61 do 65% | 1,7 km | 5 min | 96% |
| Parkovi i javne zelene površine | svi | 13 | 500 m | 27% | 23 do 30% | 2,8 km | 5 min | 88% |
| Dečja igrališta | 0 do 14 | 10 | 400 m | 13% | 10 do 14% | 4,3 km | 5 min | 68% |
| Pošte | svi | 8 | 1000 m | 59% | 57 do 61% | 2,5 km | 5 min | 92% |
| Uprava i mesne zajednice | 18+ | 4 | 2000 m | 71% | 71 do 71% | 3,7 km | 10 min | 96% |
| Policija | svi | 1 | 3000 m | 55% | 55 do 56% | 4,4 km | 10 min | 95% |
| Socijalna zaštita | 65+ | 0 | 2000 m | 0% | 0 do 0% | 7,4 km | 10 min | 28% |
| Supermarketi | svi | 15 | 800 m | 52% | 51 do 53% | 1,9 km | 5 min | 96% |
| Prodavnice mešovite robe | svi | 34 | 400 m | 30% | 29 do 31% | 1,7 km | 5 min | 97% |
| Pekare, mesare, piljarnice | svi | 26 | 500 m | 32% | 29 do 35% | 2,3 km | 5 min | 93% |
| Pijace | svi | 4 | 1500 m | 67% | 65 do 68% | 3,4 km | 10 min | 98% |
| Banke | 18+ | 9 | 1500 m | 72% | 71 do 73% | 2,9 km | 10 min | 98% |
| Bankomati | 18+ | 14 | 800 m | 48% | 45 do 49% | 2,2 km | 5 min | 93% |
| Kafići i restorani | svi | 59 | 500 m | 45% | 42 do 48% | 1,8 km | 5 min | 94% |
| Benzinske stanice | 18+ | 13 | nije primenljivo | | | | 5 min | 91% |

Tumačenje: udeo stanovništva izvan pešačkog praga je velik i zbog toga što jezgro obuhvata i retko naseljene delove (Bara Reva, okolina Ovče). Za kategorije sa malo OSM podataka (kultura, socijalna zaštita, igrališta, vrtići) niski udeli mogu biti posledica nepotpunih podataka.

## 7. Sledeći koraci

1. Zvanična provera javnih sadržaja: spisak verifikovanih privatnih vrtića Ministarstva prosvete, jedinice Doma zdravlja „Dr Milutin Ivković” i vrtići PU „Boško Buha”, osnovne škole. Uparivanje sa OSM i polje nivoa provere.
2. Pragovi iz izvora (planski normativi) umesto ilustrativnih vrednosti, uz podesive pragove u aplikaciji.
3. Zajednički pokazatelj više kategorija i karta potreba (broj kategorija ispod praga, apsolutni broj i udeo).
4. Kandidatske lokacije na mreži, retka matrica udaljenosti, izbor više lokacija sa korekcijom preklapanja i stabilnost kroz V1, V2 i V3.
5. Veb aplikacija i AI asistent sa alatima nad aktivnim scenarijem.

## 8. Izvori

1. RZS Portal otvorenih podataka: https://opendata.stat.gov.rs/odata/
2. RZS GeoCensus portal: https://geocensus.stat.gov.rs
3. JRC GHSL na AWS Open Data: https://registry.opendata.aws/ghs-built-v/
4. Google Map Tiles API, politike: https://developers.google.com/maps/documentation/tile/policies
5. OpenStreetMap saradnici, ODbL: https://www.openstreetmap.org/copyright
