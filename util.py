import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from typing import TypedDict, Optional, List
from langchain_ollama import ChatOllama
from langgraph.graph import START, END
from docx import Document
from docx.shared import Inches
import json
import os
import glob
import hashlib
from datetime import datetime

import matplotlib
matplotlib.use('Agg')

# Define State
class AgentState(TypedDict):
    file_path: str
    save_path: str
    code: Optional[str]
    output: Optional[str]
    decision: Optional[str]
    history: List[str]
    retry_count: int
    approved: Optional[str]
    report: Optional[str]
    error: bool

llm = ChatOllama(model="llama3.1:8b", temperature=0)

def planner_node(state: AgentState):

    print("Planner")
    history = "\n".join(state.get("history", []))
    prompt = f"""
    You are a senior data scientist.

    Past steps:
    {history}

    Decide next step:

    Options:
    - clean
    - eda
    - visualize
    - summarize
    - finish

    IMPORTANT:
    - Return ONLY valid JSON
    - Do NOT add explanation
    - Do NOT add text before/after JSON

    Format:
    {{"action": "...", "reason": "..."}}
    """
    response = llm.invoke(prompt).content
    response = response.replace("```json", "").replace("```", "").strip()
    try:
        decision_json = json.loads(response)
    except:
        decision_json = {"action": "clean", "reason": "fallback"}
    return {"decision": decision_json["action"]}

def code_generator(state: AgentState):
    print("Generating Code")
    decision = state["decision"]
    df = pd.read_csv(state["file_path"])
    columns = list(df.columns)
    history = "\n".join(state.get("history", []))
    prompt = f"""
    You are a Python data analyst.

    IMPORTANT:
    - The dataset is ALREADY LOADED as a pandas DataFrame named `df` and save folder as `save_dir`
    - DO NOT load any CSV file
    - DO NOT use pd.read_csv
    - Only following colummns these columns: {columns}
    - Do NOT invent columns

    Task: {decision}
    History: {history}
    Write Python code using pandas/matplotlib/seaborn.

    Rules:
    - Use ONLY the given df
    - Every plot MUST be saved with a UNIQUE filename
    - ALWAYS append a timestamp to filenames
    - In making plot make beautiful plots using seaborn, and make only sensible and simple visualiaztion, make only univariate and bivariate viz
    - look at history and don't repeat the same visualizations
    - Save result in variable `result`
    - After processing, ALWAYS use `result` for further steps
    - Save plots as PNG if needed in `save_dir` variable, do not assign it to anything
    - Output ONLY code (no explanation)
    """

    code = llm.invoke(prompt).content
    code = code.replace("```python", "").replace("```", "").strip()
    return {"code": code}

def execute_code(state: AgentState):
    print("Executing Code")
    code = state["code"]
    df = pd.read_csv(state["file_path"])
    save_dir = state["save_path"]
    os.makedirs(save_dir, exist_ok=True)
    local_vars = {"df": df, "save_dir": save_dir}
    try:
        exec(code, {}, local_vars)
        output = str(local_vars.get("result", "No result"))
        error = False
    except Exception as e:
        output = f"Error: {str(e)}"
        error = True
    return {"output": output, "error": error}

def debug_node(state: AgentState):
    print("Code Debugging")
    retry_count = state.get("retry_count", 0)
    if "Error" not in state["output"]:
        return {"decision": "continue"}
    prompt = f"""
    Code:
    {state['code']}

    Error:
    {state['output']}

    Fix the code.
    Return ONLY corrected Python code.
    """
    fixed_code = llm.invoke(prompt).content.replace("```python", "").replace("```", "").strip()
    return {"code": fixed_code, "decision": "retry", "retry_count": retry_count + 1}

def memory_node(state: AgentState):
    history = state.get("history", [])
    step_summary = f"""
    Step: {state['decision']}
    Code: {state['code']}
    Output: {state['output']}
    """
    return {"history": history + [step_summary]}

def report_node(state: AgentState):
    print("Reporting")
    history = "\n".join(state["history"])
    save_dir = state["save_path"]

    os.makedirs(save_dir, exist_ok=True)

    prompt = f"""
    You are a senior data scientist writing a PROFESSIONAL report.

    Analysis history:
    {history}

    Write a report with DEEP insights.

    IMPORTANT:
    - Go beyond obvious observations
    - Explain WHY patterns exist
    - Combine variables (e.g., class + gender)
    - Highlight anomalies
    - Think like a business analyst

    Structure:
    1. Dataset Overview
    2. Data Cleaning Summary
    3. EDA Findings
    4. Key Insights (deep reasoning)
    5. Recommendations (practical, realistic)
    6. Conclusion (strong summary + final takeaways)

    Avoid:
    - Generic statements
    - Repetition
    - Empty sections
    """
    report_text = llm.invoke(prompt).content

    # 📄 Create document
    doc = Document()
    doc.add_heading("📊 AI Data Analysis Report", 0)

    # ✨ Clean formatting
    sections = {
        "dataset overview": "Dataset Overview",
        "data cleaning": "Data Cleaning Summary",
        "eda": "Exploratory Data Analysis",
        "exploratory": "Exploratory Data Analysis",
        "key insights": "Key Insights",
        "recommendations": "Recommendations",
        "conclusion": "Conclusion"
    }
    added_sections = set()

    for line in report_text.split("\n"):
        line = line.strip()
        if not line:
            continue

        lower = line.lower()
        matched = False

        for key in sections:
            if key in lower:
                section_name = sections[key]

                if section_name not in added_sections:
                    doc.add_heading(section_name, level=1)
                    added_sections.add(section_name)

                matched = True
                break

        if not matched:
            doc.add_paragraph(line)

    # 🖼️ Add charts automatically
    def get_image_hash(image_path):
        with open(image_path, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()

    def clean_title(filename):
        name = os.path.basename(filename)
        name = name.replace(".png", "")
        name = name.split("_202")[0]  # remove timestamp
        name = name.replace("_", " ")
        return name.title()


    image_files = glob.glob(os.path.join(save_dir, "*.png"))

    if image_files:
        doc.add_heading("Visualizations & Insights", level=1)

        seen_hashes = set()

        for img in image_files:
            img_hash = get_image_hash(img)

            if img_hash in seen_hashes:
                continue  # 🚫 skip duplicate

            seen_hashes.add(img_hash)

            title = clean_title(img)
            doc.add_heading(title, level=2)

            doc.add_picture(img, width=Inches(5))

            # 🔥 Insight per chart
            insight_prompt = f"""
            You are a data analyst.

            A chart named '{title}' was generated.

            Explain:
            - What this chart likely shows
            - Key insight
            - Why it matters

            Keep it concise and professional.
            """

            insight = llm.invoke(insight_prompt).content
            doc.add_paragraph(insight)

    # 💾 Save properly
    file_path = os.path.join(save_dir, "final_report.docx")
    doc.save(file_path)

    return {"report": file_path}