# Decisions — TASK-001

Decyzje analityczne podjęte w trakcie runu. Każda z uzasadnieniem.

## D1: Wykluczyć `event_type = 'heartbeat'` z top-10 użytkowników

- **Co:** filtrowanie po wykluczeniu heartbeat przy liczeniu power-userów.
- **Czemu:** heartbeat to telemetria klienta (pingi co N sekund), nie świadoma aktywność. Włączenie zaburzałoby ranking.
- **Konsekwencja:** top-10 może wyglądać inaczej w innych analizach gdzie heartbeat ma sens (np. retencja sesji).
- **Alternatywa:** zostawić heartbeat i opatrzeć ranking gwiazdką. Odrzucone — czytelność > kompletność.

## D2: Agregować trend po dniu, rozkład po godzinie zsumować

- **Co:** główny line plot per dzień (30 punktów), histogram godzinowy zsumowany przez 30 dni (24 binów).
- **Czemu:** szum godzinowy dominował nad sygnałem dziennym przy 10k próbie (~14 eventów/godzinę).
- **Konsekwencja:** efekt dnia tygodnia (weekend dołek) widoczny w trendzie, ale niewidoczny w histogramie godzinowym.
- **Alternatywa:** heatmapa godzina × dzień tygodnia. Odrzucone — przy 10k punktów komórki mają n<10, szum >> sygnał.

## D3: Nie hostować pełnej tabeli lokalnie

- **Co:** mimo że `events` mieści się w pamięci RAM (2.4M wierszy × 6 kolumn ≈ ~300MB Parquet), trzymam się polityki "pull per zadanie".
- **Czemu:** polityka projektu (CLAUDE.md § 4 — dane efemeryczne). Lokalny cache prowadzi do pytania "czy świeży?" i pokus do ad-hoc query.
- **Konsekwencja:** następny TASK będzie musiał zrobić nowy pull (z `TABLESAMPLE`).
- **Alternatywa:** dump raz dziennie do duckdb. Odrzucone — narusza politykę i jest premature optimization.

## D4: Anomalia 2025-12-28 → osobny TASK, nie inline

- **Co:** udokumentowałem skok jako fakt w REPORT/deep_analysis, ale nie diagnozuję go w tym runie.
- **Czemu:** brief mówił "30 dni, statystyki", nie "incident review". Inline diagnoza wydłużyłaby raport i zaburzyła focus.
- **Konsekwencja:** TASK-003 musi być utworzony osobno.
- **Alternatywa:** doczepić rozdział "incident review" do tego raportu. Odrzucone — łamie kontrakt "raport czyta się w 10 minut".
