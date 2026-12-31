"""One automatic experiment with a frozen evaluation phase."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from check_puzzle import check
from creator import build
from fetch import fetch
from player import LIMITS, play

INITIAL = {p.removesuffix("_fan"): 0 for p in LIMITS}
TRAIN = [date(2026, 12, d) for d in range(14, 19)]


def update(policy, scores):
    """A detail tends to protect its own reader and challenge the others."""
    new = policy.copy()
    low = min(scores.values())
    high = max(scores.values())
    if low < 5 and sum(policy.values()):
        eligible = [t for t in policy if policy[t]]
        topic = max(eligible, key=lambda t: (scores[t], policy[t]))
        new[topic] -= 1
        reason = f"Minimum {low} below 5. Replace a {topic} detail with a headline."
    elif high > 6 and sum(policy.values()) < 7:
        topic = min(policy, key=lambda t: (scores[t], policy[t]))
        new[topic] += 1
        reason = f"Maximum {high} above 6. Add a {topic} detail to challenge non-specialists."
    else:
        reason = "All within target. Hold." if 5 <= low <= high <= 6 else "Policy at limit."
    return new, reason


def evaluate(stories, policy, day, name):
    grid, words = build(stories, policy, str(day))
    answers = {w["id"]: w["answer"] for w in words}
    questions = [(w["id"], w["clue"], len(w["answer"])) for w in words]
    plays = []
    for persona in LIMITS:
        readings = []
        for story in stories:
            readings.append(story["title"])
            if persona == story["topic"] + "_fan":
                readings.append(story["body"])
        plays.append(play(persona, questions, readings, lambda k, g: answers[k] == g))
    for w in words:
        del w["kind"], w["proper"]
    puzzle = dict(puzzle_id=name, news_date=str(day), grid=grid, words=words, plays=plays)
    errors = check(puzzle)
    if errors:
        raise ValueError(errors)
    return puzzle, {p["persona"][:-4]: p["words_solved"] for p in plays}


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def run(submit, out):
    final = [date(2026, 12, 21), date(2026, 12, 22), submit - timedelta(days=1)]
    if len(set(TRAIN + final)) != 8:
        raise ValueError("Need eight distinct dates")
    out.mkdir(exist_ok=True, parents=True)
    policy = INITIAL.copy()
    log, results = [], []
    for i, day in enumerate(TRAIN + final):
        fetch(day)
        stories = json.loads(Path(f"cache/{day}.json").read_text(encoding="utf8"))
        name = f"round-{i+1}" if i < 5 else f"final-{i-4}"
        puzzle, scores = evaluate(stories, policy, day, name)
        save(out / (name + ".json"), puzzle)
        print(name, day, scores, flush=True)
        record = dict(day=str(day), scores=scores, detail_counts=policy)
        if i < 5:
            policy, reason = update(policy, scores)
            log.append(dict(record, next_counts=policy, reason=reason))
            save(out / "improvement.json", log)
        else:
            results.append(record)
    # Baselines are computed after evaluation and never enter the controller.
    for row in log + results:
        day = row["day"]
        stories = json.loads(Path(f"cache/{day}.json").read_text(encoding="utf8"))
        row["baseline"] = evaluate(stories, INITIAL, day, "control")[1]
    save(out / "improvement.json", log)
    save(out / "evaluation.json", results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--submit", type=date.fromisoformat, default=date(2026, 12, 31))
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    run(args.submit, args.out)