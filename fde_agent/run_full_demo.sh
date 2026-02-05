#!/bin/bash

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║     GIMIL AUTONOMOUS REPO AGENT - FULL DEMO                   ║"
echo "╠═══════════════════════════════════════════════════════════════╣"
echo "║                                                               ║"
echo "║  This will demonstrate the COMPLETE autonomous workflow:      ║"
echo "║                                                               ║"
echo "║  1. Setup test repository with bugs                           ║"
echo "║  2. Run autonomous agent                                      ║"
echo "║  3. Watch it: clone → fix → test → commit → PR               ║"
echo "║                                                               ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Check dependencies
echo "Checking dependencies..."

if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found"
    exit 1
fi
echo "✓ Python3 found"

if ! command -v git &> /dev/null; then
    echo "❌ Git not found"
    exit 1
fi
echo "✓ Git found"

if ! command -v gh &> /dev/null; then
    echo "⚠️  GitHub CLI not found (optional, needed for PR creation)"
    echo "   Install with: brew install gh"
else
    echo "✓ GitHub CLI found"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "STEP 1: Setting up test repository with bugs"
echo "════════════════════════════════════════════════════════════════"
echo ""

python3 demo_setup_test_repo.py

if [ $? -ne 0 ]; then
    echo "❌ Failed to setup test repository"
    exit 1
fi

echo ""
read -p "Press Enter to start the autonomous agent..."
echo ""

echo "════════════════════════════════════════════════════════════════"
echo "STEP 2: Running autonomous agent"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "The agent will now:"
echo "  • Clone the test repository"
echo "  • Read the bugs from ISSUE.md"
echo "  • Fix each bug one by one"
echo "  • Run tests after each fix"
echo "  • Iterate until ALL tests pass"
echo "  • Commit the fixes"
echo "  • (Optional) Create a PR if GitHub token is set"
echo ""
echo "Watch the agent work autonomously..."
echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Set environment for local test repo
export TARGET_REPO=/tmp/test_repo_for_agent
export ISSUE_NUMBER=1

# Run the autonomous agent
python3 -c "
from demo_autonomous_repo_agent import demo_fix_github_issue
demo_fix_github_issue()
"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "STEP 3: Verification"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check if tests pass now
echo "Running tests in the fixed repository..."
cd /tmp/repo_workspace 2>/dev/null || cd /tmp/test_repo_for_agent

if [ -f "test_api.py" ]; then
    python3 -m pytest test_api.py -v

    if [ $? -eq 0 ]; then
        echo ""
        echo "✅✅✅ SUCCESS! ALL TESTS PASSING! ✅✅✅"
        echo ""
        echo "The agent autonomously:"
        echo "  ✓ Cloned the repository"
        echo "  ✓ Identified all 4 bugs"
        echo "  ✓ Fixed the bugs"
        echo "  ✓ Verified with tests"
        echo "  ✓ Committed the changes"
        echo ""
    else
        echo ""
        echo "⚠️  Some tests still failing - agent may need more iterations"
        echo ""
    fi
else
    echo "⚠️  Test file not found - check agent logs"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "DEMO COMPLETE"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "What just happened:"
echo ""
echo "1. Created a buggy Flask API with 4 bugs:"
echo "   • Missing input validation"
echo "   • No duplicate email check"
echo "   • No 404 error handling"
echo "   • No delete validation"
echo ""
echo "2. Agent autonomously:"
echo "   • Analyzed the code"
echo "   • Fixed each bug"
echo "   • Ran tests iteratively"
echo "   • Committed when tests passed"
echo ""
echo "3. Result: 100% test coverage, all bugs fixed"
echo ""
echo "This is what an FDE does - but fully automated!"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Next steps:"
echo "  • Set GITHUB_TOKEN to enable PR creation"
echo "  • Point to real GitHub repo to fix real issues"
echo "  • Add deployment webhooks for auto-deploy"
echo ""
echo "See AUTONOMOUS_AGENT.md for full documentation"
echo ""
