from psycopg.types.json import Jsonb

from core.errors import DomainError
from domain import actions,album,cases,chains,evidence


def _replay(record):
    basis=record.get("evidence_basis") or {}
    weight=basis.get("local_repetitions",0)+basis.get("borrowed_weight",0)
    return {**record,"replayed":True,"history_counts":weight}


def make(conn,key,job_id=None):
    """Issue at most one route step per route request, even when the worker retries."""
    context=cases.find(conn,key,lock=True)
    latest=conn.execute(
        "SELECT * FROM rework_steps WHERE case_id=%s ORDER BY step DESC LIMIT 1",(key,),
    ).fetchone()

    # A crash between the step insert and the job acknowledgement leaves the case
    # in routing with an unobserved step. Return that exact issued step untouched.
    if context["state"]=="routing" and latest is not None and latest["observed_state"] is None:
        return _replay(latest)

    if context["state"]=="queued":
        if latest is not None and latest["observed_state"] is None:
            conn.execute("UPDATE adhesive_cases SET state='routing' WHERE id=%s",(key,))
            return _replay(latest)
    elif context["state"]!="observing":
        raise DomainError(409,"Case no longer awaits route estimation")

    placed=album.label(conn,context["ref"])
    state=context["current_state"]
    counts,basis,borrowed=evidence.build(conn,placed["album"])
    if basis["local_repetitions"]<evidence.ALBUM_TARGET and basis["generic_repetitions"]<evidence.ALBUM_TARGET:
        raise DomainError(409,"Insufficient simulated state transitions")

    transitions=chains.chain(counts)
    action,normal,score=chains.choose(state,transitions)
    detail=evidence.explain(counts,basis,borrowed,state,action,normal,score)
    number=conn.execute(
        "SELECT coalesce(max(step),0)+1 AS step FROM rework_steps WHERE case_id=%s",(key,),
    ).fetchone()["step"]
    record=conn.execute(
        "INSERT INTO rework_steps("
        "case_id,step,issued_action,recommended_state,success_estimate,earliest_minute,"
        "state_before,evidence_scope,evidence_basis,job_id) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (key,number,action,normal,score,context["last_minute"]+actions.MINUTES[action],
         state,basis["scope"],Jsonb(detail),job_id),
    ).fetchone()
    conn.execute("UPDATE adhesive_cases SET state='routing' WHERE id=%s",(key,))
    return {**record,"history_counts":basis["local_repetitions"]+basis["borrowed_weight"]}
