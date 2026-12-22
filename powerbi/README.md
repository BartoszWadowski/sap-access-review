# Przegląd kontroli IT w Power BI

Raport pozwala wskazać właścicieli zaległych działań i sprawdzić, które kontrole wymagają uzupełnienia dowodów. Źródłem jest [rejestr kontroli](../data/controls.csv). Jeden wiersz odpowiada jednej kontroli w dniu przeglądu. Jedna kontrola może dotyczyć kilku kont, więc liczba kontroli i liczba alertów dotyczących kont mogą się różnić.

## Pierwsze otwarcie

1. Rozpakuj cały projekt na komputerze z Windows i aktualnym Power BI Desktop obsługującym PBIP, TMDL i PBIR. Zachowaj układ katalogów.
2. Domyślna ścieżka do danych to `C:\sap-access-review\data\controls.csv`. Jeśli plik leży gdzie indziej, przed uruchomieniem zmień wartość `CsvPath` w [expressions.tmdl](Controls.SemanticModel/definition/expressions.tmdl). Wstaw pełną ścieżkę pomiędzy cudzysłowami. Zostaw pojedyncze ukośniki odwrotne i całą część zaczynającą się od `meta`.
3. Otwórz [Controls.pbip](Controls.pbip) w Power BI Desktop. Ścieżkę możesz też ustawić w oknie **Przekształć dane → Edytuj parametry** (*Transform data → Edit parameters*).
4. Wybierz **Odśwież** (*Refresh*). Projekt zawiera definicje raportu i modelu. Power BI wczytuje dane z lokalnego pliku dopiero podczas odświeżania.
5. Przed udostępnieniem projektu przywróć domyślną wartość `CsvPath`, aby osobista ścieżka nie trafiła do repozytorium.

## Kontrola wyniku

Dla danych z 21 grudnia 2026 r. po wyczyszczeniu filtrów powinny pojawić się następujące wartości.

| Miara DAX | Wynik | Reguła |
| --- | ---: | --- |
| Total Controls | 12 | Wszystkie kontrole w bieżącym wyborze |
| Verified Controls | 4 | Test zakończył się wynikiem `Pass` i dowód ma status `Current` |
| Verification Rate | 33,3% | Liczba zweryfikowanych kontroli podzielona przez liczbę wybranych kontroli |
| Evidence Gaps | 4 | Dowód ma status `Missing` lub `Expired` |
| Overdue Actions | 4 | Kontrola pozostaje otwarta, a termin upłynął przed dniem przeglądu |
| High Overdue | 2 | Zaległe działania dotyczące kontroli o priorytecie `High` |

**Jak czytać wyniki.** Spośród 12 kontroli 8 pozostaje otwartych. Braki w dowodach i zaległe działania mogą dotyczyć tych samych kontroli. Dodawanie tych dwóch liczników może prowadzić do podwójnego liczenia. Wartość 33,3% opisuje stan weryfikacji wybranych kontroli. Nie określa poziomu zgodności firmy z ustawą ani normą.

**Przypadek graniczny.** Gdy `DueDate` i `AsOf` są równe, działanie ma jeszcze czas na realizację. Przekroczenie terminu oceniamy na dzień przeglądu zapisany w danych, dzięki czemu wynik pozostaje taki sam po otwarciu raportu w kolejnym miesiącu.

## Sprawdzenie filtrów w widoku zapytań DAX

Po odświeżeniu uruchom poniższe zapytanie. Wiersz `Open` powinien zawierać 8 kontroli, 0 zweryfikowanych i 4 zaległe. Wiersz `Verified` powinien zawierać 4 kontrole, wszystkie zweryfikowane i bez zaległości. To sprawdza, czy miary respektują filtr statusu.

```dax
EVALUATE
SUMMARIZECOLUMNS (
    'Controls'[Status],
    "Controls in scope", [Total Controls],
    "Verified count", [Verified Controls],
    "Rate", [Verification Rate],
    "Missing or expired", [Evidence Gaps],
    "Overdue count", [Overdue Actions],
    "High priority overdue", [High Overdue]
)
ORDER BY 'Controls'[Status]
```

[Definicja tabeli](Controls.SemanticModel/definition/tables/Controls.tmdl) zawiera zapytanie Power Query, dwie kolumny obliczeniowe i sześć miar DAX. Zapytanie wymaga pliku CSV w UTF-8 z przecinkiem jako separatorem i datami w formacie `yyyy-MM-dd`. Weryfikuje układ nagłówków, unikalność identyfikatorów, wspólną datę przeglądu i dozwolone wartości pól `Priority`, `Evidence` oraz `TestResult`. Przy pustym wyborze miary licznikowe zwracają zero, a odsetek pozostaje pusty.

[Dokumentacja projektów Power BI Desktop](https://learn.microsoft.com/power-bi/developer/projects/projects-overview)
