from domain.cases import find


def case(conn,key):
    result=find(conn,key)
    steps=conn.execute("SELECT * FROM rework_steps WHERE case_id=%s ORDER BY step",(key,)).fetchall()
    receipt=conn.execute("SELECT * FROM pocket_entries WHERE case_id=%s",(key,)).fetchone()
    return {"case":result,"steps":steps,"receipt":receipt}
