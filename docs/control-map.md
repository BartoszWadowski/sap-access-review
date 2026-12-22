# Od ryzyka do dowodu zamknięcia

**Czy po rozdzieleniu ról między dwa konta można zamknąć konflikt płatniczy?** Najpierw trzeba ustalić, kto kontroluje oba konta. Jeśli ta sama osoba nadal może zmieniać rachunek dostawcy i zatwierdzać płatności w tej samej spółce, ryzyko pozostaje.

W tej symulacji testy SAP dotyczą odejść pracowników i rozdziału obowiązków. Pozostałe wiersze pokazują, jak przeprowadzić przegląd dowodów z [rejestru kontroli IT](../data/controls.csv). Wskazane dokumenty są przykładami materiałów do uzyskania od właścicieli procesów. Sam wpis w rejestrze nie potwierdza ich autentyczności.

## Plan przeglądu

| Kontrola i uczestnicy przeglądu | Co sprawdzić w fikcyjnej organizacji | Oczekiwane dowody i ponowny test |
|---|---|---|
| **T06 · Odejścia** · kadry i zespół zarządzania dostępem | Po ostatnim dniu pracy sprawdź wszystkie konta osoby, również konta bez ról. Ustal, kto odpowiada za blokadę. | Potwierdzenie daty z kadr, lista powiązań osoby z kontami, czas blokady i wynik przeglądu aktywności po odejściu. Powtórz test na nowym eksporcie. |
| **T11 · Płatności** · właściciel procesu płatności | Połącz aktywne konta według osoby i spółki. Sprawdź, czy obie role obowiązywały w tym samym dniu. Potwierdź zakres faktycznych uprawnień. | Historia przypisań i operacji, decyzja właściciela oraz nowy eksport po rozdzieleniu ról. Przy wyjątku sprawdź datę wygaśnięcia zgody, niezależność osoby weryfikującej i wyniki dodatkowej kontroli na próbie płatności. |
| **T03 · Aktualizacje serwerów** · zespół platformy | Uzgodnij zakres raportu aktualizacji z inwentarzem serwerów. Sprawdź terminy wynikające z wewnętrznej oceny ryzyka. | Raport wersji przed zmianą i po niej, zapis wdrożenia, ponowna weryfikacja oraz decyzje dotyczące odstępstw z terminem kolejnego przeglądu. |
| **T07 i T02 · Kopie i odtworzenie** · zespół kopii zapasowych | Oddziel ocenę wykonania kopii od sprawdzenia, czy można z niej odtworzyć bazę. | Dla T07 uzgodnij dziennik z harmonogramem. Dla T02 sprawdź protokół odtworzenia, kompletność danych i zmierzony czas względem ustalonego celu. Po błędzie powtórz próbę. |
| **T12 · Rejestrowanie zdarzeń i alerty** · zespół platformy | Prześledź kontrolowane zdarzenie od wpisu źródłowego do odbiorcy powiadomienia. | Identyfikator i czas zdarzenia, wpis w dzienniku, alert oraz potwierdzenie odbioru. Odtwórz test po zmianie reguły lub adresata. |

## Powiązania ze standardami i przepisami

W tabeli numer z prefiksem `A.` wskazuje zabezpieczenie z załącznika A do ISO/IEC 27001:2022. Numer po ukośniku prowadzi do wskazówek wdrożeniowych ISO/IEC 27002:2022. Powiązania mają charakter tematyczny. Dobór zabezpieczeń wymaga oceny ryzyka, ustalenia zakresu systemu zarządzania i sprawdzenia deklaracji stosowania organizacji.

| Zakres | ISO/IEC 27001 / 27002 | NIS2, art. 21 ust. 2 | Związek z kontrolą |
|---|---|---|---|
| T06 | A.5.16 / 5.16 oraz A.5.18 / 5.18 | lit. i | Zarządzanie tożsamościami i odbieranie uprawnień po zmianie statusu zatrudnienia. |
| T11 | A.5.3 / 5.3 oraz A.5.18 / 5.18 | lit. i | Rozdział obowiązków i przegląd dostępów. NIS2 daje tu ogólny kontekst kontroli dostępu. |
| T03 | A.8.8 / 8.8 | lit. e | Obsługa podatności w trakcie utrzymania systemów. |
| T07 i T02 | A.8.13 / 8.13 | lit. c, f | Kopie zapasowe, odtwarzanie i ocena skuteczności zabezpieczeń. |
| T12 | A.8.15 / 8.15 oraz A.8.16 / 8.16 | lit. b, f | Dane w dziennikach i monitorowanie wspierają obsługę incydentów. Jedna próba dostarczenia alertu obejmuje tylko fragment procesu. |

**COBIT 2019.** Cel DSS05 pomaga przypisać odpowiedzialność za dostęp i monitorowanie usług bezpieczeństwa. Cel DSS06 kieruje uwagę na kontrolę procesu biznesowego. Dla T11 zespół IT potwierdza przypisania, a finanse oceniają ryzyko oraz skuteczność dodatkowej weryfikacji płatności.

**SOX §404(a).** Dla emitenta objętego tym wymogiem punktem odniesienia jest ocena skuteczności kontroli wewnętrznej nad sprawozdawczością finansową przez kierownictwo. Dla T11 trzeba wykazać związek z ryzykiem istotnego zniekształcenia sprawozdania, np. błędnego wykazania zobowiązań po płatności na niewłaściwy rachunek. Wynik jednego testu ról nie przesądza o skuteczności całego systemu kontroli.

**Granice wniosków.** Ostatni dzień pracy, para ról, zakres spółki i warunki obsługi wyjątków są założeniami ćwiczenia. Przed zastosowaniem odniesień prawnych trzeba ustalić, czy organizacja podlega danemu reżimowi, a dla NIS2 uwzględnić właściwe przepisy krajowe. Raport nie stanowi oceny zgodności prawnej ani audytu certyfikacyjnego.

## Źródła

- ISO, [ISO/IEC 27001:2022](https://www.iso.org/standard/27001), załącznik A, oraz [ISO/IEC 27002:2022](https://www.iso.org/standard/75652.html), rozdziały 5 i 8. Strony katalogowe opisują zakres norm. Pełne teksty wymagają odrębnego dostępu.
- EUR-Lex, [dyrektywa (UE) 2022/2555, art. 21 ust. 1–2](https://eur-lex.europa.eu/legal-content/PL/TXT/PDF/?uri=CELEX%3A32022L2555#page=48).
- SEC, [Management’s Report on Internal Control Over Financial Reporting, Release No. 33-8238](https://www.sec.gov/files/rules/final/33-8238.htm), omówienie sekcji 404 ustawy Sarbanes–Oxley.
- ISACA, [Digital Transformation Realized Through COBIT 2019](https://www.isaca.org/resources/news-and-trends/industry-news/2020/digital-transformation-realized-through-cobit-2019), cele DSS05 i DSS06.
