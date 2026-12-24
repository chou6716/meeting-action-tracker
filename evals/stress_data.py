"""Deterministic synthetic meetings. Keep references separate from model inputs."""
from collections import Counter
from hashlib import sha256
from functools import lru_cache
import random

WEIGHTS = {
    "uniform": (20,20,20,20,20), "beginning-heavy": (60,15,10,10,5),
    "middle-heavy": (5,15,60,15,5), "end-heavy": (5,10,10,15,60),
    "U-shaped": (40,10,0,10,40),
}
NAMES = "Bo Tim Ann Sam Pat Tom Ben Dan May Lee Kim Ray Jo Joe Max Sue Bob Kay Amy Ada".split()
DAYS = "Friday Monday Tuesday Thursday Wednesday".split()
OBJECTS = ("slides charts notes files forms orders maps photos bills data invoices tickets "
           "contracts receipts records logs reports budgets accounts proposals schedules quotes "
           "bookings payments designs plans samples claims forecasts diagrams menus "
           "emails surveys leads listings shipments bids articles drafts manuals policies "
           "expenses prices tables returns models balances reviews labels requests permits").split()
OBJECTS = list(dict.fromkeys(OBJECTS))
VERBS = "check review file verify update archive inspect".split()


def allocation(k, pattern):
    if k == 3:
        return dict(uniform=[1,0,1,0,1], **{
            "beginning-heavy":[2,0,1,0,0], "middle-heavy":[1,0,2,0,0],
            "end-heavy":[0,0,1,0,2], "U-shaped":[2,0,0,0,1]})[pattern]
    weights = WEIGHTS[pattern]
    counts = [w*k//100 for w in weights]
    for j in sorted(range(5), key=lambda j: -(weights[j]*k % 100))[:k-sum(counts)]:
        counts[j] += 1
    return counts


def commitment(i, level, compact):
    owner, day, obj = NAMES[i % len(NAMES)], DAYS[i % 5], OBJECTS[i]
    verb = VERBS[i % len(VERBS)] if not compact else "check"
    other = NAMES[(i+3) % len(NAMES)]
    earlier = DAYS[(i+2) % 5]
    line = f"{owner}: I'll {verb} {obj} {day}."
    feature = "explicit"
    if level != "low":
        feature = ("transfer", "revision", "compound")[i % 3]
        if feature == "transfer":
            line = f"{other}: I'll {verb} {obj} {day}.\n{owner}: I'll take over that task.\n{other}: Agreed."
        elif feature == "revision":
            line = f"{owner}: I'll {verb} {obj} {earlier}. Correction, {day} instead."
        else:
            verb = "review and approve"
            line = f"{owner}: I'll {verb} {obj} {day}."
    if compact and level == "low":
        line = f"{owner}: Checking {obj} {day}."
    if compact and feature == "transfer":
        line = f"{other}: Can you {verb} {obj} {day}?\n{owner}: Yes."
        feature = "accepted_request"

    return dict(task=f"{verb.capitalize()} {obj}", owner=owner, deadline=day,
                recipient=None, evidence=[line], feature=feature, obj=obj, verb=verb)


def background(rng):
    # Historical, non-action dialogue from a finite vocabulary.
    pick = rng.choice
    place = pick("West East South North Central London Austin Boston Paris Tokyo Berlin Sydney Dublin".split())
    subject = pick("attendance demand revenue occupancy volume inventory traffic engagement satisfaction".split())
    period = pick("January February March April June July August September October December".split())
    number = rng.randrange(1, 96)
    return pick([
        f"Last {period}, {place} {subject} rose by {number} percent.",
        f"At the {place} site, {subject} fell {number} percent in {period}.",
        f"The {period} reading for {subject} in {place} was {number} points.",
        f"We saw a {number} percent change in {subject} around {place} last {period}.",
        f"In {period} our {place} team recorded a drop of {number} percent in {subject}.",
        f"Compared with {period}, {place} had {number} percent higher {subject}.",
    ])


@lru_cache(maxsize=1)
def short_replies(enc):
    replies = {}
    for name in NAMES:
        for text in ("Understood.", "Yes.", "Right.", "Exactly.", "I see.", "Fair point.",
                     "Agreed.", "That fits.", "I remember.", "We saw that too.",
                     "That was the previous quarter.", "That's also what our local office saw.",
                     "That was consistent with our last quarterly report.",
                     "The same pattern was visible in our regional summary as well.",
                     "Our regional office reported a similar pattern in the same period last year."):
            line = name + ": " + text + "\n"
            replies.setdefault(len(enc.encode_ordinary(line)), []).append(line)
    return replies


def build(row, enc):
    n, k = row["input_tokens"], row["expected_tasks"]
    rng = random.Random(n*100+k)
    size = lambda text: len(enc.encode_ordinary(text))
    parts, refs, seen = [], [], set()
    pos = signal = 0
    targets = allocation(k, row["distribution"])
    def fill(space):
        while space >= 21:
            line = f"{rng.choice(NAMES)}: {background(rng)}\n"
            if line in seen:
                continue
            length = size(line)
            if length > space:
                break
            seen.add(line)
            parts.append(line)
            space -= length
        while space >= 4:
            replies = short_replies(enc)
            length = max(n for n in replies if n <= space)
            line = rng.choice(replies[length])
            parts.append(line)
            space -= length
        if space:
            parts.append(rng.choice(("OK.\n", "Yes.\n", "Right.\n")) * (space//2) + "...\n" * (space%2))

    tail = ""
    for q, count in enumerate(targets):
        for j in range(count):
            item = commitment(len(refs), row["complexity"], (n,k) in {(1000,50),(500,10)})
            line = item["evidence"][0] + "\n"
            if row["complexity"] == "high":
                if not refs and n >= 5000:
                    # Move one explicit handoff well away from the original assignment.
                    origin = item["evidence"][0].splitlines()[0]
                    tail = "Bo: I'll take over checking slides Friday.\nSam: Agreed.\n"
                    item["evidence"] = [origin,tail.strip()]
                    line = origin + "\n"
                topic = ("hotel", "boat", "train", "car", "flight", "venue", "suite", "tour")[len(refs) % 8]
                line += (f"Alex: Sure, I'll book a {topic} on Mars. Just kidding.",
                         f"Mel: Cancel my earlier plan to book a {topic}.",
                         f"Alex: Maybe we should book a {topic}. No decision yet.")[len(refs) % 3] + "\n"
            length = size(line)
            start = max(pos, int(n*(q+(j+0.5)/count)/5 - length/2), q*n//5)
            fill(start-pos)
            parts.append(line)
            evidence = item["evidence"][0]
            width = size(evidence+"\n")
            last = start + size(evidence[:evidence.rfind("\n")+1])
            item.update(start=start, end=start+width, segment=start*5//n+1,
                        confirmation=last, separation=last-start)
            signal += width
            pos = start + length
            refs.append(item)
    if pos > n:
        raise ValueError((n,k,"overfilled",pos))
    assert n-pos >= size(tail)
    fill(n-pos-size(tail))
    if tail:
        parts.append(tail)
        refs[0].update(confirmation=n-size(tail), separation=n-size(tail)-refs[0]["start"])
        signal += size(tail)
    text = "".join(parts)
    ids = enc.encode_ordinary(text)
    assert len(ids) == n, (n,k,len(ids))
    actual = [sum(x["segment"] == j for x in refs) for j in range(1,6)]
    assert actual == targets, (n,k,actual,targets)
    for ref in refs:
        excerpt = enc.decode(ids[ref["start"]:ref["end"]]).strip()
        assert excerpt == ref["evidence"][0]
        assert ref["owner"] + ":" in ref["evidence"][-1] or ref["owner"] + ":" in excerpt
        if len(ref["evidence"]) > 1:
            assert enc.decode(ids[ref["confirmation"]:]).strip() == ref["evidence"][-1]
        assert ref["deadline"] in excerpt and ref["obj"] in excerpt
    lines = text.splitlines()
    assert len(refs) == len(set(x["obj"] for x in refs)) == k
    assert "expected_actions" not in text and "tasks_per_1k" not in text
    for item in refs:
        assert all(word in item["evidence"][0].lower() for word in item["verb"].split() if word != "check" or "Checking" not in item["evidence"][0])
    if row["complexity"] != "low":
        assert {"revision","compound"} <= {x["feature"] for x in refs}
    if row["complexity"] == "high":
        assert all(s in text for s in ("Just kidding.", "Cancel my earlier", "No decision yet."))
    audit = dict(**row, positions=actual, max_separation=max(x["separation"] for x in refs), signal_fraction=signal/n,
                 repeated_line_fraction=1-len(set(lines))/len(lines),
                 features=dict(Counter(x["feature"] for x in refs)),
                 sha256=sha256(text.encode()).hexdigest())
    return dict(id=f"synthetic-{n}-{k}", transcript=text, expected_actions=refs, audit=audit)
