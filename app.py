from flask import Flask, render_template_string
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

# opens the base.html file (the nav bar + bodyy text) to use as the base template
with open('templates/base.html', 'r') as f:
    BASE_TEMPLATE = f.read()

@app.route('/')
def index():
    content = "<h1>flask is running!</h1><p>use nav bar ro test if db connection works or view tables</p>"
    #this finds '{% block content %}{% endblock %}' in base.html and replaced it with whatever we set it as ^
    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

# test database connection
@app.route('/test-db')
def test_db():
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT DATABASE()")
        #get one row from last query executed
        db_name = cur.fetchone()
        cur.close()
        #display on page
        content = f"<h1>database connection test</h1><p>connected to: <strong>{db_name[0]}</strong></p>"
    except Exception as e:
        content = f"<h1>Connection Failed</h1><p>Error: {str(e)}</p>"
    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

@app.route('/tables')
def show_tables():
    try:
        cur = mysql.connection.cursor()
        #this is hwere you execute the queries you want
        cur.execute("SHOW TABLES")
        #get all rows from query executed
        tables = cur.fetchall()
        cur.close()

        #display the content on the page
        content = "<h1>tables in database</h1><ul>"
        for table in tables:
            content += f"<li>{table[0]}</li>"
        content += "</ul>"
    except Exception as e:
        content = f"<h1>Error</h1><p>{str(e)}</p>"
    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

if __name__ == '__main__':
    app.run(debug=True)
