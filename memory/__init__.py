"""
Memory System v2 — Dave Agent hybrid memory with search.

How it works:
1. Daily Logs:    Markdown files (memory/logs/YYYY-MM-DD.md)
2. User Profile:  memory/USER_PROFILE.md — Dave's background & preferences
3. Hybrid Search: SQLite FTS5 + keyword matching
4. Short-term:    Current session (RAM)
5. Shared:        Inter-agent data exchange (RAM)
"""
import json
import os
import sqlite3
import hashlib
from datetime import datetime, timedelta


class Memory:
    """Agent memory system with hybrid search and user learning."""

    def __init__(self, storage_dir: str = "./memory/storage"):
        self.storage_dir = storage_dir
        self.logs_dir = os.path.join(storage_dir, "..", "logs")
        self.profile_path = os.path.join(storage_dir, "..", "USER_PROFILE.md")
        self.db_path = os.path.join(storage_dir, "memory.db")

        os.makedirs(storage_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)

        self.short_term: list[dict] = []
        self.shared: dict = {}

        self._init_db()

        if not os.path.exists(self.profile_path):
            self._init_profile()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                timestamp TEXT,
                category TEXT,
                content TEXT,
                metadata TEXT,
                task_request TEXT,
                task_result TEXT,
                agents_used TEXT,
                search_keywords TEXT
            )
        """)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts
            USING fts5(content, task_request, search_keywords, content='memories', content_rowid='rowid')
        """)
        conn.commit()
        conn.close()

    def _init_profile(self):
        """Create Dave's initial profile with his background."""
        with open(self.profile_path, "w", encoding="utf-8") as f:
            f.write("""# Dave's Profile

## Background
- **Name:** Dave
- **Experience:** 30+ years in education and education policy
- **Former Role:** K-12 Reading Clinic Director (15+ years)
- **Former Role:** Special Education Director, Cache Valley School District (10 years)
- **Location Focus:** Utah (primary), with interest in other U.S. states

## Core Interests
- Education policy (K-12, special education, reading programs)
- Utah education landscape and legislative developments
- Education policy across U.S. states (comparative analysis)
- Artificial Intelligence and its applications in education
- Reading instruction methodologies and literacy programs
- Special education best practices and policy

## Preferences
- Language: English
- Report style: Professional, data-driven, policy-oriented
- Preferred depth: Detailed analysis with practical implications
- Values evidence-based research and policy recommendations
- Appreciates historical context given his extensive experience

## Task History Summary
- Total tasks completed: 0
- Most common task types: none yet

## Notes
- Dave has deep domain expertise — reports should reflect professional-level analysis
- When covering education topics, prioritize Utah-specific information
- Include policy implications and practical recommendations when relevant
- Dave appreciates connections between AI and education
""")

    # ── Short-term Memory ──────────────────────────

    def remember(self, role: str, content: str, metadata: dict = None):
        self.short_term.append({
            "timestamp": datetime.now().isoformat(),
            "role": role,
            "content": content,
            "metadata": metadata or {},
        })

    def get_recent(self, n: int = 10) -> list[dict]:
        return self.short_term[-n:]

    def get_context_string(self, n: int = 10) -> str:
        recent = self.get_recent(n)
        parts = [f"[{e['role']}] {e['content']}" for e in recent]
        return "\n\n".join(parts)

    def clear_short_term(self):
        self.short_term = []

    # ── Daily Logs ─────────────────────────────────

    def write_daily_log(self, task_request: str, task_result: str,
                        agents_used: list[str], result_file: str = ""):
        today = datetime.now().strftime("%Y-%m-%d")
        log_path = os.path.join(self.logs_dir, f"{today}.md")
        time_str = datetime.now().strftime("%H:%M:%S")

        entry = f"""
### Task at {time_str}
- **Request:** {task_request}
- **Agents used:** {', '.join(agents_used)}
- **Result file:** {result_file}
- **Status:** Completed

"""
        mode = "a" if os.path.exists(log_path) else "w"
        with open(log_path, mode, encoding="utf-8") as f:
            if mode == "w":
                f.write(f"# Dave's Daily Log — {today}\n\n")
            f.write(entry)

    def get_daily_log(self, date: str = None) -> str:
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        log_path = os.path.join(self.logs_dir, f"{date}.md")
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8") as f:
                return f.read()
        return ""

    def get_recent_logs(self, days: int = 3) -> str:
        logs = []
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            log = self.get_daily_log(date)
            if log:
                logs.append(log)
        return "\n\n".join(logs)

    # ── User Profile (Learning) ────────────────────

    def update_profile(self, llm_client, task_request: str):
        """Use the LLM to update Dave's profile based on new tasks."""
        current_profile = self.get_profile()
        recent_logs = self.get_recent_logs(days=7)

        prompt = f"""Analyze Dave's latest task and update his profile.
IMPORTANT: Keep all existing background info (experience, roles, interests).
Only update the Preferences and Task History sections based on new activity.

Current profile:
{current_profile}

Recent task history:
{recent_logs}

Latest task request:
{task_request}

Output the COMPLETE updated profile in markdown format.
Keep Dave's background and core interests intact.
Update task count, add any new topic interests observed.
Output ONLY the updated markdown profile."""

        try:
            updated = llm_client.ask(
                prompt=prompt,
                system_prompt="Output only the updated user profile in markdown. Preserve all background info.",
                max_tokens=1000,
            )
            with open(self.profile_path, "w", encoding="utf-8") as f:
                f.write(updated)
            print("  [Memory] Dave's profile updated.")
        except Exception as e:
            print(f"  [Memory] Profile update failed: {e}")

    def get_profile(self) -> str:
        if os.path.exists(self.profile_path):
            with open(self.profile_path, "r", encoding="utf-8") as f:
                return f.read()
        return "No profile yet."

    # ── Hybrid Search ──────────────────────────────

    def store_memory(self, task_request: str, task_result: str,
                     agents_used: list[str], category: str = "task"):
        mem_id = hashlib.md5(
            f"{task_request}{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        keywords = self._extract_keywords(task_request)

        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT OR REPLACE INTO memories
            (id, timestamp, category, content, metadata, task_request,
             task_result, agents_used, search_keywords)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            mem_id, datetime.now().isoformat(), category,
            f"{task_request}\n\n{task_result[:500]}",
            json.dumps({"agents": agents_used}),
            task_request, task_result[:2000],
            json.dumps(agents_used), keywords,
        ))

        try:
            conn.execute("""
                INSERT INTO memories_fts (rowid, content, task_request, search_keywords)
                VALUES (last_insert_rowid(), ?, ?, ?)
            """, (f"{task_request}\n\n{task_result[:500]}", task_request, keywords))
        except Exception:
            pass

        conn.commit()
        conn.close()

    def search_memories(self, query: str, limit: int = 5) -> list[dict]:
        conn = sqlite3.connect(self.db_path)
        results = []

        try:
            rows = conn.execute("""
                SELECT m.task_request, m.task_result, m.agents_used, m.timestamp
                FROM memories_fts fts
                JOIN memories m ON m.rowid = fts.rowid
                WHERE memories_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """, (query, limit)).fetchall()

            for row in rows:
                results.append({
                    "task_request": row[0],
                    "task_result": row[1][:300] if row[1] else "",
                    "agents_used": json.loads(row[2]) if row[2] else [],
                    "timestamp": row[3],
                    "match_type": "keyword",
                })
        except Exception:
            pass

        if len(results) < limit:
            words = query.lower().split()[:3]
            for word in words:
                if len(word) < 3:
                    continue
                try:
                    rows = conn.execute("""
                        SELECT task_request, task_result, agents_used, timestamp
                        FROM memories
                        WHERE LOWER(task_request) LIKE ? OR LOWER(search_keywords) LIKE ?
                        ORDER BY timestamp DESC
                        LIMIT ?
                    """, (f"%{word}%", f"%{word}%", limit)).fetchall()

                    for row in rows:
                        if not any(r["task_request"] == row[0] for r in results):
                            results.append({
                                "task_request": row[0],
                                "task_result": row[1][:300] if row[1] else "",
                                "agents_used": json.loads(row[2]) if row[2] else [],
                                "timestamp": row[3],
                                "match_type": "keyword_like",
                            })
                except Exception:
                    pass

        conn.close()
        return results[:limit]

    def get_relevant_context(self, task_request: str) -> str:
        similar = self.search_memories(task_request, limit=3)
        profile = self.get_profile()
        recent = self.get_recent_logs(days=2)

        parts = []

        if profile:
            parts.append(f"=== DAVE'S PROFILE ===\n{profile}")

        if similar:
            parts.append("=== RELEVANT PAST TASKS ===")
            for s in similar:
                parts.append(
                    f"- Previous request: {s['task_request']}\n"
                    f"  Agents used: {', '.join(s['agents_used'])}\n"
                    f"  Date: {s['timestamp'][:10]}"
                )

        if recent:
            parts.append(f"=== RECENT ACTIVITY ===\n{recent[:500]}")

        return "\n\n".join(parts) if parts else ""

    def _extract_keywords(self, text: str) -> str:
        stop_words = {
            "a", "an", "the", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "can", "shall",
            "to", "of", "in", "for", "on", "with", "at", "by", "from",
            "as", "into", "about", "like", "after", "between", "out",
            "and", "but", "or", "not", "no", "if", "then", "than",
            "too", "very", "just", "that", "this", "it", "i", "me",
            "my", "we", "our", "you", "your", "he", "she", "they",
            "write", "create", "make", "page", "pages", "report",
        }
        words = text.lower().split()
        keywords = [w.strip(".,!?\"'()") for w in words
                     if w.lower().strip(".,!?\"'()") not in stop_words and len(w) > 2]
        return " ".join(keywords)

    def get_memory_stats(self) -> dict:
        conn = sqlite3.connect(self.db_path)
        try:
            count = conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
        except Exception:
            count = 0
        conn.close()

        log_files = [f for f in os.listdir(self.logs_dir) if f.endswith(".md")] if os.path.exists(self.logs_dir) else []

        return {
            "stored_memories": count,
            "daily_logs": len(log_files),
            "short_term": len(self.short_term),
            "shared": len(self.shared),
            "profile_exists": os.path.exists(self.profile_path),
        }

    # ── Legacy methods ─────────────────────────────

    def save_to_long_term(self, key: str, data: dict):
        file_path = os.path.join(self.storage_dir, f"{key}.json")
        entry = {"key": key, "saved_at": datetime.now().isoformat(), "data": data}
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False, indent=2)

    def load_from_long_term(self, key: str) -> dict | None:
        file_path = os.path.join(self.storage_dir, f"{key}.json")
        if not os.path.exists(file_path):
            return None
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def list_long_term_keys(self) -> list[str]:
        return [f.replace(".json", "") for f in os.listdir(self.storage_dir)
                if f.endswith(".json")]

    def share(self, key: str, data):
        self.shared[key] = {"timestamp": datetime.now().isoformat(), "data": data}

    def get_shared(self, key: str):
        entry = self.shared.get(key)
        return entry["data"] if entry else None

    def clear_shared(self):
        self.shared = {}
