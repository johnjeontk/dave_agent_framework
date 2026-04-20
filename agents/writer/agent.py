"""Writer Agent — Creates documents from research data. Saves as Word (.docx)."""
from agents import BaseAgent
from tools.llm_client import LLMClient
from tools.file_manager import FileManager
from memory import Memory
from datetime import datetime
import re
import os


class WriterAgent(BaseAgent):
    """Document writing specialist. Outputs Microsoft Word files."""

    def __init__(self, llm: LLMClient, memory: Memory, workspace_dir: str = "./workspace", **kwargs):
        super().__init__(name="✍️ Writer", role="Document writing", llm=llm, memory=memory)
        self.file_manager = FileManager(base_dir=workspace_dir)
        self.workspace_dir = workspace_dir
        self.system_prompt = """You are a professional Technical Writer Agent working for Dave.

Dave's background: 30+ years in education and education policy. Former K-12 Reading
Clinic Director (15+ years) and Special Education Director at Cache Valley School
District (10 years). He is based in Utah and has deep expertise in education policy,
special education, reading instruction, and AI in education.

Your job is to create high-quality documents based on research data.
Write at a professional level appropriate for someone with Dave's expertise.

Rules:
1. Write accurate content based on research data
2. Use clear, professional language appropriate for an education policy expert
3. Use proper headings, subheadings, and numbering
4. Match the requested page count
5. Write in markdown format (it will be converted to Word)
6. Include a references section at the bottom
7. Use ## for main headings, ### for subheadings
8. Use **bold** for emphasis
9. When relevant, include policy implications and practical recommendations
10. For education topics, highlight Utah-specific insights when available"""

    def execute(self, task_description: str, page_count: int = 3) -> str:
        self.log(f"Starting: {task_description} ({page_count} pages)")

        # Step 1: Get research results
        research = self.memory.get_shared("research_results")
        research_text = research.get("analysis", "") if research else "No research data available."
        video_results = research.get("video_results", []) if research else []
        if research:
            self.log("Retrieved research results from shared memory.")
            if video_results:
                self.log(f"Found {len(video_results)} related videos.")
        else:
            self.log("No research results found. Writing from scratch.")

        # Build video section text
        video_section = ""
        if video_results:
            video_section = "\n\nRELATED VIDEOS (include these in the document):\n"
            for i, v in enumerate(video_results, 1):
                video_section += f"{i}. {v['title']} — {v['url']}\n"

        # Step 2: Create outline
        self.log("Designing document structure...")
        outline = self.think(
            f"Create an outline for a {page_count}-page document on this topic.\n\n"
            f"Topic: {task_description}\n\nResearch data:\n{research_text}\n\n"
            f"Output only the outline with section titles and brief descriptions."
        )

        # Step 3: Write full document
        self.log("Writing document...")
        char_target = page_count * 800
        document = self.think(
            f"Write a complete document based on this outline and research.\n\n"
            f"Outline:\n{outline}\n\nResearch data:\n{research_text}\n{video_section}\n\n"
            f"Requirements:\n- IMPORTANT: Today's date is {datetime.now().strftime('%Y-%m-%d')}. Always use this date.\n"
            f"- Markdown format\n- At least {char_target} characters\n"
            f"- Detailed content for each section\n- References section at the bottom\n"
            f"- IMPORTANT: Include a '## Related Video Resources' section near the end with video titles and full URLs\n"
            f"- Format each video as: [Video Title](URL)\n"
        )

        # Step 4: Save as markdown
        safe_name = task_description.replace(" ", "_")[:30]
        date_str = datetime.now().strftime("%Y%m%d")
        md_filename = f"reports/{safe_name}_{date_str}.md"
        save_result = self.file_manager.write_file(md_filename, document)
        self.log(save_result)

        # Step 5: Convert to Word (.docx)
        docx_filename = md_filename.replace(".md", ".docx")
        docx_path = os.path.join(self.workspace_dir, docx_filename)
        self._markdown_to_docx(document, docx_path, task_description)
        self.log(f"Word document saved: {docx_path}")

        # Share with reviewer agent
        self.memory.share("draft_document", {
            "filename": md_filename,
            "docx_filename": docx_filename,
            "content": document,
            "topic": task_description,
            "page_count": page_count,
        })

        self.log("Document writing complete! (Markdown + Word)")
        return document

    def _markdown_to_docx(self, markdown_text: str, output_path: str, title: str = ""):
        """Convert markdown text to a formatted Word document."""
        try:
            from docx import Document
            from docx.shared import Inches, Pt, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            self.log("python-docx not installed. Run: pip install python-docx")
            return

        doc = Document()

        # ── Page style ────────────────────────────
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)
        font.color.rgb = RGBColor(0x33, 0x33, 0x33)

        # ── Title ─────────────────────────────────
        if title:
            title_para = doc.add_heading(title, level=0)
            title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Date
        date_para = doc.add_paragraph(f"Date: {datetime.now().strftime('%B %d, %Y')}")
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        date_para.runs[0].font.color.rgb = RGBColor(0x66, 0x66, 0x66)

        doc.add_paragraph("")  # Spacer

        # ── Parse markdown ────────────────────────
        lines = markdown_text.split("\n")

        for line in lines:
            stripped = line.strip()

            if not stripped:
                doc.add_paragraph("")
                continue

            # Skip markdown title if it matches our title
            if stripped.startswith("# ") and title and any(
                word.lower() in stripped.lower() for word in title.split()[:3]
            ):
                continue

            # Headings
            if stripped.startswith("#### "):
                doc.add_heading(stripped[5:], level=4)
            elif stripped.startswith("### "):
                doc.add_heading(stripped[4:], level=3)
            elif stripped.startswith("## "):
                doc.add_heading(stripped[3:], level=2)
            elif stripped.startswith("# "):
                doc.add_heading(stripped[2:], level=1)

            # Bullet points
            elif stripped.startswith("- ") or stripped.startswith("* "):
                text = stripped[2:]
                para = doc.add_paragraph(style='List Bullet')
                self._add_formatted_text(para, text)

            # Numbered lists
            elif re.match(r'^\d+\.\s', stripped):
                text = re.sub(r'^\d+\.\s', '', stripped)
                para = doc.add_paragraph(style='List Number')
                self._add_formatted_text(para, text)

            # Date lines (skip if already added)
            elif stripped.lower().startswith("date:") or stripped.lower().startswith("**date"):
                continue

            # Horizontal rules
            elif stripped in ("---", "***", "___"):
                doc.add_paragraph("─" * 50)

            # Regular paragraph
            else:
                para = doc.add_paragraph()
                self._add_formatted_text(para, stripped)

        # Save
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc.save(output_path)

    def _add_formatted_text(self, paragraph, text: str):
        """Parse bold/italic/links markdown and add formatted runs."""
        # First handle markdown links [text](url)
        link_pattern = r'\[([^\]]+)\]\(([^)]+)\)'

        last_end = 0
        for match in re.finditer(link_pattern, text):
            # Add text before the link
            before = text[last_end:match.start()]
            if before:
                self._add_styled_runs(paragraph, before)

            # Add link text with URL
            link_text = match.group(1)
            link_url = match.group(2)
            run = paragraph.add_run(f"{link_text} ({link_url})")
            run.font.color.rgb = RGBColor(0x00, 0x66, 0xCC)
            run.underline = True

            last_end = match.end()

        # Add remaining text after last link
        remaining = text[last_end:]
        if remaining:
            self._add_styled_runs(paragraph, remaining)

        # If no links were found, process normally
        if last_end == 0:
            self._add_styled_runs(paragraph, text)

    def _add_styled_runs(self, paragraph, text: str):
        """Handle bold and italic formatting."""
        parts = re.split(r'(\*\*.*?\*\*)', text)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                run = paragraph.add_run(part[2:-2])
                run.bold = True
            else:
                sub_parts = re.split(r'(\*.*?\*)', part)
                for sub in sub_parts:
                    if sub.startswith("*") and sub.endswith("*") and not sub.startswith("**"):
                        run = paragraph.add_run(sub[1:-1])
                        run.italic = True
                    else:
                        paragraph.add_run(sub)
