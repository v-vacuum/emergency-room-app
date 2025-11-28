import random
from flask import Flask, render_template_string, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text, ForeignKey
import os
from dotenv import load_dotenv
import uuid
from datetime import datetime

from sqlalchemy.sql import Nullable
from sqlalchemy import Column, Integer, String, BigInteger, Text, Enum, Date, DateTime, ForeignKeyConstraint, ForeignKey
from sqlalchemy.sql.base import CompileState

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

# define patient model
# this maps to paitnet table in our db, so a column here matches a column in db
class Patient(db.Model):
    __tablename__ = 'patient'

    patientID = Column(String(11), primary_key=True)
    firstName = Column(String(50), nullable=False)
    middleName = Column(String(50))
    lastName = Column(String(50), nullable=False)
    address = Column(String(200), nullable=False)
    phoneNumber = Column(Integer)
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
    contactName = Column(String(50), primary_key=True)
    contactPhoneNo = Column(Integer)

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
    strength = Column(BigInteger, primary_key=True, nullable=False)
    dosageForm = Column(Enum('Pill', 'Liquid', 'IV'), primary_key=True, nullable=False)
    cost = Column(db.Numeric(10,2), default=0) #decimal 10 digits, 2 after decimal point
    expiry = Column(Date)
    amount = Column(Integer, default=0)

#define med disp
class MedDisp(db.Model):
    __tablename__ = 'medDisp'

    dispByEmployeeID = Column(Integer, primary_key=True, nullable=False)
    adminMethod = Column(Text, default='Not specified')
    dispTime = Column(Date)
    #weak entity, so these are part of composite key
    medName = Column(String(100), primary_key=True, nullable=False)
    strength = Column(BigInteger, primary_key=True, nullable=False)
    dosageForm = Column(Enum('Pill', 'Liquid', 'IV'), primary_key=True, nullable=False)

    #foreign key constraints?
    __table_args__ = (
        db.ForeignKeyConstraint(
            ['medName', 'strength', 'dosageForm'],
            ['medInv.medName', 'medInv.strength', 'medInv.dosageForm']
        ),
    )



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
    return redirect(url_for('encounters'))

#patient list page, gets all patients and shows in left window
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
        # get all encounters from database
#order by time because the most recent people are who matter
        encounters = Encounter.query.order_by(Encounter.checkInTime.desc()).all()
        return render_template('encounters.html', encounters=encounters)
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

#place holder
@app.route('/add-encounter', methods=['GET', 'POST'])
def add_encounter():
    return render_template('placeholder.html', page_name='Add Encounter')

# more placeholders
@app.route('/rooms')
def rooms():
    return render_template('placeholder.html', page_name='Rooms')

@app.route('/employees')
def employees():
    return render_template('placeholder.html', page_name='Employees')

@app.route('/medinv')
def medinv():
    try:
        medInv = MedInv.query.order_by(MedInv.medName).all()
        return render_template('medInv.html', medInv=medInv)
    except Exception as e:
        flash(f'Error loading medicine: {str(e)}', 'danger')
        return render_template('medInv.html', medInv=[])

@app.route('/generate-medDisp', methods=['GET', 'POST'])
def generate_medDisp():
    if request.method == 'POST':
        try:
            # generate unique patient id
            patient_id = generate_patient_id()

            # get form data
            # .get() returns None if the field doens't exist
            first_name = request.form.get('firstName')
            middle_name = request.form.get('middleName') or None
            last_name = request.form.get('lastName')
            address = request.form.get('address') or None

            # handle phone number, convert to int or None
            # need to check if it empty string before convering to int
            phone_number = request.form.get('phoneNumber')
            if phone_number and phone_number.strip():
                phone_number = int(phone_number)
            else:
                phone_number = None

            med_history = request.form.get('medHistory') or None

            # handle health care number convert to int or None
            health_care_no = request.form.get('healthCareNo')
            if health_care_no and health_care_no.strip():
                health_care_no = int(health_care_no)
            else:
                health_care_no = None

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
    return render_template('generate_medDisp.html')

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

if __name__ == '__main__':
    app.run(debug=True)
