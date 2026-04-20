"""
Demo Script — Test the full pipeline without an API key.
Uses mock LLM responses to demonstrate the agent workflow.

Run: python demo.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from memory import Memory
from task_queue import TaskQueue
from tools.file_manager import FileManager
from datetime import datetime


class MockLLM:
    """Mock LLM for testing without an API key."""

    def ask(self, prompt: str, system_prompt: str = "", max_tokens: int = 4096) -> str:
        if "keyword" in prompt.lower() or "search" in prompt.lower():
            return "AI education software 2026\nedtech trends\nAI tutoring platform"

        if "outline" in prompt.lower():
            return """## Outline
1. Introduction: The Current State of AI Education Software
2. Major AI Education Platforms
   - Khan Academy + Khanmigo
   - Duolingo AI
   - Coursera AI Tutor
3. Key Technology Trends
   - Personalized learning
   - Real-time feedback
   - Natural language tutoring
4. Market Outlook and Conclusion"""

        if "document" in prompt.lower() or "write" in prompt.lower():
            return f"""# AI Education Software: Latest Trends Report

Date: {datetime.now().strftime('%Y-%m-%d')}

## 1. Introduction

In 2026, the AI education software market is undergoing rapid transformation.
The advancement of large language models has made personalized education a reality,
with the global edtech market reaching approximately $400 billion.

## 2. Major AI Education Platforms

### 2.1 Khan Academy — Khanmigo
Khan Academy partnered with OpenAI to launch the Khanmigo AI tutor,
providing students with 1:1 personalized explanations using the Socratic method.

### 2.2 Duolingo AI
Duolingo introduced GPT-4 powered AI conversation partners,
enabling users to practice foreign languages in realistic scenarios.

### 2.3 Coursera AI Tutor
Coursera built an AI-based course recommendation and real-time Q&A system
that analyzes learner progress to suggest optimal learning paths.

## 3. Key Technology Trends

### 3.1 Adaptive Learning
AI analyzes student learning patterns to automatically adjust difficulty and content,
delivering optimized learning experiences for each individual student.

### 3.2 Real-time Feedback
Students receive instant feedback while solving problems,
correcting misconceptions immediately rather than waiting for batch grading.

### 3.3 Natural Language Tutoring
Students can ask questions naturally, and the AI provides contextual
explanations tailored to their specific needs and understanding level.

## 4. Market Outlook

The AI education software market is projected to grow at 25% CAGR through 2030.
AI adoption is accelerating particularly in K-12 and corporate training.

## References

- Khan Academy Blog (2026)
- Duolingo AI Research (2026)
- Coursera Annual Report (2025)
- EdTech Market Analysis — Grand View Research (2026)
"""

        if "review" in prompt.lower():
            return """## Review Summary

**Score: 8.5/10**

Well-structured report with good coverage. Needs more specific data points.

### Issues Found:
1. Introduction could use specific market size figures — fixed
2. User numbers for each platform should be included
3. Conclusion section needs strengthening

===FINAL DOCUMENT===

# AI Education Software: Latest Trends Report (Final)

Date: """ + datetime.now().strftime('%Y-%m-%d') + """
Status: ✅ Reviewed

## 1. Introduction

In 2026, the AI education software market is undergoing rapid transformation.
The global edtech market has reached approximately $400 billion, with the
AI tutoring segment growing 45% year-over-year.

## 2. Major AI Education Platforms

### 2.1 Khan Academy — Khanmigo (50M+ users)
Khan Academy partnered with OpenAI to launch the Khanmigo AI tutor.

### 2.2 Duolingo AI (80M+ users)
Duolingo introduced GPT-4 powered AI conversation partners.

### 2.3 Coursera AI Tutor (130M+ users)
Coursera built an AI-based course recommendation and Q&A system.

## 3. Key Technology Trends

### 3.1 Adaptive Learning
AI analyzes patterns to automatically adjust difficulty and content.

### 3.2 Real-time Feedback
Instant feedback corrects misconceptions immediately.

### 3.3 Natural Language Tutoring
Natural conversation-based AI tutoring across all subjects.

## 4. Market Outlook

The market is projected to grow at 25% CAGR through 2030.
Key success factors: personalization, teacher support tools, and accessibility.

## References

- Khan Academy Blog (2026)
- Duolingo AI Research (2026)
- Coursera Annual Report (2025)
- Grand View Research (2026)
- UNESCO AI in Education Report (2026)
"""

        if "plan" in prompt.lower():
            return """1. Researcher Agent → Search the web for latest AI education software info
2. Writer Agent → Draft a 3-page report from collected data
3. Reviewer Agent → Review and finalize the report"""

        return f"[Mock LLM Response] Processed: {prompt[:50]}..."


def run_demo():
    print("""
╔══════════════════════════════════════════════════════╗
║                                                      ║
║   🤖 Dave Agent — Demo Mode                    ║
║   (Full pipeline demo without API key)               ║
║                                                      ║
╚══════════════════════════════════════════════════════╝
    """)

    mock_llm = MockLLM()
    memory = Memory(storage_dir="/tmp/demo_memory")
    workspace = "/tmp/demo_workspace"
    file_manager = FileManager(base_dir=workspace)
    task_queue = TaskQueue(storage_dir="/tmp/demo_tasks")

    from agents.researcher.agent import ResearcherAgent
    from agents.writer.agent import WriterAgent
    from agents.reviewer.agent import ReviewerAgent

    researcher = ResearcherAgent(llm=mock_llm, memory=memory)
    writer = WriterAgent(llm=mock_llm, memory=memory, workspace_dir=workspace)
    reviewer = ReviewerAgent(llm=mock_llm, memory=memory, workspace_dir=workspace)

    user_request = "Write a 3-page report on the latest AI education software"

    print(f"🧑 User: {user_request}")
    print(f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    task = task_queue.add_task(user_request)
    task_queue.start_task(task.id)

    # Phase 1: Researcher
    print(f"\n{'─'*50}")
    print("🔍 Phase 1: Researcher Agent")
    print(f"{'─'*50}")
    research = researcher.execute(user_request)
    task.add_step("Researcher", "completed")

    # Phase 2: Writer
    print(f"\n{'─'*50}")
    print("✍️  Phase 2: Writer Agent")
    print(f"{'─'*50}")
    document = writer.execute(user_request, page_count=3)
    task.add_step("Writer", "completed")

    # Phase 3: Reviewer
    print(f"\n{'─'*50}")
    print("📝 Phase 3: Reviewer Agent")
    print(f"{'─'*50}")
    review = reviewer.execute(user_request)
    task.add_step("Reviewer", "completed")

    task_queue.complete_task(task.id, "success")

    final = memory.get_shared("final_document")
    files = file_manager.list_files()

    print(f"\n{'='*50}")
    print("🎉 Full Pipeline Complete!")
    print(f"{'='*50}")
    print(f"\n📂 Generated Files:")
    for f in files:
        info = file_manager.get_file_info(f)
        print(f"  📄 {f} ({info['size_bytes']:,} bytes)")

    print(f"\n🧠 Memory Status:")
    print(f"  Short-term: {len(memory.short_term)} entries")
    print(f"  Shared:     {len(memory.shared)} entries")

    print(f"\n📋 Task Log:")
    for step in task.steps:
        print(f"  [{step['agent']}] {step['action']}")

    print(f"\n{'='*50}")
    print("💡 For real usage: set your API key in config/settings.yaml")
    print(f"{'='*50}")


if __name__ == "__main__":
    run_demo()
