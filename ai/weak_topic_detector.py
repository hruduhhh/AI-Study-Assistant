import re
from collections import Counter


# =========================================================
# STOP WORDS
# =========================================================

STOP_WORDS = {
    "the", "is", "are", "was", "were",
    "a", "an", "and", "or", "but",
    "of", "to", "in", "on", "for",
    "with", "as", "by", "from",
    "at", "this", "that", "these",
    "those", "it", "its", "be",
    "been", "being", "has", "have",
    "had", "can", "could", "will",
    "would", "should", "may",
    "might", "do", "does", "did",
    "not", "no", "than", "then",
    "also", "such", "their",
    "there", "they", "them",
    "he", "she", "we", "you",
    "your", "our", "his", "her",
    "which", "who", "what",
    "when", "where", "how",
    "why", "about", "into",
    "through", "during",
    "between", "after",
    "before", "more",
    "most", "some", "any",
    "each", "other",
    "process", "called",
    "using", "used",
    "uses", "helps",
    "very", "many",
    "much", "such"
}


# =========================================================
# TOKENIZE TEXT
# =========================================================

def tokenize(text):

    return re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9-]*\b",
        text.lower()
    )


# =========================================================
# EXTRACT IMPORTANT WORDS
# =========================================================

def extract_topics(text, limit=10):

    if not text:

        return []


    words = tokenize(text)


    useful_words = []


    for word in words:

        if word in STOP_WORDS:
            continue


        if len(word) < 4:
            continue


        useful_words.append(word)


    if not useful_words:

        return []


    frequency = Counter(
        useful_words
    )


    topics = []


    for word, count in frequency.most_common():

        topics.append({

            "topic": word,

            "frequency": count
        })


        if len(topics) >= limit:

            break


    return topics


# =========================================================
# FIND TOPICS IN A SENTENCE
# =========================================================

def find_topics_in_sentence(
    sentence,
    topics
):

    words = set(
        tokenize(sentence)
    )


    found = []


    for topic in topics:

        topic_name = topic["topic"]


        if topic_name in words:

            found.append(
                topic_name
            )


    return found


# =========================================================
# CREATE TOPIC MAP
# =========================================================

def create_topic_map(
    text,
    limit=10
):

    if not text:

        return {}


    topics = extract_topics(
        text,
        limit
    )


    if not topics:

        return {}


    topic_map = {}


    sentences = re.split(
        r"(?<=[.!?])\s+",
        text.strip()
    )


    for sentence in sentences:

        sentence = sentence.strip()


        if not sentence:

            continue


        found_topics = (
            find_topics_in_sentence(
                sentence,
                topics
            )
        )


        for topic in found_topics:

            if topic not in topic_map:

                topic_map[topic] = []


            topic_map[topic].append(
                sentence
            )


    return topic_map


# =========================================================
# ANALYZE QUIZ QUESTIONS
# =========================================================

def analyze_quiz_topics(
    questions,
    answers
):

    topic_results = {}


    if not questions:

        return topic_results


    for index, question in enumerate(
        questions
    ):

        correct_answer = (
            question.get(
                "answer",
                ""
            )
        )


        user_answer = answers.get(
            str(index),
            ""
        )


        if not correct_answer:

            continue


        topic = correct_answer.lower()


        if topic not in topic_results:

            topic_results[topic] = {

                "topic": topic,

                "correct": 0,

                "wrong": 0,

                "total": 0
            }


        topic_results[topic][
            "total"
        ] += 1


        if (
            user_answer
            and
            user_answer.lower()
            ==
            correct_answer.lower()
        ):

            topic_results[topic][
                "correct"
            ] += 1

        else:

            topic_results[topic][
                "wrong"
            ] += 1


    # =====================================================
    # CALCULATE PERCENTAGE
    # =====================================================

    results = []


    for topic_data in topic_results.values():

        total = topic_data["total"]

        correct = topic_data["correct"]


        if total > 0:

            percentage = round(
                (correct / total) * 100
            )

        else:

            percentage = 0


        if percentage < 40:

            level = "Weak"

            priority = "High"

            message = (
                "Needs immediate revision."
            )


        elif percentage < 60:

            level = "Needs Revision"

            priority = "Medium"

            message = (
                "Practice this topic again."
            )


        elif percentage < 80:

            level = "Good"

            priority = "Low"

            message = (
                "A little more practice "
                "can improve this topic."
            )


        else:

            level = "Strong"

            priority = "Low"

            message = (
                "Good understanding. "
                "Continue regular revision."
            )


        results.append({

            "topic":
                topic_data["topic"],

            "correct":
                correct,

            "wrong":
                topic_data["wrong"],

            "total":
                total,

            "percentage":
                percentage,

            "level":
                level,

            "priority":
                priority,

            "message":
                message
        })


    # Weak topics first

    results.sort(
        key=lambda item:
            item["percentage"]
    )


    return results


# =========================================================
# GET WEAK TOPICS
# =========================================================

def get_weak_topics(
    results,
    threshold=60
):

    return [

        result

        for result in results

        if result["percentage"]
        < threshold

    ]


# =========================================================
# GET STRONG TOPICS
# =========================================================

def get_strong_topics(
    results,
    threshold=80
):

    return [

        result

        for result in results

        if result["percentage"]
        >= threshold

    ]


# =========================================================
# GENERATE REVISION RECOMMENDATIONS
# =========================================================

def get_topic_recommendations(
    results
):

    recommendations = []


    for result in results:

        percentage = result[
            "percentage"
        ]


        if percentage < 40:

            recommendations.append({

                "topic":
                    result["topic"],

                "priority":
                    "High",

                "message":
                    (
                        f"Revise '{result['topic']}' "
                        f"carefully and take another "
                        f"quiz."
                    )
            })


        elif percentage < 60:

            recommendations.append({

                "topic":
                    result["topic"],

                "priority":
                    "Medium",

                "message":
                    (
                        f"Practice '{result['topic']}' "
                        f"with your study notes."
                    )
            })


    return recommendations


# =========================================================
# COMPLETE TOPIC ANALYSIS
# =========================================================

def detect_weak_topics(
    text,
    questions,
    answers,
    limit=10
):

    topics = extract_topics(
        text,
        limit
    )


    quiz_analysis = analyze_quiz_topics(
        questions,
        answers
    )


    weak_topics = get_weak_topics(
        quiz_analysis
    )


    strong_topics = get_strong_topics(
        quiz_analysis
    )


    recommendations = (
        get_topic_recommendations(
            quiz_analysis
        )
    )


    return {

        "topics": topics,

        "results": quiz_analysis,

        "weak_topics": weak_topics,

        "strong_topics": strong_topics,

        "recommendations":
            recommendations
    }