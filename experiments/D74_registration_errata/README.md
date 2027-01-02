# D74: does the frozen G4 registration say what is so?

2027-01-01. UNSCORED; records, programs and texts only. Reason: D73 had found a wrong sentence in the frozen text. The question was whether there are more, before the scored run.

- **`ERRATA.md`**: what is wrong or misleading, by weight, with the right sentence.
- **`TABLE.md`**: every sentence checked, its source, the result, RAN or READ.
- `check_numbers.py`: works the numbers out again and looks for them in the text; `results/numbers.json`.
- `test_rules_d74.py`: shows on made-up runs where text and `verdict.py` part. `test_numbers_d74.py`: the checker finds planted errors.

```bash
python -X utf8 -B experiments/D74_registration_errata/check_numbers.py      # two checks need --aim-records DIR (raw records, not in the repository)
python -X utf8 -B experiments/D74_registration_errata/make_table.py
python -B -m pytest -q experiments/D74_registration_errata                   # needs the project's environment
```
