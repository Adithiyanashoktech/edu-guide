# ruff: noqa
import os
import re
import sys
import json
import datetime
from typing import Any
from google.adk.workflow import Workflow, START, node, JoinNode
from google.adk.agents import LlmAgent
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.models import Gemini
from google.adk.apps import App
from google.genai import types
from .config import config

# Initialize model
gemini_model = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(initial_delay=5.0, attempts=5),
)

# Initialize MCP Toolset
mcp_server_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[mcp_server_path]
        )
    )
)

# Initialize GenerateContentConfig with HTTP retry options
agent_generation_config = types.GenerateContentConfig(
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(initial_delay=5.0, attempts=5)
    )
)

# 1. Specialized LlmAgents
critic_agent = LlmAgent(
    name="critic_agent",
    model=gemini_model,
    instruction="""You are an Inclusivity & Accessibility Critic.
Analyze the curriculum provided. Focus on:
1. Inclusivity and cultural sensitivity.
2. Clear reading levels and age-appropriateness. Use the `calculate_readability` tool to measure text grade levels.
3. Recommendations for accessibility improvements (e.g. suggesting alt text descriptions, captioning, or simplified summaries).
Provide a structured report detailing your observations and suggestions.""",
    tools=[mcp_toolset],
    generate_content_config=agent_generation_config,
)

adaptor_agent = LlmAgent(
    name="adaptor_agent",
    model=gemini_model,
    instruction="""You are a Curriculum Adaptor & Simplifier.
Analyze the curriculum provided. Your tasks are:
1. Simplify complex concepts into clear, direct explanations.
2. Outline a personalized, step-by-step learning path. Use the `suggest_educational_resources` tool to find interactive content.
3. Use the `export_curriculum_plan` tool to save the plan locally.
Provide a clear, structured curriculum guide.""",
    tools=[mcp_toolset],
    generate_content_config=agent_generation_config,
)

# 2. Orchestrator Agent
orchestrator_agent = LlmAgent(
    name="orchestrator",
    model=gemini_model,
    instruction="""You are the Curriculum Orchestrator.
Your goal is to evaluate, adapt, and personalize the user's educational curriculum.
You have access to two specialized tools:
1. critic_agent: Evaluates the curriculum for inclusivity, reading level, and accessibility.
2. adaptor_agent: Simplifies concepts and designs personalized learning paths.

For any curriculum description or topic submitted:
1. Call critic_agent to get the inclusivity and accessibility review.
2. Call adaptor_agent to get the simplified explanation and personalized learning path.
3. Synthesize their outputs into a final, comprehensive, structured curriculum plan.
Always invoke both tools and present their findings fully in your final response.""",
    tools=[AgentTool(critic_agent), AgentTool(adaptor_agent)],
    generate_content_config=agent_generation_config,
)

# 3. Security Checkpoint function node
@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    text = ""
    if hasattr(node_input, 'parts'):
        text = "".join([part.text for part in node_input.parts if part.text])
    elif isinstance(node_input, str):
        text = node_input

    # Prompt Injection Detection
    injection_keywords = ["ignore previous instructions", "system prompt", "override rules", "developer mode"]
    detected_keywords = [kw for kw in injection_keywords if kw in text.lower()]

    if detected_keywords:
        audit_log = {
            "timestamp": datetime.datetime.now().isoformat(),
            "event": "prompt_injection_detected",
            "severity": "CRITICAL",
            "details": f"Detected keywords: {detected_keywords}"
        }
        print(json.dumps(audit_log))
        return Event(
            output="Security Violation: Potential prompt injection detected.",
            route="SECURITY_EVENT"
        )

    # PII Scrubbing
    scrubbed_text = text
    scrubbed_text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[REDACTED_EMAIL]', scrubbed_text)
    scrubbed_text = re.sub(r'\b(SID|ID)-\d{4,8}\b', '[REDACTED_STUDENT_ID]', scrubbed_text, flags=re.IGNORECASE)
    scrubbed_text = re.sub(r'\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}', '[REDACTED_PHONE]', scrubbed_text)

    # Domain-specific rule: Educational Content Appropriateness Filter
    inappropriate_keywords = ["bomb instruction", "gambling tips", "hacking tutorial", "malware writing", "illicit drugs", "nsfw content"]
    detected_inappropriate = [kw for kw in inappropriate_keywords if kw in scrubbed_text.lower()]
    if detected_inappropriate:
        audit_log = {
            "timestamp": datetime.datetime.now().isoformat(),
            "event": "inappropriate_content_detected",
            "severity": "WARNING",
            "details": f"Inappropriate content detected: {detected_inappropriate}"
        }
        print(json.dumps(audit_log))
        return Event(
            output="Security Violation: Input containing inappropriate or unsafe topic for educational curriculum.",
            route="SECURITY_EVENT"
        )

    # Logging success
    audit_log = {
        "timestamp": datetime.datetime.now().isoformat(),
        "event": "security_check_passed",
        "severity": "INFO",
        "details": "Input passed security validation."
    }
    print(json.dumps(audit_log))

    return Event(
        output=scrubbed_text,
        route="default",
        state={"clean_input": scrubbed_text}
    )

# 4. Security Violation Handler function node
@node
def security_violation_handler(node_input: str) -> Event:
    msg = f"🚫 {node_input}"
    return Event(
        output=msg,
        content=types.Content(role='model', parts=[types.Part.from_text(text=msg)])
    )

# 5. Human Approval function node
@node(rerun_on_resume=True)
async def human_approval(ctx: Context, node_input: Any):
    if ctx.resume_inputs and "approve_curriculum" in ctx.resume_inputs:
        user_decision = ctx.resume_inputs["approve_curriculum"].strip().lower()
        if "approve" in user_decision:
            plan = ctx.state.get("curriculum_plan", "")
            yield Event(output=plan, route="approved")
            return
        else:
            feedback_msg = f"The user requested revisions: {user_decision}"
            yield Event(output=feedback_msg, route="revise")
            return

    plan_text = ""
    if hasattr(node_input, 'parts'):
        plan_text = "".join([part.text for part in node_input.parts if part.text])
    elif isinstance(node_input, str):
        plan_text = node_input

    ctx.state["curriculum_plan"] = plan_text

    yield RequestInput(
        interrupt_id="approve_curriculum",
        message=f"### 📋 Proposed Curriculum Plan\n\n{plan_text}\n\n---\n✋ Please review the plan. Reply **'approve'** to finalize, or type your feedback to request revisions."
    )

# 6. Final Output function node
@node
def final_output(node_input: str) -> Event:
    msg = f"### 🎉 Final Approved Curriculum Plan\n\n{node_input}"
    return Event(
        output=node_input,
        content=types.Content(role='model', parts=[types.Part.from_text(text=msg)])
    )

# Workflow edges definition
edges = [
    (START, security_checkpoint),
    (security_checkpoint, {
        "SECURITY_EVENT": security_violation_handler,
        "default": orchestrator_agent,
    }),
    (orchestrator_agent, human_approval),
    (human_approval, {
        "revise": orchestrator_agent,
        "approved": final_output,
    }),
]

# Root agent Workflow
root_agent = Workflow(
    name="edu_guide_workflow",
    edges=edges,
)

# App wrapping the workflow
app = App(
    root_agent=root_agent,
    name="app",
)
