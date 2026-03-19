document.getElementById('analysis-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    // UI Elements
    const submitBtn = document.getElementById('analyze-btn');
    const btnText = submitBtn.querySelector('.btn-text');
    const spinner = document.getElementById('loading-spinner');
    const resultsContainer = document.getElementById('results-container');
    const reportContent = document.getElementById('report-content');
    const logsContainer = document.getElementById('logs-container');
    const logContent = document.getElementById('log-content');

    // Setup Loading State
    btnText.textContent = "Analyzing Market Data...";
    spinner.classList.remove('hidden');
    submitBtn.disabled = true;
    submitBtn.style.opacity = '0.8';
    submitBtn.style.cursor = 'wait';
    resultsContainer.classList.add('hidden');
    logsContainer.classList.remove('hidden');
    reportContent.innerHTML = '';
    logContent.innerHTML = '';

    // Initialize Log Stream via SSE
    const eventSource = new EventSource("/stream-logs");
    eventSource.onmessage = function(event) {
        if (event.data === "[END OF LOGS]") {
            eventSource.close();
            // remove pulse class from indicator when done
            document.querySelector('.pulse-indicator').style.animation = 'none';
            document.querySelector('.pulse-indicator').style.backgroundColor = '#64748b';
            document.querySelector('.pulse-indicator').style.boxShadow = 'none';
        } else {
            const line = document.createElement("div");
            line.className = "log-line";
            
            // Clean ANSI escape codes from terminal
            let cleanText = event.data.replace(/[\u001b\u009b][[()#;?]*(?:[0-9]{1,4}(?:;[0-9]{0,4})*)?[0-9A-ORZcf-nqry=><]/g, '');
            line.textContent = cleanText || " ";
            logContent.appendChild(line);
            
            // Auto-scroll to bottom
            logContent.scrollTop = logContent.scrollHeight;
        }
    };
    eventSource.onerror = function() {
        eventSource.close();
    };

    // Collect Form Data
    const payload = {
        stock_selection: document.getElementById('stock_selection').value,
        initial_capital: document.getElementById('initial_capital').value,
        risk_tolerance: document.getElementById('risk_tolerance').value,
        trading_strategy_preference: document.getElementById('trading_strategy_preference').value,
        news_impact_consideration: document.getElementById('news_impact_consideration').checked
    };

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (response.ok && data.status === 'success') {
            // Render Markdown Output
            reportContent.innerHTML = marked.parse(data.result);
            resultsContainer.classList.remove('hidden');
            resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        } else {
            // Handle error response from server
            reportContent.innerHTML = `<p style="color: #ef4444; font-weight: bold;">Error analyzing data:</p><code>${data.message || 'Unknown server error'}</code>`;
            resultsContainer.classList.remove('hidden');
        }
    } catch (error) {
        console.error("Fetch error:", error);
        reportContent.innerHTML = `<p style="color: #ef4444; font-weight: bold;">Network Event Failed:</p><code>${error.message}</code>`;
        resultsContainer.classList.remove('hidden');
    } finally {
        // Reset Loading State
        btnText.textContent = "Run Multi-Agent Analysis";
        spinner.classList.add('hidden');
        submitBtn.disabled = false;
        submitBtn.style.opacity = '1';
        submitBtn.style.cursor = 'pointer';
    }
});
