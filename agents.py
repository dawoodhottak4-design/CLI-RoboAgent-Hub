import os
from langchain_openai import ChatOpenAI
from langchain_community.tools import DuckDuckGoSearchRun


def get_groq_llm():
    api_key = os.getenv("GROQ_API_KEY")
    return ChatOpenAI(
        openai_api_base="https://api.groq.com/openai/v1",
        openai_api_key=api_key,
        model_name="openai/gpt-oss-120b",
        temperature=0.7
    )


def run_robotics_consultation(age_group, user_query, curriculum_chunks=None):
    llm = get_groq_llm()

    # 1. Ground response strictly in uploaded school curriculum (RAG) if available
    rag_context = ""
    if curriculum_chunks:
        joined_chunks = "\n\n---\n".join(curriculum_chunks)
        rag_context = (
            f"\n\n### Official Uploaded School Curriculum for {age_group} (PRIMARY SOURCE):\n"
            f"{joined_chunks}\n"
            "IMPORTANT: Align the lesson plan, terminology, tools, and activities strictly with the uploaded school curriculum above."
        )

    # 2. Supplementary web search only if needed
    search_context = ""
    try:
        search = DuckDuckGoSearchRun()
        search_results = search.run(f"CLI robotics school {age_group} {user_query}")
        if search_results:
            search_context = f"\n\n### Additional Reference Context:\n{search_results}"
    except Exception:
        search_context = ""

    prompt = f"""
    You are an expert multi-agent AI educational and robotics assistant for CSL Meta Robotics School DHA Quetta.
    
    Current Target Student Age Group / Class: {age_group}
    Teacher / User Query: {user_query}
    {rag_context}
    {search_context}

    Please provide a detailed, classroom-ready, step-by-step response:
    
    1. 🧠 **Curriculum & Pedagogical Method**: Age-appropriate learning objectives, syllabus alignment, lesson duration breakdown, and teaching strategy.
    2. 💻 **Coding / Technical Content**: Visual block coding steps (for ages 3-10) or clean, commented Python / C++ code snippets (for ages 11-16).
    3. ⚙️ **Hardware, Mechanics & Sensors**: Practical building instructions, required sensors/kits, and hands-on lab assessment rubric.
    """

    response = llm.invoke(prompt)
    return response.content
