STATES=("damp","loose","dry")
MINUTES={"air":18,"wait":30,"set":8}
ALLOWED={"damp":("air","wait"),"loose":("air","set","wait"),"dry":()}


def permitted(state):
    return ALLOWED[state]
