"""
Visual Workflow Recorder
Captures UI interactions and converts them to replayable API workflows
"""

import base64
import json
import time
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime

from .client import CWMVisionClient, ActionResult, ParseResult


@dataclass
class WorkflowStep:
    """A single step in a recorded workflow"""
    step_number: int
    timestamp: float
    screenshot_b64: str
    action_type: str  # click, type, scroll, wait
    target_element: Optional[Dict[str, Any]] = None
    input_value: Optional[str] = None  # for type actions
    description: str = ""
    parsed_elements: List[Dict] = field(default_factory=list)


@dataclass
class RecordedWorkflow:
    """A complete recorded workflow"""
    id: str
    name: str
    description: str
    created_at: str
    steps: List[WorkflowStep]
    variables: Dict[str, str] = field(default_factory=dict)  # extracted parameters

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at,
            "steps": [
                {
                    "step": s.step_number,
                    "action": s.action_type,
                    "target": s.target_element,
                    "input": s.input_value,
                    "description": s.description
                }
                for s in self.steps
            ],
            "variables": self.variables
        }

    def to_mcp_tool(self) -> str:
        """Generate MCP tool code for this workflow"""
        # Build parameters from variables
        params = ", ".join([f'{k}: str = ""' for k in self.variables.keys()])

        # Build step execution code
        step_code = []
        for step in self.steps:
            if step.action_type == "click":
                coords = step.target_element.get("center", [0, 0]) if step.target_element else [0, 0]
                step_code.append(f'    await page.click_at({coords[0]}, {coords[1]})  # {step.description}')
            elif step.action_type == "type":
                value = step.input_value or ""
                # Check if it's a variable reference
                for var_name in self.variables:
                    if f"{{{var_name}}}" in value:
                        value = value.replace(f"{{{var_name}}}", f"' + {var_name} + '")
                step_code.append(f"    await page.type('{value}')  # {step.description}")
            elif step.action_type == "wait":
                step_code.append(f"    await asyncio.sleep(1)  # {step.description}")

        steps_str = "\n".join(step_code)

        return f'''
@mcp.tool()
async def {self.name.lower().replace(" ", "_")}({params}) -> str:
    """
    {self.description}

    Auto-generated from recorded workflow.
    """
    async with browser_context() as page:
{steps_str}
        return "Workflow completed successfully"
'''


class WorkflowRecorder:
    """
    Records visual workflows by observing screenshots and user actions
    """

    def __init__(self, vision_client: Optional[CWMVisionClient] = None):
        self.client = vision_client or CWMVisionClient()
        self.current_workflow: Optional[RecordedWorkflow] = None
        self.steps: List[WorkflowStep] = []

    async def start_recording(self, name: str, description: str = "") -> str:
        """Start recording a new workflow"""
        import uuid

        workflow_id = str(uuid.uuid4())[:8]
        self.current_workflow = RecordedWorkflow(
            id=workflow_id,
            name=name,
            description=description,
            created_at=datetime.now().isoformat(),
            steps=[],
            variables={}
        )
        self.steps = []

        return workflow_id

    async def record_step(
        self,
        screenshot: bytes,
        action_type: str,
        target_description: Optional[str] = None,
        input_value: Optional[str] = None
    ) -> WorkflowStep:
        """
        Record a single workflow step

        Args:
            screenshot: Screenshot bytes at this step
            action_type: click, type, scroll, wait
            target_description: Natural language description of target
            input_value: Value being typed (for type actions)
        """
        if not self.current_workflow:
            raise ValueError("No recording in progress. Call start_recording first.")

        screenshot_b64 = base64.b64encode(screenshot).decode()
        step_number = len(self.steps) + 1

        # Parse the screenshot
        parsed = await self.client.parse_screenshot(screenshot_b64)

        # If action is click, find the target element
        target_element = None
        if action_type == "click" and target_description:
            action = await self.client.reason_action(screenshot_b64, target_description)
            if action.element_id:
                for el in parsed.elements:
                    if el.id == action.element_id:
                        target_element = {
                            "id": el.id,
                            "label": el.label,
                            "type": el.element_type,
                            "center": el.center,
                            "bbox": el.bbox
                        }
                        break

        # Extract variables from input values (e.g., {username}, {password})
        if input_value:
            import re
            vars_found = re.findall(r'\{(\w+)\}', input_value)
            for var in vars_found:
                self.current_workflow.variables[var] = ""

        step = WorkflowStep(
            step_number=step_number,
            timestamp=time.time(),
            screenshot_b64=screenshot_b64,
            action_type=action_type,
            target_element=target_element,
            input_value=input_value,
            description=target_description or f"Step {step_number}",
            parsed_elements=[el.model_dump() for el in parsed.elements]
        )

        self.steps.append(step)
        return step

    async def stop_recording(self) -> RecordedWorkflow:
        """Stop recording and return the workflow"""
        if not self.current_workflow:
            raise ValueError("No recording in progress")

        self.current_workflow.steps = self.steps
        workflow = self.current_workflow

        # Reset state
        self.current_workflow = None
        self.steps = []

        return workflow

    async def analyze_workflow(self, workflow: RecordedWorkflow) -> Dict[str, Any]:
        """
        Use CWM to analyze and describe a recorded workflow
        """
        # Build description of all steps
        steps_desc = []
        for step in workflow.steps:
            if step.action_type == "click":
                target = step.target_element.get("label", "element") if step.target_element else "unknown"
                steps_desc.append(f"- Click on '{target}'")
            elif step.action_type == "type":
                steps_desc.append(f"- Type: {step.input_value}")
            elif step.action_type == "wait":
                steps_desc.append(f"- Wait")

        steps_text = "\n".join(steps_desc)

        prompt = f"""Analyze this recorded UI workflow:

Workflow: {workflow.name}
Steps:
{steps_text}

Variables detected: {list(workflow.variables.keys())}

Provide:
1. A clear description of what this workflow does
2. Any edge cases or error conditions to handle
3. Suggested improvements for reliability"""

        analysis = await self.client.chat([{"role": "user", "content": prompt}])

        return {
            "workflow_id": workflow.id,
            "name": workflow.name,
            "step_count": len(workflow.steps),
            "variables": list(workflow.variables.keys()),
            "analysis": analysis
        }


async def record_from_screenshots(
    screenshots: List[bytes],
    actions: List[Dict[str, str]],
    workflow_name: str,
    description: str = ""
) -> RecordedWorkflow:
    """
    Convenience function to record a workflow from pre-captured screenshots

    Args:
        screenshots: List of screenshot bytes
        actions: List of {"type": "click"|"type", "target": "...", "value": "..."}
        workflow_name: Name for the workflow
        description: Description of what the workflow does

    Returns:
        RecordedWorkflow ready for conversion to API
    """
    recorder = WorkflowRecorder()
    await recorder.start_recording(workflow_name, description)

    for screenshot, action in zip(screenshots, actions):
        await recorder.record_step(
            screenshot=screenshot,
            action_type=action.get("type", "click"),
            target_description=action.get("target"),
            input_value=action.get("value")
        )

    return await recorder.stop_recording()
