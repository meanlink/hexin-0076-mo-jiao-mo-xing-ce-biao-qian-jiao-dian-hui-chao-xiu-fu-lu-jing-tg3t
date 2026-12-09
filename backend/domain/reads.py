from domain.cases import find


def case(conn,key):
    result=find(conn,key)
    steps=conn.execute("SELECT * FROM rework_steps WHERE case_id=%s ORDER BY step",(key,)).fetchall()
    receipt=conn.execute("SELECT * FROM pocket_entries WHERE case_id=%s",(key,)).fetchone()
    return {"case":result,"steps":steps,"receipt":receipt}


def album_cases(conn,album,limit=200):
    """Look back over one album's most recent files without scanning other albums."""
    cases=conn.execute(
        "SELECT c.* FROM adhesive_cases c "
        "JOIN album_labels l ON l.ref=c.ref "
        "WHERE l.album=%s ORDER BY c.id DESC LIMIT %s",
        (album,limit),
    ).fetchall()
    if not cases:
        return {"album":album,"limit":limit,"cases":[]}
    keys=[row["id"] for row in cases]
    steps=conn.execute(
        "SELECT * FROM rework_steps WHERE case_id = ANY(%s) ORDER BY case_id, step",(keys,),
    ).fetchall()
    receipts=conn.execute(
        "SELECT * FROM pocket_entries WHERE case_id = ANY(%s) ORDER BY case_id",(keys,),
    ).fetchall()
    by_case={}
    for row in steps:
        by_case.setdefault(row["case_id"],{"steps":[],"receipt":None})["steps"].append(row)
    for row in receipts:
        by_case.setdefault(row["case_id"],{"steps":[],"receipt":None})["receipt"]=row
    return {
        "album":album,
        "limit":limit,
        "cases":[
            {**row,**by_case.get(row["id"],{"steps":[],"receipt":None})}
            for row in cases
        ],
    }
