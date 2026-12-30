# Kontrole nocnego przetwarzania na mainframe

**Czy można zamknąć sprawę CARDCLR po zakończeniu ponownego przebiegu z kodem RC00?** W tej symulacji pozostają dwie kwestie. Zadanie `J04013` ruszyło o 00:56 UTC, a zgodę `APR-854` wydano o 00:59 UTC. Dodatkowo raport `CTL-855` potwierdza 8 448 rekordów wobec oczekiwanych 8 450. Trzeba wyjaśnić zarówno kolejność decyzji, jak i różnicę dwóch rekordów.

## Pytania przy przekazaniu zmiany

| Kontrola | Pytanie do właściciela | Co porównać | Odniesienie |
|---|---|---|---|
| MF01 · Eskalacja | Kiedy operator zgłosił błąd i do kogo trafiło zgłoszenie? | Czas błędu i zdarzenia w rejestrze zgłoszeń, z uwzględnieniem zmiany daty. Osobno sprawdź czas dostarczenia dowodu. | Rozporządzenie 2024/1774, art. 8 ust. 2 lit. c ppkt (i)–(ii) |
| MF02 · Ponowne uruchomienie | Czy właściwa osoba wydała zgodę przed ponownym uruchomieniem konkretnego zadania? | Identyfikator przebiegu, czas wydania zgody, osobę zatwierdzającą i czas startu. | Rozporządzenie 2024/1774, art. 8 ust. 2 lit. c ppkt (iii) |
| MF03 · Termin zakończenia | Czy zadanie zakończyło się z dopuszczalnym wynikiem na czas? Co czeka na jego wynik? | Plan, dopuszczalne kody, rzeczywisty koniec i zależności kolejnych zadań. Wpływ na odbiorców wymaga odrębnego sprawdzenia. | Rozporządzenie 2024/1774, art. 8 ust. 2 lit. b ppkt (ii) oraz dokumentacja IBM |
| MF04 · Uzgodnienie wyniku | Czy odbiorca otrzymał wszystkie oczekiwane rekordy? | Uzgodnij liczebność dla właściwego przebiegu. Przy różnicy sprawdź identyfikatory rekordów i duplikaty. Równa liczba rekordów nie gwarantuje identycznej treści. | Podręcznik audytu, 395 C.08(b) |

**Spóźniona zgoda a spóźniony dowód.** Dla `PAYPOST` zgodę `APR-851` wydano o 00:09 UTC, przed startem o 00:14 UTC. Dowód dotarł o 06:40 UTC. Przy ponownym teście można potwierdzić terminowość zgody. W przypadku `CARDCLR` sama zgoda nastąpiła już po starcie.

## Źródła i granice oceny

- [Rozporządzenie delegowane Komisji (UE) 2024/1774 uzupełniające DORA, art. 8](https://eur-lex.europa.eu/legal-content/PL/TXT/HTML/?uri=CELEX%3A02024R1774-20240625). Przykładowy kontekst nadzoru nad operacjami ICT w sektorze finansowym. Terminy eskalacji i wymóg uprzedniej akceptacji konkretnego przebiegu wynikają z procedury przyjętej w symulacji.
- [IBM Z Workload Scheduler, Determining the success or failure of a job](https://www.ibm.com/docs/en/workload-automation/10.2.6?topic=parameters-determining-success-failure-job). Interpretacja kodu zakończenia zależy od konfiguracji. W danych ćwiczenia `RC04` jest dopuszczalny dla `AUDRPT`, a dla `CARDCLR` wymaga reakcji.
- [GAO i CIGIE, Financial Audit Manual, tom 1, czerwiec 2025, s. 395 C-4](https://www.gao.gov/assets/gao-25-107705.pdf#page=234). Przykład kontroli kompletności i poprawności danych z użyciem sum kontrolnych.

Ćwiczenie obejmuje wybrane zdarzenia z fikcyjnego harmonogramu. Ocena zgodności organizacji z DORA wymagałaby ustalenia zakresu zastosowania przepisów i szerszego badania.
