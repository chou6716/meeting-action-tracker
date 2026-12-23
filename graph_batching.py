"""Pack disjoint components first. Cut large ones along graph edges, never card rows."""
from collections import defaultdict, deque


def clusters(pairs):
    adjacent = defaultdict(set)
    for a, b in pairs:
        adjacent[a].add(b)
        adjacent[b].add(a)
    seen = set()
    for root in sorted(adjacent):
        if root in seen:
            continue
        queue = deque([root])
        seen.add(root)
        edges, recorded = [], set()
        while queue:
            a = queue.popleft()
            for b in sorted(adjacent[a]):
                if b not in seen:
                    queue.append(b)
                    seen.add(b)
                edge = tuple(sorted((a, b)))
                if edge not in recorded:
                    edges.append(edge)
                    recorded.add(edge)
        yield edges


def subset(payload, pairs):
    ids = {i for pair in pairs for i in pair}
    return dict(transcript=payload["transcript"], candidate_pairs=sorted(pairs),
                compound_pairs=[e for e in payload["compound_pairs"] if e in pairs],
                replacement_pairs=[e for e in payload["replacement_pairs"] if e in pairs],
                cards=[c for c in payload["cards"] if c["id"] in ids])


def dense_windows(edges, fits, capacity):
    """Fill each neighborhood with uncovered internal edges before cutting it."""
    pending = set(edges)
    while pending and capacity:
        adjacent = defaultdict(set)
        for a, b in pending:
            adjacent[a].add(b)
            adjacent[b].add(a)
        batch = []
        selected = set()
        # Favor nodes that cover many pairs with cards already in this window.
        while adjacent:
            node = max(adjacent, key=lambda v: (len(adjacent[v] & selected), len(adjacent[v]), -v))
            links = [tuple(sorted((node, v))) for v in adjacent.pop(node) & selected]
            if selected and not links:
                break
            if links and not fits(batch + links):
                break
            selected.add(node)
            batch.extend(links)
        if not batch:
            edge = min(pending)
            if not fits([edge]):
                pending.remove(edge)
                yield [], set(edge)
                continue
            batch = [edge]
        pending.difference_update(batch)
        capacity -= 1
        yield batch, set()
    if pending:
        yield [], {i for e in pending for i in e}


def partition(payload, budget, max_batches=32):
    components = list(clusters(payload["candidate_pairs"]))
    if budget.required(payload) <= budget.limit:
        return [payload], set(), len(components)

    def fits(edges):
        return budget.required(subset(payload, set(edges))) <= budget.limit

    batches, blocked = [], set()
    # First-fit decreasing by serialized cost, without splitting small components.
    components.sort(key=lambda es: budget.required(subset(payload, set(es))), reverse=True)
    for edges in components:
        if len(batches) >= max_batches:
            blocked.update(i for edge in edges for i in edge)
            continue
        if fits(edges):
            for batch in batches:
                if fits(batch + edges):
                    batch.extend(edges)
                    break
            else:
                batches.append(edges)
            continue

        if len(edges) > len({v for e in edges for v in e}):
            for batch, skipped in dense_windows(edges, fits, max_batches - len(batches)):
                blocked.update(skipped)
                if batch:
                    batches.append(batch)
            continue

        # Breadth-first edge order repeats boundary cards, never a candidate pair.
        start = 0
        while start < len(edges):
            if len(batches) >= max_batches:
                blocked.update(i for e in edges[start:] for i in e)
                break
            lo, hi = start, len(edges)
            while lo < hi:
                end = (lo + hi + 1) // 2
                if fits(edges[start:end]):
                    lo = end
                else:
                    hi = end - 1
            if lo == start:
                blocked.update(edges[start])
                start += 1
            else:
                batches.append(edges[start:lo])
                start = lo
    return [subset(payload, set(es)) for es in batches], blocked, len(components)
