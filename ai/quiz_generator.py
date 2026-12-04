import re
import random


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
    "helps", "using", "used"
}


def tokenize(text):
    return re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9-]*\b",
        text.lower()
    )


def get_important_words(text):
    words = tokenize(text)

    important = []

    for word in words:

        if word in STOP_WORDS:
            continue

        if len(word) < 4:
            continue

        if word not in important:
            important.append(word)

    return important


def split_sentences(text):

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text.strip()
    )

    return [
        sentence.strip()
        for sentence in sentences
        if len(sentence.strip()) >= 25
    ]


def find_keyword(sentence):

    words = tokenize(sentence)

    for word in words:

        if word in STOP_WORDS:
            continue

        if len(word) < 4:
            continue

        return word

    return None


def create_question(sentence, keyword):

    pattern = re.compile(
        r"\b" + re.escape(keyword) + r"\b",
        re.IGNORECASE
    )

    if not pattern.search(sentence):
        return None

    question = pattern.sub(
        "__________",
        sentence,
        count=1
    )

    return question


def generate_options(correct_answer, all_words):

    candidates = []

    for word in all_words:

        if word.lower() == correct_answer.lower():
            continue

        if word.lower() in candidates:
            continue

        candidates.append(word.lower())

    random.shuffle(candidates)

    distractors = candidates[:3]

    while len(distractors) < 3:

        distractors.append(
            "None of these"
        )

    options = distractors + [
        correct_answer
    ]

    random.shuffle(options)

    return options


def generate_quiz(
    text,
    number_of_questions=5
):

    if not text:
        return []

    sentences = split_sentences(text)

    if not sentences:
        return []

    important_words = get_important_words(text)

    if not important_words:
        return []

    questions = []

    used_keywords = set()

    sentence_pool = sentences.copy()

    random.shuffle(sentence_pool)

    for sentence in sentence_pool:

        if len(questions) >= number_of_questions:
            break

        keyword = find_keyword(sentence)

        if not keyword:
            continue

        if keyword in used_keywords:
            continue

        question_text = create_question(
            sentence,
            keyword
        )

        if not question_text:
            continue

        options = generate_options(
            keyword,
            important_words
        )

        question = {
            "question": question_text,
            "options": options,
            "answer": keyword
        }

        questions.append(question)

        used_keywords.add(keyword)

    return questions


def calculate_score(
    questions,
    answers
):

    score = 0

    total = len(questions)

    for index, question in enumerate(questions):

        user_answer = answers.get(
            str(index)
        )

        if not user_answer:
            continue

        if (
            user_answer.lower()
            ==
            question["answer"].lower()
        ):
            score += 1

    return score, total