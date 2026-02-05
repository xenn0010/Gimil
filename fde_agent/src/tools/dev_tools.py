"""
Developer Workflow Tools for FDE Agent
Git, GitHub, Code Execution, IDE, Docker, HTTP
Everything a Forward Deployed Engineer needs.
"""

from langchain_core.tools import tool
import subprocess
import os
import json
from typing import Optional

# Max output size to prevent context overflow
MAX_OUTPUT = 8000


# ============================================================================
# FILE TOOLS (with truncation)
# ============================================================================

@tool
def read_file(file_path: str) -> str:
    """
    Read a file's contents. Automatically truncates large files to prevent context overflow.

    Args:
        file_path: Path to the file to read
    """
    try:
        with open(file_path, 'r') as f:
            content = f.read()
        if len(content) > MAX_OUTPUT:
            return content[:MAX_OUTPUT] + f"\n\n... [TRUNCATED - {len(content)} total chars. File too large, showing first {MAX_OUTPUT}]"
        return content
    except Exception as e:
        return f"Error reading file: {e}"


@tool
def write_file(file_path: str, content: str) -> str:
    """
    Write content to a file. Creates parent directories if needed.

    Args:
        file_path: Path to the file to write
        content: Content to write to the file
    """
    try:
        # Create parent directories if needed
        parent_dir = os.path.dirname(file_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)

        with open(file_path, 'w') as f:
            f.write(content)
        return f"Successfully wrote {len(content)} chars to {file_path}"
    except Exception as e:
        return f"Error writing file: {e}"


@tool
def list_directory(directory_path: str) -> str:
    """
    List contents of a directory.

    Args:
        directory_path: Path to the directory to list
    """
    try:
        entries = os.listdir(directory_path)
        result = []
        for entry in sorted(entries):
            full_path = os.path.join(directory_path, entry)
            if os.path.isdir(full_path):
                result.append(f"📁 {entry}/")
            else:
                size = os.path.getsize(full_path)
                result.append(f"📄 {entry} ({size} bytes)")

        output = f"Contents of {directory_path}:\n" + "\n".join(result)
        if len(output) > MAX_OUTPUT:
            output = output[:MAX_OUTPUT] + "\n... [TRUNCATED]"
        return output
    except Exception as e:
        return f"Error listing directory: {e}"


@tool
def edit_file(file_path: str, old_text: str, new_text: str) -> str:
    """
    Replace text in a file. Use this for targeted edits instead of rewriting the whole file.

    Args:
        file_path: Path to the file to edit
        old_text: The exact text to find and replace
        new_text: The new text to replace it with
    """
    try:
        with open(file_path, 'r') as f:
            content = f.read()

        if old_text not in content:
            return f"Error: Could not find the text to replace in {file_path}"

        new_content = content.replace(old_text, new_text, 1)  # Replace first occurrence

        with open(file_path, 'w') as f:
            f.write(new_content)

        return f"Successfully edited {file_path}"
    except Exception as e:
        return f"Error editing file: {e}"


# ============================================================================
# GIT TOOLS
# ============================================================================

@tool
def git_status(repo_path: str = ".") -> str:
    """
    Get git repository status.

    Args:
        repo_path: Path to repository (default current directory)
    """
    try:
        result = subprocess.run(
            ["git", "status", "--short"],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return result.stdout or "Working tree clean"
    except Exception as e:
        return f"Error: {e}"


@tool
def git_diff(repo_path: str = ".", file_path: Optional[str] = None) -> str:
    """
    Show git diff (unstaged changes).

    Args:
        repo_path: Path to repository
        file_path: Specific file to diff (optional)
    """
    try:
        cmd = ["git", "diff"]
        if file_path:
            cmd.append(file_path)
        result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True)
        output = result.stdout
        if len(output) > 5000:
            output = output[:5000] + f"\n... (truncated, {len(output)} total chars)"
        return output or "No changes"
    except Exception as e:
        return f"Error: {e}"


@tool
def git_add(repo_path: str, files: str) -> str:
    """
    Stage files for commit.

    Args:
        repo_path: Path to repository
        files: Files to add (space-separated, or "." for all)
    """
    try:
        file_list = files.split()
        result = subprocess.run(
            ["git", "add"] + file_list,
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return f"Staged: {files}"
    except Exception as e:
        return f"Error: {e}"


@tool
def git_commit(repo_path: str, message: str) -> str:
    """
    Create a git commit.

    Args:
        repo_path: Path to repository
        message: Commit message
    """
    try:
        result = subprocess.run(
            ["git", "commit", "-m", message],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return result.stdout
    except Exception as e:
        return f"Error: {e}"


@tool
def git_push(repo_path: str, remote: str = "origin", branch: Optional[str] = None) -> str:
    """
    Push commits to remote repository.

    Args:
        repo_path: Path to repository
        remote: Remote name (default: origin)
        branch: Branch name (default: current branch)
    """
    try:
        cmd = ["git", "push", remote]
        if branch:
            cmd.append(branch)
        result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return result.stdout or "Push successful"
    except Exception as e:
        return f"Error: {e}"


@tool
def git_pull(repo_path: str, remote: str = "origin", branch: Optional[str] = None) -> str:
    """
    Pull changes from remote repository.

    Args:
        repo_path: Path to repository
        remote: Remote name (default: origin)
        branch: Branch name (optional)
    """
    try:
        cmd = ["git", "pull", remote]
        if branch:
            cmd.append(branch)
        result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return result.stdout
    except Exception as e:
        return f"Error: {e}"


@tool
def git_branch(repo_path: str, branch_name: Optional[str] = None, switch: bool = False) -> str:
    """
    List branches or create/switch to a branch.
    Creates new branch and switches to it by default.

    Args:
        repo_path: Path to repository
        branch_name: Name of branch to create/switch (optional)
        switch: If True, switch to existing branch instead of creating new one
    """
    try:
        if not branch_name:
            # List branches
            result = subprocess.run(
                ["git", "branch", "-a"],
                cwd=repo_path,
                capture_output=True,
                text=True
            )
            return result.stdout

        if switch:
            # Switch to existing branch
            result = subprocess.run(
                ["git", "checkout", branch_name],
                cwd=repo_path,
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                return f"Error: {result.stderr}"
            return f"Switched to branch {branch_name}"
        else:
            # Create new branch AND switch to it
            result = subprocess.run(
                ["git", "checkout", "-b", branch_name],
                cwd=repo_path,
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                # Maybe branch exists, try switching
                result2 = subprocess.run(
                    ["git", "checkout", branch_name],
                    cwd=repo_path,
                    capture_output=True,
                    text=True
                )
                if result2.returncode != 0:
                    return f"Error: {result.stderr}"
                return f"Branch {branch_name} exists, switched to it"
            return f"Created and switched to branch {branch_name}"
    except Exception as e:
        return f"Error: {e}"


@tool
def git_log(repo_path: str, limit: int = 10) -> str:
    """
    Show recent commit history.

    Args:
        repo_path: Path to repository
        limit: Number of commits to show (default 10)
    """
    try:
        result = subprocess.run(
            ["git", "log", f"-{limit}", "--oneline"],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        return result.stdout or "No commits"
    except Exception as e:
        return f"Error: {e}"


@tool
def git_clone(repo_url: str, target_dir: Optional[str] = None) -> str:
    """
    Clone a git repository.

    Args:
        repo_url: URL of repository to clone
        target_dir: Directory to clone into (optional)
    """
    try:
        cmd = ["git", "clone", repo_url]
        if target_dir:
            cmd.append(target_dir)
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return f"Cloned {repo_url}"
    except Exception as e:
        return f"Error: {e}"


# ============================================================================
# GITHUB CLI TOOLS
# ============================================================================

@tool
def gh_create_pr(repo_path: str, title: str, body: str, base: str = "main") -> str:
    """
    Create a GitHub Pull Request using gh CLI.

    Args:
        repo_path: Path to repository
        title: PR title
        body: PR description
        base: Base branch (default: main)
    """
    try:
        result = subprocess.run(
            ["gh", "pr", "create", "--title", title, "--body", body, "--base", base],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return result.stdout
    except FileNotFoundError:
        return "Error: gh CLI not installed. Install with: brew install gh"
    except Exception as e:
        return f"Error: {e}"


@tool
def gh_list_prs(repo_path: str, state: str = "open") -> str:
    """
    List GitHub Pull Requests.

    Args:
        repo_path: Path to repository
        state: PR state - open, closed, merged, or all (default: open)
    """
    try:
        result = subprocess.run(
            ["gh", "pr", "list", "--state", state],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        return result.stdout or f"No {state} PRs"
    except FileNotFoundError:
        return "Error: gh CLI not installed"
    except Exception as e:
        return f"Error: {e}"


@tool
def gh_view_pr(repo_path: str, pr_number: int) -> str:
    """
    View details of a GitHub Pull Request.

    Args:
        repo_path: Path to repository
        pr_number: PR number
    """
    try:
        result = subprocess.run(
            ["gh", "pr", "view", str(pr_number)],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        return result.stdout
    except Exception as e:
        return f"Error: {e}"


@tool
def gh_list_issues(repo_path: str, state: str = "open") -> str:
    """
    List GitHub Issues.

    Args:
        repo_path: Path to repository
        state: Issue state - open, closed, or all (default: open)
    """
    try:
        result = subprocess.run(
            ["gh", "issue", "list", "--state", state],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        return result.stdout or f"No {state} issues"
    except Exception as e:
        return f"Error: {e}"


@tool
def gh_fork(repo_url: str, clone_dir: Optional[str] = None) -> str:
    """
    Fork a GitHub repository and optionally clone it locally.
    Use this before making changes to repos you don't own.

    Args:
        repo_url: GitHub repository URL (e.g., https://github.com/owner/repo)
        clone_dir: Directory to clone into (optional, defaults to repo name in /tmp)
    """
    try:
        # Extract owner/repo from URL
        parts = repo_url.rstrip('/').split('/')
        repo_name = parts[-1].replace('.git', '')
        owner_repo = f"{parts[-2]}/{repo_name}"

        # Fork the repo
        result = subprocess.run(
            ["gh", "repo", "fork", owner_repo, "--clone=false"],
            capture_output=True,
            text=True
        )

        if result.returncode != 0 and "already exists" not in result.stderr:
            return f"Error forking: {result.stderr}"

        # Get the authenticated user's fork URL
        user_result = subprocess.run(
            ["gh", "api", "user", "-q", ".login"],
            capture_output=True,
            text=True
        )
        username = user_result.stdout.strip()
        fork_url = f"https://github.com/{username}/{repo_name}"

        # Clone if directory specified
        if clone_dir:
            clone_result = subprocess.run(
                ["git", "clone", fork_url, clone_dir],
                capture_output=True,
                text=True
            )
            if clone_result.returncode != 0:
                return f"Forked to {fork_url} but clone failed: {clone_result.stderr}"

            # Add upstream remote
            subprocess.run(
                ["git", "remote", "add", "upstream", repo_url],
                cwd=clone_dir,
                capture_output=True
            )
            return f"Forked and cloned to {clone_dir}. Fork URL: {fork_url}"

        return f"Forked successfully. Fork URL: {fork_url}"
    except FileNotFoundError:
        return "Error: gh CLI not installed. Install with: brew install gh"
    except Exception as e:
        return f"Error: {e}"


# ============================================================================
# CODE EXECUTION TOOLS
# ============================================================================

@tool
def run_python(code: str, timeout: int = 30) -> str:
    """
    Execute Python code and return output.

    Args:
        code: Python code to execute
        timeout: Timeout in seconds (default 30)
    """
    import tempfile
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            script_path = f.name

        result = subprocess.run(
            ["python3", script_path],
            capture_output=True,
            text=True,
            timeout=timeout
        )

        os.unlink(script_path)

        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]: {result.stderr}"
        if result.returncode != 0:
            output += f"\n[exit code]: {result.returncode}"

        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Timeout after {timeout}s"
    except Exception as e:
        return f"Error: {e}"


@tool
def run_node(code: str, timeout: int = 30) -> str:
    """
    Execute Node.js code and return output.

    Args:
        code: JavaScript code to execute
        timeout: Timeout in seconds (default 30)
    """
    import tempfile
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write(code)
            script_path = f.name

        result = subprocess.run(
            ["node", script_path],
            capture_output=True,
            text=True,
            timeout=timeout
        )

        os.unlink(script_path)

        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]: {result.stderr}"

        return output or "(no output)"
    except FileNotFoundError:
        return "Error: Node.js not installed"
    except subprocess.TimeoutExpired:
        return f"Timeout after {timeout}s"
    except Exception as e:
        return f"Error: {e}"


@tool
def run_tests(repo_path: str, test_command: str = "pytest") -> str:
    """
    Run test suite.

    Args:
        repo_path: Path to repository
        test_command: Test command (default: pytest)
    """
    try:
        result = subprocess.run(
            test_command.split(),
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=120
        )
        output = result.stdout
        if result.stderr:
            output += f"\n{result.stderr}"
        if len(output) > 5000:
            output = output[:5000] + f"\n... (truncated)"
        return output
    except subprocess.TimeoutExpired:
        return "Tests timed out after 120s"
    except Exception as e:
        return f"Error: {e}"


# ============================================================================
# IDE TOOLS
# ============================================================================

@tool
def open_in_vscode(path: str) -> str:
    """
    Open file or directory in VS Code.

    Args:
        path: Path to file or directory
    """
    try:
        subprocess.run(["code", path], check=True)
        return f"Opened {path} in VS Code"
    except FileNotFoundError:
        return "Error: VS Code not installed or 'code' command not in PATH"
    except Exception as e:
        return f"Error: {e}"


@tool
def search_codebase(repo_path: str, query: str, file_pattern: str = "*") -> str:
    """
    Search codebase for text pattern using grep.

    Args:
        repo_path: Path to repository
        query: Search query
        file_pattern: File pattern (default: all files)
    """
    try:
        # Use grep for fast search
        result = subprocess.run(
            ["grep", "-r", "-n", "--include", file_pattern, query, repo_path],
            capture_output=True,
            text=True
        )
        output = result.stdout
        if not output:
            return f"No matches for '{query}'"
        if len(output) > 3000:
            lines = output.split('\n')
            output = '\n'.join(lines[:50]) + f"\n... and {len(lines) - 50} more matches"
        return output
    except Exception as e:
        return f"Error: {e}"


# ============================================================================
# DOCKER TOOLS
# ============================================================================

@tool
def docker_build(dockerfile_path: str, tag: str) -> str:
    """
    Build Docker image.

    Args:
        dockerfile_path: Path to directory containing Dockerfile
        tag: Image tag (e.g., myapp:latest)
    """
    try:
        result = subprocess.run(
            ["docker", "build", "-t", tag, dockerfile_path],
            capture_output=True,
            text=True,
            timeout=300
        )
        if result.returncode != 0:
            return f"Build failed: {result.stderr}"
        return f"Built image: {tag}"
    except subprocess.TimeoutExpired:
        return "Build timed out after 5 minutes"
    except FileNotFoundError:
        return "Error: Docker not installed"
    except Exception as e:
        return f"Error: {e}"


@tool
def docker_run(image: str, command: Optional[str] = None, ports: Optional[str] = None) -> str:
    """
    Run Docker container.

    Args:
        image: Docker image name
        command: Command to run in container (optional)
        ports: Port mapping like "8080:80" (optional)
    """
    try:
        cmd = ["docker", "run", "-d"]
        if ports:
            cmd.extend(["-p", ports])
        cmd.append(image)
        if command:
            cmd.extend(command.split())

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        container_id = result.stdout.strip()
        return f"Started container: {container_id[:12]}"
    except Exception as e:
        return f"Error: {e}"


@tool
def docker_ps() -> str:
    """
    List running Docker containers.
    """
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "table {{.ID}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"],
            capture_output=True,
            text=True
        )
        return result.stdout or "No running containers"
    except Exception as e:
        return f"Error: {e}"


@tool
def docker_logs(container_id: str, tail: int = 50) -> str:
    """
    Get Docker container logs.

    Args:
        container_id: Container ID or name
        tail: Number of lines to show (default 50)
    """
    try:
        result = subprocess.run(
            ["docker", "logs", "--tail", str(tail), container_id],
            capture_output=True,
            text=True
        )
        return result.stdout or result.stderr or "(no logs)"
    except Exception as e:
        return f"Error: {e}"


@tool
def docker_stop(container_id: str) -> str:
    """
    Stop Docker container.

    Args:
        container_id: Container ID or name
    """
    try:
        result = subprocess.run(
            ["docker", "stop", container_id],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return f"Stopped container: {container_id}"
    except Exception as e:
        return f"Error: {e}"


# ============================================================================
# HTTP / API TOOLS
# ============================================================================

@tool
def http_get(url: str, headers: Optional[str] = None) -> str:
    """
    Make HTTP GET request.

    Args:
        url: URL to request
        headers: JSON string of headers (optional)
    """
    import httpx
    try:
        headers_dict = json.loads(headers) if headers else {}
        with httpx.Client(timeout=30) as client:
            resp = client.get(url, headers=headers_dict)
            output = f"Status: {resp.status_code}\n"
            output += f"Headers: {dict(resp.headers)}\n\n"
            try:
                output += f"Body: {resp.json()}"
            except:
                body = resp.text
                if len(body) > 1000:
                    body = body[:1000] + "..."
                output += f"Body: {body}"
            return output
    except Exception as e:
        return f"Error: {e}"


@tool
def http_post(url: str, data: str, headers: Optional[str] = None) -> str:
    """
    Make HTTP POST request.

    Args:
        url: URL to request
        data: JSON string of request body
        headers: JSON string of headers (optional)
    """
    import httpx
    try:
        headers_dict = json.loads(headers) if headers else {"Content-Type": "application/json"}
        data_dict = json.loads(data)

        with httpx.Client(timeout=30) as client:
            resp = client.post(url, json=data_dict, headers=headers_dict)
            output = f"Status: {resp.status_code}\n"
            try:
                output += f"Body: {resp.json()}"
            except:
                body = resp.text
                if len(body) > 1000:
                    body = body[:1000] + "..."
                output += f"Body: {body}"
            return output
    except Exception as e:
        return f"Error: {e}"


@tool
def curl_command(command: str) -> str:
    """
    Execute curl command for API testing.

    Args:
        command: Full curl command (e.g., "curl -X GET https://api.example.com")
    """
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]: {result.stderr}"
        if len(output) > 2000:
            output = output[:2000] + "..."
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return "Request timed out after 30s"
    except Exception as e:
        return f"Error: {e}"
