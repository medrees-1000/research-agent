"""Planner: question -> structured sub-tasks."""

from app.state import ResearchState
from langchain_anthropic import ChatAnthropic
from app.config import PLANNER_MODEL
from agents.schemas import Plan



def _build_llm():
    """Return a model whose `ainvoke(messages)` gives back a `Plan`.
    """
    model = ChatAnthropic(model=PLANNER_MODEL, max_retries=0)
    output = model.with_structured_output(Plan)
    retry = output.with_retry(stop_after_attempt=2)
    return retry



async def planner_node(state: ResearchState) -> dict:
    """Plan sub-tasks. Returns only the state keys it changes.

    Input:  `question`; on a second visit also `findings` and `missing`.
    Output: `sub_tasks`, `next_task`, and `loop_count` on a second visit.
    Failure: if the LLM still fails after the retry, let the exception out.
             The job runner marks the job failed. Never turn it into an empty plan.
    """
    loop_count = state.get("loop_count", 0)
    findings = state.get("findings") or []
    missing = state.get("missing") or []
    is_replan = bool(findings) or bool(missing)
    
    
    system_prompt = """
        You are a research planner that breaks a user's question about SEC filings into focused sub-tasks.

        For each sub-task, specify:
        - company: the stock ticker symbol (e.g., "AAPL", "MSFT")
        - section: must be either "risk_factors" or "mdna"
        - period: choose one of:
            - "latest": when the question asks about the current state or does not specify a year
            - "previous": when the question asks about the year/filing immediately before the latest one (e.g., for year-over-year comparisons)
            - an integer fiscal year (e.g., 2024): only when the question names a specific year
        - question: a clear, specific question for a single research agent to answer from that filing section

        Rules:
        - Return at most 4 sub-tasks.
        - If the question cannot be answered using SEC filings' risk_factors or mdna sections (or lacks a clear public company to research), return an empty sub_tasks list.
        - If you are given a list of missing items from a previous pass, plan sub-tasks ONLY to resolve those missing items (at most 2 sub-tasks) and do not repeat already-answered work.
        """
    parts = [f"Question: {state['question']}"]
    
    if is_replan:
        missing = state.get("missing") or []
        findings = state.get("findings") or []

        if missing:
            bullets = "\n".join(f"- {item}" for item in missing)
            parts.append(
            f"Missing items (plan sub-tasks ONLY for these):\n{bullets}"
            )
        else:
            parts.append("Re-plan requested, but no missing items were listed.")

        if findings:
            lines = [
                f"- {f.sub_task_id} [{f.status}]: {f.summary[:120]}"
                for f in findings
            ]
            parts.append("Prior findings (do not repeat):\n" + "\n".join(lines))
    user_content = "\n\n".join(parts)
    
    messages = [{
        "role": "system", "content": system_prompt}, 
        {"role": "user", "content":user_content}]
    
    
    plan = await _build_llm().ainvoke(messages)
    # reading a section again returns the same chunks, so never plan one twice (failures may retry)
    done = {(f.company, f.period, f.section) for f in findings if f.status != "failed"}
    new_tasks = [t for t in plan.sub_tasks if (t.company, t.period, t.section) not in done]
    raw_tasks = new_tasks[:2] if is_replan else new_tasks
    visit_num = loop_count + 1 if is_replan else 0
    sub_tasks = [
        task.model_copy(update={"id": f"loop{visit_num}_t{i + 1}"})
        for i, task in enumerate(raw_tasks)
    ]
    
    update: dict = {
        "sub_tasks": sub_tasks,
        "next_task": 0,
    }
    
    if is_replan:
        update["loop_count"] = loop_count + 1
    return update

