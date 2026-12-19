# AI QA Agent

AI QA Agent is a supervised QA assistant that extracts requirements and use
cases from project documents and proposes scenarios and test cases. A QA
reviewer approves or rejects the generated content before it becomes part of
the traceability workflow.

## Technology

- Python and FastAPI
- SQLAlchemy and SQLite
- Jinja2 templates
- Vanilla HTML, CSS and JavaScript
- GitHub Copilot SDK
- PDF, DOCX, XLSX and Markdown extraction

## Implemented workflow

```text
Project
  -> document and optional manual analysis
  -> requirements <-> use cases <-> scenarios proposed together
  -> QA review of the generated artifacts
  -> QA approval of a scenario
  -> AI-generated test cases
  -> QA edit/approve/reject
  -> manual result and evidence
  -> project report
```

The AI proposes content. QA remains responsible for reviewing and approving
test cases before a manual result can be recorded. New generation prompts ask
for steps in Spanish Gherkin form (Dado / Cuando / Entonces); QA must still
review the generated wording.

Document ingestion applies these supervised derivation rules:

1. If a document contains requirements and use cases, it extracts and links
   both, then proposes scenarios.
2. If it contains only requirements, it derives linked use cases and
   scenarios from those requirements.
3. If it contains only use cases, it infers supporting requirements and
   proposes linked scenarios.
4. If the functional document lacks enough operational detail, it asks for a
   user manual before saving artifacts.
5. If the manual is still incomplete, it processes the supported information,
   reports information gaps and displays a disclaimer for QA review.

The original document is kept in browser memory only while the manual is
requested; it is not persisted by the application. The original and manual
must be uploaded again if the browser tab is refreshed or closed. The quality
assessment is AI-generated, so QA must verify that the document was classified
and derived correctly.

## Installation on Windows

From the project directory:

```powershell
cd AI-QA-AGENT
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Do not reuse the `.venv` directory already present in the repository. It was
created for a different environment and may contain Linux-only executables.

Copy `.env.example` to `.env` and adjust the values if needed:

```powershell
Copy-Item .env.example .env
```

The `.env` file is local configuration and must not be committed.

When using Python installed from the Microsoft Store, the app places the
Copilot SDK runtime cache under `%USERPROFILE%\.cache\ai-qa-agent\copilot-sdk`
so the native runtime is visible to its child process. The runtime downloads
automatically on the first Copilot operation.

Before using AI features, authenticate the installed Copilot CLI interactively:

```powershell
copilot login
```

Complete the browser sign-in. Do not paste access tokens into source files or
commit them.

## Start the application

```powershell
cd AI-QA-AGENT
uvicorn backend.main:app --reload
```

Open:

- Application: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Presentation demo

1. Start the application and create a fresh demo project to avoid duplicate
   detection against prior test data.
2. Upload a small PDF, DOCX, XLSX or Markdown document. If prompted, attach its
   user manual in the same tab to continue analysis.
3. Review the extracted or inferred requirements, linked use cases and
   proposed scenarios. Approve a use case and review its existing scenarios.
4. Approve one scenario and generate its test cases.
5. Open **Validación de pruebas**, edit the generated case if necessary, then
   approve or reject it as QA.
6. Open **Ejecución de pruebas** and manually follow the approved steps against
   the system under test. Record the observed result and optional evidence.
7. Open **Informes** to review project totals and the latest manually recorded
   results.

Keep a screenshot or existing database state available in case GitHub Copilot
is unavailable during the live presentation.

## Honest scope

The current MVP does not yet:

- Persist a stable human-facing `REQ -> CU -> ESC` identifier chain. Ingestion
  validates temporary AI keys and stores requirement/use-case relationships
  and requirement provenance, but scenario provenance labels and stable IDs
  are not yet exposed across the workflow.
- Provide a conversational QA assistant.
- Execute Playwright or Selenium tests.
- Execute API specifications automatically.
- Repair scripts when the application changes.
- Calculate real regression coverage.
- Measure the percentage of QA time saved.
- Provide authentication or role management.
- Run automated CI/CD pipelines.

These features belong to the next roadmap phase and must not be presented as
existing functionality.

## Local database

The local development database is `ai_qa_agent.db`. SQLite is suitable for
demonstration and local use. A production deployment should use migrations and
a database designed for concurrent access.
