"""Unit tests for per-album evidence without a live database."""

from domain import chains, evidence


class Rows:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows


class FakeConn:
    """Minimal cursor surface used by evidence.build."""

    def __init__(self, observed, generic):
        self._observed = observed
        self._generic = generic
        self.queries = []

    def execute(self, sql, params=()):
        self.queries.append(sql)
        if "FROM rework_steps" in sql:
            return Rows(self._observed_for(params[0]))
        return Rows([dict(row) for row in self._generic])

    def observed_for(self, album):
        return self._observed.get(album, [])

    def _observed_for(self, album):
        return [dict(row) for row in self.observed_for(album)]


def observed(album, counts):
    rows = []
    for (before, action, after), n in counts.items():
        rows.append({"state_before": before, "action": action, "state_after": after, "repetitions": n})
    return {album: rows}


GENERIC = [
    {"state_before": "damp", "action": "air", "state_after": "damp", "repetitions": 15},
    {"state_before": "damp", "action": "air", "state_after": "loose", "repetitions": 38},
    {"state_before": "damp", "action": "air", "state_after": "dry", "repetitions": 3},
    {"state_before": "damp", "action": "wait", "state_after": "damp", "repetitions": 34},
    {"state_before": "damp", "action": "wait", "state_after": "loose", "repetitions": 4},
    {"state_before": "damp", "action": "wait", "state_after": "dry", "repetitions": 6},
    {"state_before": "loose", "action": "set", "state_after": "loose", "repetitions": 5},
    {"state_before": "loose", "action": "set", "state_after": "dry", "repetitions": 50},
    {"state_before": "loose", "action": "set", "state_after": "damp", "repetitions": 2},
    {"state_before": "loose", "action": "air", "state_after": "damp", "repetitions": 12},
    {"state_before": "loose", "action": "air", "state_after": "loose", "repetitions": 15},
    {"state_before": "loose", "action": "air", "state_after": "dry", "repetitions": 3},
    {"state_before": "loose", "action": "wait", "state_after": "damp", "repetitions": 10},
    {"state_before": "loose", "action": "wait", "state_after": "loose", "repetitions": 17},
    {"state_before": "loose", "action": "wait", "state_after": "dry", "repetitions": 5},
]


def build(album, local):
    conn = FakeConn(observed(album, local), GENERIC)
    return evidence.build(conn, album)


def estimate(album, local, state="damp"):
    counts, basis, borrowed = build(album, local)
    transitions = chains.chain(counts)
    action, normal, score = chains.choose(state, transitions)
    return action, normal, score, evidence.explain(counts, basis, borrowed, state, action, normal, score)


def test_below_target_borrows_from_generic_with_local_influence():
    # 对照册: fifteen damp measurements, ten end dry; 薄纸册: fifteen, none dry.
    control = {("damp", "air", "damp"): 5, ("damp", "air", "dry"): 10}
    thin = {("damp", "air", "damp"): 15}
    _, _, control_score, control_basis = estimate("对照册", control)
    _, _, thin_score, thin_basis = estimate("薄纸册", thin)

    assert control_basis["scope"] == "borrowed"
    assert thin_basis["scope"] == "borrowed"
    assert control_basis["local_repetitions"] == 15
    assert thin_basis["local_repetitions"] == 15
    assert control_basis["borrowed_weight"] == 15
    assert control_basis["local_counts"], "look-back must show what the album measured"
    # The borrowed share for the chosen action is visible and reconstructs the estimate.
    generic = {(r["state_before"], r["action"], r["state_after"]): r["repetitions"] for r in GENERIC}
    all_borrowed = evidence.borrowed_counts(generic, 15)
    assert abs(sum(all_borrowed.values()) - 15) < 1e-9
    assert control_basis["borrowed_contribution"]["dry"] > 0
    assert control_score != thin_score, "same state must not force one shared estimate"
    assert control_score > thin_score


def test_local_counts_are_independent_of_other_albums():
    # Same 30 local measurements, but generic pool differs drastically.
    local = {("damp", "air", "damp"): 12, ("damp", "air", "dry"): 18}
    first = estimate("对照册", local)
    assert first[3]["scope"] == "album"
    assert first[3]["borrowed_weight"] == 0

    crowded = [dict(row, repetitions=row["repetitions"] + 100) for row in GENERIC]
    conn = FakeConn(observed("对照册", local), crowded)
    counts, basis, borrowed = evidence.build(conn, "对照册")
    transitions = chains.chain(counts)
    action, normal, score = chains.choose("damp", transitions)
    second = evidence.explain(counts, basis, borrowed, "damp", action, normal, score)
    assert second["scope"] == "album"
    assert second["borrowed_weight"] == 0
    assert second["success_estimate"] == first[2]


def test_borrowed_basis_reconstructs_probabilities():
    control = {("damp", "air", "damp"): 5, ("damp", "air", "dry"): 10}
    counts, basis, borrowed = build("对照册", control)
    local = basis["local_counts"]
    assert any(row["state_after"] == "dry" for row in local)
    probabilities = evidence.probabilities(counts, "damp", "air")
    assert abs(sum(probabilities.values()) - 1.0) < 1e-9
    assert probabilities["dry"] > probabilities["loose"]
