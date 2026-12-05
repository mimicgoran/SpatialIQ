"""Taksonomija sadržaja: funkcija, domen, ciljna grupa, način kretanja, pragovi (podesivi).

Pragovi su ILUSTRATIVNI dok se ne zamene vrednostima iz izvora (polje prag_izvor).
"""
CATS = [
    # id, naziv, domen, javno/komercijalno, ciljna grupa, pesacenje prag m, automobil prag min, primarni nacin, napomena
    ('predskolska', 'Predškolske ustanove', 'Obrazovanje', 'javno', 'deca_0_6', 600, 5, 'pesacenje', 'javne i privatne odvojeno'),
    ('osnovna_skola', 'Osnovne škole', 'Obrazovanje', 'javno', 'deca_7_14', 1000, 5, 'pesacenje', 'upisni rejoni nisu modelovani'),
    ('srednja_skola', 'Srednje škole', 'Obrazovanje', 'javno', 'mladi_15_18', 2000, 15, 'automobil', 'gradski nivo usluge'),
    ('zz_primarna_javna', 'Primarna zdravstvena zaštita (javna)', 'Zdravstvo', 'javno', 'ukupno', 1000, 10, 'pesacenje', 'dom zdravlja, zdravstvene stanice, ambulante'),
    ('zz_privatna', 'Privatne ordinacije i poliklinike', 'Zdravstvo', 'komercijalno', 'ukupno', 1000, 10, 'pesacenje', 'pristup uz plaćanje'),
    ('stomatologija', 'Stomatološke ordinacije', 'Zdravstvo', 'komercijalno', 'ukupno', 1000, 10, 'pesacenje', ''),
    ('bolnica', 'Bolnice i klinike', 'Zdravstvo', 'javno', 'ukupno', 3000, 15, 'automobil', 'gradski nivo usluge'),
    ('apoteka', 'Apoteke', 'Zdravstvo', 'komercijalno', 'ukupno', 800, 5, 'pesacenje', 'javne i privatne'),
    ('biblioteka', 'Biblioteke', 'Kultura i zajednica', 'javno', 'ukupno', 1500, 10, 'pesacenje', ''),
    ('kultura_zajednica', 'Kulturni i društveni centri', 'Kultura i zajednica', 'javno', 'ukupno', 1500, 10, 'pesacenje', 'uključuje bioskope i pozorišta'),
    ('sport_zatvoreni', 'Sportski objekti (sale, bazeni, centri)', 'Sport i rekreacija', 'javno', 'ukupno', 1500, 10, 'pesacenje', 'uslovi korišćenja različiti'),
    ('sport_tereni', 'Otvoreni sportski tereni', 'Sport i rekreacija', 'javno', 'mladi_7_18', 800, 5, 'pesacenje', ''),
    ('park', 'Parkovi i javne zelene površine', 'Sport i rekreacija', 'javno', 'ukupno', 500, 5, 'pesacenje', 'pristup preko ulaza ili ivice'),
    ('igraliste', 'Dečja igrališta', 'Sport i rekreacija', 'javno', 'deca_0_14', 400, 5, 'pesacenje', ''),
    ('posta', 'Pošte', 'Javne usluge', 'javno', 'ukupno', 1000, 5, 'pesacenje', ''),
    ('uprava', 'Uprava i mesne zajednice', 'Javne usluge', 'javno', 'odrasli_18', 2000, 10, 'automobil', ''),
    ('policija', 'Policija', 'Javne usluge', 'javno', 'ukupno', 3000, 10, 'automobil', ''),
    ('socijalna_zastita', 'Socijalna zaštita', 'Javne usluge', 'javno', 'stariji_65', 2000, 10, 'automobil', 'retko mapirano'),
    ('supermarket', 'Supermarketi', 'Snabdevanje', 'komercijalno', 'ukupno', 800, 5, 'pesacenje', ''),
    ('prodavnica', 'Prodavnice mešovite robe', 'Snabdevanje', 'komercijalno', 'ukupno', 400, 5, 'pesacenje', ''),
    ('prehrana_spec', 'Pekare, mesare, piljarnice', 'Snabdevanje', 'komercijalno', 'ukupno', 500, 5, 'pesacenje', ''),
    ('pijaca', 'Pijace', 'Snabdevanje', 'komercijalno', 'ukupno', 1500, 10, 'pesacenje', ''),
    ('banka', 'Banke', 'Finansije', 'komercijalno', 'odrasli_18', 1500, 10, 'pesacenje', ''),
    ('bankomat', 'Bankomati', 'Finansije', 'komercijalno', 'odrasli_18', 800, 5, 'pesacenje', ''),
    ('ugostiteljstvo', 'Kafići i restorani', 'Ostale komercijalne usluge', 'komercijalno', 'ukupno', 500, 5, 'pesacenje', ''),
    ('gorivo', 'Benzinske stanice', 'Ostale komercijalne usluge', 'komercijalno', 'odrasli_18', None, 5, 'automobil', 'samo automobil'),
]
SCHOOL_EXCL = ['висок', 'visok', 'факултет', 'fakultet', 'академиј', 'akademij', 'academy', 'institut', 'институт', 'дом ученика',
               'dom učenika', 'dom ucenika', 'beogradska politehnika', 'струковн', 'strukovn', 'за одрасле', 'одраслих', 'odraslih', 'za odrasle']
SCHOOL_SEC = ['средњ', 'srednj', 'гимназ', 'gimnaz', 'техничк', 'tehničk', 'tehnick', 'пољопривредна школа', 'poljoprivredna škola',
              'медицинска школа', 'medicinska škola', 'економск', 'ekonomsk', 'стручн', 'угоститељ', 'ugostitelj', 'трговачк', 'trgovačk',
              'графичк', 'grafičk', 'правно-пословн', 'pravno-poslovn', 'грађевинска школа', 'građevinska škola', 'машинска школа',
              'mašinska škola', 'електротехничк', 'elektrotehničk', 'етш ', 'туристичк', 'turističk', 'зуботехн', 'медреса', 'балетска',
              'музичка школа', 'muzička škola', 'уметничк', 'umetničk', 'школа за ', 'škola za ', 'технолошк', 'tehnološk',
              'фармацеут', 'farmaceut', 'secondary']
SCHOOL_PRIM = ['ош ', 'ош „', 'ош"', 'ош„', 'оош', 'основн', 'osnovn', 'oš ', 'oš „', 'oš„',
               # međunarodne i strane škole (privatne, oba nivoa); računaju se kao osnovne
               'international', 'primary', 'француска школа', 'немачка школа', 'руска школа', 'образовни кампус']
COLS = ['id', 'naziv', 'domen', 'tip', 'ciljna_grupa', 'prag_pesacenje_m', 'prag_automobil_min', 'primarni_nacin', 'napomena']


def classify_row(t):
    """t: dict tagova. Vraća id kategorije ili None. Redosled je bitan (specifičnije pre opštijeg)."""
    g = lambda k: (t.get(k) or '')
    am, sh, hc, le, of, name = g('amenity'), g('shop'), g('healthcare'), g('leisure'), g('office'), g('name').lower()
    isced = g('isced:level')
    if am in ('kindergarten', 'childcare'):
        return 'predskolska'
    if am == 'school':
        # visokoškolske ustanove, domovi učenika i obrazovanje odraslih nisu ni osnovna ni srednja škola
        if any(s in name for s in SCHOOL_EXCL):
            return None
        if '3' in isced or any(s in name for s in SCHOOL_SEC):
            return 'srednja_skola'
        if not name or any(s in name for s in SCHOOL_PRIM) or any(x in isced for x in '12'):
            return 'osnovna_skola'
        return None  # škole jezika, plesa, privatni kursevi i sl. sa oznakom amenity=school
    if am in ('college', 'university'):
        return None  # visoko obrazovanje nije kategorija ovog modela
    if am == 'hospital' or hc == 'hospital':
        return 'bolnica'
    if am == 'pharmacy' or hc == 'pharmacy':
        return 'apoteka'
    if am == 'dentist' or hc == 'dentist':
        return 'stomatologija'
    if am in ('clinic', 'doctors') or hc in ('clinic', 'doctor', 'centre', 'laboratory', 'physiotherapist', 'optometrist', 'psychotherapist', 'rehabilitation'):
        public_words = ['дом здравља', 'dom zdravlja', 'здравствена станица', 'zdravstvena stanica', 'амбуланта', 'ambulanta']
        if any(w in name for w in public_words) or g('operator:type') in ('public', 'government'):
            return 'zz_primarna_javna'
        return 'zz_privatna'
    if am == 'library':
        return 'biblioteka'
    if am in ('community_centre', 'arts_centre', 'theatre', 'cinema', 'cultural_centre'):
        return 'kultura_zajednica'
    if le in ('sports_centre', 'stadium', 'fitness_centre', 'swimming_pool', 'sports_hall', 'ice_rink'):
        return 'sport_zatvoreni'
    if le in ('pitch', 'track'):
        return 'sport_tereni'
    if le == 'park':
        return 'park'
    if le == 'playground':
        return 'igraliste'
    if am == 'post_office' or of == 'post':
        return 'posta'
    if am in ('townhall', 'courthouse') or of in ('government', 'administrative'):
        return 'uprava'
    if am == 'police':
        return 'policija'
    if am == 'social_facility':
        return 'socijalna_zastita'
    if sh in ('supermarket', 'department_store', 'mall'):
        return 'supermarket'
    if sh in ('convenience', 'general'):
        return 'prodavnica'
    if sh in ('greengrocer', 'butcher', 'bakery', 'deli', 'dairy', 'pastry', 'seafood'):
        return 'prehrana_spec'
    if am == 'marketplace':
        return 'pijaca'
    if am == 'bank':
        return 'banka'
    if am == 'atm':
        return 'bankomat'
    if am in ('cafe', 'restaurant', 'fast_food', 'bar', 'pub'):
        return 'ugostiteljstvo'
    if am == 'fuel':
        return 'gorivo'
    return None


def ownership(t, cat):
    """javno / privatno / nepoznato, iz tagova; bez nagađanja."""
    ot = (t.get('operator:type') or '').lower()
    op = (t.get('operator') or '').lower()
    name = (t.get('name') or '').lower()
    if ot in ('public', 'government', 'municipal', 'state'):
        return 'javno'
    if ot in ('private', 'private_non_profit', 'business', 'commercial'):
        return 'privatno'
    if cat == 'zz_primarna_javna':
        return 'javno'
    if cat == 'posta' and ('пошта србије' in op or 'pošta srbije' in op):
        return 'javno'
    if cat == 'predskolska' and any(w in name for w in ['приватн', 'privatn']):
        return 'privatno'
    return 'nepoznato'
