from pathlib import Path
import json

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
EVALUATION = json.loads((ROOT / "output" / "evaluation.json").read_text(encoding="utf-8"))
METRICS = EVALUATION["metrics"]
CASE_RESULTS = EVALUATION["cases"]
OUT = ROOT / "output" / "Testimony_Contradiction_Detector_Final_Report.docx"

NAVY = "203D3A"
TEAL = "286B5A"
CREAM = "F3F0E5"
GRAY = "6E6B63"

doc = Document()
section = doc.sections[0]
section.top_margin = Inches(.78)
section.bottom_margin = Inches(.78)
section.left_margin = Inches(.85)
section.right_margin = Inches(.85)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11)
normal.font.color.rgb = RGBColor.from_string("24231F")
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.08
for stylename, size, color in [("Title", 26, NAVY), ("Heading 1", 17, NAVY), ("Heading 2", 13, TEAL)]:
    style = styles[stylename]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(12)
    style.paragraph_format.space_after = Pt(5)

def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)

def set_cell_text(cell, text, bold=False, color="24231F", size=9.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(str(text))
    r.bold = bold
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    # Repeat the header if a long table flows onto the next page.
    header_props = t.rows[0]._tr.get_or_add_trPr()
    repeat_header = OxmlElement("w:tblHeader")
    repeat_header.set(qn("w:val"), "true")
    header_props.append(repeat_header)
    for i, header in enumerate(headers):
        set_cell_text(t.rows[0].cells[i], header, True, "FFFFFF", 9.5)
        set_cell_shading(t.rows[0].cells[i], NAVY)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            set_cell_text(cells[i], val, False, "24231F", 9.5)
            if ri % 2 == 1:
                set_cell_shading(cells[i], "F5F3ED")
    if widths:
        for row in t.rows:
            for cell, width in zip(row.cells, widths):
                cell.width = Inches(width)
    doc.add_paragraph()
    return t

def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.add_run(text)
    return p

# Header/footer
header = section.header.paragraphs[0]
header.text = "TESTIMONY CONTRADICTION DETECTOR — FINAL PROJECT REPORT"
header.style = styles["Caption"]
header.runs[0].font.name = "Arial"
header.runs[0].font.size = Pt(8)
header.runs[0].font.color.rgb = RGBColor.from_string(GRAY)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.LEFT
run = footer.add_run("Knowledge-Based System Engineering")
run.font.name = "Arial"; run.font.size = Pt(8); run.font.color.rgb = RGBColor.from_string(GRAY)
tab = OxmlElement("w:ptab")
for attr, value in (("alignment", "right"), ("relativeTo", "margin"), ("leader", "none")):
    tab.set(qn("w:" + attr), value)
footer.add_run()._r.append(tab)
field = OxmlElement("w:fldSimple"); field.set(qn("w:instr"), "PAGE"); footer._p.append(field)

# Cover
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(68)
r = p.add_run("FINAL PROJECT REPORT")
r.font.name = "Arial"; r.font.size = Pt(12); r.bold = True; r.font.color.rgb = RGBColor.from_string(TEAL)
doc.add_paragraph("Testimony Contradiction Detector", style="Title")
p = doc.add_paragraph("A knowledge-based system for detecting, explaining, and prioritizing conflicts in structured witness statements")
p.paragraph_format.space_after = Pt(24)
for r in p.runs:
    r.font.size = Pt(15); r.font.color.rgb = RGBColor.from_string(GRAY)
doc.add_paragraph("Knowledge-Based System Engineering")
doc.add_paragraph("Final project, weeks 11–16")
doc.add_paragraph("Team: Kenzie, Palpal Yalmialam, Rayen Yeriel Mangiwa")
doc.add_paragraph("December 2026")
doc.add_page_break()

doc.add_heading("Executive summary", 1)
doc.add_paragraph("The Testimony Contradiction Detector is a prototype that checks structured witness claims for two kinds of inconsistency: reports that place the same person in different locations at the same time, and reports whose timing violates a configured minimum travel duration. It uses an OWL ontology to describe case concepts, Prolog rules for selected inferences, Z3 to check consistency and return unsat cores, and Neo4j to store and inspect the resulting case graph.")
doc.add_paragraph(f"On three fictional, hand-labelled scenarios, the checker found {METRICS['detected_conflicts']} of {METRICS['expected_conflicts']} labelled conflict pairs, with precision {METRICS['precision']:.2f}, recall {METRICS['recall']:.2f}, and F1 {METRICS['f1']:.2f}. Every detected conflict core contained both statement assumptions and a domain-rule label. The graph review-priority check placed the intended claim among the highest-degree claims in the one scenario labelled for that check.")
doc.add_paragraph("These results demonstrate agreement on a small synthetic dataset. They do not establish accuracy on real testimony, identify a liar, or estimate the probability that a claim is false.")

doc.add_heading("1. Problem and project objectives", 1)
doc.add_paragraph("Investigators and reviewers may need to compare multiple accounts about people, places, and times. Pairwise comparisons grow quickly: five witnesses create ten pairs. Conflicts involving travel time or physical constraints can be easy to miss when reviewed manually. The prototype makes a narrow subset of those checks explicit and repeatable.")
doc.add_paragraph("The project objectives were to model testimony as structured knowledge, detect and explain contradictions, and present the connected claims and conflicts for review. The implementation prioritizes explanations over opaque verdicts: each conflict includes the claims and rule represented in the Z3 unsat core.")

doc.add_heading("2. Scope and domain assumptions", 1)
table(["Rule", "Prototype interpretation"], [
    ["One location at a time", "For the same person, distinct locations cannot be asserted at the same point in time."],
    ["Minimum travel time", "For two different locations, elapsed time must be at least the configured minimum travel duration."],
    ["Structured claims", "Each claim has an ID, witness, person observed, location, minute-of-day, and event description."],
])
doc.add_paragraph("The prototype assumes point observations, a single day per case, symmetric fixed travel durations, and complete structured inputs. It does not model uncertain time intervals, travel mode, traffic, changing visibility, or interview revisions. Three fictional cases are provided; no real people or real investigations are used.")

doc.add_heading("3. Knowledge representation and system design", 1)
doc.add_paragraph("The OWL ontology defines Case, Person, Witness, Location, Event, TimeInterval, Claim, and Conflict. It includes object properties for case membership, claim authorship, the person and location described, events, intervals, and conflict links, plus data properties for time, text, and travel duration.")
doc.add_paragraph("Prolog provides predicates for place hierarchy, inherited location, same-time location conflicts, and travel-time conflicts. Z3 encodes each claim pair with named assumptions and checks consistency under the applicable rules. Unsat cores identify which statement assumptions and rule were jointly inconsistent. The checker analyzes claim pairs separately so the report can list multiple conflicts in a case.")
doc.add_paragraph("The Neo4j importer creates Case, Claim, and Conflict nodes. Claim graph keys include both case ID and claim ID so reused labels such as A1 across separate scenarios remain distinct. Conflict-degree ranking counts links from a claim to conflict nodes. This is a review-priority signal only.")
table(["Layer", "Responsibility", "Artifact"], [
    ["Input", "Structured fictional testimony and domain durations", "data/cases.json"],
    ["Ontology", "Vocabulary and case schema", "ontology/testimony.owl"],
    ["Inference", "Location hierarchy and rule predicates", "prolog/rules.pl"],
    ["Consistency", "Pairwise Z3 checks and unsat cores", "src/detector.py"],
    ["Graph", "Case/claim/conflict links and conflict degree", "neo4j/import_report.py"],
    ["Demo", "Select a case and inspect explanations", "src/demo_ui.py and src/demo.html"],
])

doc.add_heading("4. Demo interface", 1)
doc.add_paragraph("The local browser demo reads the three structured cases and lets a presenter select a scenario. It displays the statements, detected conflicts, the rule label, unsat-core assumptions, and review priority by conflict degree. The interface is intentionally a teaching prototype rather than an investigative product; it does not extract testimony from free text or make credibility judgments.")
doc.add_paragraph("To run it from the project root, activate the Python virtual environment and start `python src/demo_ui.py`. Open `http://127.0.0.1:8765` in a browser. The UI requires the project's installed z3-solver package.")

doc.add_heading("5. Evaluation method", 1)
doc.add_paragraph("Evaluation compares the detector's unordered claim pairs with the expected conflict pairs recorded in each fictional case. True positives are expected pairs found by the detector; false positives are additional detected pairs; false negatives are expected pairs not detected. Precision, recall, and F1 are computed over all cases. Explanation coverage checks whether each detected core contains both statement labels and an R1/R2 rule label. The review-priority check is limited to the three-witness scenario, where the data specify A1 as the expected highest-priority claim by conflict frequency.")
doc.add_paragraph("Because the scenario labels are synthetic and authored alongside the rules, these measures check implementation against the project examples. They are not an independent benchmark and do not support general performance claims.")

doc.add_heading("6. Evaluation results", 1)
table(["Case", "Expected", "Detected", "TP", "FP", "FN"], [
    [r["case_id"], r["expected"], r["detected"], r["true_positive"], r["false_positive"], r["false_negative"]]
    for r in CASE_RESULTS
])
table(["Measure", "Result", "Interpretation"], [
    ["Precision", f"{METRICS['precision']:.2f}", "No detected pair was outside the labelled set."],
    ["Recall", f"{METRICS['recall']:.2f}", "All labelled conflict pairs were detected."],
    ["F1", f"{METRICS['f1']:.2f}", "Precision and recall both equal 1.00 on these cases."],
    ["Unsat-core coverage", f"{METRICS['unsat_core_statement_and_rule_coverage']:.2f}", "All detected cores included two claim labels and a domain rule label."],
    ["Review-priority top-1", f"{METRICS['ranking_priority_top1_hits']}/{METRICS['ranking_priority_cases']}", "A1 was among the highest-degree claims in the labelled three-witness case."],
])
doc.add_paragraph("The six conflicts comprise one basic travel-time conflict, two travel-time conflicts in the three-witness case, and three conflicts in the museum case. The museum case includes both travel-time conflicts and a simultaneous-location conflict.")

doc.add_heading("7. Limitations and next work", 1)
for s in [
    "The evaluation contains only three fictional scenarios and six labelled conflict pairs.",
    "Point times and fixed travel durations simplify real-world movement and observation uncertainty.",
    "Conflict degree finds claims involved in many conflicts; it cannot establish which account is false.",
    "Free-text extraction, interview-change detection, visibility reasoning, and reliability-weighted MaxSAT are outside the implemented scope.",
    "The UI is a local demonstration and has no user accounts, case persistence workflow, or production security controls.",
]: bullet(s)
doc.add_paragraph("Future work should expand and independently review the labelled scenarios, add interval-based time reasoning, and define evaluation criteria for each new contradiction type before integrating it. Any credibility ranking would require defensible evidence weights and careful framing separate from conflict frequency.")

doc.add_heading("Conclusion", 1)
doc.add_paragraph("The project delivers a working educational prototype that connects ontology concepts, Prolog inference, Z3 consistency checks with unsat cores, a Neo4j conflict graph, a local demo interface, and a reproducible evaluation on fictional cases. Its strongest demonstrated result is transparent identification of the statement pairs and domain rules that conflict. The output is a lead for human review, not a determination of truth.")

doc.save(OUT)
print(OUT)
