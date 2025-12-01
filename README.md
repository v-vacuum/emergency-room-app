# ER Database App
We decided to build a transaction-based web application for a hospital emergency room that can track patients, encounters, staff activity, medication inventory/dispensing, insurance, and billing. This emergency room database can be used for any Albertan hospital and potentially other provinces that follow a similar system. 

## Setup Instructions

1. Clone the repository
```bash
git clone git@csgit.ucalgary.ca:vivian.vo1/cpsc471-erapp.git
cd cpsc471-erapp
```
or
```bash
git clone https://csgit.ucalgary.ca/vivian.vo1/cpsc471-erapp.git
cd cpsc471-erapp
```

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
   - `MYSQL_USER` is usually `root` unless made otherwise
   - Update `MYSQL_PASSWORD` with your MySQL password (this is the passowrd you set when you set up mysqlworkbench/MYSQL)
   - Update `MYSQL_DB` with the name of the database you will import the schema into (e.g. `er`)
   - Generate a random `SECRET_KEY` can be a random string; used by Flask but not important for this project

6. Set up the MYSQL DB

### Make sure MySQL is running
You should have MySQL server running locally.

**On macOS (Homebrew):**
```bash
brew services start mysql
brew services list      # to verify it's running
```

**To connect manually:**
```bash
mysql -u root -p
```

(Enter your MySQL password when prompted.)

### Import the database schema

You need to import `erdatabase471.sql` into your MySQL server.
You can do this in **two ways**:

#### Option A: Using MySQL Workbench
1. Open Workbench
2. Go to Data Import in Administraction
3. Select `Import from Self-Contained File`
4. Select `erdatabase471.sql` from your directory
5. Press `New...` to create a new target Schema to import to (e.g., `er`)
6. Select Start import

#### Option B: Using Terminal
```bash
mysql -u root -p < erdatabase471.sql
```

(or specify the db)
```bash
mysql -u root -p er < erdatabase471.sql
```
Once imported, the database is ready! Remember to update the .env with th name of the DB!

7. Run the Auto-Filler Script
Before running the app, populate it with data to interact with:

```bash
python3 er_autofill.py
```


8. Run the app:
```bash
   python app.py
```


fyi: if you run the flask program, and the webpage doesn't show up, just restart the server

## Troubleshooting

If you run flask, but don't see the database you're connected to/have an issue:
1. Check that your .env variables for password and database that you want to access is correct
2. Check that mysql is running, you don't need mysqlworkbench for mysql to run

to connect to mysql (mac instructions):
```bash
mysql -u root -p
# Enter your password

# if you're macos using homebrew
# Start it
brew services start mysql

# Check if it's running
brew services list
```
