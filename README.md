# News Crossword

A Python crossword setter that learns how much specialist reading to require. Eight real articles supply each connected 9×9 puzzle. The clues are fill-in-the-blank news excerpts. No model key or paid service is needed.

## Run the experiment

Use Python 3.12 from the repository root. Install dependencies once, ideally in a virtual environment.

```sh
python -m pip install -r requirements.txt
python run.py
```

The second command runs five sequential training days, freezes the creator for three unseen days, checks all puzzles, then runs the unchanged baseline on each date. It overwrites results. To leave the submitted files intact use `python run.py --out replay`.

The first run needs internet access to The Guardian's dated section archives and articles. Later runs use local cache files. Article text stays out of Git. Archives can change, so a new download may differ. Publication dates come from article metadata. If a day lacks accessible articles or a legal layout the run fails explicitly. Retry after checking connectivity and archive coverage. The date seeds the layout search.

The default submission date is December 31, 2026. For a January 3 submission run `python run.py --submit 2027-01-03` once January 2 reporting is available. This uses December 21, December 22 and January 2 for evaluation. Refresh the report and recheck outputs after changing dates.

## Verify

```sh
python -m unittest -v
python check_puzzle.py results/final-1.json results/final-2.json results/final-3.json
```

The supplied checker and illustrative sample are included unchanged. Each final JSON contains the solution, sources and all three play traces. The checker validates structure and scores. It cannot establish news accuracy or human enjoyment.

## Walkthrough

1. [fetch.py](fetch.py) reads the sports, arts and current affairs sections. It keeps article bodies for readers with the matching interest.
2. [creator.py](creator.py) extracts candidate names and words. Randomized search places each new answer through an existing letter, rejecting side contact, extensions and conflicting cells. Failed layouts restart. Start squares receive row-major numbers.
3. [player.py](player.py) ranks guesses by adjacent matching tokens. It receives only clue IDs, masked text, lengths, permitted reading and a correct/incorrect callback. The player starts fresh and stops after 3, 4 or 6 consecutive misses respectively.
4. [run.py](run.py) adjusts the number of detail clues per topic from solve counts alone. The weakest reader gets priority when adding difficulty. A score below five triggers removal of a detail favoring a stronger reader. Ties follow topic order after quota balancing. Scores in range leave the policy unchanged.
5. [Improvement log](results/improvement.json) records each decision. [Evaluation](results/evaluation.json) compares the frozen and initial policies. [One-page report](report.pdf) explains why the gains are specific to this player.

| December 2026 | Sports | Entertainment | Current affairs |
|---|---:|---:|---:|
| 14 | 8 | 8 | 8 |
| 15 | 8 | 7 | 7 |
| 16 | 7 | 7 | 6 |
| 17 | 6 | 6 | 6 |
| 18 | 6 | 6 | 6 |
| 21, 22, 30 (each) | 6 | 6 | 6 |

The headline-only baseline scored eight throughout. The fixed retrieval player can recall exact phrases and cannot reason from crossings. This experiment measures difficulty calibration for that behavior. It leaves human testing open.