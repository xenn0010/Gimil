"""
Gimil FDE Agent - Web Interface with Code Generation
"""

from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, PlainTextResponse
import subprocess
import os
import json

app = FastAPI(title="Gimil FDE Agent")

DEMO_SCRIPT = os.path.join(os.path.dirname(__file__), "demo_excel_chatgpt.py")
RESULTS_FILE = "/tmp/gimil_result.json"
API_RESULT_FILE = "/tmp/gimil_api_result.json"
CODE_FILE = "/tmp/sales_analysis.py"

html = """
<!DOCTYPE html>
<html>
<head>
    <title>Gimil FDE Agent</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'SF Mono', 'Monaco', 'Consolas', monospace;
            background: #0a0a0f;
            color: #e0e0e0;
            min-height: 100vh;
            padding: 20px;
        }
        .header {
            text-align: center;
            padding: 15px;
            border-bottom: 1px solid #222;
            margin-bottom: 20px;
        }
        h1 {
            font-size: 1.8rem;
            background: linear-gradient(90deg, #00ff88, #00d4ff);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .subtitle { color: #666; margin-top: 5px; font-size: 0.9rem; }

        /* Pipeline */
        .pipeline {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin-bottom: 20px;
            padding: 15px;
            background: #111;
            border-radius: 8px;
            flex-wrap: wrap;
        }
        .step {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 8px 12px;
            background: #1a1a1a;
            border-radius: 20px;
            font-size: 0.8rem;
            transition: all 0.3s;
        }
        .step-icon { font-size: 1.1rem; }
        .step.active {
            background: #00ff88;
            color: #000;
            box-shadow: 0 0 15px rgba(0,255,136,0.4);
        }
        .step.done {
            background: #00d4ff;
            color: #000;
        }
        .arrow { color: #333; }

        /* Controls */
        .controls {
            text-align: center;
            margin-bottom: 20px;
        }
        .btn {
            background: linear-gradient(90deg, #00ff88, #00d4ff);
            border: none;
            padding: 12px 30px;
            font-size: 0.9rem;
            color: #000;
            border-radius: 4px;
            cursor: pointer;
            font-weight: bold;
        }
        .btn:disabled { opacity: 0.5; }
        .status {
            margin-top: 10px;
            padding: 8px;
            background: #1a1a1a;
            border-radius: 4px;
            font-size: 0.85rem;
        }
        .status.running { border-left: 3px solid #ffaa00; }
        .status.success { border-left: 3px solid #00ff88; }

        /* Grid */
        .main {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            max-width: 1600px;
            margin: 0 auto;
        }
        .panel {
            background: #111;
            border: 1px solid #222;
            border-radius: 6px;
            overflow: hidden;
        }
        .panel.full { grid-column: span 2; }
        .panel-header {
            background: #1a1a1a;
            padding: 8px 12px;
            border-bottom: 1px solid #222;
            font-size: 0.85rem;
            color: #888;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .panel-body {
            padding: 12px;
            max-height: 300px;
            overflow-y: auto;
        }
        .panel-body.tall { max-height: 450px; }

        /* Table */
        table { width: 100%; border-collapse: collapse; font-size: 0.75rem; }
        th, td { padding: 6px 8px; border: 1px solid #222; text-align: left; }
        th { background: #1a1a1a; color: #00d4ff; position: sticky; top: 0; }
        tr:nth-child(even) { background: #0d0d0d; }

        /* Code */
        .code {
            background: #0a0a0a;
            padding: 12px;
            border-radius: 4px;
            font-size: 0.75rem;
            white-space: pre;
            overflow-x: auto;
            line-height: 1.4;
        }
        .code .keyword { color: #ff79c6; }
        .code .function { color: #50fa7b; }
        .code .string { color: #f1fa8c; }
        .code .comment { color: #6272a4; }
        .code .number { color: #bd93f9; }

        /* Results */
        .result-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
        }
        .result-card {
            background: #1a1a1a;
            padding: 12px;
            border-radius: 4px;
            text-align: center;
        }
        .result-card .label { color: #666; font-size: 0.75rem; margin-bottom: 5px; }
        .result-card .value { color: #00ff88; font-size: 1.1rem; font-weight: bold; }
        .result-card.highlight { border: 1px solid #00ff88; }

        /* Screenshot */
        .screenshot { max-width: 100%; border-radius: 4px; }

        /* Insight */
        .insight {
            background: linear-gradient(90deg, rgba(0,255,136,0.1), rgba(0,212,255,0.1));
            border-left: 3px solid #00ff88;
            padding: 12px;
            margin-top: 10px;
            font-size: 0.85rem;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🤖 GIMIL</h1>
        <p class="subtitle">CSV → ChatGPT Analysis → Auto-Generate Code</p>
    </div>

    <div class="pipeline">
        <div class="step" id="step1"><span class="step-icon">📄</span> Create CSV</div>
        <span class="arrow">→</span>
        <div class="step" id="step2"><span class="step-icon">🌐</span> Open ChatGPT</div>
        <span class="arrow">→</span>
        <div class="step" id="step3"><span class="step-icon">📤</span> Send Data</div>
        <span class="arrow">→</span>
        <div class="step" id="step4"><span class="step-icon">🤖</span> Analyze</div>
        <span class="arrow">→</span>
        <div class="step" id="step5"><span class="step-icon">👁️</span> Extract</div>
        <span class="arrow">→</span>
        <div class="step" id="step6"><span class="step-icon">💻</span> Write Code</div>
        <span class="arrow">→</span>
        <div class="step" id="step7"><span class="step-icon">🔌</span> API Ready</div>
    </div>

    <div class="controls">
        <button class="btn" id="runBtn" onclick="runDemo()">▶ RUN DEMO</button>
        <div class="status" id="status">Ready - Click to start</div>
    </div>

    <div class="main">
        <!-- CSV Data -->
        <div class="panel">
            <div class="panel-header">
                <span>📄 Sales Data (15 products, 8 quarters)</span>
                <span style="color:#00d4ff">/tmp/sales_data.csv</span>
            </div>
            <div class="panel-body">
                <table id="csvTable">
                    <tr><th>Product</th><th>Category</th><th>Q1'23</th><th>Q2'23</th><th>Q3'23</th><th>Q4'23</th><th>Q1'24</th><th>Q2'24</th><th>Q3'24</th><th>Q4'24</th></tr>
                    <tr><td>MacBook Pro</td><td>Laptops</td><td>45k</td><td>52k</td><td>48k</td><td>61k</td><td>58k</td><td>63k</td><td>71k</td><td>85k</td></tr>
                    <tr><td>iPhone 15</td><td>Phones</td><td>120k</td><td>135k</td><td>142k</td><td>168k</td><td>155k</td><td>172k</td><td>189k</td><td>215k</td></tr>
                    <tr><td>iPhone 14</td><td>Phones</td><td>95k</td><td>88k</td><td>76k</td><td>65k</td><td>52k</td><td>41k</td><td>33k</td><td>25k</td></tr>
                    <tr><td>AirPods Pro</td><td>Audio</td><td>55k</td><td>61k</td><td>68k</td><td>82k</td><td>78k</td><td>85k</td><td>92k</td><td>105k</td></tr>
                    <tr><td>Vision Pro</td><td>AR/VR</td><td>0</td><td>0</td><td>0</td><td>0</td><td>15k</td><td>28k</td><td>42k</td><td>58k</td></tr>
                    <tr><td>Apple Watch</td><td>Wearables</td><td>42k</td><td>48k</td><td>52k</td><td>65k</td><td>61k</td><td>68k</td><td>75k</td><td>88k</td></tr>
                    <tr><td colspan="10" style="color:#666;text-align:center">... + 9 more products</td></tr>
                </table>
            </div>
        </div>

        <!-- Analysis Results -->
        <div class="panel">
            <div class="panel-header">
                <span>📊 ChatGPT Analysis Results</span>
            </div>
            <div class="panel-body" id="results">
                <div style="color:#666;text-align:center;padding:40px">
                    Run demo to see analysis
                </div>
            </div>
        </div>

        <!-- Generated Code -->
        <div class="panel full">
            <div class="panel-header">
                <span>💻 Auto-Generated Python Code</span>
                <span style="color:#00d4ff">/tmp/sales_analysis.py</span>
            </div>
            <div class="panel-body tall" id="codePanel">
                <div class="code" id="codeDisplay">
<span class="comment"># Code will be generated here after analysis...</span>
<span class="comment"># Gimil will:</span>
<span class="comment">#   1. Send CSV to ChatGPT</span>
<span class="comment">#   2. Get analysis insights</span>
<span class="comment">#   3. Write Python code based on insights</span>
</div>
            </div>
        </div>

        <!-- Screenshot -->
        <div class="panel">
            <div class="panel-header">📸 ChatGPT Response</div>
            <div class="panel-body" id="screenshotPanel">
                <div style="color:#666;text-align:center;padding:30px">Screenshot appears here</div>
            </div>
        </div>

        <!-- API -->
        <div class="panel">
            <div class="panel-header">
                <span>🔌 API Endpoint</span>
                <span style="color:#00ff88">GET /api/analysis</span>
            </div>
            <div class="panel-body">
                <div class="code" style="font-size:0.7rem">{
  <span class="string">"status"</span>: <span class="string">"success"</span>,
  <span class="string">"analysis"</span>: {
    <span class="string">"highest_growth"</span>: <span class="string">"Vision Pro"</span>,
    <span class="string">"growth_pct"</span>: <span class="number">286.7</span>,
    <span class="string">"top_seller"</span>: <span class="string">"iPhone 15"</span>,
    <span class="string">"total_revenue"</span>: <span class="number">924000</span>
  },
  <span class="string">"code_file"</span>: <span class="string">"/tmp/sales_analysis.py"</span>
}</div>
            </div>
        </div>
    </div>

    <script>
        let polling = null;

        async function runDemo() {
            const btn = document.getElementById('runBtn');
            const status = document.getElementById('status');

            btn.disabled = true;
            btn.textContent = '⏳ RUNNING...';
            status.textContent = 'Starting...';
            status.className = 'status running';

            document.querySelectorAll('.step').forEach(s => s.classList.remove('active', 'done'));

            await fetch('/run-demo', { method: 'POST' });
            polling = setInterval(checkStatus, 800);
        }

        async function checkStatus() {
            try {
                const res = await fetch('/status');
                const data = await res.json();

                document.getElementById('status').textContent = data.step;
                updatePipeline(data.step);

                if (data.data?.analysis) showResults(data.data.analysis);
                if (data.data?.code_preview) showCode(data.data.code_preview);

                if (data.status === 'success') {
                    document.getElementById('status').className = 'status success';
                    document.getElementById('runBtn').disabled = false;
                    document.getElementById('runBtn').textContent = '▶ RUN AGAIN';
                    clearInterval(polling);
                    loadScreenshot();
                    loadFullCode();
                }
            } catch (e) {}
        }

        function updatePipeline(step) {
            const mapping = {
                'Creating CSV': 0, 'CSV Created': 0,
                'Opening ChatGPT': 1, 'ChatGPT Ready': 1,
                'Sending Data': 2, 'Data Sent': 2,
                'Analyzing': 3,
                'Capturing': 4, 'Extracting': 4, 'Analysis Complete': 4,
                'Writing Code': 5,
                'Complete': 6
            };

            const idx = mapping[step] ?? -1;
            const steps = document.querySelectorAll('.step');

            steps.forEach((s, i) => {
                s.classList.remove('active', 'done');
                if (i < idx) s.classList.add('done');
                if (i === idx) s.classList.add('active');
            });

            if (step === 'Complete') steps.forEach(s => s.classList.add('done'));
        }

        function showResults(a) {
            document.getElementById('results').innerHTML = `
                <div class="result-grid">
                    <div class="result-card highlight">
                        <div class="label">🚀 Highest Growth</div>
                        <div class="value">${a.highest_growth}</div>
                        <div style="color:#00ff88;font-size:0.8rem">+${a.growth_pct}%</div>
                    </div>
                    <div class="result-card">
                        <div class="label">⭐ Top Seller</div>
                        <div class="value">${a.top_seller}</div>
                    </div>
                    <div class="result-card">
                        <div class="label">💰 Q4 Revenue</div>
                        <div class="value">$${(a.total_revenue/1000).toFixed(0)}K</div>
                    </div>
                    <div class="result-card">
                        <div class="label">📈 Best Category</div>
                        <div class="value">${a.best_category}</div>
                    </div>
                    <div class="result-card">
                        <div class="label">📉 Declining</div>
                        <div class="value" style="color:#ff6b6b">${a.declining_product}</div>
                    </div>
                </div>
                <div class="insight">
                    💡 <strong>Insight:</strong> ${a.key_insight}
                </div>
            `;
        }

        function showCode(preview) {
            document.getElementById('codeDisplay').innerHTML = highlightPython(preview + '\\n...');
        }

        async function loadFullCode() {
            try {
                const res = await fetch('/code');
                const code = await res.text();
                document.getElementById('codeDisplay').innerHTML = highlightPython(code);
            } catch (e) {}
        }

        function highlightPython(code) {
            // Triple quote pattern needs escaping for Python string
            const tripleQuote = '"' + '""';
            const tripleQuoteRegex = new RegExp(tripleQuote + '[\\s\\S]*?' + tripleQuote, 'g');
            return code
                .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
                .replace(/(#.*)/g, '<span class="comment">$1</span>')
                .replace(tripleQuoteRegex, m => '<span class="comment">' + m + '</span>')
                .replace(/\\b(def|class|import|from|return|if|else|for|in|as|with|try|except|print)\\b/g, '<span class="keyword">$1</span>')
                .replace(/\\b(\\d+\\.?\\d*)\\b/g, '<span class="number">$1</span>')
                .replace(/"([^"]*)"/g, '<span class="string">"$1"</span>')
                .replace(/'([^']*)'/g, "<span class='string'>'$1'</span>");
        }

        function loadScreenshot() {
            document.getElementById('screenshotPanel').innerHTML =
                '<img class="screenshot" src="/screenshot?' + Date.now() + '">';
        }
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def home():
    return html

@app.post("/run-demo")
async def run_demo(background_tasks: BackgroundTasks):
    background_tasks.add_task(execute_demo)
    return {"status": "started"}

def execute_demo():
    subprocess.run(["python3", DEMO_SCRIPT], cwd=os.path.dirname(DEMO_SCRIPT))

@app.get("/status")
async def get_status():
    try:
        with open(RESULTS_FILE, 'r') as f:
            return json.load(f)
    except:
        return {"step": "Ready", "status": "idle", "data": {}}

@app.get("/api/analysis")
async def get_analysis():
    """API endpoint for other agents"""
    try:
        with open(API_RESULT_FILE, 'r') as f:
            return json.load(f)
    except:
        return {"status": "not_ready"}

@app.get("/code", response_class=PlainTextResponse)
async def get_code():
    """Get generated Python code"""
    try:
        with open(CODE_FILE, 'r') as f:
            return f.read()
    except:
        return "# No code generated yet"

@app.get("/screenshot")
async def get_screenshot():
    path = "/tmp/chatgpt_response.png"
    if os.path.exists(path):
        return FileResponse(path, media_type="image/png")
    return {"error": "No screenshot"}

if __name__ == "__main__":
    import uvicorn
    print("\n🤖 Gimil FDE Agent")
    print("   http://localhost:8888")
    print("   API: /api/analysis")
    print("   Code: /code\n")
    uvicorn.run(app, host="0.0.0.0", port=8888)
