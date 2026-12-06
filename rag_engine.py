import streamlit as st
import os
from agents import run_robotics_consultation
from rag_engine import extract_text_from_upload, chunk_text, retrieve_relevant_chunks

st.set_page_config(
    page_title="CSL RoboAgent Hub | DHA Quetta",
    page_icon="🤖",
    layout="wide"
)

if "class_curricula" not in st.session_state:
    st.session_state.class_curricula = {}

st.title("🤖 CSL RoboAgent Hub - DHA Quetta")
st.markdown("### Multi-Agent Educational & Robotics Assistant (Curriculum-Grounded RAG)")

# Sidebar: Configuration & Class-Wise Curriculum Upload
st.sidebar.header("⚙️ Configuration & Class Curriculum")

groq_api_key = None
if "GROQ_API_KEY" in st.secrets:
    groq_api_key = st.secrets["GROQ_API_KEY"]
else:
    groq_api_key = st.sidebar.text_input("Enter Groq API Key", type="password")

if groq_api_key:
    os.environ["GROQ_API_KEY"] = groq_api_key
else:
    st.warning("⚠️ Please provide your Groq API Key in Streamlit Secrets or sidebar.")

age_group = st.sidebar.selectbox(
    "Select Student Age Group / Class:",
    [
        "Age 3-5: Robotics Discovery (Tactile Learning & Logic)",
        "Age 6-8: Junior Robotics (Block Coding & Motorized Models)",
        "Age 9-10: Robotics Builder (Intermediate Block Coding & Multi-Sensors)",
        "Age 11-13: AI Innovator (Python, Basic ML & Autonomous Navigation)",
        "Age 14-16: Advanced Robotics & AI (C++, Computer Vision & Capstone Projects)"
    ]
)

st.sidebar.divider()
st.sidebar.subheader("📚 Class-Wise Curriculum Upload (RAG)")
st.sidebar.caption(f"Upload official syllabus (PDF/TXT/MD) specifically for **{age_group.split(':')[0]}**:")

uploaded_syllabus = st.sidebar.file_uploader(
    "Upload Class Curriculum File",
    type=["pdf", "txt", "md"],
    key=f"uploader_{age_group}"
)

if uploaded_syllabus is not None:
    try:
        raw_text = extract_text_from_upload(uploaded_syllabus)
        chunks = chunk_text(raw_text)
        if chunks:
            st.session_state.class_curricula[age_group] = {
                "filename": uploaded_syllabus.name,
                "chunks": chunks
            }
            st.sidebar.success(f"✅ Indexed **{uploaded_syllabus.name}** ({len(chunks)} curriculum sections)")
        else:
            st.sidebar.error("Could not extract readable text from this file.")
    except Exception as err:
        st.sidebar.error(f"Error reading file: {err}")

active_syllabus = st.session_state.class_curricula.get(age_group)
if active_syllabus:
    st.info(f"📖 **Active Class Syllabus (RAG Grounded):** `{active_syllabus['filename']}` ({len(active_syllabus['chunks'])} indexed sections for **{age_group}**)")
    if st.sidebar.button("🗑️ Clear Class Syllabus", key=f"clear_{age_group}"):
        del st.session_state.class_curricula[age_group]
        st.rerun()
else:
    st.caption("💡 Tip: Upload a class-specific PDF/TXT syllabus in the sidebar so AI agents build lessons strictly from your school's curriculum.")

user_query = st.text_area(
    "What lesson plan, coding lab, or project would you like to prepare today?",
    placeholder="e.g., Prepare a 45-minute lesson plan and hands-on lab based on Unit 2 of our class syllabus."
)

if st.button("🚀 Generate Curriculum-Aligned Lesson Plan", type="primary"):
    if not groq_api_key:
        st.error("Please configure your Groq API Key first!")
    elif not user_query.strip():
        st.error("Please enter a query or lesson topic!")
    else:
        with st.spinner("🤖 Retrieving class syllabus & generating lesson plan..."):
            try:
                relevant_chunks = None
                if active_syllabus:
                    relevant_chunks = retrieve_relevant_chunks(active_syllabus["chunks"], user_query, top_k=3)
                result = run_robotics_consultation(age_group, user_query, curriculum_chunks=relevant_chunks)
                st.success("🎉 Lesson Plan & Consultation Complete!")
                if relevant_chunks:
                    with st.expander("🔍 View Retrieved Curriculum Sections Used by AI Agent (RAG)"):
                        for i, ch in enumerate(relevant_chunks, 1):
                            st.markdown(f"**Section {i}:** {ch}")
                st.markdown("### 📋 Expert Lesson Plan & Technical Guide:")
                st.markdown(result)
            except Exception as e:
                st.error(f"An error occurred during execution: {e}")
