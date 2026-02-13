from langgraph.graph import StateGraph,START,END
from dotenv import load_dotenv
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import HumanMessage,BaseMessage,AIMessage
from langchain_core.messages import BaseMessage
from typing import TypedDict,Annotated
import sqlite3
load_dotenv()

import os
from langchain_groq import ChatGroq

api_key = os.getenv("GROQ_API_KEY")

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    api_key=api_key
)
CONFIG = {'configurable':{'thread_id':'thread-1'}}

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage],add_messages]

def chat_node(state: ChatState):
    messages=state['messages']

    response = llm.invoke(messages)
    return {"messages":[response]}
   
#checkpointer

conn=sqlite3.connect(database='chatbot.db',check_same_thread=False)

checkpointer = SqliteSaver(conn=conn)


graph = StateGraph(ChatState)

#nodes

graph.add_node('chat_node',chat_node)

#edges

graph.add_edge(START,'chat_node')
graph.add_edge('chat_node',END)

chatbot=graph.compile(checkpointer=checkpointer)


response=chatbot.invoke(
            {"messages":[HumanMessage(content='what is my name? in one word')]},
            config=CONFIG,
        )

print(response) 