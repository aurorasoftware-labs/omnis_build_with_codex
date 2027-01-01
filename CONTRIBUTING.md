# Contributing to OMNIS

Read [CHANGES.md](CHANGES.md) before making a change. The owner must approve the reviewed diff before a commit, push, or PR, and separately approve merge or deployment.

OMNIS processes untrusted repository content. Keep source inspection bounded, and execute captured code only inside the restricted runner. Never place credentials in source, frontend variables, logs, or proof exports. Preserve the plan approval and proof checks. Describe implementation, test, and live deployment evidence separately.

For local setup, follow the [README](README.md#local-development). Use Python 3.13 and Node.js 24 with the checked-in lock files. Run checks relevant to the change:

```powershell
npm test
npm run build
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m scripts.check_source_secrets
```

On other platforms, invoke the equivalent Python executable from the virtual environment. Docker runner checks require an actual working Docker engine; report them as unrun if unavailable. Update [TESTING.md](TESTING.md) with actual results and [PROJECT_STATUS.md](PROJECT_STATUS.md) when status changes. For security reports, see [SECURITY.md](SECURITY.md).
