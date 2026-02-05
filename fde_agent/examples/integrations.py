#!/usr/bin/env python3
"""
Integration examples - embedding FDE Agent into various workflows
"""

import sys
sys.path.insert(0, '..')


# ============================================================================
# 1. GitHub Actions / CI/CD Integration
# ============================================================================

def github_action_integration():
    """
    Use in GitHub Actions to auto-fix issues or review PRs.

    .github/workflows/fde-agent.yml:
    ```yaml
    name: FDE Agent
    on:
      issues:
        types: [labeled]
      pull_request:
        types: [opened]

    jobs:
      auto-fix:
        if: github.event.label.name == 'good-first-issue'
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          - uses: actions/setup-python@v5
            with:
              python-version: '3.11'
          - run: pip install fde-agent
          - run: |
              python << 'EOF'
              from sdk import Agent, Mission

              agent = Agent()
              result = agent.run(Mission.fix_bug(
                  description="${{ github.event.issue.body }}",
                  repo_path="."
              ))

              if result.success:
                  # Create PR with fix
                  import subprocess
                  subprocess.run(["gh", "pr", "create", "--title", "Fix: ${{ github.event.issue.title }}"])
              EOF
    ```
    """
    pass


# ============================================================================
# 2. Slack Bot Integration
# ============================================================================

def slack_bot_example():
    """
    Slack bot that runs FDE Agent missions.

    Requirements: slack-bolt, fde-agent
    """
    example_code = '''
from slack_bolt import App
from sdk import FDEClient

app = App(token="xoxb-your-token")
fde = FDEClient("http://your-fde-api:8000")

@app.command("/fde")
def handle_fde_command(ack, say, command):
    ack()  # Acknowledge the command

    mission = command["text"]
    say(f"Starting mission: {mission}")

    # Run async and notify when done
    job_id = fde.submit(
        mission,
        webhook_url=f"https://your-app.com/slack-webhook/{command['channel_id']}"
    )
    say(f"Job submitted: {job_id}")

@app.event("app_mention")
def handle_mention(event, say):
    text = event["text"]
    if "review" in text.lower():
        result = fde.run("Review the latest commit")
        say(f"Review complete:\\n{result.result}")

if __name__ == "__main__":
    app.start(port=3000)
'''
    print("Slack Bot Example:")
    print(example_code)


# ============================================================================
# 3. FastAPI Middleware Integration
# ============================================================================

def fastapi_middleware_example():
    """
    Add FDE Agent as middleware for auto-debugging.
    """
    example_code = '''
from fastapi import FastAPI, Request
from sdk import Agent
import traceback

app = FastAPI()
agent = Agent()

@app.middleware("http")
async def fde_error_handler(request: Request, call_next):
    try:
        response = await call_next(request)
        return response
    except Exception as e:
        # Auto-debug with FDE Agent
        error_info = f"""
        Error: {str(e)}
        Traceback: {traceback.format_exc()}
        Endpoint: {request.url.path}
        Method: {request.method}
        """

        # Submit to agent for analysis (async)
        agent.submit(f"Analyze this error and suggest a fix: {error_info}")

        raise  # Re-raise the exception

@app.get("/")
async def root():
    return {"status": "ok"}
'''
    print("FastAPI Middleware Example:")
    print(example_code)


# ============================================================================
# 4. Jupyter Notebook Magic
# ============================================================================

def jupyter_magic_example():
    """
    Use FDE Agent in Jupyter notebooks with magic commands.
    """
    example_code = '''
# In your notebook, first run:
# !pip install fde-agent

from IPython.core.magic import register_line_magic, register_cell_magic
from sdk import Agent

agent = Agent()

@register_line_magic
def fde(line):
    """Usage: %fde <mission>"""
    result = agent.run(line, stream=True)
    return result.result

@register_cell_magic
def fde_mission(line, cell):
    """
    Usage:
    %%fde_mission
    Fix the bug in the code below:
    <your code here>
    """
    result = agent.run(cell, stream=True)
    return result.result

# Now in your notebook:
# %fde List all Python files in the current directory

# Or for multi-line:
# %%fde_mission
# Review this code and suggest improvements:
# def foo(x):
#     return x + 1
'''
    print("Jupyter Magic Example:")
    print(example_code)


# ============================================================================
# 5. VS Code Extension Backend
# ============================================================================

def vscode_extension_backend():
    """
    Backend service for a VS Code extension.
    """
    example_code = '''
# vscode_backend.py
from fastapi import FastAPI, WebSocket
from sdk import Agent
import json

app = FastAPI()
agent = Agent()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    while True:
        data = await websocket.receive_text()
        message = json.loads(data)

        if message["type"] == "mission":
            # Stream results back to VS Code
            for log in agent.stream(message["mission"]):
                await websocket.send_json({"type": "log", "data": log})

            result = agent.run(message["mission"])
            await websocket.send_json({
                "type": "result",
                "data": result.result,
                "success": result.success
            })

        elif message["type"] == "quick_fix":
            # Quick fix for selected code
            result = agent.run(f"""
                Fix this code:
                ```
                {message["code"]}
                ```
                Error: {message.get("error", "unknown")}
            """)
            await websocket.send_json({
                "type": "fix",
                "code": result.result
            })
'''
    print("VS Code Extension Backend Example:")
    print(example_code)


# ============================================================================
# 6. Cron Job / Scheduled Tasks
# ============================================================================

def scheduled_tasks_example():
    """
    Run FDE Agent on a schedule for maintenance tasks.
    """
    example_code = '''
# schedule_fde.py
import schedule
import time
from sdk import Agent, Mission

agent = Agent()

def daily_code_review():
    """Review yesterday\'s commits"""
    result = agent.run("""
        Review all commits from the last 24 hours.
        Flag any security issues or code quality problems.
        Send summary to #dev-alerts webhook.
    """)
    print(f"Daily review complete: {result.status}")

def weekly_dependency_check():
    """Check for outdated dependencies"""
    result = agent.run("""
        Check all dependencies in requirements.txt and package.json.
        Identify outdated or vulnerable packages.
        Create a PR to update safe dependencies.
    """)
    print(f"Dependency check complete: {result.status}")

def hourly_test_monitor():
    """Monitor test suite health"""
    result = agent.run("Run the test suite and report any failures")
    if not result.success:
        # Alert if tests are failing
        print(f"TEST ALERT: {result.error}")

# Schedule tasks
schedule.every().day.at("09:00").do(daily_code_review)
schedule.every().monday.at("10:00").do(weekly_dependency_check)
schedule.every().hour.do(hourly_test_monitor)

while True:
    schedule.run_pending()
    time.sleep(60)
'''
    print("Scheduled Tasks Example:")
    print(example_code)


# ============================================================================
# 7. Discord Bot
# ============================================================================

def discord_bot_example():
    """
    Discord bot for coding assistance.
    """
    example_code = '''
import discord
from sdk import Agent

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
agent = Agent()

@client.event
async def on_message(message):
    if message.author == client.user:
        return

    if message.content.startswith("!fde "):
        mission = message.content[5:]
        await message.channel.send(f"Working on: {mission}")

        result = agent.run(mission)

        if result.success:
            # Split long messages
            response = result.result
            for i in range(0, len(response), 1900):
                await message.channel.send(f"```{response[i:i+1900]}```")
        else:
            await message.channel.send(f"Error: {result.error}")

client.run("your-discord-token")
'''
    print("Discord Bot Example:")
    print(example_code)


if __name__ == "__main__":
    print("FDE Agent Integration Examples")
    print("=" * 60)
    print("\nThese are code examples showing how to integrate FDE Agent")
    print("into various platforms and workflows.\n")

    slack_bot_example()
    print("\n" + "=" * 60 + "\n")
    fastapi_middleware_example()
    print("\n" + "=" * 60 + "\n")
    jupyter_magic_example()
