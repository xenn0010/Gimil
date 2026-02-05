"""
Gimil SDK for Python

Install: pip install gimil
Usage:
    from gimil import Gimil

    gimil = Gimil(api_key="fde_xxx")

    # Report errors automatically
    @gimil.watch
    def my_function():
        ...

    # Or manually
    try:
        risky_operation()
    except Exception as e:
        gimil.report_error(e)
"""

import os
import sys
import json
import traceback
import functools
from typing import Optional, Dict, Any, Callable
from datetime import datetime

try:
    import requests
except ImportError:
    requests = None


class GimilError(Exception):
    """Gimil SDK error"""
    pass


class Gimil:
    """Gimil FDE SDK - Forward Deployed Engineer as a Service"""

    DEFAULT_URL = "https://industrious-skunk-947.convex.site"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        auto_capture: bool = True,
        context: Optional[Dict[str, Any]] = None
    ):
        self.api_key = api_key or os.environ.get("GIMIL_API_KEY")
        if not self.api_key:
            raise GimilError("API key required. Set GIMIL_API_KEY or pass api_key parameter.")

        if not self.api_key.startswith("fde_"):
            raise GimilError("Invalid API key format. Must start with 'fde_'")

        self.base_url = base_url or os.environ.get("GIMIL_URL", self.DEFAULT_URL)
        self.context = context or {}
        self._session = None

        if auto_capture:
            self._install_exception_hook()

    @property
    def session(self):
        if self._session is None:
            if requests is None:
                raise GimilError("requests library required. Install with: pip install requests")
            self._session = requests.Session()
            self._session.headers.update({
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "gimil-python/1.0.0"
            })
        return self._session

    def _install_exception_hook(self):
        """Install global exception handler to auto-report uncaught exceptions"""
        original_hook = sys.excepthook

        def gimil_exception_hook(exc_type, exc_value, exc_tb):
            self.report_error(exc_value, exc_tb=exc_tb)
            original_hook(exc_type, exc_value, exc_tb)

        sys.excepthook = gimil_exception_hook

    def report_error(
        self,
        error: Exception,
        exc_tb=None,
        context: Optional[Dict[str, Any]] = None,
        tags: Optional[list] = None
    ) -> Dict[str, Any]:
        """Report an error to Gimil for analysis and fixing"""

        if exc_tb is None:
            exc_tb = error.__traceback__

        # Extract stack trace
        if exc_tb:
            tb_lines = traceback.format_tb(exc_tb)
            stack_trace = "".join(tb_lines)
        else:
            stack_trace = traceback.format_exc()

        # Build error payload
        payload = {
            "type": "error",
            "error": {
                "type": type(error).__name__,
                "message": str(error),
                "stack_trace": stack_trace,
            },
            "context": {**self.context, **(context or {})},
            "tags": tags or [],
            "timestamp": datetime.utcnow().isoformat(),
            "sdk": "python",
            "sdk_version": "1.0.0"
        }

        return self._send("/integration/report", payload)

    def request_feature(
        self,
        title: str,
        description: str,
        priority: str = "medium",
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Request a new feature from Gimil"""

        payload = {
            "type": "feature_request",
            "feature": {
                "title": title,
                "description": description,
                "priority": priority
            },
            "context": {**self.context, **(context or {})},
            "timestamp": datetime.utcnow().isoformat(),
            "sdk": "python"
        }

        return self._send("/integration/feature", payload)

    def run_mission(
        self,
        objective: str,
        payload: Optional[Dict[str, Any]] = None,
        integration_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Run a Gimil mission (FDE task)"""

        body = {
            "objective": objective,
            "payload": payload or {}
        }

        if integration_id:
            body["integrationId"] = integration_id

        return self._send("/integration/run", body)

    def get_status(self, run_id: str) -> Dict[str, Any]:
        """Get status of a Gimil run"""
        return self._send("/integration/status", {"runId": run_id})

    def _send(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send request to Gimil API"""
        url = f"{self.base_url}{endpoint}"

        try:
            response = self.session.post(url, json=data, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            # Don't throw on reporting errors - just log
            print(f"[Gimil] Failed to send to {endpoint}: {e}")
            return {"error": str(e), "sent": False}

    def watch(self, func: Callable) -> Callable:
        """Decorator to automatically report errors from a function"""

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                self.report_error(e, context={"function": func.__name__})
                raise

        return wrapper

    def capture(self, context: Optional[Dict[str, Any]] = None):
        """Context manager to capture and report errors"""
        return GimilCapture(self, context)


class GimilCapture:
    """Context manager for error capture"""

    def __init__(self, gimil: Gimil, context: Optional[Dict[str, Any]] = None):
        self.gimil = gimil
        self.context = context or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_val is not None:
            self.gimil.report_error(exc_val, exc_tb=exc_tb, context=self.context)
        return False  # Don't suppress the exception


# Convenience function for quick setup
def init(api_key: Optional[str] = None, **kwargs) -> Gimil:
    """Initialize Gimil SDK"""
    return Gimil(api_key=api_key, **kwargs)
