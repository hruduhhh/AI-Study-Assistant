from ai.quiz_generator import generate_quiz


text = """
Database normalization is the process of organizing data
in a database. It reduces data redundancy and improves
data integrity. The first normal form is called 1NF.
The second normal form is called 2NF. The third normal
form is called 3NF. Normalization helps databases store
data efficiently. It also prevents update anomalies,
insertion anomalies and deletion anomalies.
"""


quiz = generate_quiz(
    text,
    number_of_questions=5
)


print("\n================================")
print("       OFFLINE AI QUIZ")
print("================================\n")


for index, question in enumerate(
    quiz,
    start=1
):

    print(
        f"{index}. {question['question']}"
    )

    for option_index, option in enumerate(
        question["options"]
    ):

        letter = chr(
            65 + option_index
        )

        print(
            f"   {letter}. {option}"
        )

    print()

    print(
        "Answer:",
        question["answer"]
    )

    print("--------------------------------")