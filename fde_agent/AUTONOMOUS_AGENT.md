# Autonomous Repo Agent

## Overview

The **Gimil Autonomous Repo Agent** can clone repositories, fix bugs, run tests, and create Pull Requests completely autonomously - just like a human FDE would.

## Full Capabilities

### What It Can Do

✅ **Clone Repositories**
- Clone any public GitHub repo
- Clone private repos with `GITHUB_TOKEN`
- Work in isolated directories

✅ **Analyze Issues**
- Read GitHub issues via `gh issue view`
- Understand requirements
- Plan implementation strategy

✅ **Autonomous Development**
- Create feature branches
- Modify code files
- Add new features
- Fix bugs
- Write tests

✅ **Test-Driven Debugging**
- Run test suites
- Read failure messages
- Debug and iterate until tests pass
- Never give up until everything works

✅ **Git Operations**
- Stage changes
- Commit with descriptive messages
- Push to remote branches
- Follow Git best practices

✅ **Pull Requests**
- Create PRs with `gh pr create`
- Write clear descriptions
- Include test results
- Link to issues with "Closes #123"

✅ **Deployment** (Optional)
- Trigger deployment webhooks
- Monitor deployment status
- Verify production fixes

## How It Works

### The Autonomous Loop

```
1. Clone Repository
   ↓
2. Read Issue/Task
   ↓
3. Analyze Codebase
   ↓
4. Create Branch
   ↓
5. Make Changes
   ↓
6. Run Tests
   ↓
7. IF FAILED: Debug & Fix → Go back to step 5
   ↓
8. Commit Changes
   ↓
9. Push to GitHub
   ↓
10. Create Pull Request
    ↓
11. (Optional) Deploy
```

### Agent Has 47 Tools

**Git Tools:**
- `git_clone`, `git_status`, `git_diff`
- `git_add`, `git_commit`, `git_push`
- `git_branch`, `git_log`, `git_pull`

**GitHub Tools:**
- `gh_create_pr`, `gh_list_prs`, `gh_view_pr`
- `gh_list_issues`

**Code Execution:**
- `run_python`, `run_node`, `run_tests`

**File Operations:**
- `read_file`, `write_file`, `search_codebase`

**IDE Tools:**
- `open_in_vscode`, `open_file`

**And 30+ more tools** for complete development workflow

## Setup

### 1. Environment Variables

Add to `.env`:

```bash
# Required for GitHub operations
GITHUB_TOKEN=ghp_your_token_here
GITHUB_USERNAME=yourusername

# Optional: Deployment webhook
DEPLOY_WEBHOOK_URL=https://your-deployment-service.com/webhook
```

### 2. Get GitHub Token

```bash
# Login to GitHub CLI
gh auth login

# Or create token manually at:
# https://github.com/settings/tokens
# Permissions needed: repo, workflow
```

## Usage

### Demo 1: Fix GitHub Issue

```bash
# Setup test repository
python3 demo_setup_test_repo.py

# Run autonomous agent
python3 demo_autonomous_repo_agent.py
# Select option 1

# Or with environment variables:
TARGET_REPO=/tmp/test_repo_for_agent \
ISSUE_NUMBER=1 \
python3 demo_autonomous_repo_agent.py
```

### Demo 2: Build New Feature

```bash
python3 demo_autonomous_repo_agent.py
# Select option 2
```

### Real GitHub Repository

```bash
# Set environment variables
export TARGET_REPO=https://github.com/yourusername/your-repo
export ISSUE_NUMBER=42
export GITHUB_TOKEN=ghp_your_token

# Run agent
python3 demo_autonomous_repo_agent.py
```

## Example Workflow

### Scenario: Bug Report in GitHub Issue

**Issue #42:**
```
Title: API crashes when creating user without email

Steps to Reproduce:
1. POST /api/users with only name field
2. Server crashes with KeyError: 'email'

Expected: Should return 400 Bad Request
Actual: Server crashes
```

**Agent Execution:**

```bash
$ python3 demo_autonomous_repo_agent.py

🤖 Agent starting autonomous workflow...

🔧 Tool Call: git_clone({"url": "https://github.com/..."})
📋 Tool Result: Cloned to /tmp/repo_workspace

🔧 Tool Call: gh_issue_view({"issue_number": "42"})
📋 Tool Result: [Issue details...]

💭 Agent: I need to add input validation to the create_user endpoint...

🔧 Tool Call: read_file({"file_path": "/tmp/repo_workspace/api.py"})
📋 Tool Result: [Current code...]

🔧 Tool Call: git_branch({"branch_name": "fix-issue-42"})
📋 Tool Result: Created branch fix-issue-42

🔧 Tool Call: write_file({"file_path": "...", "content": "..."})
📋 Tool Result: Wrote fixed code

🔧 Tool Call: run_tests({"repo_path": "/tmp/repo_workspace"})
📋 Tool Result: FAILED - test_create_user_missing_email

💭 Agent: Test is still failing, need to add more validation...

🔧 Tool Call: write_file({...})
📋 Tool Result: Updated validation logic

🔧 Tool Call: run_tests({"repo_path": "/tmp/repo_workspace"})
📋 Tool Result: ===== 8 passed in 2.34s =====

💭 Agent: All tests passing! Committing the fix...

🔧 Tool Call: git_commit({"message": "Fix #42: Add input validation..."})
📋 Tool Result: [fix-issue-42 abc1234] Fix #42...

🔧 Tool Call: git_push({"branch": "fix-issue-42"})
📋 Tool Result: Pushed to origin/fix-issue-42

🔧 Tool Call: gh_create_pr({...})
📋 Tool Result: https://github.com/.../pull/43

✅ AUTONOMOUS WORKFLOW COMPLETE

Pull Request Created: #43
All tests passing ✓
Issue #42 resolved ✓
```

## What Makes This Unique

### 1. **True Autonomy**
- Doesn't ask for help
- Iterates until success
- Never gives up on failing tests

### 2. **Test-Driven**
- Runs tests after every change
- Debugs failures automatically
- Won't create PR until tests pass

### 3. **GitHub Native**
- Uses `gh` CLI like a human would
- Creates proper PRs with descriptions
- Links issues with "Closes #123"

### 4. **Vision AI** (Optional)
- Can SEE IDE errors
- Can click UI elements
- Can navigate visual interfaces

### 5. **Full Development Cycle**
```
Issue → Clone → Branch → Code → Test → Debug → Commit → PR → Deploy
```

## Advanced Usage

### With Real GitHub Repository

```python
from src.core.agent import FDEAgent
from src.core.config import settings

agent = FDEAgent(cwm_url=settings.CWM_URL)

mission = """
Clone https://github.com/myorg/my-api
Fix issue #42 (missing input validation)
Create a PR when tests pass
"""

result = agent.run_streaming(mission, print_output=True)
print(result['final_answer'])
```

### With Deployment

```python
mission = """
1. Clone the repo
2. Fix issue #42
3. Run tests until they pass
4. Create PR
5. If tests pass, trigger deployment:
   POST {settings.DEPLOY_WEBHOOK_URL}
   with payload: {"branch": "fix-issue-42", "tests": "passed"}
6. Monitor deployment status
7. Verify fix in production
"""
```

## Architecture

### Tools Used in Workflow

| Phase | Tools |
|-------|-------|
| Clone | `git_clone` |
| Analysis | `read_file`, `search_codebase`, `gh_issue_view` |
| Branch | `git_branch`, `git_checkout` |
| Development | `write_file`, `read_file` |
| Testing | `run_tests`, `run_python` |
| Debug | `read_file`, `write_file`, `run_tests` (loop) |
| Commit | `git_add`, `git_commit` |
| Push | `git_push` |
| PR | `gh_create_pr` |
| Deploy | `http_post` (webhook) |

### Agent Brain

- **Model**: Code World Model (CWM) on AMD MI300X
- **Framework**: LangGraph ReAct pattern
- **Iteration**: Up to 50 autonomous steps
- **Memory**: Full conversation context

## Comparison

| Feature | Traditional CI/CD | Gimil Agent |
|---------|------------------|-------------|
| Clone repo | ✅ | ✅ |
| Run tests | ✅ | ✅ |
| Read errors | ❌ (just fails) | ✅ (understands errors) |
| Fix bugs | ❌ | ✅ (autonomous) |
| Re-run tests | ✅ | ✅ |
| Debug failures | ❌ | ✅ (iterates until fixed) |
| Create PR | ❌ | ✅ (with description) |
| Deploy | ✅ | ✅ |

**Key Difference**: Traditional CI/CD just RUNS tests. Gimil FIXES them.

## Security

### Safe Practices

✅ **Uses GitHub Token**
- Scoped to specific repos
- Can be revoked anytime
- Standard OAuth flow

✅ **Sandbox Execution**
- Runs in isolated `/tmp` directories
- Can use Docker containers
- No access to host system

✅ **Code Review**
- Creates PRs, doesn't merge
- Humans approve before merge
- All changes are tracked

⚠️ **Important**:
- Store `GITHUB_TOKEN` in `.env` (gitignored)
- Use fine-grained tokens with minimal permissions
- Review agent PRs before merging

## Troubleshooting

### "gh: command not found"
```bash
# Install GitHub CLI
brew install gh  # macOS
# or
sudo apt install gh  # Linux
```

### "Permission denied (publickey)"
```bash
# Set GitHub token
export GITHUB_TOKEN=ghp_your_token
# or add to .env
```

### "Tests timeout"
```python
# Increase timeout in agent initialization
agent = FDEAgent(cwm_url=settings.CWM_URL)
# Tests timeout is configurable in run_tests tool
```

### Agent gets stuck in loop
- Check recursion_limit in agent.run_streaming()
- Default is 25 iterations
- Can increase up to 50 for complex fixes

## Future Enhancements

🚧 **Planned Features:**

- [ ] Multi-repo operations (update dependencies across repos)
- [ ] Auto-resolve merge conflicts
- [ ] Performance testing before PR
- [ ] Security scanning integration
- [ ] Auto-deploy to staging on PR creation
- [ ] Rollback on production errors
- [ ] Integration with Jira/Linear
- [ ] Slack notifications on PR creation

## Examples

See:
- `demo_autonomous_repo_agent.py` - Main autonomous workflow
- `demo_setup_test_repo.py` - Creates test repo with bugs
- `demo_self_healing.py` - Simple self-healing demo
- `demo_self_healing_ide.py` - Advanced debugging demo

## License

MIT
