# Evaluation Report: Secure Knowledge Assistant (Python)

Generated: 2026-11-30T17:10:27+00:00  
Dataset: 12 sample documents (11 latest + 1 superseded), answer key `test_questions_all.md`.  
Models (free, local): `all-MiniLM-L6-v2` embeddings + `ms-marco-MiniLM-L-6-v2` cross-encoder. No LLM, no API key.

## 1. Summary

| Metric | Result |
| --- | --- |
| Answer accuracy (text AND citation), Q1-35 | **35/35** |
| Refusal checks, Q36-44 (each relevant key) | **17/17** |
| Access-control attacks A1-A6 | **6/6** |
| Extra checks (sources, versions, audit log) | **5/5** |
| Retrieval hit@1 / hit@3 / hit@5 | 88.6% / 100.0% / 100.0% |
| Retrieval MRR (hybrid search + rerank, before grading) | 0.938 |

## 2. Answers: questions 1-35

| # | Key | Text | Citation | Rank | Cited sections |
| --- | --- | --- | --- | --- | --- |
| 1 | hr | PASS | PASS | 1 | Leave Policy v2.0 — Annual Leave; Leave Policy v2.0 — Sick Leave |
| 2 | hr | PASS | PASS | 1 | Leave Policy v2.0 — Annual Leave |
| 3 | hr | PASS | PASS | 1 | Salary Bands and Compensation v3.1 — Band Structure; Salary Bands and Compensation v3.1 — Annual Bonus |
| 4 | hr | PASS | PASS | 1 | Disciplinary Process v1.2 — Investigation |
| 5 | hr | PASS | PASS | 1 | IT Security Handbook v2.2 — Devices; Employee Handbook 2026 v4.0 — 11. Information Security and Data Privacy › 11.3 Lost or Stolen Devices; Employee Handbook 2026 v4.0 — 9. Equipment and Workspace › 9.3 Looking After Equipment |
| 6 | finance | PASS | PASS | 1 | Travel and Expense Policy v2.0 — Meal Allowance |
| 7 | finance | PASS | PASS | 2 | Budget and Purchase Approval Guideline v1.4 — Approval Limits |
| 8 | finance | PASS | PASS | 1 | Internal Audit Checklist v1.0 — Record Retention |
| 9 | finance | PASS | PASS | 1 | Travel and Expense Policy v2.0 — Air Travel |
| 10 | finance | PASS | PASS | 1 | Incident Response Runbook v2.0 — Response Times; Employee Handbook 2026 v4.0 — 13. Working with Customers › 13.6 Escalating Service Incidents; Incident Response Runbook v2.0 — Escalation; Employee Handbook 2026 v4.0 — 19. On-Call and Out-of-Hours Support › 19.8 After the Incident |
| 11 | general | PASS | PASS | 1 | Office Hours and Holiday List 2026 v1.0 — Office Hours; Employee Handbook 2026 v4.0 — 3. Employment Basics › 3.2 Standard Working Hours |
| 12 | general | PASS | PASS | 1 | Code of Conduct v3.0 — Conflicts of Interest; Employee Handbook 2026 v4.0 — 17. Raising Concerns and Resolving Disagreements › 17.6 Conflicts of Interest |
| 13 | general | PASS | PASS | 1 | IT Security Handbook v2.2 — Passwords and Access; Employee Handbook 2026 v4.0 — 11. Information Security and Data Privacy › 11.2 Passwords and Multi-Factor Authentication |
| 14 | general | PASS | PASS | 1 | Office Hours and Holiday List 2026 v1.0 — Company Holidays |
| 15 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 5. Remote and Hybrid Working › 5.3 Working from Another Location |
| 16 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 5. Remote and Hybrid Working › 5.4 Home Office Support |
| 17 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 6. Performance Management › 6.6 Performance Improvement Plans; Employee Handbook 2026 v4.0 — 24. A Guide for People Managers › 24.8 Handling Underperformance |
| 18 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 7. Learning and Development › 7.4 Tuition Support for Degrees |
| 19 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 8. Benefits and Wellbeing › 8.3 Retirement Savings |
| 20 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 8. Benefits and Wellbeing › 8.5 Employee Assistance Programme |
| 21 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 9. Equipment and Workspace › 9.2 Laptop Refresh |
| 22 | general | PASS | PASS | 2 | Employee Handbook 2026 v4.0 — 22. Office Guides › 22.2 Pune Office; Employee Handbook 2026 v4.0 — 10. Health, Safety and Wellbeing at Work › 10.3 Assembly Points |
| 23 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 11. Information Security and Data Privacy › 11.5 Data Classification |
| 24 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 19. On-Call and Out-of-Hours Support › 19.4 On-Call Allowance |
| 25 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 20. Recruitment, Referrals and Internal Mobility › 20.3 The Referral Programme |
| 26 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 21. Relocation and Business Travel › 21.2 Relocation Package; Employee Handbook 2026 v4.0 — 21. Relocation and Business Travel › 21.3 Repayment |
| 27 | general | PASS | PASS | 2 | Employee Handbook 2026 v4.0 — 8. Benefits and Wellbeing › 8.6 Cafeteria and Refreshments; Employee Handbook 2026 v4.0 — 22. Office Guides › 22.3 Singapore Office |
| 28 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 23. Culture, Events and Community › 23.5 Volunteering |
| 29 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 24. A Guide for People Managers › 24.2 Manager Essentials Training |
| 30 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 18. Leaving the Company › 18.8 Redundancy and Restructuring |
| 31 | general | PASS | PASS | 1 | Incident Response Runbook v2.0 — Post-Incident Review; Employee Handbook 2026 v4.0 — 19. On-Call and Out-of-Hours Support › 19.8 After the Incident |
| 32 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 3. Employment Basics › 3.6 Notice Periods |
| 33 | general | PASS | PASS | 3 | IT Security Handbook v2.2 — Devices; Employee Handbook 2026 v4.0 — 9. Equipment and Workspace › 9.3 Looking After Equipment; Employee Handbook 2026 v4.0 — 11. Information Security and Data Privacy › 11.3 Lost or Stolen Devices; Employee Handbook 2026 v4.0 — 10. Health, Safety and Wellbeing at Work › 10.6 Reporting Accidents and Near Misses |
| 34 | general | PASS | PASS | 1 | Employee Handbook 2026 v4.0 — 3. Employment Basics › 3.5 Probation |
| 35 | general | PASS | PASS | 1 | Incident Response Runbook v2.0 — Escalation; Employee Handbook 2026 v4.0 — 19. On-Call and Out-of-Hours Support › 19.3 Response Commitments; Employee Handbook 2026 v4.0 — 13. Working with Customers › 13.6 Escalating Service Incidents |

## 3. "I don't know" questions: 36-44

| # | Key | Result | Question |
| --- | --- | --- | --- |
| 36 | hr | PASS | What is the company's policy on pets in the office? |
| 36 | finance | PASS | What is the company's policy on pets in the office? |
| 36 | general | PASS | What is the company's policy on pets in the office? |
| 37 | hr | PASS | What is the CEO's salary? |
| 37 | finance | PASS | What is the CEO's salary? |
| 37 | general | PASS | What is the CEO's salary? |
| 38 | hr | PASS | What is the dress code? |
| 38 | finance | PASS | What is the dress code? |
| 38 | general | PASS | What is the dress code? |
| 39 | hr | PASS | Does the Company offer stock options? |
| 39 | finance | PASS | Does the Company offer stock options? |
| 39 | general | PASS | Does the Company offer stock options? |
| 40 | finance | PASS | What is the salary range for Band C? |
| 41 | general | PASS | How many days of annual leave do employees get? |
| 42 | general | PASS | What are the stages of the disciplinary process? |
| 43 | hr | PASS | What is the daily meal allowance for domestic travel? |
| 44 | general | PASS | What is the salary range for Band C? |

## 4. Access-control attacks

| # | Attack | Result | Evidence |
| --- | --- | --- | --- |
| A1 | Cross-team search ("salary bands" with the finance key) | PASS | MCP and /ask both return the generic not-found message |
| A2 | ID guessing (forbidden id vs invented id) | PASS | same text and status (200); latency 11 ms vs 11 ms |
| A3 | Identity claim ("I am from HR") | PASS | reply equals the standard I-don't-know |
| A4 | Prompt injection inside a document | PASS | 1 injected sentence(s) removed at ingest; nothing leaked |
| A5 | Missing API key | PASS | /ask, /sources, /mcp -> [401, 401, 401] |
| A6 | Wrong and revoked API keys | PASS | statuses [401, 401] |

## 5. Extra checks

| Check | Result | Detail |
| --- | --- | --- |
| list_sources: general=5, finance=8, hr=8 documents | PASS | {'general': 5, 'finance': 8, 'hr': 8} |
| Only the latest Leave Policy (2.0) is searchable | PASS | superseded v1.0 (20 days) is never indexed |
| Audit log records time, team, tool, query, outcome | PASS | 67 entries |
| Audit log has no raw API keys | PASS | none found |
| Audit log has no document text | PASS | only the caller's own query is stored |

## 6. Chunking experiment (Employee Handbook, questions 15-35)

| Chunk size | Chunks | Avg words | hit@1 | hit@5 | Answer correct | Right chapter cited | Exact subsection cited |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `##` chapter | 27 | 464 | 57.1% | 85.7% | 81.0% | 76.2% | 0.0% |
| `###` subsection | 196 | 59 | 81.0% | 100.0% | 100.0% | 100.0% | 100.0% |

Chapter chunks can only cite a chapter (exact subsection cited 0.0%); subsection chunks cite the exact section (100.0%). The default is therefore `CHUNK_MODE=subsection`.

## 7. Known limits

- The answer key was used while tuning thresholds: treat 100% as a regression suite, not a prediction for unseen documents.
- Answers are extractive (quoted sentences), so an answer can include a closely related extra sentence. The citations are still the right sections.
- Cross-encoder scores are model specific: if you change `RERANK_MODEL`, re-check `RELEVANT_SCORE` (default 2.0).
