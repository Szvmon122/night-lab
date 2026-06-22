# 06_data/schemas/

Cache DDL i opisów tabel pobieranych ze źródeł zdefiniowanych w `config/datasources.yml`.

**Co tu wpada:**
- Wynik `pg_dump --schema-only` lub `information_schema.columns` dla pojedynczych tabel.
- Ręcznie pisane `<source>/docs_index.md` linkujące do zewnętrznej dokumentacji biznesowej (jeśli istnieje).
- Notatki o relacjach, semantyce kolumn, znanych pułapkach.

**Czego TU NIGDY nie ma:**
- Surowych danych (wierszy z tabel) — te są efemeryczne, tylko w `/tmp/night-lab/<TASK>/pull/`.
- Sekretów, connection stringów.

**Reguła pracy:** zanim Claude zapyta bazę o schemat, najpierw czyta plik z tego katalogu.
Pull z `information_schema` tylko gdy w cache nie ma odpowiedzi.
