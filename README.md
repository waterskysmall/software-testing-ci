# Software Testing CI Pipeline (Lab 1 - Lab 5)

Automated CI pipeline for Software Testing Labs 1-5 using GitHub Actions.

## Scope

- `lab1/`: Unit tests & coverage (`price.py`, 21 cases)
- `lab2/`: Pure black-box design specs (no executable test code)
- `lab3/`: White-box basis-path unit tests & coverage (`classify.py`, 14 cases)
- `lab4/`: Stub & Mock unit/service tests (`order/service.py`, 15 cases)
- `lab5/`: Flask HTTP API integration/contract tests (`api.py`, 19 cases)

## Workflow

Triggered on `push`, `pull_request`, and manual `workflow_dispatch`.
Runs 4 parallel matrix jobs (`unit-tests` and `api-tests` across Python 3.11 and 3.12) with `actions/cache@v4` virtualenv caching keyed by `requirements.txt` hash. Any test failure returns a non-zero exit code and blocks PR merge via required status checks.
