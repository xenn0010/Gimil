# Autonomous Repo Agent - Quick Start

## TL;DR

```bash
# Run the full demo
./run_full_demo.sh

# Or step by step:
python3 demo_setup_test_repo.py        # Creates buggy repo
python3 demo_autonomous_repo_agent.py  # Agent fixes it autonomously
```

## What It Does

**Input:** Repository with failing tests
**Output:** Fixed code + passing tests + Pull Request

The agent:
1. Clones the repo
2. Reads the issue/bug
3. Fixes the code
4. Runs tests
5. Iterates until ALL tests pass
6. Creates a PR

**All autonomously. No human intervention.**

## Setup (30 seconds)

```bash
# 1. Add GitHub token to .env (optional, for PR creation)
echo "GITHUB_TOKEN=ghp_your_token_here" >> .env

# 2. Run demo
./run_full_demo.sh
```

## Real World Usage

### Fix a GitHub Issue

```bash
# Set your repository and issue
export TARGET_REPO=https://github.com/yourorg/yourrepo
export ISSUE_NUMBER=42
export GITHUB_TOKEN=ghp_xxx

# Run agent
python3 demo_autonomous_repo_agent.py
```

### What Happens

```
Agent: Cloning repository...
Agent: Reading issue #42...
Agent: Found bug in api.py line 34
Agent: Fixing input validation...
Agent: Running tests... FAILED
Agent: Ah, need to add email check too...
Agent: Running tests... FAILED
Agent: One more fix needed...
Agent: Running tests... PASSED ✓
Agent: Committing fix...
Agent: Creating PR #43...
Done!
```

## Architecture

```
You → Agent → [Clone → Analyze → Fix → Test → Loop until pass] → PR
```

The agent has **47 tools**:
- Git operations (clone, commit, push)
- GitHub operations (PR creation, issue reading)
- File operations (read, write, search)
- Code execution (run tests, run Python)
- And more...

## Key Features

✅ **Fully Autonomous** - No supervision needed
✅ **Test-Driven** - Won't stop until tests pass
✅ **GitHub Native** - Creates proper PRs
✅ **Iterative** - Keeps debugging until success
✅ **Safe** - Creates PRs, doesn't auto-merge

## Examples Included

| Demo | What It Does |
|------|-------------|
| `run_full_demo.sh` | Complete workflow with test repo |
| `demo_autonomous_repo_agent.py` | Main autonomous agent |
| `demo_setup_test_repo.py` | Creates test repo with bugs |
| `demo_self_healing.py` | Simple self-healing example |
| `demo_self_healing_ide.py` | Complex multi-bug example |

## Workflow Comparison

**Traditional Developer:**
```
1. Clone repo (manual)
2. Read issue (manual)
3. Find bug (manual)
4. Fix code (manual)
5. Run tests (manual)
6. Tests fail
7. Debug (manual)
8. Run tests again (manual)
9. Tests fail again
10. Debug more (manual)
...eventually...
N. Tests pass
N+1. Commit (manual)
N+2. Push (manual)
N+3. Create PR (manual)
```

**Gimil Agent:**
```
1. agent.run(mission)
   → [All of the above happens autonomously]
   → PR created
```

## What Makes This Special

**It's not just automation - it's AUTONOMOUS:**

- ❌ **Automation**: "Run these steps"
- ✅ **Autonomous**: "Fix this issue" (figures out the steps)

**It doesn't give up:**

```python
while not tests_passing:
    read_error()
    fix_bug()
    run_tests()
# Only exits when success
```

## Configuration

Minimal `.env`:
```bash
# Required
POSTGRES_CONNECTION_STRING=postgresql://...
FDE_MASTER_KEY=your-secret

# Optional (for GitHub integration)
GITHUB_TOKEN=ghp_xxx
GITHUB_USERNAME=yourname
```

## Real-World Use Cases

### 1. Automated Bug Fixes
```bash
# Every night: Fix all "good first issue" bugs
for issue in $(gh issue list --label "good first issue"); do
    ISSUE_NUMBER=$issue python3 demo_autonomous_repo_agent.py
done
```

### 2. Dependency Updates
```python
mission = """
Update all dependencies in package.json
Run tests to ensure nothing breaks
Fix any breaking changes
Create PR when tests pass
"""
```

### 3. Code Migration
```python
mission = """
Migrate all API endpoints from Express to Fastify
Update tests accordingly
Ensure 100% test coverage
Create PR when ready
"""
```

### 4. Security Fixes
```python
mission = """
Fix security vulnerability in CVE-2024-1234
Update affected dependencies
Run security scan
Create PR with security report
"""
```

## Troubleshooting

**"No module named 'src'"**
```bash
cd fde_agent
python3 demo_autonomous_repo_agent.py
```

**"gh: command not found"**
```bash
brew install gh  # macOS
# or
sudo apt install gh  # Linux
```

**"Tests timeout"**
- Increase timeout in config
- Agent is working - just needs more time
- Check logs to see progress

**Agent gets stuck in loop**
- Check recursion_limit (default 25)
- Some bugs need > 25 iterations
- Increase in agent.run_streaming(config={"recursion_limit": 50})

## Next Steps

1. ✅ Run the demo: `./run_full_demo.sh`
2. ✅ Read full docs: `AUTONOMOUS_AGENT.md`
3. ✅ Try with your repo
4. ✅ Set up GitHub token for PR creation
5. ✅ Add deployment webhooks
6. ✅ Integrate with CI/CD

## Support

- Full documentation: `AUTONOMOUS_AGENT.md`
- Architecture details: `README.md`
- Examples: `demo_*.py` files

## License

MIT

---

**Built with:**
- AMD MI300X GPU (Vision AI + Code World Model)
- LangGraph (Autonomous reasoning)
- 47 specialized tools
- Test-driven iteration
- Never-give-up attitude 🚀
