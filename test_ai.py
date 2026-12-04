from ai.summarizer import summarize, extract_keywords


text = """
Database normalization is the process of organizing data
in a database. It reduces data redundancy and improves
data integrity. The first normal form is called 1NF.
The second normal form is called 2NF. The third normal
form is called 3NF. Normalization helps databases store
data efficiently. It also prevents update anomalies,
insertion anomalies and deletion anomalies.
"""


print("\n========== SUMMARY ==========\n")

print(
    summarize(
        text,
        sentence_count=3
    )
)


print("\n========== KEYWORDS ==========\n")

print(
    extract_keywords(
        text,
        limit=8
    )
)