# =========================
# 1. Imports & ENV
# =========================
import os
from dotenv import load_dotenv

from langsmith import traceable

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from langchain_groq import ChatGroq

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import (
    RunnableParallel,
    RunnablePassthrough,
    RunnableLambda
)
from langchain_core.output_parsers import StrOutputParser

load_dotenv()
os.environ['LANGCHAIN_PROJECT'] = 'pdf rag demo'
# =========================
# 2. Config
# =========================
PDF_PATH = "islr.pdf"
TOP_K = 4

# =========================
# 3. Traced steps
# =========================
@traceable(name="load_pdf",tags=['pdf','loader'],metadata={'loader':'PyPDFLoader'})
def load_pdf(path: str):
    loader = PyPDFLoader(path)
    return loader.load()

@traceable(name="split_documents")
def split_documents(docs):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150
    )
    return splitter.split_documents(docs)

@traceable(name="build_vectorstore",tags={'embedding','vectorstore'},metadata={'embedding':'text-embedding-3-small'})
def build_vectorstore(splits):
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    return FAISS.from_documents(splits, embeddings)

# =========================
# 4. Setup pipeline (traced)
# =========================
@traceable(name="setup_pipeline")
def setup_pipeline(pdf_path: str):
    docs = load_pdf(pdf_path)
    splits = split_documents(docs)
    vectorstore = build_vectorstore(splits)
    return vectorstore

vectorstore = setup_pipeline(PDF_PATH)

retriever = vectorstore.as_retriever(
    search_type="similarity",
    search_kwargs={"k": TOP_K}
)

# =========================
# 5. Groq LLM (FREE)
# =========================
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0
)

# =========================
# 6. Prompt
# =========================
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "Answer ONLY from the provided context. "
        "If the answer is not in the context, say: 'I don't know.'"
    ),
    (
        "human",
        "Question:\n{question}\n\nContext:\n{context}"
    )
])

# =========================
# 7. Helpers
# =========================
def format_docs(docs):
    return "\n\n".join(d.page_content for d in docs)

# =========================
# 8. RAG Chain (auto-traced)
# =========================
parallel = RunnableParallel({
    "context": retriever | RunnableLambda(format_docs),
    "question": RunnablePassthrough()
})

chain = parallel | prompt | llm | StrOutputParser()

# =========================
# 9. Ask questions
# =========================
print("PDF RAG ready (Groq + FREE embeddings + LangSmith tracing)")

config={
    "run_name":"pdf_rag_query"
}
while True:
    q = input("\nQ: ").strip()
    if not q:
        continue

    answer = chain.invoke(q,config=config)
    print("\nA:", answer)
