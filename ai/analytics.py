def calculate_percentage(score, total):
    """Calculate percentage safely."""
    if total <= 0:
        return 0

    return round((score / total) * 100)


def get_performance_level(percentage):
    """Return a simple performance category."""

    if percentage >= 80:
        return "Strong"

    if percentage >= 60:
        return "Good"

    if percentage >= 40:
        return "Needs Revision"

    return "Weak"


def get_revision_message(percentage):

    if percentage >= 80:
        return "Great performance. Continue regular revision."

    if percentage >= 60:
        return "Your performance is good. Practice a little more."

    if percentage >= 40:
        return "Spend more time revising this subject."

    return "This subject needs priority revision."


def analyze_subject(score, total):

    percentage = calculate_percentage(score, total)

    return {
        "score": score,
        "total": total,
        "percentage": percentage,
        "level": get_performance_level(percentage),
        "message": get_revision_message(percentage)
    }


def analyze_all_subjects(subject_results):

    results = []

    for subject in subject_results:

        analysis = analyze_subject(
            subject["score"],
            subject["total"]
        )

        results.append({
            "subject_id": subject["subject_id"],
            "subject_name": subject["subject_name"],
            **analysis
        })

    return results


def get_weak_subjects(results):

    return [
        result
        for result in results
        if result["percentage"] < 60
    ]


def get_strong_subjects(results):

    return [
        result
        for result in results
        if result["percentage"] >= 80
    ]


def get_recommendations(results):

    recommendations = []

    for result in results:

        percentage = result["percentage"]

        if percentage < 40:

            recommendations.append({
                "subject": result["subject_name"],
                "priority": "High",
                "message":
                    f"Focus strongly on {result['subject_name']}. "
                    "Review your notes and take another quiz."
            })

        elif percentage < 60:

            recommendations.append({
                "subject": result["subject_name"],
                "priority": "Medium",
                "message":
                    f"Revise {result['subject_name']} "
                    "and practice more questions."
            })

    return recommendations