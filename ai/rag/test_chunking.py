
from chunking import split_document

policy_text = """
Employees can claim meal expenses up to INR 1500 per day.
All meal claims must include valid receipts.
Exceptions require approval from the finance controller.
"""

chunks = split_document(
    text=policy_text,
    document_name="travel_expense_policy.pdf",
    page=4,
    section="Meal Expenses",
    chunk_size=150,
    chunk_overlap=30
)

for chunk in chunks:
    print("\nChunk ID:", chunk["chunk_id"])
    print("Text:", chunk["text"])
    print("Metadata:", chunk["metadata"])

