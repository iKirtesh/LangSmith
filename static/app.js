// Base API URL config
const API_BASE = '/api';

// On Page Load
document.addEventListener('DOMContentLoaded', () => {
    loadCredentials();
    fetchRecentRuns();
});

// ==============================================================================
// 1. Credentials Configuration Handling
// ==============================================================================

function toggleCredentials() {
    const panel = document.getElementById('credPanel');
    const chevron = document.getElementById('panelChevron');
    panel.classList.toggle('collapsed');
    chevron.style.transform = panel.classList.contains('collapsed') ? 'rotate(-90deg)' : 'rotate(0deg)';
}

async function loadCredentials() {
    try {
        const response = await fetch(`${API_BASE}/config`);
        const data = await response.json();
        
        document.getElementById('langTracing').value = data.LANGCHAIN_TRACING_V2;
        document.getElementById('langEndpoint').value = data.LANGCHAIN_ENDPOINT;
        document.getElementById('langProject').value = data.LANGCHAIN_PROJECT;
        document.getElementById('langApiKey').value = data.LANGCHAIN_API_KEY;
        document.getElementById('geminiApiKey').value = data.GOOGLE_API_KEY;
        document.getElementById('openaiApiKey').value = data.OPENAI_API_KEY;
        
        updateConnectionStatus(data.has_langsmith_key, data.has_gemini_key, data.LANGCHAIN_PROJECT);
    } catch (err) {
        console.error('Error loading credentials:', err);
    }
}

async function saveCredentials() {
    const updates = {
        LANGCHAIN_TRACING_V2: document.getElementById('langTracing').value,
        LANGCHAIN_ENDPOINT: document.getElementById('langEndpoint').value,
        LANGCHAIN_PROJECT: document.getElementById('langProject').value,
        LANGCHAIN_API_KEY: document.getElementById('langApiKey').value,
        GOOGLE_API_KEY: document.getElementById('geminiApiKey').value,
        OPENAI_API_KEY: document.getElementById('openaiApiKey').value,
    };
    
    try {
        const response = await fetch(`${API_BASE}/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(updates)
        });
        const data = await response.json();
        if (data.success) {
            alert('Configuration updated successfully!');
            // Auto collapse to keep UI clean after apply
            toggleCredentials();
            // Refresh statuses
            loadCredentials();
            fetchRecentRuns();
        } else {
            alert('Failed to update config.');
        }
    } catch (err) {
        alert('Error saving variables: ' + err.message);
    }
}

function updateConnectionStatus(hasLangsmith, hasGemini, projectName) {
    const statusDot = document.getElementById('statusDot');
    const statusText = document.getElementById('statusText');
    
    if (hasLangsmith && hasGemini) {
        statusDot.className = 'pulse-dot active';
        statusText.innerHTML = `Active • Tracing Project: <strong>${projectName}</strong> (Gemini Model Enabled)`;
    } else if (hasLangsmith) {
        statusDot.className = 'pulse-dot active';
        statusText.innerHTML = `Tracing Active • Project: <strong>${projectName}</strong> (Simulated Fallback Mode)`;
    } else {
        statusDot.className = 'pulse-dot';
        statusText.innerHTML = 'Tracing Offline • Please supply your LangSmith API Key below';
    }
}

// ==============================================================================
// 2. Tab Navigation
// ==============================================================================

function switchTab(tabId, btn) {
    // Toggle active buttons
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    
    // Toggle active content pages
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabId}Tab`).classList.add('active');
    
    // Auto-refresh when entering telemetry feed
    if (tabId === 'telemetry') {
        fetchRecentRuns();
    }
}

// ==============================================================================
// 3. Agent Tracing Playground (Nested Spans Demo)
// ==============================================================================

function setTopic(text) {
    document.getElementById('agentTopic').value = text;
}

async function runAgent() {
    const topic = document.getElementById('agentTopic').value.trim();
    if (!topic) {
        alert('Please enter a topic first!');
        return;
    }
    
    const runBtn = document.getElementById('runAgentBtn');
    const consoleDiv = document.getElementById('spanConsole');
    const timerText = document.getElementById('executionTimer');
    const traceBar = document.getElementById('playgroundTraceBar');
    const traceLink = document.getElementById('playgroundTraceLink');
    
    // Reset state
    runBtn.disabled = true;
    traceBar.style.display = 'none';
    consoleDiv.innerHTML = '';
    timerText.textContent = 'Executing...';
    
    let timerVal = 0;
    const interval = setInterval(() => {
        timerVal += 0.1;
        timerText.textContent = `Running: ${timerVal.toFixed(1)}s`;
    }, 100);
    
    try {
        // Step-by-step visual span rendering simulations matching tracing.py latency
        appendConsoleSpan('chain', 'Research & Summarize Agent', 'Initiating chain run...', 0.1);
        
        await delay(800);
        appendConsoleSpan('llm', 'Query Generator', 'Analyzing input topic. Generating 3 targeted search keys...', 0.8);
        
        await delay(1200);
        appendConsoleSpan('tool', 'Mock Web Search', 'Fetching mock references and web scrape records for queries...', 1.2);
        
        await delay(1500);
        appendConsoleSpan('llm', 'Synthesize Findings', 'Synthesizing context and markdown paragraphs...', 1.5);
        
        // Trigger actual backend agent run to record tracing telemetry
        const response = await fetch(`${API_BASE}/run-agent`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic })
        });
        const data = await response.json();
        
        clearInterval(interval);
        
        if (data.success) {
            const res = data.result;
            timerText.textContent = `Finished: ${res.execution_time_seconds}s`;
            
            // Render Final Summary Output
            consoleDiv.innerHTML += `\n<div style="border-top: 1px solid var(--border-color); margin-top: 1rem; padding-top: 1rem;">` +
                                     `<span style="color: var(--accent-primary); font-weight:600;">[Final Agent Output]</span>\n` +
                                     `<div style="font-family: var(--font-sans); color: var(--text-secondary); margin-top: 0.5rem; line-height: 1.6;">${markdownToHtml(res.summary)}</div>` +
                                     `</div>`;
            
            // Show trace URL deep-link if available
            if (res.trace_url) {
                traceBar.style.display = 'flex';
                traceLink.href = res.trace_url;
            } else {
                traceBar.style.display = 'flex';
                // Direct fallback link to console if custom token URL couldn't fetch
                traceLink.href = 'https://smith.langchain.com/';
                document.querySelector('.trace-prompt').textContent = 'Spans logged locally (LangSmith connection simulated)';
            }
            
            // Scroll to bottom
            consoleDiv.scrollTop = consoleDiv.scrollHeight;
        } else {
            timerText.textContent = 'Error';
            consoleDiv.innerHTML += `\n<div style="color: var(--danger);">[Execution Error] ${data.detail || 'Unknown pipeline failure'}</div>`;
        }
    } catch (err) {
        clearInterval(interval);
        timerText.textContent = 'Error';
        consoleDiv.innerHTML += `\n<div style="color: var(--danger);">[Execution Error] ${err.message}</div>`;
    } finally {
        runBtn.disabled = false;
        fetchRecentRuns();
    }
}

function appendConsoleSpan(type, name, message, latency) {
    const consoleDiv = document.getElementById('spanConsole');
    
    // Clear initial center text if present
    if (consoleDiv.innerHTML.includes('Agent results will resolve here')) {
        consoleDiv.innerHTML = '';
    }
    
    const spanHtml = `
        <div class="span-step active-span">
            <div class="span-meta">
                <span class="span-name">${name}</span>
                <span class="span-type">${type}</span>
                <span class="span-time">+${latency}s</span>
            </div>
            <div class="span-details">${message}</div>
        </div>
    `;
    consoleDiv.innerHTML += spanHtml;
    consoleDiv.scrollTop = consoleDiv.scrollHeight;
}

// ==============================================================================
// 4. Automated Dataset & Evaluation Suite
// ==============================================================================

function addEvaluationCase() {
    const list = document.getElementById('evalCasesList');
    const newRow = document.createElement('div');
    newRow.className = 'eval-case-row';
    newRow.innerHTML = `
        <div class="form-group">
            <label>Input Prompt</label>
            <input type="text" class="case-input" placeholder="Prompt questions...">
        </div>
        <div class="form-group">
            <label>Reference Answer</label>
            <input type="text" class="case-ref" placeholder="Ground truth answers...">
        </div>
    `;
    list.appendChild(newRow);
    list.scrollTop = list.scrollHeight;
}

async function runEvaluation() {
    const datasetName = document.getElementById('evalDatasetName').value.trim();
    if (!datasetName) {
        alert('Please enter a Dataset Name!');
        return;
    }
    
    // Gather inputs
    const caseRows = document.querySelectorAll('.eval-case-row');
    const testCases = [];
    caseRows.forEach(row => {
        const inputVal = row.querySelector('.case-input').value.trim();
        const refVal = row.querySelector('.case-ref').value.trim();
        if (inputVal && refVal) {
            testCases.push({ input: inputVal, reference: refVal });
        }
    });
    
    if (testCases.length === 0) {
        alert('Please enter at least one full test case scenario!');
        return;
    }
    
    const evalBtn = document.getElementById('runEvalBtn');
    const tableBody = document.getElementById('evalResultsBody');
    
    evalBtn.disabled = true;
    tableBody.innerHTML = `
        <tr>
            <td colspan="4" style="text-align: center; padding: 5rem 0;">
                <div style="margin-bottom: 1rem; color: var(--accent-primary);">Uploading dataset, predicting runs & evaluating...</div>
                <div class="shimmer" style="height: 10px; width: 60%; margin: 0 auto; border-radius: 5px;"></div>
            </td>
        </tr>
    `;
    
    try {
        const response = await fetch(`${API_BASE}/run-evaluation`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                dataset_name: datasetName,
                test_cases: testCases
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            renderEvaluationResults(data.results);
        } else {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="4" style="text-align: center; color: var(--danger); padding: 5rem 0;">
                        <strong>Evaluation failed:</strong><br>${data.error || 'Check environment configurations.'}
                    </td>
                </tr>
            `;
        }
    } catch (err) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="4" style="text-align: center; color: var(--danger); padding: 5rem 0;">
                    <strong>Network Error:</strong> ${err.message}
                </td>
            </tr>
        `;
    } finally {
        evalBtn.disabled = false;
        fetchRecentRuns();
    }
}

function renderEvaluationResults(results) {
    const tableBody = document.getElementById('evalResultsBody');
    tableBody.innerHTML = '';
    
    results.forEach(row => {
        // Construct badge scores elements
        let scoresHtml = '';
        for (const [key, details] of Object.entries(row.scores)) {
            const val = details.score;
            const scoreClass = val >= 0.7 ? 'high' : 'low';
            scoresHtml += `
                <div style="margin-bottom: 0.35rem; display: flex; align-items: center; justify-content: space-between; gap: 0.5rem;">
                    <span style="font-size: 0.75rem; color: var(--text-secondary);">${key}:</span>
                    <span class="score-badge ${scoreClass}">${val.toFixed(2)}</span>
                </div>
            `;
        }
        
        const actionHtml = row.trace_url 
            ? `<a href="${row.trace_url}" target="_blank" class="trace-link-btn">Inspect Trace</a>`
            : `<span style="color: var(--text-muted); font-size:0.8rem;">No Tracing Connection</span>`;
            
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td style="font-weight: 500; font-size: 0.85rem; max-width: 200px; overflow-wrap: break-word;">${row.input}</td>
            <td style="font-size: 0.85rem; max-width: 250px; color: var(--text-secondary); overflow-wrap: break-word;">${row.output}</td>
            <td style="min-width: 150px;">${scoresHtml}</td>
            <td>${actionHtml}</td>
        `;
        tableBody.appendChild(tr);
    });
}

// ==============================================================================
// 5. Live Telemetry Project Runs Integration
// ==============================================================================

async function fetchRecentRuns() {
    const tableBody = document.getElementById('telemetryRunsBody');
    const refreshBtn = document.getElementById('refreshTelemetryBtn');
    
    if (refreshBtn) refreshBtn.disabled = true;
    
    try {
        const response = await fetch(`${API_BASE}/recent-runs`);
        const data = await response.json();
        
        tableBody.innerHTML = '';
        
        if (!data.runs || data.runs.length === 0) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="7" style="text-align: center; color: var(--text-muted); padding: 5rem 0;">
                        No recent traces found in project. Run an agent or config API keys.
                    </td>
                </tr>
            `;
            return;
        }
        
        data.runs.forEach(run => {
            const tr = document.createElement('tr');
            
            const duration = run.execution_time_seconds !== null ? `${run.execution_time_seconds}s` : 'N/A';
            const statusClass = run.status.toLowerCase() === 'success' || run.status.toLowerCase() === 'completed' ? 'success' : 'failed';
            const statusText = run.status.toUpperCase();
            
            const actionHtml = run.trace_url
                ? `<a href="${run.trace_url}" target="_blank" class="trace-link-btn">
                     View
                     <svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor"><path d="M19 19H5V5h7V3H5c-1.11 0-2 .9-2 2v14c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2v-7h-2v7zM14 3v2h3.59l-9.83 9.83 1.41 1.41L19 6.41V10h2V3h-7z"/></svg>
                   </a>`
                : `<span style="color: var(--text-muted); font-size: 0.8rem;">Offline</span>`;

            tr.innerHTML = `
                <td style="font-family: var(--font-mono); font-size: 0.8rem; color: var(--text-secondary);">${run.timestamp || 'Just Now'}</td>
                <td style="font-weight: 600; font-size: 0.85rem;">${run.name}</td>
                <td><span class="badge-runtype">${run.run_type}</span></td>
                <td style="max-width: 300px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 0.85rem; color: var(--text-secondary);" title="${run.topic}">
                    ${run.topic || 'N/A'}
                </td>
                <td style="font-family: var(--font-mono); font-size: 0.85rem; color: var(--accent-secondary);">${duration}</td>
                <td><span class="status-indicator-tag ${statusClass}">${statusText}</span></td>
                <td>${actionHtml}</td>
            `;
            tableBody.appendChild(tr);
        });
    } catch (err) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="7" style="text-align: center; color: var(--danger); padding: 5rem 0;">
                    Failed to sync project logs: ${err.message}
                </td>
            </tr>
        `;
    } finally {
        if (refreshBtn) refreshBtn.disabled = false;
    }
}

// ==============================================================================
// Helper Utilities
// ==============================================================================

function delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function markdownToHtml(md) {
    if (!md) return '';
    // Basic formatting translator for preview logs
    let html = md
        .replace(/### (.*)/g, '<h4 style="color:#fff; margin-top:0.75rem; margin-bottom:0.25rem;">$1</h4>')
        .replace(/#### (.*)/g, '<h5 style="color:var(--accent-primary); margin-top:0.5rem; margin-bottom:0.25rem;">$1</h5>')
        .replace(/\*\*([^*]+)\*\*/g, '<strong style="color:#fff;">$1</strong>')
        .replace(/`([^`]+)`/g, '<code style="background:rgba(255,255,255,0.06); padding:0.1rem 0.3rem; border-radius:4px; font-family:var(--font-mono); font-size:0.8rem;">$1</code>')
        .replace(/- (.*)/g, '<li style="margin-left:1rem; margin-bottom:0.25rem;">$1</li>');
        
    return html;
}
