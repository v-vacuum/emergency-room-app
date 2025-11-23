from flask import Flask, render_template_string, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text, ForeignKey
import os
from dotenv import load_dotenv
import uuid
from datetime import datetime

# load environment variables from .env file
load_dotenv()
app = Flask(__name__)

# sqlalchemy config using our env variables
db_user = os.getenv('MYSQL_USER', 'root')
db_password = os.getenv('MYSQL_PASSWORD')
db_host = os.getenv('MYSQL_HOST', 'localhost')
db_port = os.getenv('MYSQL_PORT', '3306')
db_name = os.getenv('MYSQL_DB')

# create the connection string
app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')

# initialize sqlalchemy
db = SQLAlchemy(app)

# opens the base.html file (the nav bar + body text) to use as the base template
with open('templates/base.html', 'r') as f:
    BASE_TEMPLATE = f.read()

# define patient model
class Patient(db.Model):
    __tablename__ = 'patient'

    patientID = db.Column(db.String(11), primary_key=True)
    firstName = db.Column(db.String(100))
    middleName = db.Column(db.String(100))
    lastName = db.Column(db.String(100))
    address = db.Column(db.String(255))
    phoneNumber = db.Column(db.BigInteger)
    medHistory = db.Column(db.Text)
    healthCareNo = db.Column(db.BigInteger)
    sex = db.Column(db.Enum('male', 'female', 'intersex', 'other'))
    dob = db.Column(db.Date)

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
        # test connection by running a simple query
        result = db.session.execute(text("SELECT DATABASE()"))
        db_name = result.scalar()
        # display on page
        content = f"<h1>database connection test</h1><p>connected to: <strong>{db_name}</strong></p>"
    except Exception as e:
        content = f"<h1>Connection Failed</h1><p>Error: {str(e)}</p>"
    return render_template_string(BASE_TEMPLATE.replace('{% block content %}{% endblock %}', content))

@app.route('/patients')
def view_patients():
    try:
        # get all patients from database using sqlalchemy
        patients = Patient.query.order_by(Patient.patientID).all()

        # get column names from the model
        columns = [column.name for column in Patient.__table__.columns]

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
                for col in columns:
                    # get the value for each column
                    val = getattr(patient, col)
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

            # handle phone number, convert to int or None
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

            # create new patient object
            new_patient = Patient(
                patientID=patient_id,
                firstName=first_name,
                middleName=middle_name,
                lastName=last_name,
                address=address,
                phoneNumber=phone_number,
                medHistory=med_history,
                healthCareNo=health_care_no,
                sex=sex,
                dob=dob
            )

            # add to database and commit
            db.session.add(new_patient)
            db.session.commit()

            # show success message and redirect
            flash(f'Patient added successfully! Patient ID: {patient_id}', 'success')
            return redirect(url_for('view_patients'))

        except Exception as e:
            # rollback in case of error
            db.session.rollback()
            # show error message if something went wrong
            flash(f'Error adding patient: {str(e)}', 'danger')

    # show the form (GET request) - now using render_template instead of inline html
    return render_template('add_patient.html')

class Insurance(db.Model):
    __tablename__ = 'insurance'

    patientID = db.Column(db.String(10), db.ForeignKey("patient.patientID"), nullable = False)
    policyNumber = db.Column(db.Integer, primary_key = True) 
    memberID = db.Column(db.Integer, nullable = False)
    memberName = db.Column(db.String(50), nullable = False)
    companyName = db.Column(db.String(50), nullable = False)
    coverageAvailable = db.Column(db.Numeric(10, 2))

@app.route('/view-insurance')
def view_insurance():          
    return 

@app.route('/add-insurance')
def add_insurance():
    return


if __name__ == '__main__':
    app.run(debug=True)
