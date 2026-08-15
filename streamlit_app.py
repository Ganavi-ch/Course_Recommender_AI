"""Simple web interface for the Course Recommendation Agent.

Run with: streamlit run streamlit_app.py
"""

import json
from pathlib import Path

import streamlit as st

from app import ROOT, recommend


@st.cache_data
def load_data():
    catalogue = json.loads((ROOT / "data" / "catalogue.json").read_text(encoding="utf-8"))
    profiles = json.loads((ROOT / "data" / "profiles.json").read_text(encoding="utf-8"))
    return catalogue, profiles


catalogue, sample_profiles = load_data()

st.set_page_config(page_title="Course path advisor", page_icon=":material/auto_stories:", layout="wide")

# The user explicitly requested depth and 3D effects. The project theme supplies
# the palette; this small CSS layer adds elevated surfaces and subtle motion.
st.html("""
<style>
    .stApp { background: radial-gradient(circle at 50% -10%, #485B7F 0%, #1B2941 40%, #111B2D 100%); }
    .st-key-hero, .stForm, [data-testid="stExpander"] {
        border: 1px solid rgba(137,165,211,.20) !important;
        box-shadow: 0 18px 42px rgba(3,7,18,.36), inset 0 1px 0 rgba(255,255,255,.07);
    }
    .st-key-hero {
        padding: 2rem 2.25rem; border-radius: 24px;
        background: linear-gradient(135deg, rgba(43,56,82,.84), rgba(27,38,62,.88));
        transform: perspective(900px) rotateX(1deg);
    }
    [data-testid="stExpander"] { border-radius: 18px; background: rgba(40,55,84,.72); }
    [data-testid="stExpander"]:hover { transform: translateY(-3px); transition: transform .2s ease; }
    .stButton > button, .stDownloadButton > button { box-shadow: 0 8px 18px rgba(71,217,212,.20); }
</style>
""")

with st.container(key="hero", border=False):
    st.markdown(":blue-badge[AI learning concierge]")
    st.title("Course path advisor", text_alignment="left")
    st.write("A polished, prerequisite-aware roadmap that turns your current skills into a confident next move.")

st.space("medium")

profile_options = {f"{item['name']} — sample profile": item for item in sample_profiles}
selection = st.selectbox("Start with a sample profile", ["Create my own profile", *profile_options])

if selection == "Create my own profile":
    chosen = {"name": "Student", "background": "", "goal": "", "known_skills": []}
else:
    chosen = profile_options[selection]

with st.form("student_profile"):
    name = st.text_input("Name", value=chosen["name"])
    background = st.text_area("Background", value=chosen["background"], placeholder="Example: Commerce graduate changing careers")
    goal = st.text_input("Learning goal", value=chosen["goal"], placeholder="Example: Become a junior data analyst")
    skills = st.multiselect(
        "Skills you already know",
        options=sorted({skill for course in catalogue for skill in course["skills_taught"]}),
        default=chosen["known_skills"],
        accept_new_options=True,
        placeholder="Choose from the catalogue or type a skill, e.g. HTML, CSS, React",
        help="You can add any skill. Skills used by the course catalogue help validate prerequisites.",
    )
    use_gemini = st.checkbox("Use Gemini for personalised explanations", value=True)
    submitted = st.form_submit_button("Create my learning path", type="primary", icon=":material/auto_awesome:")

if submitted:
    if not goal.strip():
        st.error("Please enter a learning goal.")
    else:
        profile = {"name": name.strip() or "Student", "background": background.strip(), "goal": goal.strip(), "known_skills": skills}
        with st.spinner("Creating your learning path..."):
            result = recommend(profile, catalogue, use_gemini=use_gemini)

        st.success(f"Your roadmap is ready — created using {result['explanation_source']}.", icon=":material/check_circle:")
        st.subheader("Your recommended sequence", divider=True)
        for item in result["learning_path"]:
            with st.expander(f"{item['order']}. {item['course']} · {item['duration_weeks']} weeks", expanded=True, icon=":material/route:"):
                st.badge(item["level"], color="blue")
                st.write(item["reason"])

        st.download_button(
            "Download your roadmap",
            data=json.dumps(result, indent=2),
            file_name="learning_path.json",
            mime="application/json",
            icon=":material/download:",
        )

st.space("medium")
st.caption("Course eligibility and order are calculated in Python; Gemini only writes personalised explanations.")
