from langgraph.graph import StateGraph,START,END
from dotenv import load_dotenv
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import HumanMessage,BaseMessage,AIMessage
from langchain_core.messages import BaseMessage
from typing import TypedDict,Annotated
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
import requests
import random

load_dotenv()

import os
from langchain_groq import ChatGroq

api_key = os.getenv("GROQ_API_KEY")

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
)
client = MultiServerMCPClient(
    {
        'arith':{
            'transport':'stdio',
            'command':'python',
            'args':[r"C:\langGraph\main.py"]
        }
    }
)

#tools

# from ddgs import DDGS

# @tool
# def web_search(query: str) -> str:
#     """Search the web for current information"""
#     try:
#         ddgs = DDGS()
#         results = ddgs.text(query, max_results=5)
        
#         if not results:
#             return "No search results found"
        
#         output = []
#         for i, r in enumerate(results, 1):
#             output.append(f"{i}. {r['title']}\n{r['body']}\nSource: {r['href']}\n")
        
#         return "\n".join(output)
#     except Exception as e:
#         return f"Search error: {str(e)}"
# @tool
# def calculator(first_num: float, second_num: float, operation: str) -> dict:
#     """
#     Perform a basic arithmetic operation on two numbers.
#     Supported operations: add, sub, mul, div
#     """
#     try:
#         if operation == "add":
#             result = first_num + second_num
#         elif operation == "sub":
#             result = first_num - second_num
#         elif operation == "mul":
#             result = first_num * second_num
#         elif operation == "div":
#             if second_num == 0:
#                 return {"error": "Division by zero is not allowed"}
#             result = first_num / second_num
#         else:
#             return {"error": f"Unsupported operation '{operation}'"}
        
#         return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
#     except Exception as e:
#         return {"error": str(e)}


# @tool
# def get_stock_price(symbol: str) -> str:
#     """
#     Fetch latest stock price for a stock symbol using Alpha Vantage.
#     """
#     url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=YOUR_KEY"
#     r = requests.get(url).json()

#     try:
#         price = r["Global Quote"]["05. price"]
#         return f"The current stock price of {symbol} is ${price}"
#     except Exception:
#         return "Could not fetch stock price."
    


# # Make tool list
# tools = [get_stock_price, web_search, calculator]

# Make the LLM tool-aware
# llm_with_tools = llm.bind_tools(
#     tools,
#     tool_choice="auto"
# )
# state
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


async def build_graph():
    tools = await client.get_tools()
    tool_node = ToolNode(tools)    



    llm_with_tools = llm.bind_tools(tools,tool_choice='calculator')
    async def chat_node(state: ChatState):
        messages=state['messages']
        response=await llm_with_tools.ainvoke(messages)
        return {'messages':[response]}

    #graph structure
    graph = StateGraph(ChatState)
    graph.add_node('chat_node',chat_node)
    graph.add_node('tools',tool_node)
    graph.add_edge(START,'chat_node')

    graph.add_conditional_edges('chat_node',tools_condition)
    graph.add_edge('tools','chat_node')
    chatbot = graph.compile()
    chatbot
 

    return chatbot

async def main():
    chatbot = await build_graph()
    out = await chatbot.ainvoke({'messages':[HumanMessage(content='what is 2 multiplied by 2 ')]})
    print(out['messages'][-1].content)    

if __name__ == '__main__':
    asyncio.run(main())