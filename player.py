"""Frozen contextual retrieval player. No access to creator state or solutions."""
import re

LIMITS = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}


def tokens(text):
    return re.findall(r"[A-Z]+|____", text.upper())


def retrieve(clue, length, readings):
    parts = tokens(clue)
    index = parts.index("____")
    left, right = parts[max(0, index-4):index], parts[index+1:index+5]
    scores = {}
    for reading in readings:
        for i, token in enumerate(reading):
            if len(token) != length:
                continue
            score = 0
            for distance, context in [(-1, left[::-1]), (1, right)]:
                for step, expected in enumerate(context, 1):
                    j = i + step * distance
                    if not 0 <= j < len(reading) or reading[j] != expected:
                        break
                    score += 1
            if score >= 2:
                scores[token] = max(score, scores.get(token, 0))
    return max(scores, key=scores.get, default=""), max(scores.values(), default=0)


def play(persona, questions, readings, submit):
    memory = [tokens(text) for text in readings]
    proposals = []
    for key, clue, size in questions:
        guess, confidence = retrieve(clue, size, memory)
        proposals.append((confidence, key, guess))
    streak = solved = 0
    attempts = []
    for _, key, guess in sorted(proposals, reverse=True):
        attempts.append(dict(word=key, guess=guess))
        if submit(key, guess):
            solved += 1
            streak = 0
        else:
            streak += 1
        if streak == LIMITS[persona]:
            break
    return dict(persona=persona, attempts=attempts, gave_up=streak == LIMITS[persona],
                words_solved=solved)