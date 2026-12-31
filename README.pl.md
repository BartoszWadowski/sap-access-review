# SAP Access Review

**Kto nadal ma dostęp do SAP?** Przegląd uprawnień, rozdział obowiązków i wskazówki do zamknięcia ustaleń na przykładzie fikcyjnej firmy.

[English overview](README.md) · [Raport Power BI](powerbi/README.md)

## Co umyka przy sprawdzaniu każdego konta osobno?

W grudniowej symulacji 9 500 osób miało łącznie 10 000 kont. Analiza każdego konta osobno wykazała 194 konflikty uprawnień. Po połączeniu kont należących do tej samej osoby liczba konfliktów wzrosła do 249. **55 dodatkowych konfliktów** wynikało z podziału ról między różne konta jednej osoby.

[Metoda i sposób odtworzenia wyniku](docs/scale.md) · [Wyniki miesięczne](reports/monthly.csv)

W osobnym przykładzie obejmującym 24 konta można [prześledzić ponowną ocenę ryzyka](docs/retest.md) po zablokowaniu konta byłego pracownika.

## Trzy widoki analizy

1. **Controls** obejmuje poranne wyniki. Przełącz widok z 12 na 30 kontroli. Po dodaniu [18 pozycji](data/extra_controls.csv) zweryfikowano 14 kontroli, osiem działań jest po terminie, a w dziewięciu przypadkach brakuje aktualnego dowodu. Power BI korzysta z podstawowej próby 12 kontroli.
2. **Risk & retest** przedstawia [ponowny test o 14:00](reports/retest.csv). Dla U018 potwierdzono blokadę i niezależny przegląd aktywności. Ocena ryzyka spadła z 20 do 5 na 25. U007 nadal jest aktywne, dlatego kontrola T06 pozostaje otwarta. [Metoda oceny](docs/retest.md).
3. **12-month study** to niezależna [symulacja](docs/scale.md) obejmująca 9500 osób, 10 000 kont, 50 000 przypisań ról i 10 reguł. W grudniu analiza po osobie i spółce wykryła 249 konfliktów. Analiza po samym koncie wykryła 194. W tej próbie celowo rozdzielono część uprawnień między kontami tej samej osoby.

[Powiązania z ISO, NIS2, SOX i COBIT oraz oczekiwane dowody](docs/control-map.md) · [Wyniki miesięczne](reports/monthly.csv)

## Panel kontroli IT

Po rozpakowaniu projektu otwórz `index.html`. Wyszukaj `U018` i kliknij **Leaver access removal**, aby sprawdzić, jakie uprawnienie pozostało na koncie. Wybierz **SAP findings**, wyczyść wyszukiwanie i otwórz **SAP payment roles**. Kontrola T11 ma aktualny dokument, ale wynik testu to `Fail`. Do zamknięcia potrzebne są jednocześnie aktualny dowód i pozytywny wynik testu.

Podstawowy widok obejmuje 12 kontroli w pięciu obszarach IT. Cztery kontrole zweryfikowano, a osiem pozostaje otwartych. Terminy czterech działań minęły. W czterech kontrolach brakuje aktualnego dowodu. Trzy kontrole należą do obu grup. Eksport CSV obejmuje odfiltrowane wiersze, liczniki na górze dotyczą całej próby.

## Wynik analizy z 21 grudnia 2026 r.

Spośród 24 kont 21 jest aktywnych. Dwa aktywne konta należą do osób, które odeszły. Dwa kolejne mają konflikt ról w obszarze płatności. Każdy z czterech alertów wymaga potwierdzenia przez właściciela procesu.

[Rejestr ustaleń w CSV](reports/alerty.csv) · [Raport HTML do pobrania](reports/raport.html) · [Testy](tests)

![Przegląd 24 fikcyjnych kont. Konta U007 i U018 są aktywne po odejściu pracowników, a U005 i U020 mają konflikt ról.](reports/wyniki.png)

## Uruchomienie

Aby zobaczyć gotowy wynik, pobierz projekt, rozpakuj go i otwórz plik `reports/raport.html` w przeglądarce. Przyciski nad tabelą pozwalają filtrować ustalenia. Plik działa lokalnie. Podgląd kodu HTML w serwisie GitHub pokazuje źródło dokumentu.

Do ponownego wygenerowania raportów wystarczy Python 3.10 lub nowszy z biblioteką standardową. Otwórz terminal w katalogu zawierającym plik `review.py`.

```bash
python review.py
python assurance.py
python scale.py
python portfolio.py
python -m unittest discover -v
```

W Windows można użyć `py -3` w miejsce `python`. W systemach macOS i Linux można użyć `python3`.

Skrypt `review.py` odczytuje trzy pliki z katalogu `data`. Po udanej analizie zastępuje dwa wyniki w katalogu `reports`.

- `alerty.csv` zawiera identyfikatory, dowód, ryzyko, proponowanego właściciela, zalecenie i dowód zamknięcia. Plik można otworzyć w Excelu.
- `raport.html` przedstawia liczniki, listę alertów i działania dla zespołów. Wszystko działa offline.

Skrypt [portfolio.py](portfolio.py) łączy wynik analizy z [rejestrem kontroli](data/controls.csv) dla dnia `AsOf` i tworzy anglojęzyczny `index.html`. Rejestr używa przecinków jako separatorów. Zawiera fikcyjne wyniki testów i identyfikatory dowodów. Program sprawdza, czy kontrole powiązane z wykrytymi alertami mają wynik `Fail`. Sam nie ocenia dokumentów.

Obraz w README to stały podgląd przykładowego wyniku z 21 grudnia. Po zmianie danych bieżący wynik znajduje się w HTML i CSV. Jeśli program zgłosi błąd danych wejściowych, wcześniej zapisane raporty dotyczą poprzedniego udanego uruchomienia.

## Jak działają reguły

### 1. Aktywne konto po zakończeniu pracy · LEAVER

Łączę konta z pracownikami po identyfikatorze osoby. Sprawdzam, czy konto jest aktywne i czy ostatni dzień pracy minął. W tym ćwiczeniu osoba ma prawo pracować do końca dnia odejścia. Reguła obejmuje również konta bez ról.

Dla U007 ostatnim dniem pracy był 11 grudnia. W danych z 21 grudnia konto jest aktywne i nadal ma przypisaną rolę zatwierdzania płatności w spółce PL01. U018 ma analogiczną rolę w PL02. Należy potwierdzić datę z kadrami, doprowadzić do blokady według procedury i sprawdzić, czy po odejściu wystąpiły logowania. Potwierdzeniem zamknięcia będzie aktualny status konta z datą blokady oraz wynik przeglądu logowań.

### 2. Rozdział obowiązków · SOD

*Segregation of Duties* ogranicza sytuacje, w których jedna osoba może samodzielnie przeprowadzić ryzykowną operację. Dla aktywnych kont grupuję ważne role według osoby i spółki. Obie poniższe role muszą obowiązywać w dniu analizy.

| Rola w symulacji | Uprawnienie |
| --- | --- |
| `Z_DOSTAWCA_BANK` | Zmiana numeru rachunku dostawcy |
| `Z_PLATNOSC_AKC` | Zatwierdzanie płatności |

U005 ma oba uprawnienia w PL01. Przed podjęciem decyzji trzeba sprawdzić rzeczywiste uprawnienia, obowiązki pracownika i historię operacji. Po rozdzieleniu ról należy potwierdzić wynik w nowym eksporcie. Jeśli proces wymaga wyjątku, trzeba potwierdzić jego akceptację i skuteczność dodatkowej kontroli.

| Przykład bez alertu SOD | Uzasadnienie na 21 grudnia |
| --- | --- |
| U003 | Konto jest zablokowane. |
| U009 | Zmiana rachunku dotyczy PL01, a zatwierdzanie płatności dotyczy PL02. |
| U011 | Rola umożliwiająca zmianę rachunku wygasła 1 grudnia. |
| U015 | Uprawnienie do zatwierdzania zacznie obowiązywać 23 grudnia. |

### Spróbuj zmienić jeden parametr

```bash
python review.py --data data --as-of 2026-12-22 --out reports/day_22
```

W drugim katalogu wyników powinny się pojawić trzy alerty. Uprawnienie U020 do zmiany rachunku wygasa z końcem 21 grudnia. Eksperyment zmienia dzień oceny, a statusy kont pozostają takie jak w danych wejściowych.

## Dane i zakres

Wszystkie rekordy i nazwy ról są fikcyjne. Program symuluje eksport z uproszczonego modelu SAP. Nie łączy się z firmowym systemem i nie zmienia uprawnień. Każdy z trzech poniższych plików używa kodowania UTF-8 i średnika jako separatora. Daty zapisano w formacie RRRR-MM-DD.

| Plik | Pola i ich znaczenie |
| --- | --- |
| [pracownicy.csv](data/pracownicy.csv) | `id_osoby` jest unikalny. `dzial` wskazuje dział. Puste pole `data_odejscia` oznacza trwające zatrudnienie. |
| [konta.csv](data/konta.csv) | `id_konta` jest unikalny. `id_osoby` wskazuje pracownika, a `status` przyjmuje wartość AKTYWNE lub ZABLOKOWANE. |
| [role.csv](data/role.csv) | `id_konta`, `kod_spolki`, `rola`, `wazna_od`, `wazna_do`. Obie daty graniczne wliczają się do okresu ważności. |

[review.py](review.py) sprawdza m.in. wymagane kolumny, unikalność identyfikatorów pracowników i kont, powiązania między plikami oraz okresy obowiązywania ról. Identyczne przypisania ról liczą się tylko raz przy wykrywaniu konfliktu. [reporting.py](reporting.py) łączy wynik z zaleceniami i wypełnia [szablon HTML](report.html).

### Granice interpretacji

- Liczba alertów to liczba ustaleń. Jedno konto może wygenerować więcej niż jeden alert.
- Reguła SOD łączy role ze wszystkich aktywnych kont danej osoby w spółce i wskazuje, z którego konta pochodzi każde uprawnienie. Przy analizie rzeczywistych danych trzeba by zweryfikować również zakresy uprawnień, kompletność eksportu i wyjątki.
- Statusy są migawką. Zmiana daty nie odtwarza historii kont. Dane o rolach nie pozwalają rozstrzygnąć, czy ktoś rzeczywiście wykonał przelew.
- Testy obejmują obie reguły, warunki graniczne, błędy danych oraz generowanie raportów. Wyniki stanowią materiał do dalszego przeglądu.
