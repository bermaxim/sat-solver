# SAT Solver (DPLL) 

Реализация SAT-решателя на основе алгоритма **DPLL** (backtracking) с оптимизациями:
- **Unit propagation** (правило единичной клаузы)
- **Pure literal elimination** (правило чистого литерала)
- Ветвление по выбранной переменной

## Требования
- Python 3.10+ (на macOS подойдёт `python3`)

## Как запустить

### Проверка одного файла
```bash
python3 sat_solver.py path/to/file.cnf
```

### Бенчмарк на папке с .cnf
(2.0 — лимит времени на один файл, секунды)
```bash
python3 benchmark.py benchset 2.0 > results_bench.csv
```

Формат CSV:
`file,vars,clauses,time_sec,result,decisions,unit_props,pure_lits`

## Датасеты (SATLIB)
Файлы в формате DIMACS CNF можно взять из SATLIB:
- `uf20-91` (SAT)
- `uuf50-218` (UNSAT)

Датасеты в репозиторий не загружаются (много файлов и большой размер).
Для отчёта использовался набор `benchset` (100 SAT + 100 UNSAT).
