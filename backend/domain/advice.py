from core.errors import DomainError
from domain import actions,album,cases,chains


def make(conn,key):
    context=cases.find(conn,key,lock=True)
    if context["state"]!="queued":
        raise DomainError(409,"Case no longer awaits route estimation")
    rows=album.reference(conn)
    if sum(row["repetitions"] for row in rows)<30:
        raise DomainError(409,"Insufficient simulated state transitions")
    action,normal,score=chains.choose(context["current_state"],rows)
    number=conn.execute(
        "SELECT coalesce(max(step),0)+1 AS step FROM rework_steps WHERE case_id=%s",(key,),
    ).fetchone()["step"]
    record=conn.execute(
        "INSERT INTO rework_steps(case_id,step,issued_action,recommended_state,success_estimate,earliest_minute) "
        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
        (key,number,action,normal,score,context["last_minute"]+actions.MINUTES[action]),
    ).fetchone()
    conn.execute("UPDATE adhesive_cases SET state='routing' WHERE id=%s",(key,))
    return {**record,"history_counts":sum(row["repetitions"] for row in rows)}
