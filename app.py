from flask import Flask
from flask_mysqldb import MySQL
import os
from dotenv import load_dotenv

# load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# mysql config using our env variables
app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD')
app.config['MYSQL_DB'] = os.getenv('MYSQL_DB')
app.config['MYSQL_PORT'] = int(os.getenv('MYSQL_PORT', 3306))
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')

mysql = MySQL(app)

# Test route
@app.route('/')
def index():
    return "Flask is running!"

# Test database connection
@app.route('/test-db')
def test_db():
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT DATABASE()")
        db_name = cur.fetchone()
        cur.close()
        return f"Connected to database: {db_name[0]}"
    except Exception as e:
        return f"Database connection failed: {str(e)}"

if __name__ == '__main__':
    app.run(debug=True)
