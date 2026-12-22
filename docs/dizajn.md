# Dizajn klijenta

Dogovoren izgled aplikacije, za sve koji rade na klijentu (i agente). Pročitaj
pre pravljenja nove stranice. Slike su u `docs/dizajn/`.

Slike pokazuju **izgled**, a ne spisak funkcionalnosti. Podaci na njima su
izmišljeni. Šta stranica sadrži i kako radi određuje issue; ako se slika i issue
razlikuju, važi issue. Slike ekrana imaju staru zelenu, stari znak i stara dugmad:
sa njih se uzima raspored, a boje, znak i dugmad iz ovog teksta. Na slikama su i
stare šarene boje tipova i podataka o stazi, koje se više ne koriste.

Primeri gotovih komponenti su na `/razvoj/komponente` (samo u razvoju).

## Osnovna pravila

- Samo **svetla tema**. Tamne su jedino fotografija šume i podnožje.
- **Bez crvene.** Uz zelenu i fotografije šume previše odudara. Greške i brisanje
  su tamnonarandžasti (`destructive`).
- Boje se koriste **po nazivu** (`bg-primary`), nikad kao heksadecimalne
  vrednosti. Sve su u `client/src/index.css`; nova boja se dodaje tamo.
- Boja nikad nije jedini znak: uz nju ide tekst ili ikonica.
- Na stazama su **prave fotografije**, ne ilustracije. Staza bez slike dobija
  `bg-muted` i ikonicu.
- Korisniku se obraća sa „vi“: „Nemate nalog?“, „Unesite lozinku.“. Dugmad i
  stavke menija su kratke, u obliku kao „Prijavi se“, „Obriši“, „Dodaj stazu“.
- Tekst je na srpskom, latinicom. Brojevi se pišu `14,2 km`, `1.050 m`,
  `4 h 35 min`.
- Vrednost koja ne postoji piše se rečima („Još nema ocena“), ne kao 0.

## Boje

| Klasa | Vrednost | Upotreba |
| --- | --- | --- |
| `primary` | `#2A5530` | glavno dugme, linkovi, brojevi deonica |
| `primary-dark` | `#14291A` | hover glavnog dugmeta, podnožje |
| `accent` | `#F5BE4B` | zastavica, srce i zvezdice kad su izabrani, aktivan link |
| `star` | `#C98410` | zvezdica uz prosečnu ocenu, ivica zvezdica |
| `foreground` | `#1B2B2A` | tekst |
| `muted-foreground` | `#566563` | sporedni tekst |
| `muted` | `#EFF4ED` | blago obojene celine, prazno stanje |
| `border`, `input` | `#DDE5DB`, `#83917F` | linije, ivice polja |
| `destructive`, `-soft`, `-dark` | `#B4501C`, `#FCE9DD`, `#7C3510` | brisanje, greška: podloga i tekst |

Tipovi staza nemaju svoje boje: oznaka tipa je `bg-secondary text-secondary-foreground`,
a tip se vidi iz teksta. Naglašeno je samo ono što je izabrano ili važno, zelenom
(`primary`).

## Oblik i tekst

- Font je Figtree. Naslovi su `font-extrabold`, nazivi polja i dugmad `font-bold`.
  Osnovni tekst je 16 px, a sporedni najmanje 14 px.
- Kartice i veće celine su `rounded-2xl`, dugmad i polja `rounded-lg`, oznake i
  filteri `rounded-full`.
- Senka stoji samo na onome što „lebdi“: `shadow-sm` na kartici,
  `shadow-lift` na hover, `shadow-float` na meniju i modalu.
- Širina sadržaja je `page-width`. Meta za dodir je najmanje 44 px (`size-11`).
- Svaka stranica mora da radi na 360 px, bez horizontalnog skrola.

## Logo

![Logo](dizajn/logo.jpg)

`<Logo size={36} />` iz `components/Logo.jsx`. Znak ima boju teksta
(`text-primary` na svetlom, beo na tamnom), a strana vrha u senci je ista boja,
samo providnija. Ne menjaj oblik i ne dodaj senku ili okvir. Ikonica u kartici
pregledača je beli znak na zelenoj podlozi, `client/public/favicon.svg`.

## Kartica staze (#15, koriste je i #18 i #25)

![Kartice staza](dizajn/kartice.jpg)

Od vrha ka dnu:

1. Fotografija `aspect-4/3`, zaobljena samo gore. Levo gore je oznaka tipa,
   desno gore belo okruglo dugme sa srcem.
2. Naziv (`text-lg font-bold`) i desno zvezdica sa prosekom.
3. Masiv i težina, pa dužina, uspon i trajanje, u `text-muted-foreground`.

- Mreža: `grid grid-cols-[repeat(auto-fill,minmax(min(330px,100%),1fr))] gap-7`.
- Cela kartica vodi na stazu, ali je srce posebno dugme, van linka.
- Hover: kartica se podigne (`-translate-y-1.5`, `shadow-lift`), a slika blago
  uveća (`scale-105`).
- Filter po tipu je red belih dugmadi sa ivicom. Izabrano je zeleno (`primary`) i
  ima `aria-pressed`.
- Filteri važe odmah, bez dugmeta za pretragu. „Poništi filtere“ se vidi samo kad
  je neki izabran.

## Početna (#25)

![Početna](dizajn/pocetna.jpg)

Vrh sa šumom je gotov (`features/home/ForestScene.jsx`); sadržaj se dodaje ispod
njega u `pages/HomePage.jsx`. Popularne staze su kartice iz #15. Autori su u
celini sa podlogom `bg-muted`: krug sa slikom ili inicijalima, ime i prosek.

Polje za pretragu sa slike je izgled za pretragu i filtere na `/staze` (#15): bela
traka sa poljima u redu, koja se na telefonu slažu jedno ispod drugog.

## Stranica staze (#15, #18, #21, #28)

![Stranica staze](dizajn/staza.jpg)

1. Link „Sve staze“, pa velika fotografija (460 px, na telefonu 290 px,
   `rounded-2xl`).
2. Oznaka tipa, naziv (`h1`), pa ocena, broj ocena, masiv i autor u jednom redu.
3. Pet polja na `bg-muted`, sa vrednošću u `text-primary`: dužina, uspon, najviša tačka, trajanje, težina. Vrednost je
   velika (`text-[28px] font-extrabold tabular-nums`), naziv ispod nje.
4. Levo su **deonice** kao numerisana lista sa uspravnom linijom, pa komentari.
   Desno je bela kartica sa omiljenim, praćenjem i ocenom. Na telefonu ide ispod.

Prelasci (#21) i uslovi na vrhu (#28) nisu nacrtani. To su nove celine u levoj
koloni, sa naslovom `h2` kao „Deonice“. Svaka celina sama učitava podatke i sama
prikazuje `Loading`, `EmptyState` ili `ErrorMessage`.

## Prijava i registracija (#6)

![Prijava](dizajn/prijava.jpg)

Bela kartica (do 460 px, `rounded-2xl`) preko fotografije šume, desno, da se put i
svetlo vide. Na telefonu zauzima širinu ekrana. Koristi postojeći `ForestScene`
unutar elementa sa `position: relative`. Opšta greška je `ErrorMessage` iznad
polja, a greška polja stoji ispod njega.

## Ostale stranice

Profil (#8), administracija (#12, #31), forma za stazu (#14), dnevnik (#21),
obaveštenja (#22) i stranica autora (#25) nisu nacrtani. Pravi ih ovako:

- `h1`, pa celine sa `h2`, na beloj podlozi.
- Forme su u jednoj koloni, do 520 px (`max-w-130`). Dugu formu podeli na celine.
- Na ekranu je jedno glavno dugme (`default`); ostala su `outline` ili `ghost`.
- Brisanje je `variant="destructive"` i uvek traži potvrdu u `Modal`-u.
- Široka tabela na telefonu postaje lista ili se pomera unutar svog okvira
  (`overflow-x-auto`), a ne cela stranica.

- Profil (#8) ima tri celine u jednoj koloni: slika profila, podaci i promena
lozinke, svaka sa svojim dugmetom i porukom o uspehu (`toast`). Uklanjanje slike
traži potvrdu u `Modal`-u. Posle izmene poziva se `refreshUser`, pa se ime i slika
odmah menjaju i u zaglavlju.




## Telefon

![Telefon](dizajn/telefon.jpg)

## Komponente

| Potreba | Komponenta |
| --- | --- |
| dugme, link kao dugme | `ui/button`, uz `asChild` za `Link`; `loading` dok traje slanje |
| dugme na fotografiji ili tamnoj podlozi | `ui/button`: glavno `variant="light"` (belo), sporedno `variant="glass"` (providno) |
| polje, višeredno polje, izbor | `TextField`, `TextField multiline`, `SelectField` |
| slika | `ImagePicker` |
| krug sa slikom ili inicijalima | `UserAvatar` |
| potvrda, forma u prozoru | `Modal` |
| kratka poruka posle radnje | `toast` iz `sonner` |
| učitavanje, nema podataka, greška | `Loading`, `EmptyState`, `ErrorMessage` |
| stranice liste | `Pagination` |
| celina stranice koja sme da padne sama | `PageSection` |
| poziv ka serveru pri otvaranju stranice | `useApi` iz `src/hooks` |
| staze u karticama | `TrailGrid` i `TrailCard` iz `src/features/trails` |

Ikonice su iz `lucide-react`. Dugme samo sa ikonicom mora imati `aria-label`.

## Animacije

Umerene i samo u CSS-u, uz malo JavaScript-a gde CSS ne može. Bez biblioteke.

| Gde | Šta |
| --- | --- |
| početna i prijava | šuma svane, staza se iscrta, zastavica se pojavi, slojevi prate skrol i miš (gotovo) |
| promena stranice | kratko pretapanje: `viewTransition` na svakom `Link` i `NavLink` (gotovo) |
| kartice i celine | ulaze jednom pri skrolu: 34 px nagore uz pretapanje, oko 0,6 s, svaka 80 ms posle prethodne |
| kartica → staza | fotografija se iz kartice proširi u veliku, oko 0,55 s (`view-transition-name` na obe slike) |
| polja na stranici staze | brojevi se odbroje za oko 1 s |
| deonice | linija se popunjava dok se skroluje |
| srce, zvezdice, zvonce | kratko poskoče, odnosno zazvone na klik |

- Nove animacije idu u `client/src/styles/animations.css`.
- Ko u sistemu isključi animacije, dobija mirnu stranicu. CSS animacije to već
  poštuju, a JavaScript mora sam da proveri `prefers-reduced-motion`.
- Sadržaj nikad ne sme da čeka animaciju da bi bio dostupan.

## Fotografije

Fotografija šume je deo aplikacije, pa njen autor mora da ostane naveden u
podnožju (detalji su u `client/README.md`). Fotografije staza na slikama u ovom
dokumentu služe samo kao primer i nisu u aplikaciji.

Na slikama ekrana su, smanjene i isečene, ove fotografije sa Wikimedia Commons:

- šuma: [KatrinS83](https://commons.wikimedia.org/wiki/File:Waldweg_Richtung_Teichstein-hintere_S%C3%A4chsische_Schweiz.jpg), CC BY-SA 3.0
- Babin zub: [Mixapirgossi](https://commons.wikimedia.org/wiki/File:Babin_zub,_Stara_planina_01.jpg) i [DjordjeMarkovic](https://commons.wikimedia.org/wiki/File:Babin_zub_i_%C5%BEi%C4%8Dara.jpg), CC BY-SA 4.0
- Trem: [Viktorija Jovanonvic](https://commons.wikimedia.org/wiki/File:Trem_Peak,_Suva_Planina_05.jpg), CC BY-SA 4.0
- Tara: Misa.stefanovic.07, [potok](https://commons.wikimedia.org/wiki/File:NP_TARA_-_Potok.jpg) i [cveće](https://commons.wikimedia.org/wiki/File:NP_TARA_-_Sumsko_cvece.jpg), CC BY-SA 4.0
- Zlatibor: [Dani. zuni](https://commons.wikimedia.org/wiki/File:Zlatibor_mountain.jpg), CC BY-SA 4.0
