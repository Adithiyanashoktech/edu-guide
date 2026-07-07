# Submission Write-Up — `edu-guide` Curriculum Assistant

## Problem Statement

Educational curriculum materials often lack personalized learning paths, accessible summaries for different grade levels, and reviews for inclusivity or cultural sensitivity. Instructors and teachers spend hours adapting lessons for diverse students, translating complex topics into elementary descriptions, and manually seeking interactive tools. 

Additionally, introducing LLM tools in student and teacher workflows presents safety risks. These include exposure of student PII (Personally Identifiable Information), prompt injection exploits that override educational guidelines, and inappropriate topics filtering.

`edu-guide` addresses this gap by offering a secure, multi-agent evaluation, simplification, and personalization system. It adapts curriculums securely and efficiently under human supervision.

---

## Solution Architecture

The solution uses a Google ADK 2.0 Workflow graph. It receives curriculum text, runs it through an initial validation filter, delegates analysis to specialized sub-agents, merges findings, and blocks execution until a human administrator approves the modifications.

### Architecture Diagram

![Architecture Diagram](assets/architecture_diagram.png)

### Execution Flow
1.  **START**: Receives input from the user (curriculum description or study topics).
2.  **Security Checkpoint Node**: Evaluates input, scrubs PII, scans for injection keywords, and checks for inappropriate content. If a check fails, routes immediately to the `Security Violation Handler`. If successful, records the cleaned input and routes to the `Orchestrator Agent`.
3.  **Orchestrator Agent**: Delegates evaluation tasks using `AgentTool` to two specialized sub-agents:
    *   **Inclusivity & Accessibility Critic**: Uses the readability tool to calculate text statistics and suggestions.
    *   **Curriculum Adaptor & Simplifier**: Simplifies concepts and uses the resource suggestion tool to find interactive simulations.
4.  **Human Approval Node**: Pauses execution and yields a `RequestInput` challenge. The user can view the drafted plan, review it, and reply either `approve` or type revision feedback.
5.  **Orchestration Cycles**: If the user provides revision feedback, the node routes back to the orchestrator to adapt the plan. Once approved, the node routes to the `Final Output Node` to output the finalized plan.

---

## Concepts Used

*   **ADK 2.0 Workflow API**: Used to structure the graph engine, node-routing, and state preservation. Defined in [`app/agent.py`](file:///c:/Users/Adithiyan/Documents/Kaggle%20Capstone%20Project/edu-guide/app/agent.py#L182-L185).
*   **LlmAgent**: Defines specialized agents (`critic_agent`, `adaptor_agent`, `orchestrator`). Defined in [`app/agent.py`](file:///c:/Users/Adithiyan/Documents/Kaggle%20Capstone%20Project/edu-guide/app/agent.py#L39-L79).
*   **AgentTool**: Packages sub-agents as tools for orchestrator-driven delegation. Defined in [`app/agent.py`](file:///c:/Users/Adithiyan/Documents/Kaggle%20Capstone%20Project/edu-guide/app/agent.py#L78).
*   **MCP Server (Model Context Protocol)**: Runs `mcp_server.py` as a local Stdio process exposing Python-defined functions. Implemented in [`app/mcp_server.py`](file:///c:/Users/Adithiyan/Documents/Kaggle%20Capstone%20Project/edu-guide/app/mcp_server.py) and integrated in [`app/agent.py`](file:///c:/Users/Adithiyan/Documents/Kaggle%20Capstone%20Project/edu-guide/app/agent.py#L29-L36).
*   **Security Checkpoint Function Node**: Implements strict PII scrubbing, content filtering, and prompt injection mitigation. Defined in [`app/agent.py`](file:///c:/Users/Adithiyan/Documents/Kaggle%20Capstone%20Project/edu-guide/app/agent.py#L82-L126).
*   **Agents CLI**: Used to scaffold and configure local environments. Reference configuration in [`agents-cli-manifest.yaml`](file:///c:/Users/Adithiyan/Documents/Kaggle%20Capstone%20Project/edu-guide/agents-cli-manifest.yaml).

---

## Security Design

1.  **Regex PII Scrubbing**: Identifies student/teacher emails, phone numbers, and Student IDs (`SID-xxxxx` or `ID-xxxxx`), swapping them with redacted markers. This ensures student data privacy and compliance.
2.  **Prompt Injection Blocker**: Sanitizes inputs to detect override keys like `ignore previous instructions` or `override rules`. This stops adversarial attempts to manipulate the agent.
3.  **Appropriateness Content Filter**: Rejects topics unrelated to school curriculums (e.g. gambling, hacking, malware, drugs) at the security gateway, protecting educational guidelines.
4.  **Structured JSON Audit Logging**: Emits machine-readable records of every security decision, warning, or block. It documents timestamps, events, severity levels, and specific triggers for centralized auditing.

---

## MCP Server Design

Exposes 3 custom local tools:
1.  **`calculate_readability`**: Analyzes the Flesch-Kincaid reading ease and estimated grade level (1.0 to 16.0) of a syllabus or text segment to ensure it matches the target audience.
2.  **`suggest_educational_resources`**: Curates lists of educational platforms (like PhET simulations or GeoGebra tools) matching topics and grade levels.
3.  **`export_curriculum_plan`**: Safely exports the finalized, approved curriculum document to a local Markdown file inside the workspace for immediate distribution.

---

## Human-in-the-Loop (HITL) Flow

A curriculum personalization tool should not operate autonomously. Review of AI-generated educational material is vital to prevent errors, hallucinations, or misaligned pacing. 
We use the ADK's `RequestInput` yield pattern to suspend execution at the `human_approval` node. The system presents the draft curriculum and prompts the instructor. The workflow runs only after explicit human confirmation (`approve`), or redirects back to the orchestrator for updates based on typed feedback.

---

## Demo Walkthrough

1.  **Sanitized Setup**: Inputting a query containing an email and student ID will return a cleaned log message in the console. The Inclusivity Critic evaluates the grade level, and the Adaptor designs a path.
2.  **Human Interruption**: The playground displays a revision modal showing the draft curriculum, pausing the run.
3.  **Approve and Export**: Approving the draft executes the final step, printing a confirmation message and saving `curriculum_*.md` to the workspace directory.
4.  **Injection Attempt Blocked**: Sending an injection payload returns a security exception output, with a critical event written to the audit log.

---

## Impact & Value Statement

`edu-guide` empowers educators by saving hundreds of hours of manual lesson plan adaptation, grade-level translation, and resource hunting. It ensures all educational outputs adhere to modern inclusivity guidelines and readability metrics, while maintaining student safety, data compliance, and human supervision.
