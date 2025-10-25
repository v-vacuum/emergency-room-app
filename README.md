# ER Database App

## Setup Instructions

1. Clone the repository
2. Create virtual environment:
```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
   pip install -r requirements.txt
```

4. Create `.env` file: (the .env.example is the template you want to use)
```bash
   cp .env.example .env
```

5. Edit `.env` with your MySQL credentials:
   - Update `MYSQL_PASSWORD` with your MySQL password (this is the passowrd you set when you set up mysqlworkbench)
   - Update `MYSQL_DB` with your database name (the one you named when you imported the database to mysqlworkbench (eg. tammi's would be er))
   - Generate a random `SECRET_KEY` (this is not really needed for our purposes rn, but it's just to sign your interactions, dw about it until it becomes a problem)

6. Run the app:
```bash
   python app.py
```
