# Expense Tracker — Simple Python Application

**Goal:** Small CLI expense tracker where users can log daily expenses, set monthly budgets per category, receive budget alerts, and run basic reports (total spending per month, spending vs budget per category).

---

## Repo contents
- `expense_tracker.py` — main application (single-file CLI using SQLite).
- `requirements.txt` — Python requirements (minimal).
- `Dockerfile` — to build a container image and run the app.
- `docker-compose.yml` — optional convenience file to run with `docker compose up`.
- `sql_examples.md` — SQL queries and small ORM snippet demonstrating queries for scoring.
- `tests/sample_data.sh` — seed script to add sample expenses quickly for validation.

---

## Prerequisites
- Python 3.8+ installed (or Docker).
- (Optional) `git`, `docker` & `docker-compose` if using Docker.

---
## Install requirements
pip install -r requirements.txt

## Run the app:
python expense_tracker.py

## Docker run
docker build -t expense-tracker:latest .

docker run -it --rm \
  -v ~/.expense_tracker.db:/root/.expense_tracker.db \
  expense-tracker:latest

## Docker compose run
docker compose up --build


## Documentations:
Preparation

Ensure Python 3.8+ or Docker is available.

Test 1 — App starts

Run python expense_tracker.py

Expected: interactive menu prints. (Pass → +6 points for "Working application & README" requirement)

Test 2 — Add & persist expense

Use interactive add expense to add:

Date: 2025-12-03, Amount: 50, Category: Food, Note: lunch

Expected: confirmation line Added expense: 2025-12-03 | Food | 50.00 | lunch

Verify persistence:

Exit and re-run app, use compare for 2025-12 → spent 50 in Food.

Test 3 — Set budget & alert

set budget for Food for 2025-12 to 40.00

Add another expense in Food for 20 on 2025-12-04

Expected: After adding you should see an alert: You have exceeded the budget for category 'Food' for 2025-12.

(This demonstrates alert logic.)

Test 4 — Reports

show total for 2025-12 — expected total sum.

compare for 2025-12 — expected table with Spent, Budget, Status (OK/OVER/No budget).

Test 5 — CSV export

Use export to export the month to test_export.csv

Confirm file exists and contains rows (CSV header + expenses).

Test 6 — SQL verification (optional)

Use SQLite CLI or DB browser to run example SQL (see sql_examples.md) and confirm expected sums.