# AccuKnox Assignment - Code

## Problem Statement 1 (Code)

### Assumptions
- **API Data Retrieval and Storage:** Used Open Library public API. Normalized fields to `id, title, author, publication_year`. 
- **Data Processing and Visualization:** The prompt did not specify a scores API endpoint. I used a public JSON API (`https://dummyjson.com/users?limit=6&select=firstName,age,height,weight`) and averaged the numeric fields for each user to plot the chart.
- **CSV Data Import to a Database:** Used a small synthetic `sample_users.csv` (`name,email,role`). `email` is `UNIQUE` and import uses parameterized `INSERT ... ON CONFLICT(email) DO NOTHING` so reruns are idempotent.

### Run
```bash
cd assignment-1
python3 -m pip install -r requirements.txt
python3 books_api_sqlite.py
python3 scores_viz.py
python3 csv_to_sqlite.py
```
