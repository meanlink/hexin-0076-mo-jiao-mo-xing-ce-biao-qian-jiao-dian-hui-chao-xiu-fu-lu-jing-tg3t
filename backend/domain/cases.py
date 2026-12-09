from core.errors import DomainError
from core.jobs import enqueue
from domain.album import label


def find(conn,key,*,lock=False):
    q="SELECT * FROM adhesive_cases WHERE id=%s"+(" FOR UPDATE" if lock else "")
    row=conn.execute(q,(key,)).fetchone()
    if row is None:
        raise DomainError(404,"Restoration case not found")
    return row


def create(conn,ref,body,actor):
    label(conn,ref)
    if body.state=="dry":
        raise DomainError(409,"A dry label does not need a humidity rework case")
    return conn.execute(
        "INSERT INTO adhesive_cases(ref,current_state,operator_id,last_minute) VALUES (%s,%s,%s,%s) RETURNING *",
        (ref,body.state,actor,body.minute),
    ).fetchone()


def latest_step(conn,key):
    return conn.execute(
        "SELECT * FROM rework_steps WHERE case_id=%s ORDER BY step DESC LIMIT 1",(key,),
    ).fetchone()


def queued_job(conn,key):
    return conn.execute(
        "SELECT id, kind, status FROM jobs WHERE kind='route-residue' AND status='queued' "
        "AND payload->>'case_id'=%s ORDER BY id LIMIT 1",
        (str(key),),
    ).fetchone()


def queue(conn,key,actor):
    """Request the next route step. Every re-entry returns the existing work."""
    item=find(conn,key,lock=True)
    if item["operator_id"]!=actor:
        raise DomainError(409,"Only the operator may compute a route for the last observed state")

    # A route was already issued for this state: hand back the exact step and the
    # evidence snapshot it carried, never a freshly recomputed estimate.
    if item["state"]=="routing":
        step=latest_step(conn,key)
        if step is not None and step["observed_state"] is None:
            return {**step,"replayed":True}
        raise DomainError(409,"Observation is already recorded for the issued route")

    if item["state"]=="queued":
        job=queued_job(conn,key)
        if job is not None:
            return job
        step=latest_step(conn,key)
        if step is not None and step["observed_state"] is None:
            conn.execute("UPDATE adhesive_cases SET state='routing' WHERE id=%s",(key,))
            return {**step,"replayed":True}
        # The earlier attempt failed or was interrupted before a step landed.
        # Re-enqueue; make() recomputes only because no step exists yet.
        return enqueue(conn,"route-residue",{"case_id":key})

    if item["state"]!="observing":
        raise DomainError(409,"Only the operator may compute a route for the last observed state")

    count=conn.execute("SELECT count(*) AS n FROM rework_steps WHERE case_id=%s",(key,)).fetchone()["n"]
    if count>=12:
        raise DomainError(409,"Use a separate recovery file after twelve corrective steps")
    job=enqueue(conn,"route-residue",{"case_id":key})
    conn.execute("UPDATE adhesive_cases SET state='queued' WHERE id=%s",(key,))
    return job
