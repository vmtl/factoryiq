"""Small transparent forecasting methods; each forecast consumes only prior weeks."""
from math import ceil, isfinite
from statistics import mean

METHODS=("fixed_plan_reference","expanding_mean","moving_average_4","last_week","exponential_smoothing")

def predict(method, history, fixed_reference, alpha):
    if len(history)<4 or not all(isfinite(x) and x>=0 for x in history):
        raise ValueError("Expected at least four completed, nonnegative weekly observations")
    if method=="fixed_plan_reference":
        value=fixed_reference
    elif method=="expanding_mean":
        value=mean(history)
    elif method=="moving_average_4":
        value=mean(history[-4:])
    elif method=="last_week":
        value=history[-1]
    elif method=="exponential_smoothing":
        value=history[0]
        for x in history[1:]:
            value=alpha*x+(1-alpha)*value
    else:
        raise ValueError(f"Unknown method {method}")
    if not isfinite(value) or value<0:
        raise ValueError("Invalid forecast")
    return float(value)

def metrics(rows):
    if not rows:
        raise ValueError("Empty evaluation")
    actual=sum(r["actual_units"] for r in rows)
    signed=sum(r["forecast_units"]-r["actual_units"] for r in rows)
    absolute=sum(abs(r["forecast_units"]-r["actual_units"]) for r in rows)
    return {"observations":len(rows),"actual_units":actual,
            "mae_units":absolute/len(rows),"wape_pct":100*absolute/actual if actual else None,
            "bias_pct":100*signed/actual if actual else None}

def select_method(rows, methods=METHODS):
    # Lower validation WAPE is better. Method order is the predeclared tie-break.
    validation=[r for r in rows if r["split"]=="validation"]
    scores={m:metrics([r for r in validation if r["method"]==m])["wape_pct"] for m in methods}
    if any(v is None for v in scores.values()):
        raise ValueError("Undefined validation WAPE")
    return min(methods,key=lambda m:(scores[m],methods.index(m))),scores

def residual_buffer(validation_rows, quantile):
    # Nearest-rank upper quantile of signed underforecast residuals, floored at zero.
    if not validation_rows or not 0<quantile<=1:
        raise ValueError("Invalid residual calibration")
    residuals=sorted(r["actual_units"]-r["forecast_units"] for r in validation_rows)
    return max(0,ceil(residuals[ceil(quantile*len(residuals))-1]))

def coverage_target(forecast, buffer, actual):
    # Unconstrained weekly finished-unit availability target, not production starts.
    target=ceil(forecast+buffer)
    return {"target_units":target,"shortfall_units":max(0,actual-target),
            "excess_units":max(0,target-actual),"covered":target>=actual}
