# Mainframe compliance · Przekazanie nocnej zmiany

[English overview](README.md) · [Wyniki kontroli](reports/findings.csv) · [Opis reguł](controls.pl.md)

**Czy można zamknąć oba ustalenia dla PAYPOST?** Zgodę na ponowne uruchomienie wydano o 00:09, pięć minut przed restartem. Dowód dotarł później, ale potwierdził zachowanie wymaganej kolejności. Drugie ustalenie pozostaje otwarte, bo zgłoszenie przekazano po 17 minutach przy limicie 15 minut.

## Jak sprawdzić dane w symulacji

Wybierz na GitHubie **Code → Download ZIP** i rozpakuj archiwum. Otwórz `index.html` w przeglądarce i wybierz **Omówienie PL**. Wyszukiwanie w zakładce **Findings** działa po nazwie zadania, numerze przebiegu i identyfikatorze dowodu. Kliknij wiersz, aby zobaczyć oś czasu. Wszystkie godziny podano w UTC.

## Notatka dla zmiany dziennej

W symulacji z 18 na 19 grudnia 2026 r. kontroler sprawdził 30 zaplanowanych zadań, 33 przebiegi i 21 zapisów potwierdzających wykonanie czynności. O 06:00 miał 10 ustaleń dotyczących sześciu zadań. O 08:00 można było zamknąć trzy ustalenia. **Pięć zadań nadal wymaga reakcji.**

| Zadanie | Co przekazać o 08:00 |
| --- | --- |
| RISKETL | Brakuje potwierdzenia eskalacji i poprawnego zakończenia. Ustalić właściciela incydentu oraz stan odtworzenia. |
| CARDCLR | Wstrzymać przekazanie wyniku do czasu wyjaśnienia różnicy dwóch rekordów. Wyjaśnić zgodę wydaną po starcie. |
| ACCTSUM | Sprawdzić u zespołu planowania, czy zadanie się wykonało i czy eksport jest pełny. |
| GLMERGE | Eskalacja nastąpiła w terminie. Zadanie skończyło się siedem minut po terminie. Sprawdzić wpływ na odbiorców. |
| PAYPOST | Potwierdzono zgodę sprzed restartu. Eskalacja przekroczyła wewnętrzny limit o dwie minuty. |

**Próba na rozmowę.** Porównaj PAYPOST i CARDCLR. Które potwierdzenie przyszło późno, a w którym przypadku sama zgoda była spóźniona? Następnie porównaj AUDRPT i CARDCLR w harmonogramie. Kod RC04 ma różne znaczenie zależnie od wymagań konkretnego zadania.

[Macierz i źródła](controls.pl.md) · [Harmonogram](data/schedule.csv) · [Rejestr ustaleń](reports/findings.csv) · [Kod i uruchomienie](README.md)

Dane, nazwy zadań i procedury są fikcyjne. W ćwiczeniu nie ma dostępu do środowiska produkcyjnego ani danych pracodawcy.
