from typing import TypedDict, Annotated
from langgraph.graph import add_messages, StateGraph, END
from langchain_core.messages import HumanMessage
from langchain_tavily import TavilySearch
from dotenv import load_dotenv
from app.ai.checkpointer import get_checkpointer
from app.ai.llm_factory import build_resilient_chat_model
from app.core.logger import logger
import json
import re

load_dotenv()

# --------------------------
# Graph State Definition
# --------------------------
class State(TypedDict):
    des: Annotated[list, add_messages]
    research: Annotated[list, add_messages]
    question: Annotated[list, add_messages]


# --------------------------
# Initialize Tools
# --------------------------
search_tool = TavilySearch(max_results=2)
llm = build_resilient_chat_model(temperature=0, timeout=45, max_retries=2, max_output_tokens=3000)


# --------------------------
# Search Node
# --------------------------
async def tavily_search_node(state: State):
    topic = state["des"][-1].content
    try:
        search_results = await search_tool.ainvoke({"query": topic})
        combined_results = (
            "\n".join(
                [
                    f"- {item['title']}: {item['content']}"
                    for item in search_results["results"]
                ]
            )
            if search_results and "results" in search_results
            else "No search results found."
        )
    except Exception as exc:
        logger.warning(f"Tavily search failed in assignment_graph: {exc}")
        combined_results = "No search results found."

    return {
        "des": state["des"],
        "research": [HumanMessage(content=combined_results)],
        "question": state.get("question", []),
    }


# --------------------------
# Question Generation Node
# --------------------------
async def generate_question_node(state: State):
    des = state["des"][-1].content
    res = (
        state["research"][-1].content
        if state["research"]
        else "No research data available."
    )

    prompt = f"""
You are an expert at creating assignment questions for students.
Generate **3 questions** based on the assignment description and research data.
Some should be theoretical, some should be coding-based.
Use markdown for formatting, and include code blocks for coding questions.

Return output as a **valid JSON list**, where each item is:
{{
  "id": number,
  "type": "theory" | "coding",
  "question": "text in markdown"
}}

Assignment Description: {des}
Research Data: {res}
    """

    try:
        response = await llm.ainvoke(prompt)
        content = response.content if isinstance(response.content, str) else str(response.content)
        json_match = re.search(r"\[.*\]", content, re.DOTALL)
        json_data = json.loads(json_match.group()) if json_match else []
    except Exception as exc:
        logger.error(f"Question generation failed in assignment_graph: {exc}")
        json_data = []

    return {
        "des": state["des"],
        "research": state["research"],
        "question": [HumanMessage(content=json.dumps(json_data, indent=2))],
    }


# --------------------------
# Graph Workflow
# --------------------------
workflow = StateGraph(State)
workflow.add_node("tavily_search", tavily_search_node)
workflow.add_node("generate_question", generate_question_node)
workflow.set_entry_point("tavily_search")
workflow.add_edge("tavily_search", "generate_question")
workflow.add_edge("generate_question", END)
graph = workflow.compile(checkpointer=get_checkpointer())
