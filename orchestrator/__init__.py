"""
Orchestrator — Coordinates multiple agents to complete tasks.
Like an orchestra conductor, decides which agent goes first
and how results flow between them.
"""
from tools.llm_client import LLMClient
from memory import Memory
from task_queue import TaskQueue
from plugin_registry import PluginRegistry
from datetime import datetime
import os


class Orchestrator:
    """Multi-agent orchestrator with plugin support."""

    def __init__(self, llm: LLMClient, workspace_dir: str = "./workspace"):
        self.llm = llm
        self.memory = Memory()
        self.task_queue = TaskQueue()
        self.workspace_dir = workspace_dir

        # Auto-discover agents via plugin registry
        self.registry = PluginRegistry()
        self.registry.discover()
        self.registry.instantiate_all(
            llm=llm, memory=self.memory,
            workspace_dir=workspace_dir, max_results=10,
        )

        print(f"🔌 {len(self.registry.agent_instances)} agent(s) loaded")
        self.registry.print_agents()

    def process_request(self, user_request: str) -> str:
        """Analyze a user request and run the appropriate agent pipeline."""
        print(f"\n{'='*60}")
        print(f"📨 New request: {user_request}")
        print(f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}\n")

        self.memory.remember("user", user_request)
        task = self.task_queue.add_task(description=user_request)
        self.task_queue.start_task(task.id)

        try:
            available = self.registry.list_agents()
            agent_list_str = "\n".join(
                f"- {a['name']}: {a['display_name']} — {a['role']}" for a in available
            )

            plan = self._create_plan(user_request, agent_list_str)
            print(f"📋 Execution plan:\n{plan}\n")

            # ── LEARNING: Check past experiences ─────
            past_context = self.memory.get_relevant_context(user_request)
            if past_context:
                print(f"🧠 Found relevant past experiences!")
                self.memory.remember("system", f"Past context:\n{past_context}")

            execution_order = self._determine_order(user_request, agent_list_str)
            print(f"🔄 Execution order: {execution_order}\n")

            results = {}
            for i, agent_name in enumerate(execution_order, 1):
                agent = self.registry.get_agent(agent_name)
                if not agent:
                    print(f"⚠️  Agent not found: {agent_name}")
                    continue

                print(f"\n{'─'*40}")
                print(f"📌 Phase {i}: {agent.name}")
                print(f"{'─'*40}")

                task.add_step(agent.name, "started")

                if agent_name == "writer":
                    page_count = self._extract_page_count(user_request)
                    result = agent.execute(user_request, page_count=page_count)
                else:
                    result = agent.execute(user_request)

                results[agent_name] = result
                task.add_step(agent.name, "completed", result="success")

            final_data = self.memory.get_shared("final_document")
            final_file = final_data.get("filename", "unknown") if final_data else "no output"

            result_summary = (
                f"\n{'='*60}\n"
                f"✅ Task complete!\n"
                f"📄 Output: {self.workspace_dir}/{final_file}\n"
                f"🤖 Agents used: {len(execution_order)}\n"
                f"⏰ Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"{'='*60}"
            )
            print(result_summary)

            self.task_queue.complete_task(task.id, result=final_file)
            self.memory.save_to_long_term(f"task_{task.id}", {
                "request": user_request, "agents_used": execution_order,
                "result_file": final_file, "steps": task.steps,
                "completed_at": datetime.now().isoformat(),
            })

            # ── LEARNING: Store this experience ──────
            print(f"\n🧠 Learning from this task...")

            # 1. Write daily log
            self.memory.write_daily_log(
                task_request=user_request,
                task_result=final_file,
                agents_used=execution_order,
                result_file=final_file,
            )

            # 2. Store in searchable memory
            self.memory.store_memory(
                task_request=user_request,
                task_result=result_summary,
                agents_used=execution_order,
            )

            # 3. Update user profile
            self.memory.update_profile(self.llm, user_request)

            print("  ✅ Experience saved to memory.")

            return result_summary

        except Exception as e:
            error_msg = f"Error during task: {str(e)}"
            self.task_queue.fail_task(task.id, error=error_msg)
            print(f"\n❌ {error_msg}")
            import traceback
            traceback.print_exc()
            return error_msg

    def _create_plan(self, request: str, agent_list: str) -> str:
        return self.llm.ask(
            prompt=f'User request: "{request}"\n\nAvailable agents:\n{agent_list}\n\n'
                   f'Describe the execution plan in 3 lines or fewer.',
            system_prompt="Output only the execution plan. Be brief.",
            max_tokens=300,
        )

    def _determine_order(self, request: str, agent_list: str) -> list[str]:
        response = self.llm.ask(
            prompt=f'User request: "{request}"\n\nAvailable agents:\n{agent_list}\n\n'
                   f'List the agent folder names needed for this task in execution order.\n'
                   f'One per line, folder names only. Exclude unnecessary agents.\n\n'
                   f'Example output:\nresearcher\nwriter\nreviewer',
            system_prompt="Output only agent folder names, one per line. No other text.",
            max_tokens=200,
        )

        available_names = set(self.registry.agent_instances.keys())
        order = [line.strip().lower() for line in response.strip().split("\n")
                 if line.strip().lower() in available_names]

        if not order:
            default = ["researcher", "writer", "reviewer"]
            order = [n for n in default if n in available_names]

        return order

    def _extract_page_count(self, request: str) -> int:
        for word in request.split():
            cleaned = word.strip("-").strip(".")
            if cleaned.endswith("-page"):
                try:
                    return int(cleaned.replace("-page", ""))
                except ValueError:
                    pass
        # Try to find patterns like "3 page" or "3 pages"
        words = request.lower().split()
        for i, word in enumerate(words):
            if word in ("page", "pages") and i > 0:
                try:
                    return int(words[i - 1])
                except ValueError:
                    pass
        return 3

    def add_agent_via_llm(self, description: str) -> str:
        """Generate a new agent using the LLM and register it automatically."""
        code = self.llm.ask(
            prompt=f"""Create a Python AI Agent class matching this description.

Description: {description}

Rules:
1. Must inherit from BaseAgent (from agents import BaseAgent)
2. __init__ must set name, role, system_prompt
3. Must implement execute(self, task_description: str) -> str
4. Constructor params: (self, llm: LLMClient, memory: Memory, **kwargs)
5. Include all necessary imports
6. Add English docstrings and comments

Output ONLY the Python code. No markdown, no backticks, no explanation.""",
            system_prompt="Output only Python code. No markdown backticks or explanation.",
            max_tokens=2000,
        )

        code = code.replace("```python", "").replace("```", "").strip()

        folder_name = self.llm.ask(
            prompt=f"Create a single lowercase English folder name for a '{description}' agent. "
                   f"One word only, underscores allowed. Output only the word.",
            system_prompt="Output one word only.",
            max_tokens=20,
        ).strip().lower().replace(" ", "_")

        agents_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agents")
        agent_folder = os.path.join(agents_dir, folder_name)
        os.makedirs(agent_folder, exist_ok=True)

        with open(os.path.join(agent_folder, "__init__.py"), "w") as f:
            f.write("")
        with open(os.path.join(agent_folder, "agent.py"), "w", encoding="utf-8") as f:
            f.write(code)

        # Refresh registry
        self.registry.discover()
        self.registry.instantiate_all(
            llm=self.llm, memory=self.memory,
            workspace_dir=self.workspace_dir, max_results=10,
        )

        result = f"\n✅ New agent created!\n\n📁 Location: agents/{folder_name}/agent.py\n🤖 Description: {description}\n\nRegistered agents:"
        for a in self.registry.list_agents():
            result += f"\n  {a['display_name']} — {a['role']}"

        return result
