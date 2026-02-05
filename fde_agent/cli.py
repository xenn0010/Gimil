#!/usr/bin/env python3
"""
FDE Agent CLI - Command-line interface for the autonomous agent

Usage:
    fde run "Fix the bug in main.py"
    fde run --stream "Review the code"
    fde api start
    fde templates list
    fde templates run fix-github-issue
"""

import argparse
import sys
import json


def cmd_run(args):
    """Run a mission"""
    from sdk import Agent

    agent = Agent(cwm_url=args.cwm_url)
    result = agent.run(args.mission, stream=args.stream)

    if args.json:
        print(json.dumps({
            "status": result.status.value,
            "result": result.result,
            "duration": result.duration_seconds,
            "logs": result.logs
        }, indent=2))
    else:
        print(f"\n{'='*60}")
        print(f"Status: {result.status.value}")
        print(f"Duration: {result.duration_seconds:.1f}s")
        print(f"{'='*60}")
        print(result.result or result.error)

    return 0 if result.success else 1


def cmd_api(args):
    """Start the API server"""
    if args.action == "start":
        import uvicorn
        uvicorn.run(
            "api:app",
            host=args.host,
            port=args.port,
            reload=args.reload
        )
    else:
        print(f"Unknown action: {args.action}")
        return 1
    return 0


def cmd_templates(args):
    """Manage templates"""
    from sdk import Agent, Mission

    if args.action == "list":
        templates = {
            "fix-github-issue": "Find and fix a GitHub issue, create PR",
            "code-review": "Review code in a repository",
            "add-tests": "Add unit tests for a file",
            "refactor": "Refactor code to improve quality",
            "fix-bug": "Fix a specific bug"
        }
        print("Available templates:")
        for name, desc in templates.items():
            print(f"  {name:20} - {desc}")

    elif args.action == "run":
        agent = Agent(cwm_url=args.cwm_url)

        if args.template == "fix-github-issue":
            result = agent.run(Mission.fix_github_issue(), stream=True)
        elif args.template == "code-review":
            if not args.path:
                print("Error: --path required for code-review")
                return 1
            result = agent.run(Mission.code_review(args.path), stream=True)
        elif args.template == "add-tests":
            if not args.path:
                print("Error: --path required for add-tests")
                return 1
            result = agent.run(Mission.add_tests(args.path), stream=True)
        elif args.template == "refactor":
            if not args.path:
                print("Error: --path required for refactor")
                return 1
            result = agent.run(Mission.refactor(args.path), stream=True)
        else:
            print(f"Unknown template: {args.template}")
            return 1

        print(f"\nResult: {result.status.value}")
        return 0 if result.success else 1

    return 0


def cmd_health(args):
    """Check API health"""
    from sdk import FDEClient

    client = FDEClient(args.api_url)
    try:
        health = client.health()
        print(f"API Status: {health['status']}")
        print(f"CWM Status: {health['cwm_status']}")
        print(f"CWM URL: {health['cwm_url']}")
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1


def main():
    parser = argparse.ArgumentParser(
        description="FDE Agent - Autonomous coding agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  fde run "List files in /tmp"
  fde run --stream "Fix the bug in main.py"
  fde api start --port 8000
  fde templates list
  fde templates run code-review --path /path/to/repo
        """
    )

    parser.add_argument(
        "--cwm-url",
        default="http://165.245.133.196:8080",
        help="CWM server URL"
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # run command
    run_parser = subparsers.add_parser("run", help="Run a mission")
    run_parser.add_argument("mission", help="Mission to execute")
    run_parser.add_argument("--stream", "-s", action="store_true", help="Stream output")
    run_parser.add_argument("--json", "-j", action="store_true", help="JSON output")
    run_parser.set_defaults(func=cmd_run)

    # api command
    api_parser = subparsers.add_parser("api", help="API server commands")
    api_parser.add_argument("action", choices=["start"], help="Action")
    api_parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    api_parser.add_argument("--port", "-p", type=int, default=8000, help="Port")
    api_parser.add_argument("--reload", "-r", action="store_true", help="Auto-reload")
    api_parser.set_defaults(func=cmd_api)

    # templates command
    templates_parser = subparsers.add_parser("templates", help="Mission templates")
    templates_parser.add_argument("action", choices=["list", "run"], help="Action")
    templates_parser.add_argument("template", nargs="?", help="Template name (for run)")
    templates_parser.add_argument("--path", help="Path for templates that need it")
    templates_parser.set_defaults(func=cmd_templates)

    # health command
    health_parser = subparsers.add_parser("health", help="Check API health")
    health_parser.add_argument("--api-url", default="http://localhost:8000", help="API URL")
    health_parser.set_defaults(func=cmd_health)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
