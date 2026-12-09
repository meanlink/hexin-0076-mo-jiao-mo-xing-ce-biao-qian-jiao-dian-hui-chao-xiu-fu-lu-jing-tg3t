def seed(conn):
    conn.execute(
        "INSERT INTO album_labels(ref,album,pocket,face) VALUES ('TAG-26','沪滨模型车图册',26,'杏色首轮标') ON CONFLICT DO NOTHING"
    )
    for before,act,values in (
        ("damp","air",(15,38,3)),("damp","wait",(34,4,6)),("loose","air",(12,15,3)),
        ("loose","set",(2,5,50)),("loose","wait",(10,17,5)),
    ):
        for end,n in zip(("damp","loose","dry"),values,strict=True):
            conn.execute(
                "INSERT INTO adhesive_trials(state_before,action,state_after,repetitions) "
                "VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",(before,act,end,n),
            )
