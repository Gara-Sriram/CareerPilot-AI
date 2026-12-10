# Emergent project submission

**CareerPilot AI**

## Project description

CareerPilot AI helps students turn placement preparation into a daily plan they can follow and revise. It extracts skills and project evidence from a PDF resume, compares them with a target job, and schedules practice around the student's availability. Mock interviews test the skills the student is practicing. The evaluator scores each answer against a rubric and, for SQL questions, quotes the explanation that earned credit and identifies the next concept to practice. When an answer on a target skill falls below the accuracy threshold and the plan has unfinished work, CareerPilot can reprioritize that topic while preserving completed tasks. Students can compare saved roadmap versions to see which tasks moved, which were added, and why. Agent Activity links the change to the grading and decision recorded during the interview. The credential-free demo opens a fictional Backend Developer workspace with a sample resume, job, and seven-day roadmap ready to try.

## Objectives

- Explain skill gaps with resume, self-report and observed interview evidence.
- Generate time-bounded learning plans and preserve completion history.
- Use interview results to decide when to replan.
- Make agent execution and recovery visible through actual activity events.
- Give students control over personal data, job records and saved progress.

## Demo and optional live integrations

- **Credential-free demo.** **Explore live demo** creates a fresh fictional Backend Developer workspace with a sample resume, labeled sample jobs, adaptive questions drawn from a question bank, and deterministic scoring. The Windows walkthrough used local SQLite and required zero external API keys.
- **Optional live integrations.** With provider credentials, regular workspaces can use Adzuna for live job search and an OpenAI-compatible endpoint for model-generated interview questions and rubric responses. Configure these through `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, and `LLM_API_KEY`. The [README](../README.md) documents the provider and local startup settings.

## One autonomous decision

After completing the day 1 Docker task, the demo student answered a Technical interview question about `GROUP BY`, window functions, and ranking orders with “GROUP BY aggregates into one row per customer. I don't know how to use window functions.”

The grader credited the grouping explanation, quoted “GROUP BY aggregates into one row per customer,” and identified keeping the original rows in a window calculation as the next concept to practice. Technical accuracy was **25%**. Advanced SQL was a required skill, the score was below the **50%** replanning threshold, and the roadmap had unfinished tasks. The orchestrator published version 2 when the student submitted the answer. Advanced SQL practice moved from **day 4 to day 2**, and the completed Docker task kept its original ID and status. The linked Agent Activity run recorded “Triggered replanning for Advanced SQL.”

## Three-minute demonstration

Start on the [local landing page](http://127.0.0.1:5173/) in a fresh browser session. The [README](../README.md) has the Windows startup steps.

| Time | Screen and action | Narration |
| --- | --- | --- |
| 0:00 to 0:20 | **Landing page.** Select **Explore live demo**. On **Overview**, show **Welcome, Aarav** and the **Demo mode** label. | “This fictional student is preparing for a Backend Developer placement. The demo is ready to use without API keys.” |
| 0:20 to 0:45 | **Overview.** Under **Preparation tasks**, select the completion button for **Docker · practice**. Show **1 of 7 tasks complete**. | “I'll complete the day 1 Docker task so we can see what happens to it when the roadmap changes.” |
| 0:45 to 1:20 | **Mock Interviews.** Keep **Technical**, **Beginner**, and **Backend Developer** selected. Select **Start interview**. In **Your answer**, enter `GROUP BY aggregates into one row per customer. I don't know how to use window functions.` Select **Submit answer**. | “The student explains grouping and leaves out a key part of the window function question. Watch for the roadmap update as soon as the answer is submitted.” |
| 1:20 to 1:55 | **Performance report.** Select **Finish and view report**. In **Question 1 · Advanced SQL**, show **Technical accuracy** at **25%**, the credited `GROUP BY` quote, and **Next concept to practice**. | “The grader shows the phrase that earned credit and points the student to how window calculations keep the original rows.” |
| 1:55 to 2:35 | **My Roadmap.** Select **Open roadmap** on the report. In **What changed**, show **Version 1 to version 2**, the Advanced SQL practice row moving from **Day 4** to **Day 2**, and the **New** task labels. Under **Version history**, select **Version 1**, show **1 of 7 complete**, then return to **Version 2** and show **1 completed task carried over**. | “SQL practice moved to the first unfinished day. The new exercises are labeled, and the completed Docker task carries over.” |
| 2:35 to 3:00 | **Agent Activity.** In **What changed**, select **View Agent Activity run**. In **Workflow trace**, point to **Triggered replanning for Advanced SQL** and **Published roadmap v2 with 7 tasks**. Show **Completed checkpoints**. | “This link opens the exact run that graded the answer, decided to replan, and published version 2. The decision is visible alongside the evidence that triggered it.” |

## Verification

- **Windows with SQLite.** All 32 backend tests, 3 frontend component tests, and 3 Chrome end-to-end tests passed. Frontend lint and the production build passed. Pytest reported six dependency deprecation warnings.
- **First-time browser walkthrough.** The full script flow passed in separate Chrome demo sessions at 1440 × 900 and 390 × 844. The mobile check used emulation.
- **Decision and retry checks.** A weak answer on required SQL created version 2. A strong answer on the same question and a weak answer on a topic outside the target kept version 1. Two concurrent copies of the weak SQL submission returned the same run ID and produced one graded answer and one new version.

## Next extensions

Broader skills and interview libraries would improve coverage across disciplines. OCR would help students with scanned resumes. A durable queue with distributed leases would support multiple API workers. Voice practice and additional approved job providers could follow after the text workflow has been evaluated with students.
