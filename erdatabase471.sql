-- MySQL dump 10.13  Distrib 8.0.43, for macos15 (x86_64)
--
-- Host: localhost    Database: er
-- ------------------------------------------------------
-- Server version	8.0.44

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;


--
-- Table structure for table `patient`
--

DROP TABLE IF EXISTS `patient`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `patient` (
  `patientID` VARCHAR(11) NOT NULL,
  `firstName` VARCHAR(50) NOT NULL,
  `middleName` VARCHAR(50) DEFAULT NULL,
  `lastName` VARCHAR(50) NOT NULL,
  `address` VARCHAR(200) NOT NULL,
  `phoneNumber` BIGINT(10) DEFAULT NULL,
  `medHistory` text NULL DEFAULT NULL,
  -- Only allow Albertan healthcare number
  `healthCareNo` int(9) NULL DEFAULT NULL,
  `sex` enum('male','female','intersex','other') NOT NULL,
  `dob` date NOT NULL,

  PRIMARY KEY (`patientID`),

  CONSTRAINT `chk_patient_phone_positive` CHECK (`phoneNumber` > 0),
  CONSTRAINT `chk_patient_phone_length` CHECK (CHAR_LENGTH(`phoneNumber`) = 10),
  CONSTRAINT `chk_patient_healthCareNo_positive` CHECK (`healthCareNo` > 0)

  -- Must be validated in app code, CURDATE must be transformed into a non changing value.
  -- CONSTRAINT `chk_dob_valid` CHECK (`dob` < CURDATE())

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `patient`
--

LOCK TABLES `patient` WRITE;
/*!40000 ALTER TABLE `patient` DISABLE KEYS */;
/*!40000 ALTER TABLE `patient` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `emergencyContact`
--

DROP TABLE IF EXISTS `emergencyContact`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `emergencyContact` (
  `patientID` VARCHAR(11) NOT NULL,
  `contactName` VARCHAR(50) DEFAULT NULL,
  `contactPhoneNo` int(10) NOT NULL,

  -- Emergency contact is a multivalued attribute of patientID
  PRIMARY KEY(`patientID`, `contactPhoneNo`),

  FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`) 
    ON DELETE CASCADE 
    ON UPDATE CASCADE,

  CONSTRAINT `chk_contact_phone_pos` CHECK (`contactPhoneNo` >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `emergencyContact`
--

LOCK TABLES `emergencyContact` WRITE;
/*!40000 ALTER TABLE `emergencyContact` DISABLE KEYS */;
/*!40000 ALTER TABLE `emergencyContact` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `insurance`
--

DROP TABLE IF EXISTS `insurance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `insurance` (
  `patientID` VARCHAR(11) NOT NULL,
  `policyNumber` BIGINT(11) NOT NULL,
  `memberID` BIGINT(10) NOT NULL,
  `memberName` VARCHAR(50) NOT NULL,
  `companyName` VARCHAR(50) NOT NULL,
  `coverageAvailable` DECIMAL(10,2) DEFAULT 0,

  -- insurance is a weak entity of patient
  PRIMARY KEY (`patientID`, `policyNumber`),

  -- If an insurance exists that references the patient P,
  -- Deleting P will delete all referencing insurances
  -- Updating P will update for all referencing insurances
  FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)
    ON DELETE CASCADE
    ON UPDATE CASCADE,

  CONSTRAINT `chk_policyNumber_nonNegative` CHECK (`policyNumber` >= 0),
  CONSTRAINT `chk_coverage_nonnegative` CHECK (`coverageAvailable` >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `insurance`
--

LOCK TABLES `insurance` WRITE;
/*!40000 ALTER TABLE `insurance` DISABLE KEYS */;
/*!40000 ALTER TABLE `insurance` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `encounter`
--

DROP TABLE IF EXISTS `encounter`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `encounter` (
  `patientID` VARCHAR(11) NOT NULL,
  `encounterID` VARCHAR(10) NOT NULL,
  -- triage number urgency: 1 (most) <-> 5 (least)
  `triageLevel` enum('1','2','3','4','5') DEFAULT '5',
  `checkInTime` timestamp NULL DEFAULT NULL,
  `encounterStatus` enum('checked in','waiting','seen','discharge') DEFAULT 'waiting',
  `arrivalMode` enum('walk in','ambulance','transfer') DEFAULT 'walk in',

  -- Encounter is a weak entity of patient
  PRIMARY KEY (`patientID`, `encounterID`),

  -- If an encounter exists that references the patient P,
  -- Deleting P will raise an error
  -- Updating P will update for all referencing encounters
  FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)
    ON UPDATE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `encounter`
--

LOCK TABLES `encounter` WRITE;
/*!40000 ALTER TABLE `encounter` DISABLE KEYS */;
/*!40000 ALTER TABLE `encounter` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `employee`
--

DROP TABLE IF EXISTS `employee`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee` (
  `employeeID` int(11) NOT NULL,
  `pagerNumber` int(7) DEFAULT NULL,
  `firstName` VARCHAR(50) NOT NULL,
  `middleName` VARCHAR(50) DEFAULT NULL,
  `lastName` VARCHAR(50) NOT NULL,
  `licenseNumber` VARCHAR(6) NOT NULL,
  -- Assume that either doctor or nurse must be selected,
  -- otherwise, both flags default to 0 and the employee has no permissions (limited?)
  `isDoctor` tinyint(1) DEFAULT 0,
  `isNurse` tinyint(1) DEFAULT 0,

  PRIMARY KEY (`employeeID`),

  CONSTRAINT `chk_employee_id_positive` CHECK (`employeeID` >= 0),
  CONSTRAINT `chk_employee_pager_positive` CHECK (`pagerNumber` >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `employee`
--

LOCK TABLES `employee` WRITE;
/*!40000 ALTER TABLE `employee` DISABLE KEYS */;
/*!40000 ALTER TABLE `employee` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `ambulance`
--

DROP TABLE IF EXISTS `ambulance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ambulance` (
  `licenseNo` VARCHAR(8) NOT NULL,
  `paramedicName` VARCHAR(50) NOT NULL,
  `unitCode` int(4) NOT NULL,

  PRIMARY KEY (`licenseNo`)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ambulance`
--

LOCK TABLES `ambulance` WRITE;
/*!40000 ALTER TABLE `ambulance` DISABLE KEYS */;
/*!40000 ALTER TABLE `ambulance` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `room`
--

DROP TABLE IF EXISTS `room`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `room` (
  `roomNumber` int(3) NOT NULL,
  `floor` enum('1', '2', '3') NOT NULL,
  `triageZone` enum('1', '2', '3', '4', '5') DEFAULT NULL,
  `roomStatus` enum('occupied', 'available') DEFAULT 'available',
  `patientID` VARCHAR(11) DEFAULT NULL,
  `encounterID` VARCHAR(10) DEFAULT NULL,

  PRIMARY KEY (`roomNumber`),

  -- If a room exists that references the encounter E, 
  -- Deleting E will set the referenced attributes to null
  -- Updating E will update for all referencing rooms
  FOREIGN KEY (`patientID`, `encounterID`) REFERENCES `encounter` (`patientID`, `encounterID`)
    ON DELETE SET NULL
    ON UPDATE CASCADE,

  -- Natural: non-negative and non-zero
  CONSTRAINT `chk_room_number_natural` CHECK (`roomNumber` > 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `room`
--

LOCK TABLES `room` WRITE;
/*!40000 ALTER TABLE `room` DISABLE KEYS */;
/*!40000 ALTER TABLE `room` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `billingInvoice`
--

DROP TABLE IF EXISTS `billingInvoice`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `billingInvoice` (
  `patientID` VARCHAR(11) NOT NULL,
  `encounterID` VARCHAR(10) NOT NULL,
  `invoiceID` int(7) NOT NULL,
  `policyNumber` int(11) NOT NULL,
  `invoiceDate` date NOT NULL,  -- Handle getting current date in app code
  -- Default to these values: billing invoice exists as soon as encounter is created, from there update its attributes
  `subTotal` DECIMAL(10,2) DEFAULT 0,
  `billingStatus` enum('final','draft','paid') DEFAULT 'draft',

  -- Billing invoice is a weak entity of encounter (which is a weak entity of patient)
  PRIMARY KEY (`patientID`, `encounterID`, `invoiceID`),
  
  -- If a billing invoice exists that references the encounter E, 
  -- Deleting E will raise an error
  -- Updating E will update for all referencing billing invoices
  FOREIGN KEY (`patientID`, `encounterID`) REFERENCES `encounter` (`patientID`, `encounterID`)
    ON UPDATE CASCADE,

  CONSTRAINT `chk_subtotal_positive` CHECK (`subTotal` >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `billingInvoice`
--

LOCK TABLES `billingInvoice` WRITE;
/*!40000 ALTER TABLE `billingInvoice` DISABLE KEYS */;
/*!40000 ALTER TABLE `billingInvoice` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `delivers`
--

DROP TABLE IF EXISTS `delivers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `delivers` (
  `licenseNo` VARCHAR(20) NOT NULL,
  `encounterID` VARCHAR(10) NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,

  -- delivers is a relationship between ambulance and encounter
  PRIMARY KEY (`licenseNo`, `patientID`, `encounterID`),

  -- If a delivery exists that references the ambulance A and encounter E,
  -- Deleting A or E will raise an error
  -- Updating A or E will update for all referencing deliveries
  FOREIGN KEY (`licenseNo`) REFERENCES `ambulance` (`licenseNo`)
    ON UPDATE CASCADE,
  FOREIGN KEY (`patientID`, `encounterID`) REFERENCES `encounter` (`patientID`, `encounterID`)
    ON UPDATE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `delivers`
--

LOCK TABLES `delivers` WRITE;
/*!40000 ALTER TABLE `delivers` DISABLE KEYS */;
/*!40000 ALTER TABLE `delivers` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `ERHandoff`
--

DROP TABLE IF EXISTS `ERHandoff`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ERHandoff` (
  `handOffID` int NOT NULL AUTO_INCREMENT,
  `licenseNo` VARCHAR(8) NOT NULL,
  `hospitalName` VARCHAR(100) NOT NULL,
  `handOffTime` timestamp NULL DEFAULT NULL,
  `notes` text DEFAULT NULL,
  `patientID` VARCHAR(11) NOT NULL,
  `encounterID` VARCHAR(10) NOT NULL,

  -- ERHandoff is a weak entity of ambulance
  PRIMARY KEY (`handOffID`, `licenseNo`),

  -- If a handoff exists that references the ambulance A and encounter E,
  -- Deleting A or E will raise an error
  -- Updating A or E will update for all referencing handoffs
  FOREIGN KEY (`licenseNo`) REFERENCES `ambulance` (`licenseNo`)
    ON UPDATE CASCADE,
  FOREIGN KEY (`patientID`, `encounterID`) REFERENCES `encounter` (`patientID`, `encounterID`)
    ON UPDATE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ERHandoff`
--

LOCK TABLES `ERHandoff` WRITE;
/*!40000 ALTER TABLE `ERHandoff` DISABLE KEYS */;
/*!40000 ALTER TABLE `ERHandoff` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `invoiceAdjustment`
--

DROP TABLE IF EXISTS `invoiceAdjustment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `invoiceAdjustment` (
  `encounterID` VARCHAR(10) NOT NULL,
  `policyNumber` BIGINT NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,
  `invoiceID` int NOT NULL,
  `coverageProvided` DECIMAL(10,2) DEFAULT 0,

  -- invoiceAdjustment is a relationship between insurance and billingInvoice
  PRIMARY KEY (`patientID`, `encounterID`, `invoiceID`, `policyNumber`),

  -- If an invoice adjustment exists that references the insurance I and billing invoice BI,
  -- Deleting I or BI will delete all referencing invoice adjustments
  -- Updating I or BI will update for all referencing invoice adjustments
  FOREIGN KEY (`patientID`, `policyNumber`) REFERENCES `insurance` (`patientID`, `policyNumber`)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  FOREIGN KEY (`patientID`, `encounterID`, `invoiceID`) REFERENCES `billingInvoice` (`patientID`, `encounterID`, `invoiceID`)
    ON DELETE CASCADE
    ON UPDATE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `invoiceAdjustment`
--

LOCK TABLES `invoiceAdjustment` WRITE;
/*!40000 ALTER TABLE `invoiceAdjustment` DISABLE KEYS */;
/*!40000 ALTER TABLE `invoiceAdjustment` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `medInv`
--

DROP TABLE IF EXISTS `medInv`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `medInv` (
  `medName` VARCHAR(100) NOT NULL,
  `strength` int NOT NULL,
  `dosageForm` enum('Pill', 'Liquid', 'IV') NOT NULL,
  `cost` DECIMAL(10,2) DEFAULT 0,
  `expiry` date NULL DEFAULT NULL,
  `amount` int DEFAULT 0,

  PRIMARY KEY (`medName`,`strength`,`dosageForm`),

  CONSTRAINT `chk_cost_nonnegative` CHECK (`cost` >= 0),
  CONSTRAINT `chk_amount_nonnegative` CHECK (`amount` >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `medInv`
--

LOCK TABLES `medInv` WRITE;
/*!40000 ALTER TABLE `medInv` DISABLE KEYS */;
/*!40000 ALTER TABLE `medInv` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `medDisp`
--

DROP TABLE IF EXISTS `medDisp`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `medDisp` (
  `medDispID` int NOT NULL AUTO_INCREMENT,
  `medName` VARCHAR(100) NOT NULL,
  `strength` int NOT NULL,
  `dosageForm` enum('Pill', 'Liquid', 'IV') NOT NULL,
  `dispByEmployeeID` int NOT NULL,
  `amount` int DEFAULT 0,
  `adminMethod` text DEFAULT ('Not specified'),
  `dispTime` timestamp NULL DEFAULT NULL,

  -- medDisp is a weak entity of medInv
  PRIMARY KEY (`medDispID`),

  -- If a med dispense exists that references the med inventory MI,
  -- Deleting MI will raise an error
  -- Updating MI will update all referencing med dispenses
  FOREIGN KEY (`medName`, `strength`, `dosageForm`) REFERENCES `medInv` (`medName`, `strength`, `dosageForm`)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `medDisp`
--

LOCK TABLES `medDisp` WRITE;
/*!40000 ALTER TABLE `medDisp` DISABLE KEYS */;
/*!40000 ALTER TABLE `medDisp` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `prescribedByDoc`
--

DROP TABLE IF EXISTS `prescribedByDoc`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `prescribedByDoc` (
  `patientID` VARCHAR(11) NOT NULL,
  `employeeID` int(11) NOT NULL,
  `dispByEmployeeID` int(11) NOT NULL,
  `medName` VARCHAR(100) NOT NULL,
  `strength` int NOT NULL,
  `dosageForm` enum('Pill', 'Liquid', 'IV') NOT NULL,

  -- prescribedByDoc is a ternary relationship between patient, doctor, and medDisp
  PRIMARY KEY (`patientID`, `employeeID`, `medName`, `strength`, `dosageForm`),

  -- If a prescription exists that references the patient P, employee E, and med inventory MI,
  -- Deleting P, E, or MI will raise an error
  -- Updating P, E, or MI will update for all referencing prescriptions
  FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)
    ON UPDATE CASCADE,
  FOREIGN KEY (`employeeID`) REFERENCES `employee` (`employeeID`)
    ON UPDATE CASCADE,
  FOREIGN KEY (`medName`, `strength`, `dosageForm`) REFERENCES `medInv` (`medName`, `strength`, `dosageForm`)
    ON UPDATE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `prescribedByDoc`
--

LOCK TABLES `prescribedByDoc` WRITE;
/*!40000 ALTER TABLE `prescribedByDoc` DISABLE KEYS */;
/*!40000 ALTER TABLE `prescribedByDoc` ENABLE KEYS */;
UNLOCK TABLES;


--
-- Table structure for table `treatedByDoc`
--

DROP TABLE IF EXISTS `treatedByDoc`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `treatedByDoc` (
  `patientID` VARCHAR(11) NOT NULL,
  `employeeID` int(11) NOT NULL,

  -- treatedByDoc is a relationship between patient and doctor
  PRIMARY KEY (`patientID`, `employeeID`),

  -- If a doctor treatment exists that references the patient and employee E
  -- Deleting P or E will raise an error
  -- Updating P or E will update for all referencing doctor treatments
  FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)
    ON UPDATE CASCADE,
  FOREIGN KEY (`employeeID`) REFERENCES `employee` (`employeeID`)
    ON UPDATE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `treatedByDoc`
--

LOCK TABLES `treatedByDoc` WRITE;
/*!40000 ALTER TABLE `treatedByDoc` DISABLE KEYS */;
/*!40000 ALTER TABLE `treatedByDoc` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `triagedByNurse`
--

DROP TABLE IF EXISTS `triagedByNurse`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `triagedByNurse` (
  `patientID` VARCHAR(11) NOT NULL,
  `employeeID` int(11) NOT NULL,

  -- triagedByNurse is a relationship between patient and nurse
  PRIMARY KEY (`patientID`, `employeeID`),

  -- If a nurse triage exists that references the patient and employee E
  -- Deleting P or E will raise an error
  -- Updating P or E will update for all referencing nurse triages
  FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)
    ON UPDATE CASCADE,
  FOREIGN KEY (`employeeID`) REFERENCES `employee` (`employeeID`)
    ON UPDATE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `triagedByNurse`
--


LOCK TABLES `triagedByNurse` WRITE;
/*!40000 ALTER TABLE `triagedByNurse` DISABLE KEYS */;
/*!40000 ALTER TABLE `triagedByNurse` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2025-10-22 21:36:23
