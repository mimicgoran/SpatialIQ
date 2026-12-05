# Interaktivna aplikacija sa AI asistentom

Datum: 4. decembar 2026.
Adresa (vidljiva samo vlasniku dok je ne podeli): https://claude.ai/artifact/FnGb1VhmFCj3zx1tjKcqLs
Lokalna kopija: `E:\AI planer\app` (index.html, podaci u `app/data`), serverska funkcija za javnu verziju u `E:\AI planer\server`, testovi u `E:\AI planer\tests`.

## Šta radi

1. Velika karta: ulice obojene po mrežnoj udaljenosti (pešice) ili vremenu vožnje (automobil) do najbližeg sadržaja, u pet klasa u odnosu na prag; zgrade u istim bojama pri zumiranju; heksagoni (H3, rezolucija 9) sa brojem ljudi ciljne grupe van praga. Legenda prikazuje stvarne vrednosti (na primer do 500 m, 500 do 1.000 m u okviru praga od 1.000 m).
2. Izbor 26 kategorija, načina kretanja, praga (podesiv, označen kao ilustrativan ili korisnički), varijante raspodele stanovništva (V1, V2, V3), vlasništva i starosne varijante za Krnjaču i Kotež.
3. Pokazatelji jezgra: ciljna grupa, broj u pragu i van praga, ponderisana prosečna udaljenost, prag najlošije opsluženih 10%, nedostupno u mreži, broj sadržaja; upozorenja za nedovoljno proverene kategorije.
4. Nove lokacije: klik na kartu ili predlog sistema (1 do 5 lokacija, cilj „najviše novih ljudi u pragu” ili „prednost najlošije opsluženima”). Kartica lokacije prikazuje samostalni efekat, efekat uz prethodne lokacije, smanjenje prosečne udaljenosti, promenu P90, preklapanje sa postojećom pokrivenošću i stabilnost kroz V1, V2 i V3. Zajednički efekat svih lokacija računa se sa korekcijom preklapanja.
5. Označena zona: pravougaonik sa dva klika; za svaku kategoriju udeo ciljne grupe u pragu, od najslabije dostupne.
6. Više kategorija: broj kategorija van praga po heksagonu ili ponderisani indeks sa vidljivim i promenljivim težinama.
7. Kopiranje scenarija kao JSON (parametri, pokazatelji, lokacije, zona, ograničenja i poslednje pitanje i odgovor asistenta).
8. Oznake porekla: zvanični podatak, modelovana procena, korisnički scenario. Dijalog „Izvori i pretpostavke”.
9. Asistent (dugme „Asistent” u traci naslova), opisan ispod.

## AI asistent

Uloga je uža od opšteg razgovora: složena pitanja, objašnjenje promena između scenarija i pisanje obrazloženja. Asistent ne računa ništa sam.

1. Tok: pitanje, tumačenje parametara, poziv alata nad aktivnim scenarijem (karta i panel se menjaju), odgovor sa brojevima iz rezultata alata i ograničenjima.
2. Alati (6): postavljanje analize (pokazatelji jezgra, po naseljima, stabilnost kroz V1 do V3, mesta sa najviše ljudi van praga), predlog lokacija, stanje scenarija sa istorijom poslednjih analiza, analiza područja (jezgro, Borča, Ovča, „Krnjača, Kotež i Reva”, označena zona), poređenje namena za postojeću lokaciju, zajednički pregled više kategorija.
3. Mesta se opisuju iz podataka, kao udaljenost i pravac od oznake naselja na karti. Koordinate dolaze samo iz predloga sistema ili klika korisnika.
4. Uputstva modelu (`app/ai_rules.txt`) i opis alata (`app/ai_tools.json`) su zajednički za oba načina rada; `python app/build.py` pravi `index.html` i `server/worker.js`.
5. U Claude aplikaciji asistent koristi Claude preko naloga osobe koja gleda stranicu (prvi poziv traži odobrenje). Podrazumevan je brži model; „temeljniji model” je sporiji. Ne troši budžet projekta.
6. U javnoj verziji (na primer GitHub Pages) koristi OpenAI preko serverske funkcije na Cloudflare Workers: ključ ostaje na serveru, server sam dodaje uputstva i alate, ograničava broj zahteva po adresi na sat, dnevnu potrošnju (podrazumevano 0,50 USD), veličinu zahteva i odgovora i kešira prvi korak za isto pitanje u istom stanju. Uputstvo za objavu: `server/README.md`. Procena: oko 0,02 do 0,04 USD po pitanju za `gpt-5.4-mini`.

## Provere

1. Rezultati jezgra u pregledaču poklapaju se sa Python referencom; kraći su samo za 0,5 do 0,7% zgrada, gde se zgrada i sadržaj nalaze na istoj grani. Stil karte prolazi validaciju MapLibre specifikacije.
2. Svih 26 kategorija se učitava bez greške, pešice i automobilom, u pravom pregledaču (Chrome).
3. Alati: provera ulaza (nepoznata kategorija, pešačka analiza za benzinske stanice, prag van opsega, zona koja ne postoji) vraća jasnu grešku; rezultat alata odgovara panelu (na primer osnovne škole 53,6% u pragu, panel 54%).
4. Asistent preko Claude: test sa simuliranim modelom u pregledaču (pitanje, dva alata, karta prelazi na srednje škole, odgovor sa brojevima iz alata, zaustavljanje, istorija razgovora).
5. Serverska funkcija: 23 testa sa lažnim OpenAI odgovorima (validacija, izvor zahteva, keš, limit po adresi, dnevni limit, obračun potrošnje, ponovni pokušaj bez parametra `reasoning`, nedostajući ključ) i test cele petlje u pregledaču.
6. Nije provereno: rad sa pravim Claude prikazom i pravim OpenAI ključem. To se proverava pri prvom korišćenju.

## Ispravke tokom rada

1. Izmena legende je privremeno prekidala izbor kategorije iz liste; ispravljeno i provereno za sve kategorije.
2. Razvrstavanje škola: fakulteti, visoke škole i domovi učenika više nisu srednje škole; stručne srednje škole više nisu osnovne; škole jezika i plesa nisu škole. Promena je samo na desnoj obali, pa se rezultati leve obale nisu promenili (osnovne škole 54%, srednje škole 10% pešice u pragu od 2.000 m).
3. Na levoj obali OSM ima jednu srednju školu (Poljoprivredna škola sa domom učenika PK „Beograd”, Pančevački put 39, Krnjača), što odgovara javnim izvorima (Telegraf, maj 2021: jedna srednja škola na levoj obali Palilule, nijedna u Borči).

## Ograničenja

1. Sadržaji nisu potvrđeni zvaničnim spiskovima.
2. Pragovi i brzine vožnje su ilustrativni.
3. Javni prevoz nije modelovan; za srednjoškolce rezultat za automobil precenjuje stvarnu dostupnost.
4. Podloga karte je sopstvena (ulice, zgrade, Dunav, granice), jer stranica ne sme da učitava pločice sa drugih servera.
5. Javna verzija sa asistentom zahteva Cloudflare nalog, OpenAI ključ i objavu aplikacije (na primer GitHub Pages).
