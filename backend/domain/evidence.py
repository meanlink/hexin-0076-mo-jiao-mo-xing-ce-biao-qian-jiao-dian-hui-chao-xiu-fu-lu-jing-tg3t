from domain.actions import STATES,permitted

ALBUM_TARGET=30
SMOOTHING=1.0


def _tuple(row):
    return (row["state_before"],row["action"],row["state_after"])


def observed_counts(conn,album):
    """Transitions this album itself has measured through its rework files."""
    rows=conn.execute(
        "SELECT s.state_before,s.issued_action AS action,s.observed_state AS state_after,"
        " count(*) AS repetitions "
        "FROM rework_steps s "
        "JOIN adhesive_cases c ON c.id=s.case_id "
        "JOIN album_labels l ON l.ref=c.ref "
        "WHERE l.album=%s AND s.state_before IS NOT NULL AND s.observed_state IS NOT NULL "
        "GROUP BY 1,2,3 ORDER BY 1,2,3",
        (album,),
    ).fetchall()
    return {_tuple(row):int(row["repetitions"]) for row in rows}


def generic_counts(conn):
    rows=conn.execute(
        "SELECT state_before,action,state_after,repetitions FROM adhesive_trials "
        "ORDER BY state_before,action,state_after"
    ).fetchall()
    return {_tuple(row):int(row["repetitions"]) for row in rows}


def _rows(counts):
    return [
        {"state_before":state,"action":action,"state_after":end,"repetitions":round(amount,3)}
        for (state,action,end),amount in sorted(counts.items())
        if amount
    ]


def _normalise(counts):
    """Smoothed end-state distribution for every permitted (state, action)."""
    prior={}
    for state in STATES:
        for action in permitted(state):
            weights={end:counts.get((state,action,end),0)+SMOOTHING for end in STATES}
            total=sum(weights.values())
            prior[(state,action)]={end:weight/total for end,weight in weights.items()}
    return prior


def _pair_mass(counts):
    mass={}
    for (state,action,_),amount in counts.items():
        mass[(state,action)]=mass.get((state,action),0)+amount
    return mass


def borrowed_counts(generic,weight):
    """Spread ``weight`` pseudo-observations across actions in the generic proportion."""
    prior=_normalise(generic)
    mass=_pair_mass(generic)
    total=sum(mass.values())
    borrowed={}
    for state in STATES:
        for action in permitted(state):
            share=weight*(mass.get((state,action),0)/total) if total else 0.0
            for end in STATES:
                borrowed[(state,action,end)]=share*prior[(state,action)][end]
    return borrowed


def build(conn,album):
    """Effective counts, the frozen evidence note, and the generic prior used."""
    local=observed_counts(conn,album)
    generic=generic_counts(conn)
    local_repetitions=sum(local.values())
    generic_repetitions=sum(generic.values())

    if local_repetitions>=ALBUM_TARGET:
        effective={key:float(amount) for key,amount in local.items()}
        borrowed={}
        borrowed_weight=0
        scope="album"
    else:
        borrowed_weight=ALBUM_TARGET-local_repetitions
        borrowed=borrowed_counts(generic,borrowed_weight)
        effective={
            (state,action,end): local.get((state,action,end),0)+borrowed.get((state,action,end),0)
            for state in STATES for action in permitted(state) for end in STATES
        }
        scope="borrowed"

    basis={
        "scope":scope,
        "album":album,
        "target":ALBUM_TARGET,
        "smoothing":SMOOTHING,
        "local_repetitions":local_repetitions,
        "borrowed_weight":borrowed_weight,
        "generic_repetitions":generic_repetitions,
        "local_counts":_rows(local),
    }
    return effective,basis,borrowed


def probabilities(counts,state,action):
    smoothed={end:counts.get((state,action,end),0)+SMOOTHING for end in STATES}
    total=sum(smoothed.values())
    return {end:amount/total for end,amount in smoothed.items()}


def explain(counts,basis,borrowed,state,action,normal,score):
    """The exact counts behind one issued estimate, frozen alongside the step."""
    local={
        end:counts.get((state,action,end),0)-borrowed.get((state,action,end),0) for end in STATES
    }
    borrowed_part={
        end:borrowed.get((state,action,end),0) for end in STATES
    }
    return {
        **basis,
        "state_before":state,
        "action":action,
        "recommended_state":normal,
        "success_estimate":score,
        "effective_counts":{end:round(counts.get((state,action,end),0),6) for end in STATES},
        "local_contribution":{end:round(max(0.0,value),6) for end,value in local.items()},
        "borrowed_contribution":{end:round(value,6) for end,value in borrowed_part.items()},
        "probabilities":{end:round(value,6) for end,value in probabilities(counts,state,action).items()},
    }
