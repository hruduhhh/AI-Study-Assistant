
import re
import random
from collections import Counter

STOP_WORDS = {
    "the", "is", "are", "was", "were", "a", "an",
    "and", "or", "but", "of", "to", "in", "on",
    "for", "with", "as", "by", "from", "at",
    "this", "that", "these", "those", "it", "its",
    "be", "been", "being", "has", "have", "had",
    "can", "could", "will", "would", "should",
    "may", "might", "do", "does", "did", "not",
    "than", "then", "also", "such", "their",
    "there", "they", "them", "he", "she", "we",
    "you", "your", "our", "his", "her", "which",
    "who", "what", "when", "where", "how", "why",
    "about", "into", "through", "during", "between",
    "after", "before", "more", "most", "some", "any",
    "each", "other", "process", "called", "helps",
    "using", "used", "use", "its", "many", "very",
    "system", "example", "such", "because"
}


def tokenize(text):
    return re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9-]*\b",
        text.lower()
    )


def split_sentences(text):
    sentences = re.split(
        r"(?<=[.!?])\s+",
        text.strip()
    )

    return [
        sentence.strip()
        for sentence in sentences
        if len(sentence.strip()) >= 20
    ]


def get_important_words(text):
    words = tokenize(text)

    filtered = [
        word for word in words
        if word not in STOP_WORDS and len(word) >= 4
    ]

    frequency = Counter(filtered)

    return [
        word for word, count in frequency.most_common()
    ]


def find_keyword(sentence, used_words):
    words = tokenize(sentence)

    candidates = [
        word for word in words
        if word not in STOP_WORDS
        and len(word) >= 4
        and word not in used_words
    ]

    if not candidates:
        return None

    return candidates[0]


def create_question(sentence, keyword):
    pattern = re.compile(
        r"\b" + re.escape(keyword) + r"\b",
        re.IGNORECASE
    )

    question = pattern.sub("__________", sentence, count=1)

    return question


def generate_flashcards(text, number_of_cards=10):

    if not text or not text.strip():
        return []

    try:
        number_of_cards = int(number_of_cards)
    except (ValueError, TypeError):
        number_of_cards = 10

    number_of_cards = max(1, min(number_of_cards, 15))

    sentences = split_sentences(text)

    if not sentences:
        return []

    random.shuffle(sentences)

    cards = []
    used_words = set()

    for sentence in sentences:

        if len(cards) >= number_of_cards:
            break

        keyword = find_keyword(sentence, used_words)

        if not keyword:
            continue

        question = create_question(sentence, keyword)

        card = {
            "question": question,
            "answer": keyword.capitalize()
        }

        cards.append(card)
        used_words.add(keyword)

    return cards
