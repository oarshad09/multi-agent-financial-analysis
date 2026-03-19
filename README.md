# Multi-Agent Financial Analysis AI

This project is an advanced, multi-agent financial analysis platform built on **CrewAI**, **FastAPI**, and natively driven by **GPT-4 Turbo**. It utilizes a distributed architecture of specialized AI agents working collaboratively to ingest market data, formulate trading strategies, perform execution planning, and strictly evaluate operational risk profiles in real-time.

## Features

- **Multi-Agent Architecture**: 
  - **Data Analyst Agent**: Scrapes and analyzes live market data utilizing Serper and Scrapfly to spot immediate trends.
  - **Trading Strategy Developer**: Evaluates analytical insights against your bespoke risk tolerance to forge robust strategies.
  - **Trade Advisor**: Proposes optimized execution windows and methodologies considering optimal pricing and logistics.
  - **Risk Advisor**: Scrutinizes all output vectors against global risk-assessment models to ensure market adherence.

- **Stunning Asynchronous UI**: A totally bespoke, high-performance HTML/CSS/JS frontend styled in beautiful "hacker aesthetic" glassmorphism.
- **Server-Sent Events (SSE)**: Verbose backend streaming built-in natively to let you watch precisely what the agents are thinking in real-time via the built-in Terminal UI.

## Environment Setup

1. **Clone the repository**
2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   ```
3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure Secrets**: Create a `.env` file containing your API keys:
   ```env
   OPENAI_API_KEY=your_key_here
   SERPAPI_API_KEY=your_key_here
   SCRAPFLY_API_KEY=your_key_here
   ```

## Running the Application

Execute the FastAPI backend using Uvicorn:

```bash
uvicorn main:app --port 8000 --reload
```

Then open your browser to [http://localhost:8000](http://localhost:8000) to access the integrated dashboard. Simply punch in a stock ticker and visualize the agents solving your task via the scrolling log console.

## Architecture Highlights
- Powered by `pydantic` for strict type-enforced inputs on the API tier.
- Bypassed the native `crewai` synchronous console limitation by dynamically patching `sys.stdout` natively via `QueueStream` into a `StreamingResponse`.
