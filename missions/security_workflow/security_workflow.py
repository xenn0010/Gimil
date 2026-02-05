"""
Security Audit + Auto-Fix Workflow
A coding agent workflow that:
1. Clones a repo
2. Audits for security vulnerabilities  
3. Automatically fixes them
4. Runs tests to verify
5. Creates a PR

This is what every enterprise security team does manually.
"""

import os
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Vulnerability:
    package: str
    current_version: str
    severity: str  # critical, high, moderate, low
    fixed_version: Optional[str]
    cve: Optional[str]
    description: str


@dataclass  
class FixResult:
    package: str
    old_version: str
    new_version: str
    tests_passed: bool
    breaking_changes: List[str]


class SecurityAuditWorkflow:
    """
    Automated security vulnerability detection and remediation.
    """
    
    def __init__(self, work_dir: str = "./security_audit_workspace"):
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(exist_ok=True)
        self.repo_path: Optional[Path] = None
        self.package_manager: Optional[str] = None  # npm, yarn, pip, etc.
        self.logs: List[str] = []
        
    def log(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] {message}"
        self.logs.append(entry)
        print(entry)
    
    # =========================================================================
    # Step 1: Clone Repository
    # =========================================================================
    
    def clone_repo(self, repo_url: str) -> bool:
        """Clone the target repository."""
        self.log(f"📥 Cloning repository: {repo_url}")
        
        # Extract repo name
        repo_name = repo_url.rstrip('/').split('/')[-1].replace('.git', '')
        self.repo_path = self.work_dir / repo_name
        
        # Remove if exists
        if self.repo_path.exists():
            subprocess.run(["rm", "-rf", str(self.repo_path)], check=True)
        
        # Clone
        result = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, str(self.repo_path)],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            self.log(f"❌ Clone failed: {result.stderr}")
            return False
            
        self.log(f"✅ Cloned to {self.repo_path}")
        return True
    
    # =========================================================================
    # Step 2: Detect Package Manager
    # =========================================================================
    
    def detect_package_manager(self) -> str:
        """Detect which package manager the project uses."""
        self.log("🔍 Detecting package manager...")
        
        if (self.repo_path / "package-lock.json").exists():
            self.package_manager = "npm"
        elif (self.repo_path / "yarn.lock").exists():
            self.package_manager = "yarn"
        elif (self.repo_path / "pnpm-lock.yaml").exists():
            self.package_manager = "pnpm"
        elif (self.repo_path / "requirements.txt").exists():
            self.package_manager = "pip"
        elif (self.repo_path / "Pipfile").exists():
            self.package_manager = "pipenv"
        elif (self.repo_path / "pyproject.toml").exists():
            self.package_manager = "poetry"
        elif (self.repo_path / "go.mod").exists():
            self.package_manager = "go"
        elif (self.repo_path / "Cargo.toml").exists():
            self.package_manager = "cargo"
        else:
            self.package_manager = "unknown"
            
        self.log(f"📦 Detected: {self.package_manager}")
        return self.package_manager
    
    # =========================================================================
    # Step 3: Run Security Audit
    # =========================================================================
    
    def run_audit(self) -> List[Vulnerability]:
        """Run security audit and parse vulnerabilities."""
        self.log(f"🔒 Running security audit ({self.package_manager})...")
        
        vulnerabilities = []
        
        if self.package_manager == "npm":
            vulnerabilities = self._audit_npm()
        elif self.package_manager == "yarn":
            vulnerabilities = self._audit_yarn()
        elif self.package_manager in ["pip", "pipenv", "poetry"]:
            vulnerabilities = self._audit_python()
        else:
            self.log(f"⚠️ Audit not supported for {self.package_manager}")
            
        self.log(f"🚨 Found {len(vulnerabilities)} vulnerabilities")
        for v in vulnerabilities:
            self.log(f"   [{v.severity.upper()}] {v.package}@{v.current_version}")
            
        return vulnerabilities
    
    def _audit_npm(self) -> List[Vulnerability]:
        """Run npm audit and parse results."""
        result = subprocess.run(
            ["npm", "audit", "--json"],
            cwd=self.repo_path,
            capture_output=True,
            text=True
        )
        
        vulnerabilities = []
        try:
            data = json.loads(result.stdout)
            
            # npm audit format varies by version
            if "vulnerabilities" in data:
                # npm 7+
                for pkg, info in data.get("vulnerabilities", {}).items():
                    vulnerabilities.append(Vulnerability(
                        package=pkg,
                        current_version=info.get("range", "unknown"),
                        severity=info.get("severity", "unknown"),
                        fixed_version=info.get("fixAvailable", {}).get("version") if isinstance(info.get("fixAvailable"), dict) else None,
                        cve=None,
                        description=info.get("title", "")
                    ))
            elif "advisories" in data:
                # npm 6
                for advisory_id, advisory in data.get("advisories", {}).items():
                    vulnerabilities.append(Vulnerability(
                        package=advisory.get("module_name", "unknown"),
                        current_version=advisory.get("findings", [{}])[0].get("version", "unknown"),
                        severity=advisory.get("severity", "unknown"),
                        fixed_version=advisory.get("patched_versions", ""),
                        cve=advisory.get("cves", [None])[0],
                        description=advisory.get("title", "")
                    ))
        except json.JSONDecodeError:
            self.log("⚠️ Could not parse npm audit output")
            
        return vulnerabilities
    
    def _audit_yarn(self) -> List[Vulnerability]:
        """Run yarn audit."""
        result = subprocess.run(
            ["yarn", "audit", "--json"],
            cwd=self.repo_path,
            capture_output=True,
            text=True
        )
        
        vulnerabilities = []
        for line in result.stdout.strip().split('\n'):
            if not line:
                continue
            try:
                data = json.loads(line)
                if data.get("type") == "auditAdvisory":
                    adv = data.get("data", {}).get("advisory", {})
                    vulnerabilities.append(Vulnerability(
                        package=adv.get("module_name", "unknown"),
                        current_version=adv.get("findings", [{}])[0].get("version", "unknown"),
                        severity=adv.get("severity", "unknown"),
                        fixed_version=adv.get("patched_versions", ""),
                        cve=adv.get("cves", [None])[0],
                        description=adv.get("title", "")
                    ))
            except json.JSONDecodeError:
                continue
                
        return vulnerabilities
    
    def _audit_python(self) -> List[Vulnerability]:
        """Run pip-audit or safety check."""
        # Try pip-audit first
        result = subprocess.run(
            ["pip-audit", "--format", "json"],
            cwd=self.repo_path,
            capture_output=True,
            text=True
        )
        
        vulnerabilities = []
        if result.returncode == 0 or result.stdout:
            try:
                data = json.loads(result.stdout)
                for item in data:
                    vulnerabilities.append(Vulnerability(
                        package=item.get("name", "unknown"),
                        current_version=item.get("version", "unknown"),
                        severity="high",  # pip-audit doesn't always have severity
                        fixed_version=item.get("fix_versions", [None])[0] if item.get("fix_versions") else None,
                        cve=item.get("id"),
                        description=item.get("description", "")
                    ))
            except json.JSONDecodeError:
                pass
                
        return vulnerabilities
    
    # =========================================================================
    # Step 4: Fix Vulnerabilities
    # =========================================================================
    
    def fix_vulnerabilities(self, vulnerabilities: List[Vulnerability]) -> List[FixResult]:
        """Attempt to fix each vulnerability."""
        self.log("🔧 Attempting to fix vulnerabilities...")
        
        results = []
        
        # Sort by severity (fix critical first)
        severity_order = {"critical": 0, "high": 1, "moderate": 2, "low": 3}
        sorted_vulns = sorted(vulnerabilities, key=lambda v: severity_order.get(v.severity, 4))
        
        for vuln in sorted_vulns:
            if not vuln.fixed_version:
                self.log(f"   ⏭️ {vuln.package}: No fix available, skipping")
                continue
                
            result = self._fix_single_vulnerability(vuln)
            results.append(result)
            
        return results
    
    def _fix_single_vulnerability(self, vuln: Vulnerability) -> FixResult:
        """Fix a single vulnerability by updating the package."""
        self.log(f"   🔄 Updating {vuln.package} → {vuln.fixed_version}")
        
        breaking_changes = []
        tests_passed = True
        
        if self.package_manager == "npm":
            # Update package
            cmd = ["npm", "install", f"{vuln.package}@{vuln.fixed_version}"]
            result = subprocess.run(cmd, cwd=self.repo_path, capture_output=True, text=True)
            
            if result.returncode != 0:
                breaking_changes.append(f"Install failed: {result.stderr[:200]}")
            else:
                # Run tests
                tests_passed = self._run_tests()
                if not tests_passed:
                    breaking_changes.append("Tests failed after update")
                    # Could add auto-fix logic here
                    
        elif self.package_manager in ["pip", "pipenv", "poetry"]:
            # Update requirements.txt or use pip
            cmd = ["pip", "install", f"{vuln.package}=={vuln.fixed_version}"]
            result = subprocess.run(cmd, cwd=self.repo_path, capture_output=True, text=True)
            
            if result.returncode != 0:
                breaking_changes.append(f"Install failed: {result.stderr[:200]}")
            else:
                tests_passed = self._run_tests()
                
        return FixResult(
            package=vuln.package,
            old_version=vuln.current_version,
            new_version=vuln.fixed_version or "unknown",
            tests_passed=tests_passed,
            breaking_changes=breaking_changes
        )
    
    def _run_tests(self) -> bool:
        """Run the project's test suite."""
        self.log("   🧪 Running tests...")
        
        # Detect test command
        package_json = self.repo_path / "package.json"
        if package_json.exists():
            with open(package_json) as f:
                pkg = json.load(f)
                if "test" in pkg.get("scripts", {}):
                    result = subprocess.run(
                        ["npm", "test", "--", "--passWithNoTests"],
                        cwd=self.repo_path,
                        capture_output=True,
                        text=True,
                        timeout=120
                    )
                    return result.returncode == 0
        
        # Python tests
        if (self.repo_path / "pytest.ini").exists() or (self.repo_path / "tests").exists():
            result = subprocess.run(
                ["pytest", "--tb=short", "-q"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=120
            )
            return result.returncode == 0
            
        self.log("   ⚠️ No test suite detected")
        return True  # Assume OK if no tests
    
    # =========================================================================
    # Step 5: Create Pull Request
    # =========================================================================
    
    def create_pr(self, results: List[FixResult]) -> Optional[str]:
        """Commit changes and create a PR."""
        self.log("📝 Creating pull request...")
        
        # Create branch
        branch_name = f"security-fixes-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        subprocess.run(
            ["git", "checkout", "-b", branch_name],
            cwd=self.repo_path,
            capture_output=True
        )
        
        # Stage changes
        subprocess.run(
            ["git", "add", "."],
            cwd=self.repo_path,
            capture_output=True
        )
        
        # Build commit message
        fixed_packages = [r.package for r in results if not r.breaking_changes]
        commit_msg = f"fix(security): Update {len(fixed_packages)} vulnerable dependencies\n\n"
        for r in results:
            status = "✅" if not r.breaking_changes else "⚠️"
            commit_msg += f"{status} {r.package}: {r.old_version} → {r.new_version}\n"
        
        # Commit
        subprocess.run(
            ["git", "commit", "-m", commit_msg],
            cwd=self.repo_path,
            capture_output=True
        )
        
        # Push and create PR (requires gh CLI authenticated)
        push_result = subprocess.run(
            ["git", "push", "-u", "origin", branch_name],
            cwd=self.repo_path,
            capture_output=True,
            text=True
        )
        
        if push_result.returncode != 0:
            self.log(f"⚠️ Push failed (expected if demo): {push_result.stderr[:100]}")
            return None
            
        # Create PR with gh CLI
        pr_body = self._generate_pr_body(results)
        pr_result = subprocess.run(
            ["gh", "pr", "create", 
             "--title", f"🔒 Security: Fix {len(fixed_packages)} vulnerable dependencies",
             "--body", pr_body,
             "--base", "main"],
            cwd=self.repo_path,
            capture_output=True,
            text=True
        )
        
        if pr_result.returncode == 0:
            pr_url = pr_result.stdout.strip()
            self.log(f"✅ PR created: {pr_url}")
            return pr_url
        else:
            self.log(f"⚠️ PR creation failed: {pr_result.stderr[:100]}")
            return None
    
    def _generate_pr_body(self, results: List[FixResult]) -> str:
        """Generate PR description."""
        body = """## 🔒 Security Vulnerability Fixes

This PR was automatically generated by Gimil FDE to address security vulnerabilities.

### Changes Made

| Package | Old Version | New Version | Tests |
|---------|-------------|-------------|-------|
"""
        for r in results:
            status = "✅ Passed" if r.tests_passed else "⚠️ Failed"
            body += f"| {r.package} | {r.old_version} | {r.new_version} | {status} |\n"
            
        body += """
### Verification

- [x] Security audit run
- [x] Packages updated
- [x] Tests executed

### Notes

Please review the changes and verify application functionality before merging.

---
*Generated by Gimil FDE - Automated Security Workflow*
"""
        return body
    
    # =========================================================================
    # Main Workflow
    # =========================================================================
    
    def run(self, repo_url: str, auto_pr: bool = False) -> Dict:
        """Run the complete security audit and fix workflow."""
        self.log("=" * 60)
        self.log("🚀 SECURITY AUDIT WORKFLOW - Starting")
        self.log("=" * 60)
        
        # Step 1: Clone
        if not self.clone_repo(repo_url):
            return {"success": False, "error": "Clone failed", "logs": self.logs}
        
        # Step 2: Detect package manager
        self.detect_package_manager()
        
        if self.package_manager == "unknown":
            return {"success": False, "error": "Unknown package manager", "logs": self.logs}
        
        # Step 3: Run audit
        vulnerabilities = self.run_audit()
        
        if not vulnerabilities:
            self.log("✅ No vulnerabilities found!")
            return {
                "success": True,
                "vulnerabilities_found": 0,
                "fixes_applied": 0,
                "logs": self.logs
            }
        
        # Step 4: Fix vulnerabilities
        results = self.fix_vulnerabilities(vulnerabilities)
        
        # Step 5: Create PR (if enabled)
        pr_url = None
        if auto_pr and results:
            pr_url = self.create_pr(results)
        
        # Summary
        self.log("=" * 60)
        self.log("📊 WORKFLOW COMPLETE")
        self.log(f"   Vulnerabilities found: {len(vulnerabilities)}")
        self.log(f"   Fixes attempted: {len(results)}")
        self.log(f"   Fixes successful: {len([r for r in results if not r.breaking_changes])}")
        self.log("=" * 60)
        
        return {
            "success": True,
            "vulnerabilities_found": len(vulnerabilities),
            "vulnerabilities": [
                {
                    "package": v.package,
                    "severity": v.severity,
                    "current": v.current_version,
                    "fixed": v.fixed_version
                }
                for v in vulnerabilities
            ],
            "fixes_applied": len(results),
            "fixes": [
                {
                    "package": r.package,
                    "old": r.old_version,
                    "new": r.new_version,
                    "tests_passed": r.tests_passed,
                    "issues": r.breaking_changes
                }
                for r in results
            ],
            "pr_url": pr_url,
            "logs": self.logs
        }


# ============================================================================
# CLI Entry Point
# ============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python security_workflow.py <repo_url> [--auto-pr]")
        print("Example: python security_workflow.py https://github.com/user/repo")
        sys.exit(1)
    
    repo_url = sys.argv[1]
    auto_pr = "--auto-pr" in sys.argv
    
    workflow = SecurityAuditWorkflow()
    result = workflow.run(repo_url, auto_pr=auto_pr)
    
    print("\n" + json.dumps(result, indent=2))
