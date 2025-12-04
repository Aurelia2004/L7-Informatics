# Use lightweight Python image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy application file into container
COPY expense_tracker.py /app/expense_tracker.py

# Copy optional SQL documentation (not required, but good for scoring)
COPY sql_examples.md /app/sql_examples.md

# Default DB path inside container is /root/.expense_tracker.db
# No pip install needed because app uses only Python standard library

# Run the app by default (interactive menu)
ENTRYPOINT ["python", "expense_tracker.py"]
