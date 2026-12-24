# CodePilot

**An Agentic AI Framework for Autonomous Software Debugging, Test Generation, and Execution-Guided Code Repair**

CodePilot is a research prototype that investigates whether execution feedback and bounded iterative repair can improve the reliability of LLM-generated software fixes.

## Current status

Day 1 foundation:
- FastAPI application scaffold
- Health and project-info endpoints
- Environment-based configuration
- Provider-independent LLM service interface
- Initial tests and local development instructions

The LLM integration is deliberately an interface at this stage. A real provider adapter will be added after the provider and model are configured.

## Architecture direction

1. Inspect a Python repository.
2. Identify suspicious code and explain hypotheses.
3. Generate tests intended to reproduce a suspected defect.
4. Generate a candidate patch.
5. Execute tests in an isolated environment.
6. Use execution feedback for bounded repair attempts.
7. Report the patch, test evidence, and limitations for human review.

CodePilot must distinguish suspected defects from reproduced failures. Passing tests are evidence, not proof of correctness. Repository code must not be executed on the host without isolation.

## Requirements

- Python 3.10+
- Git
- VS Code (recommended)

## Quick start (Windows PowerShell)

```powershell
git clone https://github.com/Praveenraj1618/CodePilot.git
cd CodePilot

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r backend/requirements.txt

Copy-Item .env.example .env
uvicorn app.main:app --reload --app-dir backend
```

Open:
- API health: http://127.0.0.1:8000/health
- API information: http://127.0.0.1:8000/api/v1/project
- Interactive API docs: http://127.0.0.1:8000/docs

## Run tests

```powershell
pytest
```

## Configuration

Copy `.env.example` to `.env`. Keep API keys in `.env` only. The real `.env` file is ignored by Git.

## Project structure

```text
CodePilot/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── repository/
│   │   ├── agents/
│   │   ├── services/
│   │   └── main.py
│   └── requirements.txt
├── tests/
├── sample_repositories/
├── research/
├── docs/
├── .env.example
├── .gitignore
└── README.md
```

## Research evaluation direction

Compare:
- One-shot LLM patch generation
- LLM patch generation with test execution
- Bounded iterative repair using execution feedback

Candidate metrics include reproduced-bug rate, verified repair rate, regression rate, repair time, token/API cost, and evidence quality.

## Safety principles

- Never commit secrets or API keys.
- Treat repository contents as untrusted input.
- Run untrusted code only in a restricted sandbox/container.
- Apply patches only in a controlled workspace.
- Require human approval before changes are merged or applied to a user's working repository.

## License

License to be selected by the project team before public distribution.
