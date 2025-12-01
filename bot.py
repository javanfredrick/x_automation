import os
import re
import traceback
from datetime import datetime
from typing import TypedDict, Annotated

import tweepy
import schedule
import time
from tavily import TavilyClient
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv

# ===============================================================
# 🔑 LOAD ENVIRONMENT VARIABLES
# ===============================================================
load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

TWITTER_API_KEY=os.getenv("TWITTER_API_KEY")
TWITTER_API_SECRET =os.getenv("TWITTER_API_SECRET")
TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
TWITTER_ACCESS_SECRET =os.getenv("TWITTER_ACCESS_SECRET")

# ===============================================================
# ⚙️ INITIALIZE SERVICES
# ===============================================================
from langchain_groq import ChatGroq
from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY=os.getenv("GROQ_API_KEY")

llm=ChatGroq(api_key=GROQ_API_KEY, model="llama-3.3-70b-versatile")
tavily = TavilyClient(api_key=TAVILY_API_KEY)
# llm = ChatGoogleGenerativeAI(use_application_default_credentials=False ,model="gemini-2.5-flash", google_api_key=GEMINI_API_KEY)
twitter_client = tweepy.Client(
    consumer_key="B9sef6NTbTwB5YFBDV9H10Sa2",
    consumer_secret=TWITTER_API_SECRET,
    access_token=TWITTER_ACCESS_TOKEN,
    access_token_secret=TWITTER_ACCESS_SECRET,
    wait_on_rate_limit=True,
)

# ===============================================================
# 🧠 STATE & NODES (same as before)
# ===============================================================
class AgentState(TypedDict):
    topic: str
    blog_content: str
    tweet_summary: str
    post_success: Annotated[dict, lambda a,b: {**a, **b}]

def search_trends(state: AgentState) -> AgentState:
    query = "trending ai research papers latest ones"
    response = tavily.search(query=query, search_depth="basic", max_results=3)
    if response.get("results"):
        topic_texts = [r["content"] for r in response["results"]]
        state["topic"] = topic_texts[0][:200] + "..."
    else:
        state["topic"] = "General Kenya news and updates."
    return state

def generate_blog(state: AgentState) -> AgentState:
    prompt = ChatPromptTemplate.from_template(
        "Write a 500-word engaging blog post about this trending topic in Kenya: {topic}. Make it factual, balanced, and informative."
    )
    chain = prompt | llm | StrOutputParser()
    state["blog_content"] = chain.invoke({"topic": state["topic"]})
    return state

def summarize_for_tweet(state: AgentState) -> AgentState:
    prompt = ChatPromptTemplate.from_template(
        "Summarize the following blog post into one engaging tweet under 500 characters:\n\n{blog}"
    )
    chain = prompt | llm | StrOutputParser()
    state["tweet_summary"] = chain.invoke({"blog": state["blog_content"]}).strip()
    return state

def post_to_x(state: AgentState) -> AgentState:
    def safe_tweet(text: str) -> str:
        replacements = {
            r"\b(failing|failure|fail)\b": "struggling",
            r"\b(violence|violent|attack|abuse)\b": "hardship",
            r"\b(vulnerable|victim)\b": "affected",
            r"\b(government|politics|political|leaders?)\b": "authorities",
            r"\b(crisis|conflict|chaos)\b": "challenge",
        }
        for pattern, repl in replacements.items():
            text = re.sub(pattern, repl, text, flags=re.I)
        if not text.endswith("🇰🇪"):
            text += " 🇰🇪"
        return text[:240]

    def make_variant(text: str) -> str:
        import random
        suffixes = [" | #KenyaAI", " | #KenyaTech", " | #Innovation", " | Building Africa's AI future", ""]
        suffix = random.choice(suffixes)
        combined = text
        if suffix and suffix not in text:
            combined = f"{text} {suffix}"
        return combined[:260]

    try:
        raw_text = state.get("tweet_summary") or state.get("blog_content", "")[:200]
        tweet_text = make_variant(safe_tweet(raw_text))
        response = twitter_client.create_tweet(text=tweet_text)
        if response and hasattr(response, "data") and "id" in response.data:
            tweet_id = response.data["id"]
            me = twitter_client.get_me()
            username = me.data.username if me and me.data else "unknown"
            tweet_url = f"https://x.com/{username}/status/{tweet_id}"
            state["post_success"]["x"] = {"ok": True, "url": tweet_url, "text": tweet_text}
        else:
            state["post_success"]["x"] = {"ok": False, "response": str(response)}
    except Exception as e:
        state["post_success"]["x"] = {"ok": False, "error": str(e)}
    return state

# def post_to_yt(state: AgentState) -> AgentState:
#     state["post_success"]["yt"] = {"ok": True, "note": "simulated"}
#     return state

workflow = StateGraph(AgentState)
workflow.add_node("search", search_trends)
workflow.add_node("generate", generate_blog)
workflow.add_node("summarize", summarize_for_tweet)
workflow.add_node("post_x", post_to_x)
# workflow.add_node("post_yt", post_to_yt)
workflow.set_entry_point("search")
workflow.add_edge("search", "generate")
workflow.add_edge("generate", "summarize")
workflow.add_edge("summarize", "post_x")
workflow.add_edge("post_x", END)
# workflow.add_edge("post_yt", END)
app = workflow.compile()

# ===============================================================
# ▶️ FUNCTION TO RUN BOT ONCE
# ===============================================================
def run_bot_once():
    print("\n" + "="*50)
    print(f"🚀 RUN START: {datetime.now()}")
    print("="*50)
    initial_state = {"topic": "", "blog_content": "", "tweet_summary": "", "post_success": {}}
    try:
        result = app.invoke(initial_state)
        print("🏁 RUN RESULT:", result["post_success"])
    except Exception as e:
        print("❌ ERROR:", e)
        print(traceback.format_exc())

# ===============================================================
# ▶️ SCHEDULE TO RUN DAILY AT 7AM
# ===============================================================
schedule.every().day.at("07:00").do(run_bot_once)
# run_bot_once()


if __name__ == "__main__":
    print("🕒 Bot scheduled to run daily at 07:00")
    run_bot_once()

    while True:
        schedule.run_pending()
        time.sleep(30)
