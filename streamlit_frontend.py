import streamlit as st
from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage
import time


CONFIG = {'configurable':{'thread_id':'thread-1'}}

# ****************** SESSION SETUP *******************
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input=st.chat_input('type here')

if user_input:
    st.session_state['message_history'].append({'role':'user','content':user_input})
    with st.chat_message('user'):
        st.text(user_input)
    
    ans=chatbot.invoke({'messages':[HumanMessage(content=user_input)]},config=CONFIG)
    response=ans['messages'][-1].content
    st.session_state['message_history'].append({'role':'AI','content':response})
    with st.chat_message('AI'):
        placeholder=st.empty()
        full_text=""
        for message_chunk,metadata in chatbot.stream(
            {"messages":[HumanMessage(content=user_input)]},
            config=CONFIG,
            stream_mode="messages"
        ):
            if message_chunk.content:
                for char in message_chunk.content:

                    full_text += char
                    placeholder.markdown(full_text)
                    time.sleep(0.01)

