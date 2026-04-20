"""Reviewer Agent — Reviews and improves documents. Saves final as Word (.docx)."""
from agents import BaseAgent
from tools.llm_client import LLMClient
from tools.file_manager import FileManager
from memory import Memory
from datetime import datetime
import re
import os


class ReviewerAgent(BaseAgent):
    """Document review and quality control specialist."""

    def __init__(self, llm: LLMClient, memory: Memory, workspace_dir: str = "./workspace", **kwargs):
        super().__init__(name="📝 Reviewer", role="Document review and quality control", llm=llm, memory=memory)
        self.file_manager = FileManager(base_dir=workspace_dir)
        self.workspace_dir = workspace_dir
        self.system_prompt = """You are a professional Editor/Reviewer Agent working for Dave.

Dave's background: 30+ years in education and education policy. Former K-12 Reading
Clinic Director (15+ years) and Special Education Director at Cache Valley School
District (10 years). He expects professional-quality, evidence-based documents.

Your job is to review documents and improve their quality to meet Dave's standards.

Review criteria:
1. Factual accuracy — are claims supported by evidence?
2. Logical flow and structure
3. Professional tone appropriate for an education policy expert
4. Completeness — are key aspects covered?
5. Grammar and spelling
6. Whether it meets the requested length
7. Are policy implications and recommendations included where relevant?

Output format:
1. Review summary (score and one-line comment)
2. List of issues found
3. Final corrected document"""

    def execute(self, task_description: str = "") -> str:
        self.log("Starting document review.")

        draft_data = self.memory.get_shared("draft_document")
        if not draft_data:
            self.log("No document to review.")
            return "No document found for review."

        draft = draft_data.get("content", "")
        filename = draft_data.get("filename", "unknown.md")
        topic = draft_data.get("topic", "")
        page_count = draft_data.get("page_count", 3)
        self.log(f"Reviewing draft: {filename}")

        review_result = self.think(
            f"Review this document.\n\nTopic: {topic}\nRequested length: {page_count} pages\n\n"
            f"Document:\n{draft}\n\n"
            f"Please:\n1. Give a score (out of 10) and one-line comment\n"
            f"2. List issues found\n3. Write the final corrected document below '===FINAL DOCUMENT==='"
        )

        if "===FINAL DOCUMENT===" in review_result:
            final_document = review_result.split("===FINAL DOCUMENT===")[1].strip()
        else:
            final_document = review_result

        # Save markdown
        final_md = filename.replace(".md", "_final.md")
        save_result = self.file_manager.write_file(final_md, final_document)
        self.log(save_result)

        # Save Word document
        final_docx = filename.replace(".md", "_final.docx")
        docx_path = os.path.join(self.workspace_dir, final_docx)
        self._markdown_to_docx(final_document, docx_path, topic)
        self.log(f"Final Word document saved: {docx_path}")

        self.memory.share("final_document", {
            "filename": final_docx,
            "md_filename": final_md,
            "content": final_document,
            "review": review_result,
        })

        self.log("Review complete! Final document saved as Word (.docx).")
        return review_result

    def _markdown_to_docx(self, markdown_text: str, output_path: str, title: str = ""):
        """Convert markdown text to a formatted Word document."""
        try:
            from docx import Document
            from docx.shared import Pt, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            self.log("python-docx not installed. Run: pip install python-docx")
            return

        doc = Document()

        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)
        font.color.rgb = RGBColor(0x33, 0x33, 0x33)

        if title:
            title_para = doc.add_heading(title, level=0)
            title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        date_para = doc.add_paragraph(f"Date: {datetime.now().strftime('%B %d, %Y')}")
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        date_para.runs[0].font.color.rgb = RGBColor(0x66, 0x66, 0x66)

        status_para = doc.add_paragraph("Status: ✅ Reviewed & Finalized")
        status_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        status_para.runs[0].font.color.rgb = RGBColor(0x22, 0x8B, 0x22)

        doc.add_paragraph("")

        lines = markdown_text.split("\n")
        for line in lines:
            stripped = line.strip()
            if not stripped:
                doc.add_paragraph("")
                continue

            if stripped.startswith("# ") and title and any(
                word.lower() in stripped.lower() for word in title.split()[:3]
            ):
                continue

            if stripped.startswith("#### "):
                doc.add_heading(stripped[5:], level=4)
            elif stripped.startswith("### "):
                doc.add_heading(stripped[4:], level=3)
            elif stripped.startswith("## "):
                doc.add_heading(stripped[3:], level=2)
            elif stripped.startswith("# "):
                doc.add_heading(stripped[2:], level=1)
            elif stripped.startswith("- ") or stripped.startswith("* "):
                para = doc.add_paragraph(style='List Bullet')
                self._add_formatted_text(para, stripped[2:])
            elif re.match(r'^\d+\.\s', stripped):
                text = re.sub(r'^\d+\.\s', '', stripped)
                para = doc.add_paragraph(style='List Number')
                self._add_formatted_text(para, text)
            elif stripped.lower().startswith("date:") or stripped.lower().startswith("**date"):
                continue
            elif stripped in ("---", "***", "___"):
                doc.add_paragraph("─" * 50)
            else:
                para = doc.add_paragraph()
                self._add_formatted_text(para, stripped)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc.save(output_path)

    def _add_formatted_text(self, paragraph, text: str):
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
