---
poc_id: POC-NNN
task_id: TASK-NNN
status: in_progress       # in_progress | works | broken | abandoned | promoted_to_prod
created: YYYY-MM-DD
---

# POC-NNN — <nazwa>

## Co to jest

<1-2 zdania: co ten POC pokazuje / sprawdza>

## Status

`in_progress` / `works` / ...

## Jak uruchomić

```bash
cd 04_implementations/POC-NNN-<nazwa>
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/main.py
```

## Struktura

```
src/        ← kod
docs/       ← notatki, decyzje techniczne
tests/      ← testy
data/       ← przykładowe dane (małe, anonimizowane!)
```

## Decyzje techniczne

- <co i dlaczego>

## Co działa / co nie

- [x] <co działa>
- [ ] <czego brakuje>
- [ ] <co jest zepsute>

## Co dalej — HANDOFF

Patrz `HANDOFF.md`.
