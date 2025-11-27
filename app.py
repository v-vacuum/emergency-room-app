from flask import Flask, render_template_string, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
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

# DEBUG: show the loaded connection string
print("LOADED DB URI:", app.config['SQLALCHEMY_DATABASE_URI'])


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

# define employee model
class Employee(db.Model):
    __tablename__ = 'employee'

    employeeID = db.Column(db.Integer, primary_key=True)
    pagerNumber = db.Column(db.Integer)
    firstName = db.Column(db.String(50), nullable=False)
    middleName = db.Column(db.String(50))
    lastName = db.Column(db.String(50), nullable=False)
    licenseNumber = db.Column(db.String(6), nullable=False)
    isDoctor = db.Column(db.Boolean, default=False)
    isNurse = db.Column(db.Boolean, default=False)

    def full_name(self):
        if self.middleName:
            return f"{self.firstName} {self.middleName} {self.lastName}"
        return f"{self.firstName} {self.lastName}"

# define billing invoice model
class BillingInvoice(db.Model):
    __tablename__ = 'billingInvoice'

    invoiceID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    encounterID = db.Column(db.String(10), nullable=False)
    patientID = db.Column(db.String(11), nullable=False)
    policyNumber = db.Column(db.Integer, nullable=False)
    invoiceDate = db.Column(db.Date, nullable=False)
    subTotal = db.Column(db.Numeric(10,2), default=0)
    billingStatus = db.Column(db.Enum('final', 'draft', 'paid'), default='draft')

# ---------------- EMPLOYEE ROUTES -----------------

@app.route('/employees')
def employees():
    all_emps = Employee.query.order_by(Employee.employeeID).all()
    return render_template("employees.html", employees=all_emps, employee=None)

@app.route('/employees/<int:emp_id>')
def employee_detail(emp_id):
    all_emps = Employee.query.order_by(Employee.employeeID).all()
    emp = Employee.query.get(emp_id)
    return render_template("employees.html", employees=all_emps, employee=emp)

@app.route('/employees/add', methods=['GET', 'POST'])
def add_employee():
    if request.method == "POST":
        try:
            emp = Employee(
                pagerNumber=request.form['pagerNumber'],
                firstName=request.form['firstName'],
                middleName=request.form.get('middleName'),
                lastName=request.form['lastName'],
                licenseNumber=request.form['licenseNumber'],
                isDoctor=1 if request.form.get("role") == "Doctor" else 0,
                isNurse=1 if request.form.get("role") == "Nurse" else 0
            )
            db.session.add(emp)
            db.session.commit()
            return redirect("/employees")
        except Exception as e:
            db.session.rollback()
            flash(str(e), "danger")
    return render_template("add_employee.html")



# ---------------- BILLING ROUTES -----------------

@app.route('/billing')
def billing():
    invoices = BillingInvoice.query.order_by(BillingInvoice.invoiceID).all()
    return render_template("billing_invoice.html", invoices=invoices, invoice=None)

@app.route('/billing/<int:invoice_id>')
def billing_detail(invoice_id):
    invoices = BillingInvoice.query.order_by(BillingInvoice.invoiceID).all()
    invoice = BillingInvoice.query.get(invoice_id)
    return render_template("billing_invoice.html", invoices=invoices, invoice=invoice)

@app.route('/billing/create', methods=['GET', 'POST'])
def create_invoice():
    if request.method == "POST":
        try:
            new_inv = BillingInvoice(
                encounterID=request.form['encounterID'],
                patientID=request.form['patientID'],
                policyNumber=request.form['policyNumber'],
                invoiceDate=datetime.today(),
                subTotal=request.form['subTotal'],
                billingStatus='draft'
            )
            db.session.add(new_inv)
            db.session.commit()
            return redirect("/billing")
        except Exception as e:
            db.session.rollback()
            flash(str(e), "danger")

    patients = Patient.query.all()
    return render_template("billing_invoice.html", invoices=[], invoice=None, patients=patients)


# generate unique patient id using uuid
def generate_patient_id():
    # generates a unique 11 character id like 'P-12345678'
    return f"P-{str(uuid.uuid4().int)[:9]}"

@app.route('/')
def index():
    return render_template("home.html")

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

if __name__ == '__main__':
    app.run(debug=True)
