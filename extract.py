import pdfplumber
import json
import re


def extract_text_from_pdf(pdf_path):
    text = ""

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

    return text


def extract_syllabus(text):
    """
    Extract syllabus units directly from text.
    Returns JSON string.
    """

    units = []

    pattern = r"Unit\s+\d+\s*:\s*(.*?)\n(.*?)(?=\nUnit\s+\d+\s*:|\Z)"

    matches = re.findall(
        pattern,
        text,
        re.DOTALL | re.IGNORECASE
    )

    for unit_name, chapter_text in matches:

        chapters = [
            chapter.strip()
            for chapter in chapter_text.split(",")
            if chapter.strip()
        ]

        units.append(
            {
                "subject": "Computer Science",
                "unit": unit_name.strip(),
                "chapters": chapters,
                "exam_date": None,
                "weightage": None
            }
        )

    return json.dumps(
        units,
        indent=2,
        ensure_ascii=False
    )


def clean_json_response(raw):

    start = raw.find("[")
    end = raw.rfind("]")

    if start == -1 or end == -1:
        raise ValueError(
            "No JSON array found in response."
        )

    return raw[start:end + 1]


def main():

    pdf_file = "COMPUTER SCIENCE SYLLABUS.pdf"

    try:

        print("Reading PDF...")

        text = extract_text_from_pdf(pdf_file)

        print("PDF text extracted successfully.")

        raw_output = extract_syllabus(text)

        data = json.loads(raw_output)

        output_file = "syllabus.json"

        with open(
            output_file,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                data,
                f,
                indent=4,
                ensure_ascii=False
            )

        print("✅ JSON file created successfully!")
        print(f"📄 File saved as: {output_file}")

    except FileNotFoundError:

        print(
            f"❌ PDF file '{pdf_file}' not found."
        )

    except Exception as e:

        print(f"❌ Error: {e}")


# if __name__ == "__main__":
#     main()