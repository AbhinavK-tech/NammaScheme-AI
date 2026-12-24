def check_eligibility(user, scheme):
    missing = []

    if user.get("age") is None:
        missing.append("age")

    if user.get("annual_income") is None:
        missing.append("annual_income")

    if missing:
        return {
            "status": "insufficient_information",
            "missing": missing
        }

    # Evaluate actual scheme-specific rules here.
    return {
        "status": "needs_rule_evaluation",
        "missing": []
    }
