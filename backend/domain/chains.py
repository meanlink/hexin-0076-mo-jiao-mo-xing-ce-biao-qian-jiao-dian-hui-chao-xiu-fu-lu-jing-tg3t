from functools import lru_cache

from domain.actions import MINUTES,STATES,permitted


def probability(state,action,counts):
    smoothed={end:counts.get((state,action,end),0)+1 for end in STATES}
    total=sum(smoothed.values())
    return {end:amount/total for end,amount in smoothed.items()}


def chain(counts):
    return {
        (state,action):probability(state,action,counts)
        for state in STATES for action in permitted(state)
    }


def choose(state,transitions,turns=2):
    @lru_cache(maxsize=None)
    def chance(condition,remaining):
        if condition=="dry":
            return 1.0
        if remaining==0:
            return 0.0
        return max(expected(condition,a,remaining) for a in permitted(condition))

    def expected(condition,action,remaining):
        return sum(p*chance(next_state,remaining-1) for next_state,p in transitions[(condition,action)].items())

    action=max(permitted(state),key=lambda candidate:(expected(state,candidate,turns),-MINUTES[candidate]))
    probabilities=transitions[(state,action)]
    return action,max(probabilities,key=probabilities.get),round(expected(state,action,turns),6)
