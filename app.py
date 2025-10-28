from flask import Flask, render_template_string, request, redirect, url_for, flash
from flask_mysqldb import MySQL
import os
from dotenv import load_dotenv
import uuid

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

# opens the base.html file (the nav bar + body text) to use as the base template
with open('templates/base.html', 'r') as f:
    BASE_TEMPLATE = f.read()

# generate unique patient id using uuid
def generate_patient_id():
    # generates a unique 11 character id like 'P-12345678'
    return f"P-{str(uuid.uuid4().int)[:9]}"

@app.route('/')
def index():
    content = "<h1>flask is running!</h1><p>use nav bar to test if db connection works or view patients</p>"
    # this finds '{% block content %}{% endblock %}' in base.html and replaces it with whatever we set it as ^
    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

# test database connection
@app.route('/test-db')
def test_db():
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT DATABASE()")
        # get one row from last query executed
        db_name = cur.fetchone()
        cur.close()
        # display on page
        content = f"<h1>database connection test</h1><p>connected to: <strong>{db_name[0]}</strong></p>"
    except Exception as e:
        content = f"<h1>Connection Failed</h1><p>Error: {str(e)}</p>"
    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

@app.route('/patients')
def view_patients():
    try:
        cur = mysql.connection.cursor()
        # get all patients from database
        cur.execute("SELECT * FROM patient ORDER BY patientID")
        patients = cur.fetchall()

        # get column names
        cur.execute("DESCRIBE patient")
        columns = [col[0] for col in cur.fetchall()]
        cur.close()

        # build the table html
        content = """
        <h1>All Patients</h1>
        <p><a href="/add-patient" style="padding: 8px 15px; background: #28a745; color: white; text-decoration: none; border-radius: 3px; display: inline-block;">Add New Patient</a></p>
        <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse; margin-top: 20px;">
                <thead>
                    <tr style="background: #007bff; color: white;">
        """

        # add column headers
        for col in columns:
            content += f'<th style="padding: 10px; border: 1px solid #ddd; text-align: left;">{col}</th>'

        content += '</tr></thead><tbody>'

        # add patient rows
        if patients:
            for patient in patients:
                content += '<tr>'
                for val in patient:
                    # format the display value
                    if val is None:
                        display_val = 'NULL'
                    else:
                        display_val = str(val)
                    content += f'<td style="padding: 10px; border: 1px solid #ddd;">{display_val}</td>'
                content += '</tr>'
        else:
            # if no patients, show message
            content += f'<tr><td colspan="{len(columns)}" style="padding: 10px; text-align: center;">No patients found</td></tr>'

        content += '</tbody></table></div>'

    except Exception as e:
        content = f'<h1>Error</h1><p>{str(e)}</p>'

    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

@app.route('/add-patient', methods=['GET', 'POST'])
def add_patient():
    # if form was submitted (POST request)
    if request.method == 'POST':
        try:
            # generate unique patient id
            patient_id = generate_patient_id()

            # get form data
            first_name = request.form.get('firstName')
            middle_name = request.form.get('middleName') or None
            last_name = request.form.get('lastName')
            address = request.form.get('address') or None

            # handle phone number - convert to int or None
            phone_number = request.form.get('phoneNumber')
            if phone_number and phone_number.strip():
                phone_number = int(phone_number)
            else:
                phone_number = None

            med_history = request.form.get('medHistory') or None

            # handle health care number - convert to int or None
            health_care_no = request.form.get('healthCareNo')
            if health_care_no and health_care_no.strip():
                health_care_no = int(health_care_no)
            else:
                health_care_no = None

            sex = request.form.get('sex')
            dob = request.form.get('dob')

            # insert into database
            cur = mysql.connection.cursor()
            query = """
                INSERT INTO patient
                (patientID, firstName, middleName, lastName, address, phoneNumber,
                 medHistory, healthCareNo, sex, dob)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cur.execute(query, (patient_id, first_name, middle_name, last_name,
                              address, phone_number, med_history, health_care_no,
                              sex, dob))
            mysql.connection.commit()
            cur.close()

            # show success message and redirect
            flash(f'Patient added successfully! Patient ID: {patient_id}', 'success')
            return redirect(url_for('view_patients'))

        except Exception as e:
            # show error message if something went wrong
            flash(f'Error adding patient: {str(e)}', 'danger')


    content = """
    <h1>Add New Patient</h1>
    <form method="POST" style="max-width: 600px; margin: 20px 0;">
        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">First Name <span style="color: red;">*</span></label>
            <input type="text" name="firstName" required maxlength="100" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Middle Name</label>
            <input type="text" name="middleName" maxlength="100" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Last Name <span style="color: red;">*</span></label>
            <input type="text" name="lastName" required maxlength="100" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Address</label>
            <input type="text" name="address" maxlength="255" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Phone Number</label>
            <input type="tel" name="phoneNumber" pattern="[0-9]{10}" placeholder="1234567890" maxlength="10" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
            <small style="color: #666;">Enter 10 digit phone number</small>
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Medical History</label>
            <textarea name="medHistory" rows="4" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;"></textarea>
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Health Care Number</label>
            <input type="number" name="healthCareNo" min="0" style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Sex <span style="color: red;">*</span></label>
            <select name="sex" required style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
                <option value="">-- Select --</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="intersex">Intersex</option>
                <option value="other">Other</option>
            </select>
        </div>

        <div style="margin-bottom: 15px;">
            <label style="display: block; margin-bottom: 5px; font-weight: bold;">Date of Birth <span style="color: red;">*</span></label>
            <input type="date" name="dob" required style="width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px;">
        </div>

        <button type="submit" style="padding: 10px 20px; background: #28a745; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 16px;">Add Patient</button>
        <a href="/patients" style="margin-left: 10px; padding: 10px 20px; background: #6c757d; color: white; text-decoration: none; border-radius: 3px; display: inline-block;">Cancel</a>
    </form>
    """

    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

if __name__ == '__main__':
    app.run(debug=True)
