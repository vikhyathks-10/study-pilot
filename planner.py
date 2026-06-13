import json
import os
from datetime import date, datetime
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


def load_syllabus(path="syllabus.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def calculate_priority(subject, today=None):
    if today is None:
        today = date.today()

    exam_date_str = subject.get("exam_date")
    weightage_str = subject.get("weightage", "0%")

    try:
        weightage = float(
            str(weightage_str).replace("%", "").strip()
        )
    except Exception:
        weightage = 1

    if exam_date_str:
        try:
            exam_date = datetime.strptime(
                exam_date_str,
                "%Y-%m-%d"
            ).date()

            days_remaining = max(
                (exam_date - today).days,
                1
            )
        except Exception:
            days_remaining = 30
    else:
        days_remaining = 30

    priority = (weightage / days_remaining) * 100

    return priority


def allocate_hours(subjects, daily_hours=4):
    scored = []

    for subject in subjects:

        score = calculate_priority(subject)

        scored.append(
            {
                "subject": subject.get("subject", "Unknown"),
                "chapters": subject.get("chapters", []),
                "exam_date": subject.get(
                    "exam_date",
                    "Not specified"
                ),
                "priority_score": score
            }
        )

    scored.sort(
        key=lambda x: x["priority_score"],
        reverse=True
    )

    total_score = sum(
        item["priority_score"]
        for item in scored
    )

    total_daily_minutes = daily_hours * 60

    for subject in scored:

        if total_score > 0:
            proportion = (
                subject["priority_score"]
                / total_score
            )
        else:
            proportion = 0

        allocated = round(
            proportion * total_daily_minutes
        )

        subject["allocated_minutes"] = max(
            allocated,
            20
        )

    return scored


def generate_study_plan(
    allocated_subjects,
    daily_hours=4,
    days_ahead=7
):

    today = date.today()

    subjects_summary = ""

    for subject in allocated_subjects:

        subjects_summary += f"""
Subject: {subject['subject']}
Chapters: {', '.join(subject['chapters'])}
Exam Date: {subject['exam_date']}
Priority Score: {subject['priority_score']}
Daily Study Time: {subject['allocated_minutes']} minutes
"""

    prompt = f"""
You are a study planner AI.

Today is {today}.
The student can study {daily_hours} hours per day.

Create a {days_ahead}-day study plan.

Subjects:

{subjects_summary}

Rules:
1. Higher priority subjects should receive more time.
2. Cover chapters logically.
3. Include revision.
4. Include short breaks.
5. Return ONLY JSON.

Format:

{{
  "timetable": [
    {{
      "day": 1,
      "date": "YYYY-MM-DD",
      "slots": [
        {{
          "subject": "string",
          "duration_minutes": 60,
          "chapters_to_cover": ["string"],
          "notes": "string"
        }}
      ],
      "total_study_minutes": 240
    }}
  ],
  "weekly_summary": "string"
}}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=4000
    )

    return response.choices[0].message.content


def clean_json_response(raw):

    start = raw.find("{")
    end = raw.rfind("}")

    if start == -1 or end == -1:
        raise ValueError(
            "No JSON found in response."
        )

    return raw[start:end + 1]


def display_timetable(timetable_data):

    print("\n" + "=" * 60)
    print("📚 STUDY TIMETABLE")
    print("=" * 60)

    for day in timetable_data["timetable"]:

        print(
            f"\n📅 Day {day['day']} - {day['date']}"
        )

        for slot in day["slots"]:

            chapters = ", ".join(
                slot["chapters_to_cover"]
            )

            print(
                f"⏱ {slot['duration_minutes']} min | "
                f"{slot['subject']}"
            )

            print(f"   Chapters: {chapters}")

            if slot.get("notes"):
                print(
                    f"   Note: {slot['notes']}"
                )

        print(
            f"Total: "
            f"{day['total_study_minutes']} minutes"
        )

    print("\nWeekly Summary:")
    print(
        timetable_data.get(
            "weekly_summary",
            ""
        )
    )


def main():

    subjects = load_syllabus()

    allocated = allocate_hours(
        subjects,
        daily_hours=4
    )

    raw_response = generate_study_plan(
        allocated
    )

    cleaned = clean_json_response(
        raw_response
    )

    timetable_data = json.loads(
        cleaned
    )

    with open(
        "timetable.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            timetable_data,
            f,
            indent=4,
            ensure_ascii=False
        )

    display_timetable(
        timetable_data
    )


#if __name__ == "__main__":
   # main()

