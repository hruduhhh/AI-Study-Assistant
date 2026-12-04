import re
from collections import Counter


# ============================================================
# STOP WORDS
# ============================================================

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
    "through", "during", "between",
    "after", "before", "more",
    "most", "some", "any",
    "each", "other", "very",
    "many", "much", "only",
    "same", "different",
    "used", "using", "use",
    "called", "known", "often"
}


# ============================================================
# CLEAN TEXT
# ============================================================

def clean_text(text):

    if not text:
        return ""

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove excessive spaces
    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    # Remove excessive blank lines
    text = re.sub(
        r"\n+",
        "\n",
        text
    )

    return text.strip()


# ============================================================
# SPLIT SENTENCES
# ============================================================

def split_sentences(text):

    text = clean_text(text)

    if not text:
        return []

    # Handle normal punctuation
    sentences = re.split(
        r"(?<=[.!?])\s+",
        text
    )

    result = []

    for sentence in sentences:

        sentence = sentence.strip()

        if len(sentence) >= 20:
            result.append(sentence)

    # If punctuation wasn't used properly,
    # split lines instead.
    if len(result) <= 1:

        lines = text.split("\n")

        result = []

        for line in lines:

            line = line.strip()

            if len(line) >= 20:
                result.append(line)

    return result


# ============================================================
# TOKENIZE
# ============================================================

def tokenize(text):

    return re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9-]*\b",
        text.lower()
    )


# ============================================================
# GET WORD FREQUENCY
# ============================================================

def get_word_frequency(text):

    words = tokenize(text)

    filtered_words = []

    for word in words:

        if word in STOP_WORDS:
            continue

        if len(word) < 3:
            continue

        filtered_words.append(word)

    return Counter(filtered_words)


# ============================================================
# SCORE SENTENCE
# ============================================================

def score_sentence(sentence, word_frequency):

    words = tokenize(sentence)

    if not words:
        return 0

    score = 0

    for word in words:

        if word in STOP_WORDS:
            continue

        if len(word) < 3:
            continue

        score += word_frequency.get(
            word,
            0
        )

    return score


# ============================================================
# SUMMARIZE
# ============================================================

def summarize(text, sentence_count=5):

    text = clean_text(text)

    if not text:
        return ""

    sentences = split_sentences(text)

    if not sentences:
        return text

    # If there are very few sentences,
    # return the original content.
    if len(sentences) <= sentence_count:

        return " ".join(sentences)

    word_frequency = get_word_frequency(text)

    scored_sentences = []

    for index, sentence in enumerate(sentences):

        score = score_sentence(
            sentence,
            word_frequency
        )

        scored_sentences.append(
            (
                score,
                index,
                sentence
            )
        )

    # Highest scoring sentences
    scored_sentences.sort(
        key=lambda item: item[0],
        reverse=True
    )

    selected = scored_sentences[
        :sentence_count
    ]

    # Restore original order
    selected.sort(
        key=lambda item: item[1]
    )

    summary = " ".join(
        item[2]
        for item in selected
    )

    return summary


# ============================================================
# KEYWORD EXTRACTION
# ============================================================

def extract_keywords(text, limit=10):

    text = clean_text(text)

    if not text:
        return []

    words = tokenize(text)

    frequency = Counter()

    for word in words:

        if word in STOP_WORDS:
            continue

        if len(word) < 4:
            continue

        frequency[word] += 1

    keywords = [
        word
        for word, count
        in frequency.most_common(limit)
    ]

    return keywords