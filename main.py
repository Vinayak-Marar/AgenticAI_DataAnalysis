from flask import Flask, render_template, request, jsonify, send_from_directory
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command, interrupt
from util import *
import os

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'data'
app.config['REPORT_FOLDER'] = 'save_folder'

# Graph Construction
builder = StateGraph(AgentState)
builder.add_node("planner", planner_node)
builder.add_node("code", code_generator)
builder.add_node("execute", execute_code)
builder.add_node("memory", memory_node)
builder.add_node("report", report_node)
builder.add_node("debug", debug_node)

builder.add_edge(START, "planner")
builder.add_edge("code", "execute") # Simplified for web: auto-execute or manual via route

def execute_router(state):
    return "debug" if state.get("error") and state.get("retry_count", 0) <= 3 else "memory"

builder.add_conditional_edges("execute", execute_router, {"debug": "debug", "memory": "memory"})
builder.add_edge("debug", "execute")
builder.add_edge("memory", "planner")
builder.add_conditional_edges("planner", lambda x: "report" if x["decision"] == "finish" else "code", {"code": "code", "report": "report"})
builder.add_edge("report", END)

memory = MemorySaver()
graph = builder.compile(checkpointer=memory)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/run', methods=['POST'])
def run_agent():
    file = request.files['file']
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(file_path)
    
    config = {"configurable": {"thread_id": "1"}}
    initial_state = {
        "file_path": file_path,
        "save_path": os.path.join(app.config['REPORT_FOLDER'], "latest"),
        "history": [],
        "retry_count": 0
    }
    
    result = graph.invoke(initial_state, config=config)
    return jsonify({"status": "complete", "report_path": result.get("report")})

if __name__ == '__main__':
    os.makedirs('data', exist_ok=True)
    app.run(debug=True)