from core.errors import DomainError
from domain.cases import find


def current_step(conn,key):
    return conn.execute(
        "SELECT * FROM rework_steps WHERE case_id=%s ORDER BY step DESC LIMIT 1",(key,),
    ).fetchone()


def observe(conn,key,body,actor):
    context=find(conn,key,lock=True)
    if context["state"]!="routing" or context["operator_id"]!=actor:
        raise DomainError(409,"Only the operator may observe an issued route step")
    advice=current_step(conn,key)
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
