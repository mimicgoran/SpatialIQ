# Asistent za javnu verziju: serverska funkcija sa OpenAI ključem

Ovaj folder je potreban samo za javnu verziju aplikacije (na primer na GitHub Pages, za LinkedIn). U Claude aplikaciji asistent radi bez ovoga, preko Claude naloga osobe koja gleda stranicu.

## Kako radi

1. Stranica šalje serverskoj funkciji pitanje i kratak opis aktivnog scenarija.
2. Funkcija dodaje uputstva i spisak alata, pa poziva OpenAI (Responses API). Ključ je tajna na serveru i nikad ne stiže do pregledača.
3. Model traži alat; stranica ga izvršava nad aktivnim scenarijem (karta se menja) i vraća rezultat; model piše odgovor iz tih rezultata.
4. Funkcija ograničava broj zahteva po adresi na sat, dnevnu potrošnju u dolarima, veličinu zahteva i dužinu odgovora. Prvi korak za isto pitanje u istom stanju stranice čuva se 7 dana, pa primeri sa predavanja ne troše ponovo.

## Fajlovi

1. `worker.js`: gotova funkcija za Cloudflare Workers (pravi se iz `worker.src.js` komandom `python app/build.py`, zajedno sa `ai_rules.txt` i `ai_tools.json`).
2. `wrangler.toml`: podešavanja (model, cene, dnevni limit, limit zahteva, dozvoljena adresa).

## Objava, korak po korak

Ove korake radiš ti, jer traže tvoje naloge i tvoj ključ.

1. OpenAI: napravi poseban projekat i ključ samo za ovaj demo. U podešavanjima projekta postavi ograničenje ili upozorenje potrošnje, koliko ti nalog dozvoljava.
2. Cloudflare: napravi besplatan nalog na dash.cloudflare.com.
3. U ovom folderu, u terminalu (potreban je Node.js):
   1. `npx wrangler login`
   2. `npx wrangler kv namespace create LIMITS`, pa dobijeni `id` upiši u `wrangler.toml` umesto `UPISI_ID_KV_SKLADISTA`.
   3. U `wrangler.toml` upiši adresu javne aplikacije u `ALLOWED_ORIGINS`, na primer `https://tvoje-ime.github.io`.
   4. `npx wrangler secret put OPENAI_API_KEY`, pa sam nalepi ključ kada te pita.
   5. `npx wrangler deploy`. Na kraju dobijaš adresu oblika `https://planer-dostupnosti-ai.NESTO.workers.dev`.
   Ako novija verzija alata `wrangler` koristi drugačiji naziv komande, ona sama ispisuje predlog.
4. U folder aplikacije dodaj fajl `ai-config.json` sa sadržajem `{"endpoint": "https://planer-dostupnosti-ai.NESTO.workers.dev/chat"}` i objavi aplikaciju (na primer GitHub Pages: repozitorijum sa sadržajem foldera `app` bez `node_modules`, pa Settings, Pages, grana `main`).
5. Provera: otvori `https://planer-dostupnosti-ai.NESTO.workers.dev/status`. Pokazuje model, dnevni limit i potrošnju danas.

## Trošak

1. Jedno pitanje obično traži 2 do 4 poziva modela. Svaki poziv nosi uputstva, stanje stranice, opis alata i rezultate alata, oko 4.000 do 8.000 ulaznih tokena, i nekoliko stotina izlaznih.
2. Za `gpt-5.4-mini` (0,75 USD ulaz, 0,075 USD keširan ulaz i 4,50 USD izlaz na milion tokena, prema ceniku od 4.12.2026) to je procena od oko 0,02 do 0,04 USD po pitanju. Sa dnevnim limitom od 0,50 USD to je otprilike 12 do 25 pitanja dnevno. Procena se proverava na adresi `/status` posle prvih pitanja.
3. Model i cene menjaš u `wrangler.toml` (`MODEL` i tri `PRICE_` vrednosti). Jeftiniji model treba prvo isprobati na primerima pitanja iz aplikacije.
4. Kada se dnevni limit potroši, asistent javlja da je limit dostignut, a karta i panel rade dalje.

## Testovi bez pravog ključa

1. `node tests/test_worker.mjs`: provera validacije, izvora zahteva, keša, limita, potrošnje i ponovnog pokušaja bez parametra `reasoning`, sa lažnim OpenAI odgovorima.
2. `node tests/serve_worker.mjs` i `python tests/test_openai_e2e.py`: cela petlja u pregledaču (pitanje, alati nad kartom, odgovor) sa lažnim OpenAI odgovorima.
