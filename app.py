import random
from flask import Flask, render_template_string, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text, ForeignKey
import os
from dotenv import load_dotenv
import uuid
from datetime import datetime
from er_autofill import HOSPITAL_NAMES


from sqlalchemy.orm.scoping import QueryPropertyDescriptor
from sqlalchemy.sql import Nullable
from sqlalchemy import Column, Integer, String, BigInteger, Text, Enum, Date, DateTime, ForeignKeyConstraint, ForeignKey
from sqlalchemy.sql.base import CompileState

# load environment variables from .env file
load_dotenv()
app = Flask(__name__)


<<<<<<< HEAD
=======

>>>>>>> 511136a8cad15837dabe6d30d7b976191302104a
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

# define patient model
# this maps to paitnet table in our db, so a column here matches a column in db
class Patient(db.Model):
    __tablename__ = 'patient'

    patientID = Column(String(11), primary_key=True)
    firstName = Column(String(50), nullable=False)
    middleName = Column(String(50))
    lastName = Column(String(50), nullable=False)
    address = Column(String(200), nullable=False)
    phoneNumber = Column(BigInteger)
    medHistory = Column(Text)
    healthCareNo = Column(Integer)
    sex = Column(Enum('male', 'female', 'intersex', 'other'), nullable=False)
    dob = Column(Date, nullable=False)

# define emergency contact model
class EmergencyContact(db.Model):
    __tablename__ = 'emergencyContact'

    # using a composite pk using patientId and contact name, so that each patient can have multiple emergency contact
    # but each contact name must be unique per patient
    patientID = Column(String(11), db.ForeignKey('patient.patientID'), primary_key=True, nullable=False)
    contactName = Column(String(50))
    contactPhoneNo = Column(Integer, primary_key=True, nullable=False)

class Insurance(db.Model):
    __tablename__ = 'insurance'

    # Insurance is a weak entity of patient entity
    # Composite PK using patientID (FK from patient entity) and policy number
    #   - A patient may have multiple insurances, given they provide multiple policy numbers.
    patientID = db.Column(db.String(11), db.ForeignKey("patient.patientID"), primary_key = True, nullable = False)
    policyNumber = db.Column(db.Integer, primary_key = True)
    memberID = db.Column(db.Integer, nullable = False)
    memberName = db.Column(db.String(50), nullable = False)
    companyName = db.Column(db.String(50), nullable = False)
    #   coverageAvailable should be adjusted if coverage is provided for billingInvoice
    coverageAvailable = db.Column(db.Numeric(10, 2))

# define encounter model
class Encounter(db.Model):
    __tablename__ = 'encounter'

    encounterID = Column(String(10), primary_key=True)
    patientID = Column(String(11), db.ForeignKey('patient.patientID'), nullable=False)
    triageLevel = Column(Enum('1', '2', '3', '4', '5'), default='5')
    checkInTime = Column(DateTime)
    encounterStatus = Column(Enum('checked in', 'waiting', 'seen', 'discharge'), default='waiting')
    arrivalMode = Column(Enum('walk in', 'ambulance', 'transfer'), default='walk in')

#define medinv
class MedInv(db.Model):
    __tablename__ = 'medInv'

    medName = Column(String(100), primary_key=True, nullable=False)
    strength = Column(Integer, primary_key=True, nullable=False)
    dosageForm = Column(Enum('Pill', 'Liquid', 'IV'), primary_key=True, nullable=False)
    cost = Column(db.Numeric(10,2), default=0) #decimal 10 digits, 2 after decimal point
    expiry = Column(Date)
    amount = Column(Integer, default=0)


class Room(db.Model):
    __tablename__ = 'room'

    roomNumber = db.Column(db.Integer, primary_key = True)
    floor = db.Column(db.Enum('1', '2', '3'), nullable = False)
    triageZone = db.Column(db.Enum('1', '2', '3', '4', '5'))
    roomStatus = db.Column(db.Enum('occupied', 'available'), nullable = False)
    encounterID = db.Column(db.String(10), ForeignKey("encounter.encounterID") )
    patientID = db.Column(db.String(11), ForeignKey("patient.patientID"))

#define med disp
class MedDisp(db.Model):
    __tablename__ = 'medDisp'
    medDispID = Column(Integer, primary_key=True, autoincrement=True)
    dispByEmployeeID = Column(Integer, nullable=False)
    adminMethod = Column(Text, default='Not specified')
    dispTime = Column(DateTime)
    amount = Column(Integer, default=0)
    #weak entity, so these are part of composite key
    medName = Column(String(100), nullable=False)
    strength = Column(Integer, nullable=False)
    dosageForm = Column(Enum('Pill', 'Liquid', 'IV'), nullable=False)

    #foreign key constraints?
    __table_args__ = (
        db.ForeignKeyConstraint(
            ['medName', 'strength', 'dosageForm'],
            ['medInv.medName', 'medInv.strength', 'medInv.dosageForm']
        ),
    )

class Ambulance(db.Model):
    __tablename__ = 'ambulance'

    # match DB: VARCHAR(8), composite PK on (licenseNo, paramedicName)
    licenseNo = db.Column(db.String(8), primary_key=True)
    paramedicName = db.Column(db.String(50), primary_key=True)

    # DB: unitCode is INT(4) – using Integer is fine
    unitCode = db.Column(db.Integer, nullable=False)


# define the ERHandoff model
class ERHandoff(db.Model):
    __tablename__ = 'ERHandoff'

    handoffID = db.Column('handOffID', db.Integer, primary_key=True, autoincrement=True)

    licenseNo = db.Column(db.String(8), primary_key=True, nullable=False)
    handoffTime = db.Column('handOffTime', db.DateTime)
    hospitalName = db.Column(db.String(100))
    notes = db.Column(db.Text)
    patientID = db.Column(db.String(11))
    encounterID = db.Column(db.String(10))



class PrescribedByDoc(db.Model):
    __tablename__ = 'prescribedByDoc'

    patientID = Column(String(11), primary_key=True, nullable=False)
    employeeID = Column(Integer, primary_key=True, nullable=False)
    dispByEmployeeID = Column(Integer, nullable=False)
    medName = Column(String(100), primary_key=True, nullable=False)
    strength = Column(Integer, primary_key=True, nullable=False)
    dosageForm = Column(Enum('Pill', 'Liquid', 'IV'), primary_key=True, nullable=False)

    __table_args__ = (
            # FK to patient
            ForeignKeyConstraint(
                ['patientID'],
                ['patient.patientID']
            ),
            # FK to employee (the prescribing doctor)
            ForeignKeyConstraint(
                ['employeeID'],
                ['employee.employeeID']
            ),
            # FK to medInv (the medicine being prescribed)
            ForeignKeyConstraint(
                ['medName', 'strength', 'dosageForm'],
                ['medInv.medName', 'medInv.strength', 'medInv.dosageForm']
            ),
        )
    #relationships?
    patient = db.relationship("Patient", backref="prescriptions")
    doctor = db.relationship("Employee", foreign_keys=[employeeID], backref="prescriptions_given")
    medicine = db.relationship("MedInv", backref="prescriptions")



# define employee model
class Employee(db.Model):
    __tablename__ = 'employee'

    employeeID = db.Column(db.Integer, primary_key=True, autoincrement=False)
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

# ---------------- EMPLOYEE ROUTES (FINAL) -----------------

@app.route('/employees')
def employees():
    all_emps = Employee.query.order_by(Employee.employeeID).all()
    return render_template("employees.html", employees=all_emps)


@app.route('/employee-details/<int:emp_id>')
def employee_details(emp_id):
    emp = Employee.query.get(emp_id)
    if not emp:
        return jsonify({"error": "Not found"}), 404

    role = "Doctor" if emp.isDoctor else ("Nurse" if emp.isNurse else "Other")

    return jsonify({
        "employeeID": emp.employeeID,
        "firstName": emp.firstName,
        "middleName": emp.middleName,
        "lastName": emp.lastName,
        "pagerNumber": emp.pagerNumber,
        "licenseNumber": emp.licenseNumber,
        "role": role
    })


@app.route('/employees/add', methods=['POST'])
def add_employee():
    try:
        role = request.form.get("role")
        new_emp = Employee(
            employeeID=int(request.form.get("employeeID")),
            pagerNumber=request.form.get("pagerNumber"),
            firstName=request.form.get("firstName"),
            middleName=request.form.get("middleName"),
            lastName=request.form.get("lastName"),
            licenseNumber=request.form.get("licenseNumber"),
            isDoctor=1 if role == "Doctor" else 0,
            isNurse=1 if role == "Nurse" else 0
        )
        db.session.add(new_emp)
        db.session.commit()
        flash("Employee added!", "success")
    except Exception as e:
        db.session.rollback()
        flash(str(e), "danger")
    return redirect("/employees")


@app.route('/employees/update/<int:emp_id>', methods=['POST'])
def update_employee(emp_id):
    emp = Employee.query.get(emp_id)
    if not emp:
        flash("Employee not found", "danger")
        return redirect("/employees")

    try:
        role = request.form.get("role")

        emp.firstName = request.form.get("firstName")
        emp.middleName = request.form.get("middleName")
        emp.lastName = request.form.get("lastName")
        emp.pagerNumber = request.form.get("pagerNumber")
        emp.licenseNumber = request.form.get("licenseNumber")
        emp.isDoctor = 1 if role == "Doctor" else 0
        emp.isNurse = 1 if role == "Nurse" else 0

        db.session.commit()
        flash("Employee updated!", "success")
    except Exception as e:
        db.session.rollback()
        flash(str(e), "danger")

    return redirect("/employees")


@app.route('/employees/delete/<int:emp_id>')
def delete_employee(emp_id):
    emp = Employee.query.get(emp_id)
    if not emp:
        flash("Employee not found.", "danger")
        return redirect("/employees")

    try:
        db.session.delete(emp)
        db.session.commit()
        flash("Employee deleted.", "success")
    except Exception as e:
        db.session.rollback()
        flash(str(e), "danger")

    return redirect("/employees")




# ---------------- BILLING ROUTES -----------------

@app.route('/billing')
def billing():
    invoices = BillingInvoice.query.order_by(BillingInvoice.invoiceID).all()
    return render_template("billing_invoice.html", invoices=invoices, invoice=None)

@app.route('/billing/<invoice_id>')
def billing_detail(invoice_id):
    invoices = BillingInvoice.query.order_by(BillingInvoice.invoiceID).all()
    invoice = BillingInvoice.query.filter_by(invoiceID=invoice_id).first()
    return render_template("billing_invoice.html", invoices=invoices, invoice=invoice)


@app.route('/billing/create', methods=['GET', 'POST'])
def create_invoice():
    if request.method == "POST":
        try:
            new_inv = BillingInvoice(
                invoiceID=request.form['invoiceID'],  # <-- ADD THIS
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

    # GET → show add invoice page
    return render_template("add_billing.html")

@app.route('/billing/<invoice_id>/edit', methods=['GET', 'POST'])
def edit_billing(invoice_id):
    invoice = BillingInvoice.query.filter_by(invoiceID=invoice_id).first()
    if not invoice:
        flash("Invoice not found", "danger")
        return redirect("/billing")

    if request.method == "POST":
        try:
            invoice.policyNumber = request.form.get("policyNumber")
            invoice.subTotal = request.form.get("subTotal")
            invoice.billingStatus = request.form.get("billingStatus")

            db.session.commit()
            flash("Invoice updated!", "success")
            return redirect(f"/billing/{invoice_id}")

        except Exception as e:
            db.session.rollback()
            flash(str(e), "danger")

    return render_template("edit_billing.html", invoice=invoice)

<<<<<<< HEAD
=======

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

>>>>>>> 511136a8cad15837dabe6d30d7b976191302104a

# generate unique patient id using uuid
def generate_patient_id():
    #  9 int id
    return f"{str(uuid.uuid4().int)[:9]}"

# generate unique encounter id
def generate_encounter_id():
    # 8 int id
    return f"{str(uuid.uuid4().int)[:8]}"

#home page redirects to encounters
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
        # orders by id
        patients = Patient.query.order_by(Patient.patientID).all()
        return render_template('patients.html', patients=patients)
    except Exception as e: #threow error
        flash(f'Error loading patients: {str(e)}', 'danger')
        return render_template('patients.html', patients=[])

#api endpoint that returns patient details as json
# this is what is called when you click a paitent in the llist
@app.route('/patient-details/<patient_id>')
def patient_details(patient_id):
    try:
        #look up the patient by id
        patient = Patient.query.get(patient_id)
        if patient:
            # get emergency contacts for this patient
            contacts = EmergencyContact.query.filter_by(patientID=patient_id).all()
            insurances = Insurance.query.filter_by(patientID=patient_id).all()

            #return everything as son so javascript can display
            return jsonify({
                'patientID': patient.patientID,
                'firstName': patient.firstName,
                'middleName': patient.middleName,
                'lastName': patient.lastName,
                'dob': patient.dob.strftime('%Y-%m-%d') if patient.dob else None,
                'sex': patient.sex,
                'address': patient.address,
                'phoneNumber': str(patient.phoneNumber) if patient.phoneNumber else None,
                'healthCareNo': str(patient.healthCareNo) if patient.healthCareNo else None,
                'medHistory': patient.medHistory,
                'emergencyContacts': [{
                    'contactName': contact.contactName,
                    'contactPhoneNo': str(contact.contactPhoneNo) if contact.contactPhoneNo else None
                } for contact in contacts],

                'insurances': [{
                    'patientID' : insurance.patientID,
                    'policyNumber' : insurance.policyNumber,
                    'memberID' : insurance.memberID,
                    'memberName' : insurance.memberName,
                    'companyName' : insurance.companyName,
                    'coverageAvailable' : insurance.coverageAvailable if insurance.coverageAvailable else None
                } for insurance in insurances]

            })
        else:
            return jsonify({'error': 'Patient not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

#add new patient page
# handles both showing form (GET) and processing it (POST)
@app.route('/add-patient', methods=['GET', 'POST'])
def add_patient():
    # if form was submitted (POST request)
    if request.method == 'POST':
        try:
            # generate unique patient id
            patient_id = generate_patient_id()

            # get form data
            # .get() returns None if the field doens't exist
            first_name = request.form.get('firstName')
            middle_name = request.form.get('middleName') or None
            last_name = request.form.get('lastName')
            address = request.form.get('address')

            # handle phone number, convert to int or None
            # need to check if it empty string before convering to int
            phone_number = request.form.get('phoneNumber')
            if phone_number and phone_number.strip():
                phone_number = int(phone_number)

            med_history = request.form.get('medHistory') or None

            # handle health care number convert to int or None
            health_care_no = request.form.get('healthCareNo')
            if health_care_no and health_care_no.strip():
                health_care_no = int(health_care_no)

            sex = request.form.get('sex')
            dob = request.form.get('dob')

            # create new patient object, does not save to db just creates the python object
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
            # this actually saves to db
            db.session.add(new_patient)
            db.session.commit()

            # show success message and redirect
            flash(f'Patient added successfully! Patient ID: {patient_id}', 'success')
            return redirect(url_for('view_patients'))

        except Exception as e:
            # rollback in case of error (undoes any changes)
            db.session.rollback()
            # show error message if something went wrong
            flash(f'Error adding patient: {str(e)}', 'danger')

    # show the form (GET request)
    return render_template('add_patient.html')

#encounters list page
# same pattern as patients, left window shows lilst, right shows details
@app.route('/encounters')
def encounters():
    try:
        # get Encounters + their Patients
        results = (
            db.session.query(Encounter, Patient)
            .join(Patient, Encounter.patientID == Patient.patientID)
            .order_by(Encounter.checkInTime.desc())
            .all()
        )
        # results is a list of (Encounter, Patient) tuples
        return render_template('encounters.html', encounters=results)
    except Exception as e:
        flash(f'Error loading encounters: {str(e)}', 'danger')
        return render_template('encounters.html', encounters=[])


#api endpoint for encoujter details
# called when you click an encounter in list
@app.route('/encounter-details/<encounter_id>')
def encounter_details(encounter_id):
    try:
        encounter = Encounter.query.get(encounter_id)
        if encounter:
            #return json for javascript display
            return jsonify({
                'encounterID': encounter.encounterID,
                'patientID': encounter.patientID,
                'triageLevel': encounter.triageLevel,
                'encounterStatus': encounter.encounterStatus,
                'checkInTime': encounter.checkInTime.strftime('%Y/%m/%d %H:%M') if encounter.checkInTime else None,
                'arrivalMode': encounter.arrivalMode
            })
        else:
            return jsonify({'error': 'Encounter not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/transfers')
def transfers():
    try:
        # join ERHandoff with Encounter, Patient, Ambulance so we can show useful
        # ERhandoff encounter id issue here
        results = (
            db.session.query(ERHandoff, Encounter, Patient, Ambulance)
            .join(Encounter, ERHandoff.encounterID == Encounter.encounterID)
            .join(Patient, Encounter.patientID == Patient.patientID)
            .outerjoin(Ambulance, ERHandoff.licenseNo == Ambulance.licenseNo)
            .order_by(ERHandoff.handoffTime.desc())
            .all()
        )
        # results is a list of tuples (handoff, encounter, patient, ambulance)
        return render_template('transfers.html', transfers=results)
    except Exception as e:
        flash(f'Error loading transfers: {str(e)}', 'danger')
        return render_template('transfers.html', transfers=[])


@app.route('/add-transfer', methods=['GET', 'POST'])
def add_transfer():
    if request.method == 'POST':
        try:
            # patient selected from popup
            patient_id = request.form.get('patientID')

            # ambulance data
            paramedic_name = request.form.get('paramedicName')
            license_no = request.form.get('licenseNo')
            unit_code = request.form.get('unitCode')

            # ER handoff extras (optional)
            is_er_handoff = request.form.get('isERHandoff') == 'on'
            hospital_name = request.form.get('hospitalTransferName') or None
            notes = request.form.get('notes') or None

            # allow user to override time; if empty, use now
            handoff_time_str = request.form.get('handoffTime')
            if handoff_time_str:
                handoff_time = datetime.strptime(
                    handoff_time_str,
                    '%Y-%m-%dT%H:%M'
                )
            else:
                handoff_time = datetime.now()

            # basic validation
            if not (patient_id and paramedic_name and license_no and unit_code):
                flash('Please select a patient and fill all ambulance fields.', 'danger')
                patients = Patient.query.order_by(Patient.patientID).all()
                return render_template(
                    'add_transfer.html',
                    patients=patients,
                    hospital_names=HOSPITAL_NAMES
                )

            # if it's an ER handoff, make sure hospital name is provided
            if is_er_handoff and not hospital_name:
                flash('Please enter a receiving hospital name for an ER handoff.', 'danger')
                patients = Patient.query.order_by(Patient.patientID).all()
                return render_template(
                    'add_transfer.html',
                    patients=patients,
                    hospital_names=HOSPITAL_NAMES
                )

            # fallback so hospitalName is never NULL (DB has NOT NULL)
            if not hospital_name:
                hospital_name = "N/A"

            # 1) create a NEW encounter for this transfer
            new_encounter = Encounter(
                encounterID=generate_encounter_id(),
                patientID=patient_id,
                triageLevel='5',              # default triage level for transfers
                checkInTime=handoff_time,     # use transfer time as check-in
                encounterStatus='waiting',    # default status
                arrivalMode='transfer'        # mark this as created from a transfer
            )
            db.session.add(new_encounter)

            # 2) upsert ambulance (find by license plate)
            ambulance = Ambulance.query.filter_by(licenseNo=license_no).first()
            if ambulance:
                ambulance.paramedicName = paramedic_name
                ambulance.unitCode = unit_code
            else:
                ambulance = Ambulance(
                    licenseNo=license_no,
                    unitCode=unit_code,
                    paramedicName=paramedic_name
                )
                db.session.add(ambulance)

            # 3) create an ERHandoff row
            new_handoff = ERHandoff(
                licenseNo=license_no,
                hospitalName=hospital_name,
                handoffTime=handoff_time,
                notes=notes if is_er_handoff else None,
                patientID=patient_id,
                encounterID=new_encounter.encounterID
            )
            db.session.add(new_handoff)

            db.session.commit()
            flash('Transfer saved successfully.', 'success')
            return redirect(url_for('transfers'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error saving transfer: {str(e)}', 'danger')
            patients = Patient.query.order_by(Patient.patientID).all()
            return render_template(
                'add_transfer.html',
                patients=patients,
                hospital_names=HOSPITAL_NAMES
            )

    # GET: we only need patients for the popup
    patients = Patient.query.order_by(Patient.patientID).all()
    return render_template(
        'add_transfer.html',
        patients=patients,
        hospital_names=HOSPITAL_NAMES
    )

#place holder
@app.route('/add-encounters', methods=['GET', 'POST'])
def add_encounters():
    if request.method == 'POST':
        try:
            patient_id = request.form.get('patientID')
            arrival_mode = request.form.get('arrivalMode')
            status = request.form.get('status')
            triage_level = request.form.get('triageLevel')

            # basic validation (in case someone bypasses the front-end)
            if not (patient_id and arrival_mode and status and triage_level):
                flash('Please select a patient and complete all fields.', 'danger')
                patients = Patient.query.order_by(Patient.patientID).all()
                return render_template('add_encounters.html',
                                       page_name='Add Encounter',
                                       patients=patients)

            new_encounter = Encounter(
                encounterID=generate_encounter_id(),
                patientID=patient_id,
                triageLevel=triage_level,
                checkInTime=datetime.now(),
                encounterStatus=status,
                arrivalMode=arrival_mode
            )

            db.session.add(new_encounter)
            db.session.commit()
            flash('Encounter created successfully.', 'success')
            return redirect(url_for('encounters'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error creating encounter: {str(e)}', 'danger')
            patients = Patient.query.order_by(Patient.patientID).all()
            return render_template('add_encounters.html',
                                   page_name='Add Encounter',
                                   patients=patients)

    # GET: show form
    patients = Patient.query.order_by(Patient.patientID).all()
    return render_template('add_encounters.html',
                           page_name='Add Encounter',
                           patients=patients)

<<<<<<< HEAD
# more placeholders
@app.route('/rooms')
def rooms():
    return render_template('placeholder.html', page_name='Rooms')


=======
>>>>>>> 511136a8cad15837dabe6d30d7b976191302104a
@app.route('/medinv')
def medinv():
    try:
        medInv = MedInv.query.order_by(MedInv.medName).all()
        medDisp = MedDisp.query.order_by(MedDisp.dispTime.desc()).all()
        return render_template('medInv.html', medInv=medInv, medDisp=medDisp)
    except Exception as e:
        flash(f'Error loading medicine: {str(e)}', 'danger')
        return render_template('medInv.html', medInv=[])

@app.route('/generate-medDisp', methods=['GET', 'POST'])
def generate_medDisp():
    # GET = show form
    if request.method == 'GET':
        medName = request.args.get('medName')
        strength = request.args.get('strength')
        dosageForm = request.args.get('dosageForm')
        stock_amount = request.args.get('amount')

        # fetch employees to show in dropdown
        employees = Employee.query.order_by(Employee.firstName).all()
        doctors = Employee.query.filter_by(isDoctor=1).order_by(Employee.firstName).all()

        #fetch all patients for prescribed by dov
        patients = Patient.query.order_by(Patient.firstName).all()

        return render_template(
            'generate_medDisp.html',
            medName=medName,
            strength=strength,
            dosageForm=dosageForm,
            stock_amount=stock_amount,
            employees=employees,
            doctors=doctors,
            patients=patients
        )
    #POST
    try:
        emp_id = int(request.form.get('employeeID'))
        medName = request.form.get('medName')
        strength = int(request.form.get('strength'))
        dosageForm = request.form.get('dosageForm')
        adminMethod = request.form.get('adminMethod')
        amount = int(request.form.get('amount'))
        patientID = int(request.form.get('patientID'))
        doctorID = int(request.form.get('prescribingDoctor'))

        # verify employee exists
        employee = Employee.query.get(emp_id)
        prescribingDoctor = Employee.query.get(doctorID)
        if not employee or not prescribingDoctor:
            flash("Employee ID does not exist", "danger")
            return redirect(url_for('medinv'))

        patient = Patient.query.get(patientID)
        if not patient:
            flash("Patient ID does not exist", "danger")
            return redirect(url_for('medinv'))

        # verify inventory exists
        med = MedInv.query.filter_by(
            medName=medName,
            strength=strength,
            dosageForm=dosageForm
        ).first()

        if not med:
            flash("Medicine not found in inventory.", "danger")
            return redirect(url_for('medinv'))

        # check stock
        if med.amount < amount:
            flash("Not enough stock to dispense.", "danger")
            return redirect(url_for('medinv'))

        # deduct amount dispensed
        med.amount -= amount

        new_disp = MedDisp(
            dispByEmployeeID=emp_id,
            adminMethod=adminMethod,
            dispTime=datetime.now(),
            medName=medName,
            strength=strength,
            dosageForm=dosageForm,
            amount=amount
        )

        new_prescription = PrescribedByDoc(
            patientID=patientID,
            employeeID=doctorID,
            medName=medName,
            strength=strength,
            dosageForm=dosageForm,
            dispByEmployeeID=emp_id
        )

        db.session.add(new_disp)
        db.session.add(new_prescription)
        db.session.commit()

        flash("Medicine dispensed and prescription recorded!", "success")
        return redirect(url_for('medinv'))

    except Exception as e:
        db.session.rollback()
        flash(f"Error dispensing medicine: {str(e)}", "danger")
        return redirect(url_for('medinv'))

#this is not a page, but is used to add new medicine into the system
@app.route('/add-medicine', methods=['POST'])
def add_medicine():
    try:
        medName = request.form.get('medName')
        strength = int(request.form.get('strength'))
        dosageForm = request.form.get('dosageForm')
        cost = request.form.get('cost')
        expiry = request.form.get('expiry')
        amount = int(request.form.get('amount'))

        #check for existing medicine
        existing = MedInv.query.filter_by(
            medName=medName,
            strength=strength,
            dosageForm=dosageForm
        ).first()

        if existing: #if there is already an existing medicine, the update
        #we're going to add amount on top, and update the cost to newest cost
            existing.cost = cost
            existing.expiry = expiry
            existing.amount += amount
            msg = "Medicine updated."
        else:
            # create new row
            new_med = MedInv(
                medName=medName,
                strength=strength,
                dosageForm=dosageForm,
                cost=cost,
                expiry=expiry,
                amount=amount
            )
            db.session.add(new_med)
            msg = "New medicine added."
        db.session.commit()

        flash(msg, "success")
        return redirect(url_for('medinv'))

    except Exception as e:
        db.session.rollback()
        flash(f"Error adding medicine: {str(e)}", "danger")
        return redirect(url_for('medinv'))

@app.route('/add-emergency-contact', methods=['POST'])
def add_emergency_contact():
    try:
        patientID = request.form.get('patientID')
        contactName = request.form.get('contactName', '').strip()
        contactPhoneNumber = request.form.get('contactPhoneNumber')

        #check if patient exists
        if not patientID:
            flash("No patient selected.", "danger")
            return redirect(url_for('view_patients'))

        #check phone nubmer is proper length
        if not contactPhoneNumber or len(contactPhoneNumber) != 10 or not contactPhoneNumber.isdigit():
            flash("Please enter a valid 10-digit phone number.", "danger")
            return redirect(url_for('view_patients'))
        contactPhoneNumber = int(contactPhoneNumber)

        #check for duplicate phone number for this speicifc patietn
        existing = EmergencyContact.query.filter_by(
            patientID=patientID,
            contactPhoneNo=contactPhoneNumber
        ).first()

        if existing:
            flash("This phone number is already registered as an emergency contact for this patient.", "danger")
            return redirect(url_for('view_patients'))

        # Create new emergency contact
        new_contact = EmergencyContact(
            patientID=patientID,
            contactName=contactName or "Unnamed Contact",
            contactPhoneNo=contactPhoneNumber
        )

        db.session.add(new_contact)
        db.session.commit()

        flash(f"Emergency contact added!", "success")
        return redirect(url_for('view_patients'))
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding emergency contact: {str(e)}", "danger")
        return redirect(url_for('view_patients'))
#this is not a page, but is used to add new medicine into the system
@app.route('/add-insurance', methods=['POST'])
def add_insurance():
    try:
        patientID = request.form.get('patientID')
        policyNumber = int(request.form.get('policyNumber'))
        memberID = int(request.form.get('memberID'))
        memberName = request.form.get('memberName')
        companyName = request.form.get('companyName')

        #check for existing medicine
        existing = Insurance.query.filter_by(
            patientID=patientID,
            policyNumber=policyNumber
        ).first()

        if existing: #if there is already an existing medicine, the update
            msg = "Insurance already exists."
        else:
            # create new row
            new_insurance = Insurance(
                patientID=patientID,
                policyNumber=policyNumber,
                memberID=memberID,
                memberName=memberName,
                companyName=companyName,
                coverageAvailable=random.randint(1, 10000)
            )
            db.session.add(new_insurance)
            msg = "New insurance added."
        db.session.commit()

        flash(msg, "success")
        return redirect(url_for('view_patients'))

    except Exception as e:
        db.session.rollback()
        flash(f"Error adding insurance: {str(e)}", "danger")
        return redirect(url_for('view_patients'))


# FUNCTIONS FOR ROOM

# Render rooms page
@app.route('/rooms')
def view_rooms():
    return render_template('room_templates/view_rooms.html')

# Render floor on rooms page
@app.route("/floor/<int:floor>")
def view_floor(floor):
    return render_template(f"room_templates/floor_{floor}.html")

# Get all the rooms on a floor, given the floor number
@app.route('/rooms-on-floor/<int:floor>')
def get_floor_rooms(floor):
    try:
        # Query the database for the rooms on the current floor being viewed, get tuples (roomNumber, roomStatus)
        rooms_tuples = db.session.query(Room.roomNumber, Room.roomStatus).filter_by(floor=floor).all()

        # Turn the list of room tuples into a dictionary where roomNumber:roomStatus
        rooms_dictionary = dict()
        for room in rooms_tuples :
            roomNumber, roomStatus = room
            rooms_dictionary[roomNumber] = roomStatus

        return jsonify(rooms_dictionary)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Get the details of a specific room, given the room number
@app.route('/room-details/<room_number>')
def room_details(room_number):
    try:
        # Query the database for the specific room
        room = Room.query.get(int(room_number))
        if room:
            # Return everything as json so javascript can display
            return jsonify({
                'roomNumber': room.roomNumber,
                'floor': room.floor,
                'triageZone': room.triageZone,
                'roomStatus': room.roomStatus,
                'patientID': room.patientID if room.patientID else None,
                'encounterID': room.encounterID if room.encounterID else None,
            })

        else:
            return jsonify({'error': 'Room not found'}), 404

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Get all patients that are room candidates
@app.route("/room-candidates")
def get_room_candidates():
    try:
        # Query the database for the patients that are in rooms.
        room_patients_tuples = db.session.query(Room.patientID).filter(Room.patientID.isnot(None)).all()

        # Turn the list of tuples into a list of patientIDs
        room_patients = []
        for (patientID, ) in room_patients_tuples:
            room_patients.append(patientID)

        #
        if room_patients != []:
            encounters = db.session.query(Encounter.patientID).filter(~Encounter.patientID.in_(room_patients), Encounter.encounterStatus!='discharge').all()
            patient_ids = [pid for (pid,) in encounters]

        patients = Patient.query.filter(Patient.patientID.in_(patient_ids)).all()

        return jsonify([
            {"patientID": p.patientID, "firstName": p.firstName,
            "lastName": p.lastName, "middleName": p.middleName or ""}
            for p in patients
        ])

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/update-room', methods=['POST'])
def update_room():
    try:
        room_number = int(request.form.get('roomNumberInput'))
        patient_ID = request.form.get('patientID')

        room = Room.query.get(room_number)
        if not room:
            flash("Room not found", "danger")
            return redirect(url_for('view_rooms'))

        # Current patient in room
        current_patient = room.patientID

        if current_patient != patient_ID:
            if not patient_ID:
                # Remove patient
                room.patientID = None
                room.encounterID = None
                room.roomStatus = "available"
            else:
                # Find active encounter
                encounter = Encounter.query.filter(
                    Encounter.patientID == patient_ID,
                    Encounter.encounterStatus != 'discharge'
                ).first()

                if not encounter:
                    flash(f"No active encounter found for patient {patient_ID}", "danger")
                    return redirect(url_for('view_rooms'))

                room.patientID = patient_ID
                room.encounterID = encounter.encounterID
                room.roomStatus = "occupied"

            db.session.commit()
            flash("Room updated successfully", "success")
        else:
            flash("No changes made to the room", "info")

        return redirect(url_for('view_rooms'))

    except Exception as e:
        db.session.rollback()
        flash(f"Error updating room: {str(e)}", "danger")
        return redirect(url_for('view_rooms'))


if __name__ == '__main__':
    app.run(debug=True)
