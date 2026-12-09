from functools import lru_cache

from domain.actions import MINUTES,STATES,permitted


def transitions(history):
    counts={}
    for item in history:
        key=(item["state_before"],item["action"],item["state_after"])
        counts[key]=item["repetitions"]
    return {
        (state,action):probability(state,action,counts)
        for state in STATES for action in permitted(state)
    }


def probability(state,action,counts):
    smoothed={end:counts.get((state,action,end),0)+1 for end in STATES}
    total=sum(smoothed.values())
    return {end:amount/total for end,amount in smoothed.items()}


def choose(state,rows,turns=2):
    chain=transitions(rows)

    @lru_cache(maxsize=None)
    def chance(condition,remaining):
        if condition=="dry":
            return 1.0
        if remaining==0:
            return 0.0
        return max(expected(condition,a,remaining) for a in permitted(condition))

    def expected(condition,action,remaining):
        return sum(p*chance(next_state,remaining-1) for next_state,p in chain[(condition,action)].items())

    action=max(permitted(state),key=lambda candidate:(expected(state,candidate,turns),-MINUTES[candidate]))
    probabilities=chain[(state,action)]
    return action,max(probabilities,key=probabilities.get),round(expected(state,action,turns),6)
