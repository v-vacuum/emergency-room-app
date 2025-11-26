from flask import Flask, render_template_string, render_template, request, redirect, url_for, flash, jsonify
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

# initialize sqlalchemy
db = SQLAlchemy(app)

# define patient model
# this maps to paitnet table in our db, so a column here matches a column in db
class Patient(db.Model):
    __tablename__ = 'patient'

    patientID = db.Column(db.String(11), primary_key=True)
    firstName = db.Column(db.String(50), nullable=False)
    middleName = db.Column(db.String(50))
    lastName = db.Column(db.String(50), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    phoneNumber = db.Column(db.BigInteger)
    medHistory = db.Column(db.Text)
    healthCareNo = db.Column(db.Integer)
    sex = db.Column(db.Enum('male', 'female', 'intersex', 'other'), nullable=False)
    dob = db.Column(db.Date, nullable=False)

# define emergency contact model
class EmergencyContact(db.Model):
    __tablename__ = 'emergencyContact'

# using a composite pk using patientId and contact name, so that each patient can have multiple emergency contact
# but each contact name must be unique per patient
    patientID = db.Column(db.String(11), db.ForeignKey('patient.patientID'), primary_key=True, nullable=False)
    contactName = db.Column(db.String(50), primary_key=True)
    contactPhoneNo = db.Column(db.Integer)

# define encounter model
class Encounter(db.Model):
    __tablename__ = 'encounter'

    encounterID = db.Column(db.String(10), primary_key=True)
    patientID = db.Column(db.String(11), db.ForeignKey('patient.patientID'), nullable=False)
    triageLevel = db.Column(db.Enum('1', '2', '3', '4', '5'), default='5')
    checkInTime = db.Column(db.DateTime)
    encounterStatus = db.Column(db.Enum('checked in', 'waiting', 'seen', 'discharge'), default='waiting')
    arrivalMode = db.Column(db.Enum('walk in', 'ambulance', 'transfer'), default='walk in')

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
                } for contact in contacts]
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

# more placeholders
@app.route('/rooms')
def rooms():
    return render_template('placeholder.html', page_name='Rooms')

@app.route('/employees')
def employees():
    return render_template('placeholder.html', page_name='Employees')

@app.route('/medinv')
def medinv():
    return render_template('placeholder.html', page_name='Medical Inventory')


if __name__ == '__main__':
    app.run(debug=True)
