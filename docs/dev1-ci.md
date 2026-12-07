# Dev 1 continuous integration

First correct the misplaced backend packages in commit f7d76be: api, repositories, services and workers belong inside backend/app; move core/exceptions.py and core/transactions.py into backend/app/core; replace backend/app/main.py with the integration version at backend/main.py and remove the duplicate. Preserve existing core, algorithms and schemas.

Run backend tests from backend using `python -m unittest discover -s tests -v`. Run frontend checks from frontend using `npm ci`, `npm test`, `npm run generate:api`, `npm run typecheck`, `npm run build`.

The two workflows run on main pushes and pull requests. Dummy environment values are not real credentials. No live database or AI calls are intended. Future integration tests must use isolated infrastructure and a separate opt-in job. Do not add real secrets to these files. Enable required checks only after successful runs. CI is not deployment.

Python 3.12 and Node 22 are selected CI runtimes. OR-Tools currently has a version range in requirements-ai.txt; reproducibility is not fully pinned. Workflow execution must be verified on GitHub Actions.
