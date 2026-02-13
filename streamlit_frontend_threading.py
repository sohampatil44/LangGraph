import streamlit as st
from langgraph_backend import chatbot,retrieve_all_threads
from langchain_core.messages import HumanMessage
import time
import uuid

# ***************** Utility functiosd **************

def generate_thread_id(title="New Chat"):
    thread_id=uuid.uuid4()
    return str(thread_id)

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    add_thread(st.session_state['thread_id'])
    st.session_state['message_history'] = []

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)   

def load_conversation(thread_id):
    return chatbot.get_state(config={'configurable':{'thread_id':thread_id}}).values['messages']
# ***************** SESSION SETUP *******************

if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] =retrieve_all_threads()

    add_thread(st.session_state['thread_id'])

  ################ SIDEBAR UI ###################

if "thread_titles"  not in st.session_state:
    st.session_state['thread_titles'] = {} 

st.sidebar.title("Langgraph chatbot")
if st.sidebar.button("New Chat"):
    reset_chat()

st.sidebar.header("my conversations")
for thread_id in st.session_state['chat_threads']:
    title=st.session_state['thread_titles'].get(thread_id,"New Chat")
    if st.sidebar.button(title,key=thread_id):
        st.session_state['thread_id'] = thread_id
        messages=load_conversation(thread_id)
        
        temp_msgs=[]
        
        for message in messages:
            if isinstance(message,HumanMessage):
                role = 'user'

            else:
                role = "AI"
            temp_msgs.append({'role':role,'content':message.content})       

        st.session_state['message_history'] = temp_msgs
  
# ****************** SESSION SETUP *******************

for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input=st.chat_input('type here')

if user_input:
    st.session_state['message_history'].append({'role':'user','content':user_input})
    if st.session_state['thread_id'] not in st.session_state["thread_titles"]:
        st.session_state["thread_titles"][st.session_state['thread_id']]=user_input[:30]
    with st.chat_message('user'):
        st.text(user_input)
    
    CONFIG = {'configurable':{'thread_id':st.session_state['thread_id']},
              'metadata':{
                  'thread_id':st.session_state['thread_id']
              },
              'run_name':'chat_turn',
              }

        
    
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

