import os
import sys
import queue
import threading
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv

# Load environment variables securely from .env
load_dotenv()

# Map SERPAPI_API_KEY to SERPER_API_KEY for SerperDevTool
if "SERPAPI_API_KEY" in os.environ and "SERPER_API_KEY" not in os.environ:
    os.environ["SERPER_API_KEY"] = os.environ["SERPAPI_API_KEY"]

# Required crewai imports
from crewai import Agent, Task, Crew, Process
from crewai_tools import ScrapeWebsiteTool, SerperDevTool
from langchain_openai import ChatOpenAI

os.environ["OPENAI_MODEL_NAME"] = 'gpt-4-turbo'

app = FastAPI(title="Multi-agent Collaboration for Financial Analysis API")

class FinancialAnalysisRequest(BaseModel):
    stock_selection: str
    initial_capital: str = "100000"
    risk_tolerance: str = "Medium"
    trading_strategy_preference: str = "Day Trading"
    news_impact_consideration: bool = True

# Global queue to stream verbose logs
log_queue = queue.Queue()

class QueueStream:
    def __init__(self, original):
        self.original = original
    
    def write(self, s):
        self.original.write(s)
        self.original.flush()
        if s:
            log_queue.put(s)
            
    def flush(self):
        self.original.flush()


# Initialize tools
search_tool = SerperDevTool()
scrape_tool = ScrapeWebsiteTool()

# 1. Provide Agents
data_analyst_agent = Agent(
    role="Data Analyst",
    goal="Monitor and analyze market data in real-time to identify trends and predict market movements.",
    backstory="Specializing in financial markets, this agent uses statistical modeling and machine learning to provide crucial insights. With a knack for data, the Data Analyst Agent is the cornerstone for informing trading decisions.",
    verbose=True,
    allow_delegation=True,
    tools=[scrape_tool, search_tool]
)

trading_strategy_agent = Agent(
    role="Trading Strategy Developer",
    goal="Develop and test various trading strategies based on insights from the Data Analyst Agent.",
    backstory="Equipped with a deep understanding of financial markets and quantitative analysis, this agent devises and refines trading strategies. It evaluates the performance of different approaches to determine the most profitable and risk-averse options.",
    verbose=True,
    allow_delegation=True,
    tools=[scrape_tool, search_tool]
)

execution_agent = Agent(
    role="Trade Advisor",
    goal="Suggest optimal trade execution strategies based on approved trading strategies.",
    backstory="This agent specializes in analyzing the timing, price, and logistical details of potential trades. By evaluating these factors, it provides well-founded suggestions for when and how trades should be executed to maximize efficiency and adherence to strategy.",
    verbose=True,
    allow_delegation=True,
    tools=[scrape_tool, search_tool]
)

risk_management_agent = Agent(
    role="Risk Advisor",
    goal="Evaluate and provide insights on the risks associated with potential trading activities.",
    backstory="Armed with a deep understanding of risk assessment models and market dynamics, this agent scrutinizes the potential risks of proposed trades. It offers a detailed analysis of risk exposure and suggests safeguards to ensure that trading activities align with the firm’s risk tolerance.",
    verbose=True,
    allow_delegation=True,
    tools=[scrape_tool, search_tool]
)

# 2. Define tasks
data_analysis_task = Task(
    description=(
        "Continuously monitor and analyze market data for "
        "the selected stock ({stock_selection}). "
        "Use statistical modeling and machine learning to "
        "identify trends and predict market movements."
    ),
    expected_output=(
        "Insights and alerts about significant market "
        "opportunities or threats for {stock_selection}."
    ),
    agent=data_analyst_agent,
)

strategy_development_task = Task(
    description=(
        "Develop and refine trading strategies based on "
        "the insights from the Data Analyst and "
        "user-defined risk tolerance ({risk_tolerance}). "
        "Consider trading preferences ({trading_strategy_preference})."
    ),
    expected_output=(
        "A set of potential trading strategies for {stock_selection} "
        "that align with the user's risk tolerance."
    ),
    agent=trading_strategy_agent,
)

execution_planning_task = Task(
    description=(
        "Analyze approved trading strategies to determine the "
        "best execution methods for {stock_selection}, "
        "considering current market conditions and optimal pricing."
    ),
    expected_output=(
        "Detailed execution plans suggesting how and when to "
        "execute trades for {stock_selection}."
    ),
    agent=execution_agent,
)

risk_assessment_task = Task(
    description=(
        "Evaluate the risks associated with the proposed trading "
        "strategies and execution plans for {stock_selection}. "
        "Provide a detailed analysis of potential risks "
        "and suggest mitigation strategies."
    ),
    expected_output=(
        "A comprehensive risk analysis report detailing potential "
        "risks and mitigation recommendations for {stock_selection}."
    ),
    agent=risk_management_agent,
)

# 3. Create the Crew
financial_trading_crew = Crew(
    agents=[data_analyst_agent, 
            trading_strategy_agent, 
            execution_agent, 
            risk_management_agent],
    tasks=[data_analysis_task, 
           strategy_development_task, 
           execution_planning_task, 
           risk_assessment_task],
    manager_llm=ChatOpenAI(model="gpt-4-turbo", temperature=0.7),
    process=Process.hierarchical,
    verbose=True
)

@app.post("/analyze")
def analyze(request: FinancialAnalysisRequest):
    """
    Endpoint that triggers the Financial Trading Multi-Agent Crew workflow.
    """
    inputs = {
        'stock_selection': request.stock_selection,
        'initial_capital': request.initial_capital,
        'risk_tolerance': request.risk_tolerance,
        'trading_strategy_preference': request.trading_strategy_preference,
        'news_impact_consideration': request.news_impact_consideration
    }
    
    # Patch sys.stdout to capture verbose outputs to queue
    old_stdout = sys.stdout
    sys.stdout = QueueStream(old_stdout)
    
    try:
        # Kickoff the crew workflow
        result = financial_trading_crew.kickoff(inputs=inputs)
        
        # Safely convert the result to a string representation
        # (CrewOutput objects in newer CrewAI versions will correctly stringify)
        return {
            "status": "success", 
            "result": str(result)
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        # Restore sys.stdout and signal completion
        sys.stdout = old_stdout
        log_queue.put("<EOF>")

@app.get("/stream-logs")
def stream_logs():
    def event_generator():
        while True:
            try:
                # Add a timeout so we can yield keep-alive messages easily
                msg = log_queue.get(timeout=0.5)
                if msg == "<EOF>":
                    yield "data: [END OF LOGS]\n\n"
                    break
                lines = msg.split('\n')
                for line in lines:
                    if line.strip():
                        # Replace special characters for SSE
                        safe_line = line.replace('"', '\\"').replace('\r', '')
                        yield f"data: {safe_line}\n\n"
            except queue.Empty:
                yield ": keep-alive\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


# Serve frontend statically
app.mount("/", StaticFiles(directory="static", html=True), name="static")
