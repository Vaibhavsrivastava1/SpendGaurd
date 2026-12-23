
from pathlib import Path
from loader import load_document

documents_dir = Path(__file__).parent / "documents"

pdf_files = list(documents_dir.glob("*.pdf"))
txt_files = list(documents_dir.glob("*.txt"))

files = pdf_files + txt_files

if not files:
    print("No PDF or TXT policy documents found.")
else:
    for file_path in files:
        documents = load_document(str(file_path))

        print(f"\nDocument: {file_path.name}")
        print("Pages/sections loaded:", len(documents))

        for document in documents:
            print("Page:", document["metadata"]["page"])
            print("Characters:", len(document["text"]))
