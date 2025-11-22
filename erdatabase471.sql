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
  `phoneNumber` int(10) DEFAULT NULL,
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

  PRIMARY KEY (`encounterID`),
  KEY `patientID` (`patientID`),

  CONSTRAINT `encounter_ibfk_1` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)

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
-- Table structure for table `ambulance`
--

DROP TABLE IF EXISTS `ambulance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ambulance` (
  `licenseNo` VARCHAR(8) NOT NULL,
  `paramedicName` VARCHAR(50) NOT NULL,
  `ambulanceStatus` enum('occupied','maintenance','outOfService') DEFAULT 'outOfService',
  `unitCode` int(4) NOT NULL,

  PRIMARY KEY (`licenseNo`, `paramedicName`)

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
  `encounterID` VARCHAR(10) NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,

  PRIMARY KEY (`roomNumber`),
  KEY `encounterID` (`encounterID`),
  KEY `patientID` (`patientID`),

  CONSTRAINT `room_ibfk_1` FOREIGN KEY (`encounterID`) REFERENCES `encounter` (`encounterID`),
  CONSTRAINT `room_ibfk_2` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
  -- Natural: non-negative and non-zero
  CONSTRAINT `chk_room_number_natural` CHECK (`roomNumber` > 0),
  CONSTRAINT `chk_room_floor_natural` CHECK (`floor` > 0)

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
  `encounterID` VARCHAR(10) NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,
  `policyNumber` int(11) NOT NULL,
  `invoiceID` int(7) NOT NULL AUTO_INCREMENT,
  `invoiceDate` date NOT NULL,  -- Handle getting current date in app code
  -- Default to these values: billing invoice exists as soon as encounter is created, from there update its attributes
  `subTotal` DECIMAL(10,2) DEFAULT 0,
  `billingStatus` enum('final','draft','paid') DEFAULT 'draft', 

  PRIMARY KEY (`invoiceID`),
  KEY `encounterID` (`encounterID`),
  KEY `policyNumber` (`policyNumber`),
  KEY `patientID` (`patientID`),

  CONSTRAINT `billinginvoice_ibfk_1` FOREIGN KEY (`encounterID`) REFERENCES `encounter` (`encounterID`),
  CONSTRAINT `billinginvoice_ibfk_2` FOREIGN KEY (`policyNumber`) REFERENCES `insurance` (`policyNumber`),
  CONSTRAINT `billinginvoice_ibfk_3` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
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
  `paramedicName` VARCHAR(50) DEFAULT NULL,
  `encounterID` VARCHAR(10) NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,

  KEY `licenseNo` (`licenseNo`,`paramedicName`),
  KEY `encounterID` (`encounterID`),
  KEY `patientID` (`patientID`),

  CONSTRAINT `delivers_ibfk_1` FOREIGN KEY (`licenseNo`, `paramedicName`) REFERENCES `ambulance` (`licenseNo`, `paramedicName`),
  CONSTRAINT `delivers_ibfk_2` FOREIGN KEY (`encounterID`) REFERENCES `encounter` (`encounterID`),
  CONSTRAINT `delivers_ibfk_3` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)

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
-- Table structure for table `emergencyContact`
--

DROP TABLE IF EXISTS `emergencyContact`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `emergencyContact` (
  `patientID` VARCHAR(11) NOT NULL,
  `contactName` VARCHAR(50) DEFAULT NULL,
  `contactPhoneNo` int(10) DEFAULT NULL,

  KEY `patientID` (`patientID`),

  CONSTRAINT `emergencycontact_ibfk_1` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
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
-- Table structure for table `ERHandoff`
--

DROP TABLE IF EXISTS `ERHandoff`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ERHandoff` (
  `handOffID` int NOT NULL AUTO_INCREMENT,
  `licenseNo` VARCHAR(8) NOT NULL,
  `paramedicName` VARCHAR(50) NOT NULL,
  `handOffTime` timestamp NULL DEFAULT NULL,
  `notes` text DEFAULT NULL,

  PRIMARY KEY (`handOffID`),
  KEY `licenseNo` (`licenseNo`,`paramedicName`),

  CONSTRAINT `erhandoff_ibfk_1` FOREIGN KEY (`licenseNo`, `paramedicName`) REFERENCES `ambulance` (`licenseNo`, `paramedicName`) ON UPDATE CASCADE
  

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
-- Table structure for table `generates`
--

DROP TABLE IF EXISTS `generates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `generates` (
  `policyNumber` int NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,
  `invoiceID` int(7) NOT NULL,
  `encounterID` VARCHAR(10) NOT NULL,

  KEY `policyNumber` (`policyNumber`),
  KEY `patientID` (`patientID`),
  KEY `invoiceID` (`invoiceID`),
  KEY `encounterID` (`encounterID`),

  CONSTRAINT `generates_ibfk_1` FOREIGN KEY (`policyNumber`) REFERENCES `insurance` (`policyNumber`),
  CONSTRAINT `generates_ibfk_2` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
  CONSTRAINT `generates_ibfk_3` FOREIGN KEY (`invoiceID`) REFERENCES `billingInvoice` (`invoiceID`),
  CONSTRAINT `generates_ibfk_4` FOREIGN KEY (`encounterID`) REFERENCES `encounter` (`encounterID`)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `generates`
--

LOCK TABLES `generates` WRITE;
/*!40000 ALTER TABLE `generates` DISABLE KEYS */;
/*!40000 ALTER TABLE `generates` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `insurance`
--

DROP TABLE IF EXISTS `insurance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `insurance` (
  `patientID` VARCHAR(11) NOT NULL,
  `policyNumber` int(11) NOT NULL,
  `memberId` int(10) NOT NULL,
  `memberName` VARCHAR(50) NOT NULL,
  `companyName` VARCHAR(50) NOT NULL,
  `coverageAvailable` DECIMAL(10,2) DEFAULT 0,

  PRIMARY KEY (`policyNumber`),
  KEY `patientID` (`patientID`),

  CONSTRAINT `insurance_ibfk_1` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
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
-- Table structure for table `invoiceAdjustment`
--

DROP TABLE IF EXISTS `invoiceAdjustment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `invoiceAdjustment` (
  `encounterID` VARCHAR(10) NOT NULL,
  `policyNumber` int NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,
  `invoiceID` int DEFAULT NULL,
  `coverageProvided` DECIMAL(10,2) DEFAULT NULL,

  KEY `encounterID` (`encounterID`),
  KEY `policyNumber` (`policyNumber`),
  KEY `patientID` (`patientID`),
  KEY `invoiceID` (`invoiceID`),

  CONSTRAINT `invoiceadjustment_ibfk_1` FOREIGN KEY (`encounterID`) REFERENCES `encounter` (`encounterID`),
  CONSTRAINT `invoiceadjustment_ibfk_2` FOREIGN KEY (`policyNumber`) REFERENCES `insurance` (`policyNumber`),
  CONSTRAINT `invoiceadjustment_ibfk_3` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
  CONSTRAINT `invoiceadjustment_ibfk_4` FOREIGN KEY (`invoiceID`) REFERENCES `billingInvoice` (`invoiceID`)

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
-- Table structure for table `medDisp`
--

DROP TABLE IF EXISTS `medDisp`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `medDisp` (
  `dispByEmployeeID` int NOT NULL,
  `adminMethod` text DEFAULT ('Not specified'),
  `dispTime` timestamp NULL DEFAULT NULL,
  `medName` VARCHAR(100) NOT NULL,
  `strength` int NOT NULL,
  `dosageForm` enum('Pill', 'Liquid', 'IV') NOT NULL,

  PRIMARY KEY (`dispByEmployeeID`),
  KEY `medName` (`medName`,`strength`,`dosageForm`),

  CONSTRAINT `meddisp_ibfk_1` FOREIGN KEY (`medName`, `strength`, `dosageForm`) REFERENCES `medInv` (`medName`, `strength`, `dosageForm`)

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
-- Table structure for table `prescribedByDoc`
--

DROP TABLE IF EXISTS `prescribedByDoc`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `prescribedByDoc` (
  `patientID` VARCHAR(11) NOT NULL,
  `employeeID` int(11) NOT NULL,
  `dispByEmployeeID` int(11) NOT NULL,
  `medName` VARCHAR(100) DEFAULT NULL,
  `strength` int NOT NULL,
  `dosageForm` enum('Pill', 'Liquid', 'IV') NOT NULL,

  KEY `medName` (`medName`,`strength`,`dosageForm`),
  KEY `dispByEmployeeID` (`dispByEmployeeID`),
  KEY `employeeID` (`employeeID`),
  KEY `patientID` (`patientID`),

  CONSTRAINT `prescribedbydoc_ibfk_1` FOREIGN KEY (`medName`, `strength`, `dosageForm`) REFERENCES `medInv` (`medName`, `strength`, `dosageForm`),
  CONSTRAINT `prescribedbydoc_ibfk_2` FOREIGN KEY (`dispByEmployeeID`) REFERENCES `medDisp` (`dispByEmployeeID`),
  CONSTRAINT `prescribedbydoc_ibfk_3` FOREIGN KEY (`employeeID`) REFERENCES `employee` (`employeeID`),
  CONSTRAINT `prescribedbydoc_ibfk_4` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)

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
-- Table structure for table `resultsIn`
--

DROP TABLE IF EXISTS `resultsIn`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `resultsIn` (
  `handOffID` int NOT NULL,
  `encounterID` VARCHAR(10) NOT NULL,
  `patientID` VARCHAR(11) NOT NULL,

  KEY `handOffID` (`handOffID`),
  KEY `encounterID` (`encounterID`),
  KEY `patientID` (`patientID`),

  CONSTRAINT `resultsin_ibfk_1` FOREIGN KEY (`handOffID`) REFERENCES `ERHandoff` (`handOffID`),
  CONSTRAINT `resultsin_ibfk_2` FOREIGN KEY (`encounterID`) REFERENCES `encounter` (`encounterID`),
  CONSTRAINT `resultsin_ibfk_3` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `resultsIn`
--

LOCK TABLES `resultsIn` WRITE;
/*!40000 ALTER TABLE `resultsIn` DISABLE KEYS */;
/*!40000 ALTER TABLE `resultsIn` ENABLE KEYS */;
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

  KEY `patientID` (`patientID`),
  KEY `employeeID` (`employeeID`),

  CONSTRAINT `treatedbydoc_ibfk_1` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
  CONSTRAINT `treatedbydoc_ibfk_2` FOREIGN KEY (`employeeID`) REFERENCES `employee` (`employeeID`)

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

  KEY `patientID` (`patientID`),
  KEY `employeeID` (`employeeID`),

  CONSTRAINT `triagedbynurse_ibfk_1` FOREIGN KEY (`patientID`) REFERENCES `patient` (`patientID`),
  CONSTRAINT `triagedbynurse_ibfk_2` FOREIGN KEY (`employeeID`) REFERENCES `employee` (`employeeID`)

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
