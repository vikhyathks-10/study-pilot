import streamlit as st
import json
import tempfile

from datetime import datetime, date

from extract import (
    extract_syllabus,
    extract_text_from_pdf
)

from planner import (
    allocate_hours,
    generate_study_plan,
    clean_json_response
)

from pdf_export import (
    generate_pdf,
    load_timetable
)

from remainder import send_daily_nudge

st.set_page_config(
    page_title="Study Pilot",
    page_icon="🎓",
    layout="wide"
)

st.markdown("""
<style>

.red-card{
    background:#f8d7da;
    padding:15px;
    border-radius:12px;
    margin-bottom:12px;
    border-left:8px solid #dc3545;
}

.yellow-card{
    background:#fff3cd;
    padding:15px;
    border-radius:12px;
    margin-bottom:12px;
    border-left:8px solid #ffc107;
}

.green-card{
    background:#d4edda;
    padding:15px;
    border-radius:12px;
    margin-bottom:12px;
    border-left:8px solid #28a745;
}

</style>
""", unsafe_allow_html=True)


def get_card_class(days_left):

    if days_left <= 7:
        return "red-card"

    elif days_left <= 15:
        return "yellow-card"

    return "green-card"


st.title("🎓 Study Pilot")

st.caption(
    "Stop guessing what to study, ask your agent instead"
)

st.header("Your Study Profile")

uploaded_file = st.file_uploader(
    "Upload your syllabus PDF file",
    type=["pdf"]
)

email = st.text_input(
    "Your email (for daily nudge)"
)

hours = st.slider(
    "Daily study hours",
    min_value=1,
    max_value=8,
    value=4
)
if st.button("🚀 Generate Plan"):

    if not uploaded_file:
        st.error(
            "Please upload a syllabus PDF file"
        )
        st.stop()

    with st.spinner(
        "Reading your syllabus..."
    ):

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        ) as tmp:

            tmp.write(
                uploaded_file.read()
            )

            tmp_path = tmp.name

        raw_text = extract_text_from_pdf(
            tmp_path
        )

        if not raw_text.strip():

            st.error(
                "Could not extract text from PDF."
            )

            st.stop()

        raw_syllabus = extract_syllabus(
            raw_text
        )

        cleaned = raw_syllabus.strip()

        try:

            syllabus = json.loads(
                cleaned
            )

        except Exception as e:

            st.error(
                f"JSON Error: {e}"
            )

            st.code(cleaned)

            st.stop()

    with st.spinner(
        "Building your study plan..."
    ):

        allocated_subjects = (
            allocate_hours(
                syllabus,
                daily_hours=hours
            )
        )

        raw_timetable = (
            generate_study_plan(
                allocated_subjects,
                daily_hours=hours
            )
        )

    try:

        cleaned_timetable = (
            clean_json_response(
                raw_timetable
            )
        )

        timetable_data = json.loads(
            cleaned_timetable
        )

    except Exception as e:

        st.error(
            f"Timetable JSON Error: {e}"
        )

        st.code(
            raw_timetable
        )

        st.stop()

    with open(
        "timetable.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            timetable_data,
            f,
            indent=2,
            ensure_ascii=False
        )

    rows, summary = load_timetable(
        "timetable.json"
    )

    generate_pdf(
        rows,
        summary,
        output_path="timetable.pdf"
    )

    st.success(
        "✅ Plan Completed"
    )
    st.header(
        "📋 Your Weekly Timetable"
    )

    for day in timetable_data["timetable"]:

        study_date = datetime.strptime(
            day["date"],
            "%Y-%m-%d"
        ).date()

        days_left = (
            study_date - date.today()
        ).days

        card_class = get_card_class(
            days_left
        )

        html = ""

        for slot in day["slots"]:

            # Safe extraction
            chapters = ", ".join(
                slot.get(
                    "chapters_to_cover",
                    ["No chapters provided"]
                )
            )

            notes = slot.get(
                "notes",
                "No notes"
            )

            subject = slot.get(
                "subject",
                "Unknown Subject"
            )

            duration = slot.get(
                "duration_minutes",
                0
            )

            html += f"""
            <p>
                <b>{subject}</b>
                ({duration} min)

                <br>

                📚 {chapters}

                <br>

                📝 {notes}
            </p>
            """

        st.markdown(
            f'''
            <div class="{card_class}">
                <h4>
                    Day {day['day']}
                    -
                    {day['date']}
                </h4>

                {html}
            </div>
            ''',
            unsafe_allow_html=True
        )

    with open(
        "timetable.pdf",
        "rb"
    ) as f:

        st.download_button(
            label="📄 Download Timetable PDF",
            data=f,
            file_name="my_study_plan.pdf",
            mime="application/pdf"
        )

    if email:

        try:

            send_daily_nudge(
                rows,
                email
            )

            st.success(
                "📧 Daily reminder sent successfully"
            )

        except Exception as e:

            st.warning(
                f"Reminder error: {e}"
            )
