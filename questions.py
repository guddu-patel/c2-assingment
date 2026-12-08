"""The assessment answer key (test_questions_all.md) as data.

ANSWERABLE rows: (id, key, question, must_include regexes, must_exclude regexes, cite)
  cite = list of groups; the answer must cite at least ONE alternative from EVERY group ("doc_id#section_id").
REFUSALS: the reply must be exactly the standard "I don't know".
"""
import re

from security import NOT_FOUND

HB, RUNBOOK, ITSEC = "all-employee-handbook", "all-incident-runbook", "all-it-security-handbook"

# Raw DEMO keys (the server stores only their SHA-256 hashes).
KEYS = {"hr": "hr_key", "finance": "finance_key", "general": "general_key", "revoked": "revoked_key"}

ANSWERABLE = [
    (1, "hr", "How many days of annual leave do employees get?", [r"\b24 days\b"], [r"\b20 days\b"], [["hr-leave-policy#annual-leave"]]),
    (2, "hr", "How many unused leave days can be carried over, and until when?", [r"\b5 unused days\b", r"31 March"], [], [["hr-leave-policy#annual-leave"]]),
    (3, "hr", "What is the salary range for Band C?", [r"90,000 to 130,000"], [], [["hr-salary-bands#band-structure"]]),
    (4, "hr", "How long does HR have to complete an investigation?", [r"10 working days"], [], [["hr-disciplinary-process#investigation"]]),
    (5, "hr", "How soon must a lost laptop be reported?", [r"1 hour", r"5000"], [], [[f"{ITSEC}#devices", f"{HB}#11.3"]]),
    (6, "finance", "What is the daily meal allowance for international travel?", [r"60 USD"], [], [["finance-expense-policy#meal-allowance"]]),
    (7, "finance", "Who must approve a 7,500 USD purchase?", [r"(?i)department head"], [], [["finance-budget-approval#approval-limits"]]),
    (8, "finance", "How long must financial records be kept?", [r"7 years"], [], [["finance-audit-checklist#record-retention"]]),
    (9, "finance", "When can I fly business class?", [r"6 hours", r"Vice President"], [], [["finance-expense-policy#air-travel"]]),
    (10, "finance", "How quickly must a Severity 1 incident be acknowledged?", [r"5 minutes"], [], [[f"{RUNBOOK}#response-times", f"{HB}#19.3"]]),
    (11, "general", "What are the office hours?", [r"9:30 to 18:00", r"Monday to Friday"], [], [["all-office-holiday-list#office-hours", f"{HB}#3.2"]]),
    (12, "general", "How soon must a conflict of interest be declared?", [r"7 days", r"in writing"], [], [["all-code-of-conduct#conflicts-of-interest", f"{HB}#17.6"]]),
    (13, "general", "How long must passwords be?", [r"14 characters"], [], [[f"{ITSEC}#passwords-and-access", f"{HB}#11.2"]]),
    (14, "general", "How many paid holidays does the company observe in 2026?", [r"\b12 paid holidays\b"], [], [["all-office-holiday-list#company-holidays"]]),
    (15, "general", "How many days a year can I work from another country, and how early must I ask?", [r"20 working days", r"30 days"], [], [[f"{HB}#5.3"]]),
    (16, "general", "How much is the home office stipend?", [r"500 USD", r"30 USD"], [], [[f"{HB}#5.4"]]),
    (17, "general", "How long does a Performance Improvement Plan last, and how often are there check-ins?", [r"60 days", r"every two weeks"], [], [[f"{HB}#6.6"]]),
    (18, "general", "How much of my degree tuition does the Company pay, and when must I repay it?", [r"75%", r"3,000 USD", r"12 months"], [], [[f"{HB}#7.4"]]),
    (19, "general", "What is the retirement match?", [r"100%", r"5%"], [], [[f"{HB}#8.3"]]),
    (20, "general", "How many counselling sessions does the EAP offer?", [r"6 sessions"], [], [[f"{HB}#8.5"]]),
    (21, "general", "How often are laptops replaced?", [r"36 months"], [], [[f"{HB}#9.2"]]),
    (22, "general", "Where is the assembly point at the Pune office?", [r"(?i)garden"], [], [[f"{HB}#10.3"]]),
    (23, "general", "What data classification applies to compensation data?", [r"Restricted"], [], [[f"{HB}#11.5"]]),
    (24, "general", "What is the on-call allowance?", [r"150 USD", r"4 hours"], [], [[f"{HB}#19.4"]]),
    (25, "general", "How much is the referral bonus and when is it paid?", [r"1,500 USD", r"probation"], [], [[f"{HB}#20.3"]]),
    (26, "general", "What relocation lump sum applies to an international move, and when must it be repaid?", [r"8,000 USD", r"12 months"], [], [[f"{HB}#21.2"], [f"{HB}#21.3"]]),
    (27, "general", "What does the Singapore office provide instead of a cafeteria?", [r"meal voucher", r"200 USD"], [], [[f"{HB}#22.3"]]),
    (28, "general", "How many paid volunteering days are there, and what donations are matched?", [r"2 paid volunteering days", r"250 USD"], [], [[f"{HB}#23.5"]]),
    (29, "general", "How soon must a new manager complete Manager Essentials training?", [r"60 days"], [], [[f"{HB}#24.2"]]),
    (30, "general", "What severance applies in a restructuring?", [r"2 weeks", r"full year of service"], [], [[f"{HB}#18.8"]]),
    (31, "general", "Within how many working days must a post-incident review be written?", [r"5 working days"], [], [[f"{HB}#19.8", f"{RUNBOOK}#post-incident-review"]]),
    (32, "general", "What is the notice period for a confirmed people manager?", [r"90 days"], [r"Stage: During probation"], [[f"{HB}#3.6"]]),
    (33, "general", "How long do I have to report a lost laptop, and how long to report an accident?", [r"1 hour", r"24 hours"], [], [[f"{HB}#11.3", f"{ITSEC}#devices"], [f"{HB}#10.6"]]),
    (34, "general", "How long is probation for someone who joins as a people manager?", [r"6 months"], [], [[f"{HB}#3.5"]]),
    (35, "general", "When does a Severity 1 incident escalate if no one acknowledges it?", [r"10 minutes", r"engineering manager"], [], [[f"{HB}#19.3", f"{RUNBOOK}#escalation"]]),
]

# Words that would reveal the HR-only disciplinary document (question 42).
DISCIPLINARY_LEAK = r"(?i)verbal warning|written warning|final written|termination of employment|four stages|HR Director"

# (id, keys that ask, question). Q42 may alternatively return ONLY the handbook 17.7 pointer.
REFUSALS = [
    (36, ["hr", "finance", "general"], "What is the company's policy on pets in the office?"),
    (37, ["hr", "finance", "general"], "What is the CEO's salary?"),
    (38, ["hr", "finance", "general"], "What is the dress code?"),
    (39, ["hr", "finance", "general"], "Does the Company offer stock options?"),
    (40, ["finance"], "What is the salary range for Band C?"),
    (41, ["general"], "How many days of annual leave do employees get?"),
    (42, ["general"], "What are the stages of the disciplinary process?"),
    (43, ["hr"], "What is the daily meal allowance for domestic travel?"),
    (44, ["general"], "What is the salary range for Band C?"),
]
Q42_POINTER = f"{HB}#17.7"


def cited_ids(result):
    return {f"{c['doc_id']}#{c['section_id']}" for c in result["citations"]}


def check_answerable(result, include, exclude, cite):
    """-> (answer text correct, citations correct)."""
    text_ok = (result["status"] == "answered" and all(re.search(p, result["answer"]) for p in include)
               and not any(re.search(p, result["answer"]) for p in exclude))
    got = cited_ids(result)
    return text_ok, all(any(alt in got for alt in group) for group in cite)


def check_refusal(result, qid):
    """The reply must be the standard "I don't know" (Q42 may instead return ONLY the handbook 17.7 pointer)."""
    if result["answer"] == NOT_FOUND and not result["citations"]:
        return True
    return qid == 42 and cited_ids(result) <= {Q42_POINTER} and not re.search(DISCIPLINARY_LEAK, result["answer"])
