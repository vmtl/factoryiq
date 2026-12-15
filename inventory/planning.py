"""Transparent weekly planning heuristic; no future actuals enter the allocation."""
from fractions import Fraction
from math import ceil

def released(starts,yield_fraction):
    return starts*yield_fraction.numerator//yield_fraction.denominator

def plan_week(policy, stock, backlog, forecast, buffers, yields, routes, budgets, start_cap, stock_cap, fixed):
    skus=sorted(stock)
    if set(skus)!=set(backlog) or set(skus)!=set(forecast) or set(skus)!=set(buffers):
        raise ValueError("SKU mismatch")
    if sum(stock.values())>stock_cap:
        raise ValueError("Opening stock exceeds capacity")
    target={s:backlog[s]+ceil(forecast[s]+buffers[s]) for s in skus}
    if policy.startswith("fixed_"):
        requested=dict(fixed[policy])
    else:
        requested={s:ceil(Fraction(max(0,target[s]-stock[s]),1)/yields[s]) for s in skus}
    allocated={s:0 for s in skus}
    minutes={k:0 for k in budgets}
    def priority(s):
        available=stock[s]+released(allocated[s],yields[s])
        overdue=max(0,backlog[s]-available)
        forecast_gap=max(0,backlog[s]+ceil(forecast[s])-available)
        buffer_gap=max(0,target[s]-available)
        tier=3 if overdue else 2 if forecast_gap else 1 if buffer_gap else 0
        return (tier,overdue,forecast_gap,buffer_gap,requested[s]-allocated[s])
    while sum(allocated.values())<start_cap and sum(stock.values())+sum(allocated.values())<stock_cap:
        feasible=[s for s in skus if allocated[s]<requested[s] and all(minutes[k]+v<=budgets[k] for k,v in routes[s].items())]
        if not feasible:
            break
        # Stable lexical SKU tie-break: feasible is lexically ordered.
        s=max(feasible,key=priority)
        allocated[s]+=1
        for k,v in routes[s].items():
            minutes[k]+=v
    return requested,allocated,minutes

def settle(stock,backlog,actual,starts,yield_fraction):
    good=released(starts,yield_fraction)
    available=stock+good
    prior=min(backlog,available)
    current=min(actual,available-prior)
    shipped=prior+current
    return {"released_units":good,"unreleased_proxy_units":starts-good,
            "pre_dispatch_fg":available,"prior_backlog_shipped":prior,"current_demand_shipped":current,
            "shipped_units":shipped,"ending_fg":available-shipped,"ending_backlog":backlog+actual-shipped}
