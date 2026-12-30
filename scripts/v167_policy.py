"""Research screens fixed before replay. No clinical approval or accuracy floor."""
# Minimum sensitivity, specificity, AUROC. Each label and each site must pass.
TASKS = {
    "kidney": ([1, 2, 22], (.90, .80, .85)),
    "diabetes": ([4, 5, 23], (.75, .65, .75)),
    "liver": ([10, 11, 24], (.75, .65, .75)),
    "heart": ([8, 9, 19], (.75, .70, .75)),
    "radiograph": ([3, 15, 16, 25], (.90, .65, .80)),
    "ecg": ([6, 26], (.85, .75, .80)),
    "sepsis": ([17, 20, 27], (.75, .90, .75)),
    "stroke": ([18, 21, 28], (.75, .75, .75)),
}
LIMIT = {i: limits for ids, limits in TASKS.values() for i in ids}


def assess(i, m):
    if i not in LIMIT or not m:
        return ["missing endpoint or evaluation"]
    if "per_label" in m:
        return [label + "/" + reason for label, values in m["per_label"].items()
                for reason in assess(i, values)] or ([] if m["per_label"] else ["no labels"])
    failures = [k for k, floor in zip(("sensitivity", "specificity", "auroc"), LIMIT[i])
                if m.get(k) is None or not floor <= m[k] <= 1]
    if not 0 <= m.get("prevalence", -1) < (m.get("auprc") or 0) <= 1:
        failures.append("no PR lift")
    return failures
