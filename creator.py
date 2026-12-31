"""Extract short cloze clues and search for a legal connected layout."""
import random
import re

STOP = set("""THE AND FOR WITH FROM THAT THIS ARE WAS HAS HAVE HAD ITS WHAT WHY HOW WHO
WHEN WHERE WHICH AFTER BEFORE OVER INTO OUT BUT NOT CAN NEW MAY WILL WOULD COULD SHOULD
BEEN BEING ALSO THAN THEY THEM THEIR FIRST LAST YEAR YEARS MORE MOST ABOUT OTHER SAYS SAID
ONE TWO THREE HIS HER SHE ALL JUST YOU YOUR OUR THERE WERE THESE THOSE SOME ONLY NOW VERY
LIKE ANY DID DOES BACK MUCH EVEN THEN STILL HERE SUCH BOTH WHILE TAKE MADE MAKE GET GOT
EVERY BEEN OFF TOO DAY OWN THROUGH TIME UNDER AGAIN AGAINST SINCE WELL LONG NEXT DOWN""".split())


def candidates(stories):
    for story in stories:
        source = {k: story[k] for k in ("title", "url", "published_date")}
        sentences = re.split(r"(?<=[.!?])\s+", story["body"])
        for kind, lines in [("headline", [source["title"]]), ("detail", sentences[:20])]:
            for line in lines:
                if not 32 <= len(line) <= 124 or "____" in line:
                    continue
                for match in re.finditer(r"\b[A-Za-z]{3,9}\b", line):
                    word = match[0].upper()
                    if word in STOP or (kind == "detail" and word in source["title"].upper()):
                        continue
                    if not match[0][0].isupper() and len(word) < 5:
                        continue
                    clue = line[:match.start()] + "____" + line[match.end():]
                    if word in re.sub("[^A-Z]", "", clue.upper()):
                        continue
                    yield dict(answer=word, clue=clue, topic=story["topic"], source=source,
                               kind=kind, proper=match[0][0].isupper() and match.start() > 0)


def placements(board, word):
    for (r, c), (letter, axis) in board.items():
        if axis == 2:
            continue
        dr, dc = 1-axis, axis
        for i, char in enumerate(word):
            if char != letter:
                continue
            y, x = r-i*dr, c-i*dc
            if min(y, x) < 0 or max(y+dr*(len(word)-1), x+dc*(len(word)-1)) > 8:
                continue
            if (y-dr, x-dc) in board or (y+dr*len(word), x+dc*len(word)) in board:
                continue
            for j, ch in enumerate(word):
                a, b = y+j*dr, x+j*dc
                if (a, b) in board:
                    if board[a, b] != (ch, axis):
                        break
                elif (a+dc, b+dr) in board or (a-dc, b-dr) in board:
                    break
            else:
                yield y, x, dr


def build(stories, quotas, seed):
    rng = random.Random(seed)
    pool = list(candidates(stories))
    for _ in range(400):
        board, words, used = {}, [], set()
        goals = [topic for topic, count in quotas.items() for _ in range(count)]
        goals += [None] * (8-len(goals))
        rng.shuffle(goals)
        for goal in goals:
            options = [w for w in pool if w["source"]["url"] not in used
                       and (w["topic"] if w["kind"] == "detail" else None) == goal
                       and all(w["answer"] != old["answer"] for old in words)]
            rng.shuffle(options)
            options.sort(key=lambda w: rng.random() + .75*w["proper"]
                         + .3*(w["answer"].title() in w["source"]["title"]))
            for w in reversed(options):
                answer = w["answer"]
                spots = list(placements(board, answer)) if board else [
                    (rng.randrange(2, 7), (9-len(answer))//2, 0)]
                if not spots:
                    continue
                y, x, dr = rng.choice(spots)
                for j, ch in enumerate(answer):
                    pos = y+j*dr, x+j*(1-dr)
                    board[pos] = ch, 2 if pos in board else dr
                used.add(w["source"]["url"])
                words.append(dict(w, row=y+1, col=x+1, direction="down" if dr else "across"))
                break
            else:
                break
        if len(words) == 8:
            starts = sorted({(w["row"], w["col"]) for w in words})
            for w in words:
                n = starts.index((w["row"], w["col"])) + 1
                w["id"] = str(n) + w["direction"][0].upper()
            grid = ["".join(board.get((r, c), "#")[0] for c in range(9)) for r in range(9)]
            return grid, sorted(words, key=lambda w: w["id"])
    raise ValueError(f"Insufficient compatible articles for {seed}, {quotas}")
