"""LangChain Tool 占位：后续可接入搜索、计算器、API 等。"""
from langchain_core.tools import tool


@tool
def search_placeholder(query: str) -> str:
    """占位：站内或网络搜索。后续可接入 Bing/Google API 或自建检索。"""
    return f"[Tool not implemented] Search for: {query}"


@tool
def calculator_placeholder(expression: str) -> str:
    """占位：简单数学计算。后续可接入安全求值或 Wolfram 等。"""
    return f"[Tool not implemented] Calculate: {expression}"


def get_placeholder_tools():
    """返回当前占位工具列表，供 create_react_agent 或 LangGraph 绑定。"""
    return [search_placeholder, calculator_placeholder]
