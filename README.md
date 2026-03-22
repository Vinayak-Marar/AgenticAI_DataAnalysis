# 📊 Agentic AI Data Analyst

An autonomous data science agent built with **LangGraph**, **Ollama**, and **Flask**. This system acts as a senior data scientist that plans, writes code, executes analysis, and self-corrects until a final professional report is generated.

## 🚀 Features
* **Autonomous Planning**: Uses `llama3.1` to dynamically decide the next analysis step (Cleaning, EDA, Visualization, or Summary).
* **Self-Healing Code**: Automatically captures execution errors and attempts to fix the Python code using LLM-driven debugging.
* **Human-in-the-Loop**: Integrated approval nodes to review generated code before execution.
* **Automated Reporting**: Compiles findings into a professional `.docx` report with deep insights and embedded Seaborn visualizations.
* **Thread-Safe Visualization**: Configured with the `Agg` backend to prevent GUI errors when running inside a Flask web server.

## 🏗️ Project Structure
* `main.py`: The Flask entry point and LangGraph workflow orchestration.
* `util.py`: Contains the `AgentState` definition and all node functions (Planner, Code Gen, Executor, Reporter).
* `templates/`: HTML templates for the web interface.
* `data/`: Directory for uploaded CSV datasets.
* `save_folder/`: Destination for generated PNG plots and the final `.docx` report.

## 🛠️ Setup & Installation

### 1. Prerequisites
* Python 3.11+ (Current environment: `.venv`).
* [Ollama](https://ollama.com/) running locally.
* Pull the required model:
    ```bash
    ollama pull llama3.1:8b
    ```

### 2. Installation
```bash
# Clone the repository
git clone <your-repository-link>
cd AgenticAIDataAnalysis

# Install dependencies
pip install flask langchain_ollama langgraph pandas matplotlib seaborn python-docx
```

### 3. Run the Application
```bash
python main.py
```