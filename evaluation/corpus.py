import json
from pathlib import Path
from textwrap import wrap

ROOT = Path(__file__).resolve().parent.parent

# Each verified fact has a question and an exact phrase expected in a correct answer.
POLICIES = [
    ("remote-work", "Remote Work Policy", "pdf", [
        ("Weekly allowance", "Staff may work remotely up to two days per week. The allowance applies to eligible hybrid employees.", "How many days per week can eligible staff work remotely?", "two"),
        ("Approval", "Submit remote days in the Team Calendar by Thursday noon for the following week, then ask your manager to approve.", "When must staff submit remote days for the following week?", "Thursday noon"),
        ("Availability", "Remote staff must be reachable between 10:00 and 15:00 Casablanca time, except at lunch.", "What are the core availability hours for remote staff?", "10:00"),
    ], "Can employees claim reimbursement for a second home office?"),
    ("employee-handbook", "Employee Handbook", "docx", [
        ("Probation", "The standard probation review takes place after 90 calendar days. The manager records the decision with People Operations.", "When is the standard probation review?", "90"),
        ("Learning", "Employees receive 24 hours of paid learning time per calendar year. Schedule learning time with your lead.", "How much paid learning time is available per year?", "24"),
        ("Directory", "People Operations updates the company directory every Monday morning. Send corrections to the internal people team.", "When is the company directory updated?", "Monday"),
    ], "Which company stocks are offered to interns?"),
    ("it-security", "IT Security Policy", "txt", [
        ("Screen lock", "Company laptops lock automatically after five minutes of inactivity. Manually lock the session when stepping away.", "How soon must an idle laptop lock?", "five minutes"),
        ("Multi-factor authentication", "Staff must use a hardware security key to sign in to privileged company accounts. Request a spare key from IT.", "What authentication device is required for privileged accounts?", "hardware security key"),
        ("Device loss", "Report a missing laptop to the IT service desk within 30 minutes of discovery, even when full-disk encryption is enabled.", "How quickly must someone report a missing laptop?", "30 minutes"),
    ], "Which antivirus vendor will the company use in 2032?"),
    ("incident-management", "Incident Management Procedure", "pdf", [
        ("Coordination", "The on-call incident commander creates an incident channel in the internal messaging workspace.", "Who opens the incident coordination channel?", "incident commander"),
        ("Communications", "Publish internal updates every 30 minutes during severity-one incidents. Include a time for the next update.", "How often should teams post updates during a severity-one incident?", "30 minutes"),
        ("Review", "Complete a blameless incident review within five working days after resolution.", "What is the deadline for a blameless incident review?", "five working days"),
    ], "What is the direct phone number of the incident commander today?"),
    ("development", "Software Development Guidelines", "docx", [
        ("Review", "A maintainer must obtain two independent approvals for changes to shared service interfaces.", "How many approvals are required for changes to shared service interfaces?", "two"),
        ("Branches", "Delete feature branches after merge when they have no open dependencies. Use a fresh branch for follow-up changes.", "When should a feature branch without dependencies be removed?", "after merge"),
        ("Release freeze", "The regular production deployment freeze begins at 16:00 on Fridays. The on-call lead authorizes exceptions.", "What time does the Friday production deployment freeze begin?", "16:00"),
    ], "Which features were approved for next year's product roadmap?"),
    ("privacy", "Politique de protection des données", "pdf", [
        ("Conservation", "Les exports de diagnostic sont supprimés après sept jours. Le responsable de service confirme la suppression.", "Combien de temps conserve-t-on les exports de diagnostic ?", "sept jours"),
        ("Accès", "Les dossiers de données sensibles sont revus chaque trimestre par l'équipe de gouvernance.", "À quelle fréquence les accès sensibles sont-ils revus ?", "trimestre"),
        ("Demandes", "Les demandes d'accès aux données sont enregistrées dans le registre de confidentialité.", "Où enregistre-t-on les demandes d'accès aux données ?", "registre de confidentialité"),
    ], "Quel est le salaire du délégué à la protection des données ?"),
    ("onboarding", "Onboarding Guide", "txt", [
        ("Welcome", "New starters attend the welcome session at 09:30 on their first day. The session covers workplace access.", "When is the new-starter welcome session?", "09:30"),
        ("Buddy", "A designated onboarding buddy checks in twice weekly for the first month.", "How often does the onboarding buddy check in?", "twice"),
        ("Equipment", "Collect your laptop and security key at the IT counter on level 2. Bring your staff badge.", "Where do new hires collect a laptop and security key?", "level 2"),
    ], "What is the name of my assigned onboarding buddy?"),
    ("leave", "Gestion des congés", "docx", [
        ("Préavis", "Pour un congé planifié de cinq jours ou plus, soumettre une demande trois semaines à l'avance.", "Quel préavis faut-il pour un congé planifié de cinq jours ?", "trois semaines"),
        ("Validation", "Le responsable direct valide les demandes de congé dans le portail RH.", "Qui valide les demandes de congé ?", "responsable direct"),
        ("Report", "Les jours de congé reportés doivent être pris avant le 31 mars de l'année suivante.", "Quelle est la date limite d'utilisation des congés reportés ?", "31 mars"),
    ], "Quel est mon solde personnel de congés aujourd'hui ?"),
    ("cloud", "Cloud Infrastructure Guide", "txt", [
        ("Backups", "The infrastructure team runs automated encrypted database backups every night.", "How often are encrypted database backups taken?", "every night"),
        ("Restores", "Perform a test restore monthly in the recovery sandbox. Record measured recovery time.", "How often is a test restore required?", "monthly"),
        ("Tagging", "Tag all managed cloud resources with a cost-center code and owning team before provisioning.", "Which two ownership tags are required on cloud resources?", "owning team"),
    ], "What is the production database password?"),
    ("expenses", "Remboursement des frais", "pdf", [
        ("Dépôt", "Les notes de frais doivent être envoyées sous 15 jours après la dépense.", "Quel délai s'applique au dépôt d'une note de frais ?", "15 jours"),
        ("Repas", "Le plafond de remboursement d'un repas en déplacement est de 180 MAD par personne.", "Quel est le plafond par repas en déplacement ?", "180 MAD"),
        ("Justificatif", "Une facture datée est exigée pour toute dépense supérieure à 50 MAD.", "Quel justificatif est exigé au-delà de 50 MAD ?", "facture datée"),
    ], "Quels sont les numéros de la carte bancaire du service financier ?"),
    ("quality", "Quality Assurance Guidelines", "md", [
        ("Regression", "Run the regression suite before promoting a release candidate to staging.", "When must the regression suite run for a release candidate?", "before"),
        ("Acceptance", "A product owner signs off on the acceptance checklist before a public release.", "Who signs the acceptance checklist?", "product owner"),
        ("Triage", "The QA team triages newly reported defects each Wednesday afternoon.", "When do QA staff triage newly reported defects?", "Wednesday"),
    ], "What was the exact number of bugs open on a date in 2021?"),
    ("continuity", "Business Continuity Plan", "docx", [
        ("Recovery target", "The target recovery time for the internal service portal is four hours after disaster declaration.", "What is the recovery time target for the portal?", "four hours"),
        ("Drills", "Continuity exercises take place twice a year. The continuity lead selects a different scenario for each drill.", "How frequently are continuity exercises held?", "twice"),
        ("Fallback", "If the service portal is unavailable, file urgent internal requests using the operations hotline.", "How should employees file urgent requests during a portal outage?", "operations hotline"),
    ], "Which insurer covers the company headquarters?"),
]


def build(directory=ROOT / "data" / "demo_documents"):
    from docx import Document
    from docx.shared import Pt
    from reportlab.pdfgen.canvas import Canvas

    directory.mkdir(parents=True, exist_ok=True)
    dataset, paths = [], []
    for slug, title, kind, facts, gap in POLICIES:
        path = directory / f"{slug}.{kind}"
        paths.append(path)
        header = f"{title} - Northline Systems (fictional / fictive)"
        if kind == "pdf":
            pdf = Canvas(str(path), pagesize=(612, 792), invariant=True)
            pdf.setTitle(title)
            pdf.setAuthor("Northline Systems (fictional)")
            for index, (section, fact, _, _) in enumerate(facts, 1):
                pdf.setFont("Helvetica", 12)
                for line, value in enumerate([header, "", section, "", *wrap(fact, 75)]):
                    pdf.drawString(55, 719 - line * 20, value)
                pdf.drawCentredString(306, 48, str(index))
                pdf.showPage()
            pdf.save()
        elif kind == "docx":
            document = Document()
            for style in ("Normal", "Title", "Heading 1"):
                document.styles[style].font.name = "Times New Roman"
                document.styles[style].font.size = Pt({"Normal": 12, "Title": 18, "Heading 1": 15}[style])
            document.add_paragraph(title, "Title")
            document.add_paragraph("Northline Systems (fictional / fictive)")
            for section, fact, _, _ in facts:
                document.add_heading(section, level=1)
                document.add_paragraph(fact)
            document.save(path)
        else:
            path.write_text(header + "\n\n" + "\n\n".join(f"{section}\n{fact}" for section, fact, _, _ in facts),
                            encoding="utf-8")
        for index, (section, fact, question, expected) in enumerate(facts, 1):
            dataset.append({"id": f"{slug}-{index}", "question": question, "expected_answer": fact,
                            "expected_phrase": expected, "relevant_document_ids": [slug],
                            "relevant_pages": [index] if kind == "pdf" else [],
                            "relevant_sections": [section] if kind == "docx" else [],
                            "category": slug, "answerable": True})
        dataset.append({"id": f"{slug}-gap", "question": gap, "expected_answer": None, "expected_phrase": None,
                        "relevant_document_ids": [], "relevant_pages": [], "relevant_sections": [],
                        "category": slug, "answerable": False})
    return paths, dataset


if __name__ == "__main__":
    _, dataset = build()
    (ROOT / "evaluation" / "dataset.json").write_text(json.dumps(dataset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
