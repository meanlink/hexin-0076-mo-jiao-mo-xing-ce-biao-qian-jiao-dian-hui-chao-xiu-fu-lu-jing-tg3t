from core.errors import DomainError
from domain.cases import find


def current_step(conn,key):
    return conn.execute(
        "SELECT * FROM rework_steps WHERE case_id=%s ORDER BY step DESC LIMIT 1",(key,),
    ).fetchone()


def observe(conn,key,body,actor):
    context=find(conn,key,lock=True)
    advice=current_step(conn,key)

    # An interrupted caller may repeat the same observation. When it matches the
    # step that already holds it, return the stored row without touching state.
    if (
        advice is not None and advice["observed_state"] is not None
        and advice["observed_state"]==body.state and advice["observed_minute"]==body.minute
        and context["operator_id"]==actor
    ):
        return advice

    if context["state"]!="routing" or context["operator_id"]!=actor:
        raise DomainError(409,"Only the operator may observe an issued route step")
    if advice["observed_state"] is not None:
        raise DomainError(409,"This route step already has its observation")
    if body.minute < advice["earliest_minute"]:
        raise DomainError(409,"Label reclip interval for this route action is still open")
    saved=conn.execute(
        "UPDATE rework_steps SET observed_state=%s,observed_minute=%s WHERE case_id=%s AND step=%s RETURNING *",
        (body.state,body.minute,key,advice["step"]),
    ).fetchone()
    next_state="ready" if body.state=="dry" else "observing"
    conn.execute(
        "UPDATE adhesive_cases SET last_minute=%s,current_state=%s,state=%s WHERE id=%s",
        (body.minute,body.state,next_state,key),
    )
    return saved
