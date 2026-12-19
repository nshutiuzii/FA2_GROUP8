-- MariaDB dump 10.19  Distrib 10.4.21-MariaDB, for Win64 (AMD64)
--
-- Host: localhost    Database: student_promotion_deployment
-- ------------------------------------------------------
-- Server version	10.4.21-MariaDB

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `student_promotion_deployment`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `student_promotion_deployment` /*!40100 DEFAULT CHARACTER SET utf8mb4 */;

USE `student_promotion_deployment`;

--
-- Table structure for table `attendance_records`
--

DROP TABLE IF EXISTS `attendance_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `attendance_records` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `result_id` int(11) NOT NULL,
  `session_date` date NOT NULL,
  `status` enum('PRESENT','ABSENT','LATE') NOT NULL,
  `marked_by` int(11) NOT NULL,
  `marked_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_student_module_date` (`result_id`,`session_date`),
  KEY `fk_attendance_user` (`marked_by`),
  CONSTRAINT `fk_attendance_result` FOREIGN KEY (`result_id`) REFERENCES `results` (`id`),
  CONSTRAINT `fk_attendance_user` FOREIGN KEY (`marked_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance_records`
--

LOCK TABLES `attendance_records` WRITE;
/*!40000 ALTER TABLE `attendance_records` DISABLE KEYS */;
/*!40000 ALTER TABLE `attendance_records` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `audit_logs`
--

DROP TABLE IF EXISTS `audit_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `audit_logs` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) DEFAULT NULL,
  `action` varchar(400) DEFAULT NULL,
  `at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=177 DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `audit_logs`
--

LOCK TABLES `audit_logs` WRITE;
/*!40000 ALTER TABLE `audit_logs` DISABLE KEYS */;
INSERT INTO `audit_logs` VALUES (1,1,'login','2026-12-18 06:53:43'),(2,2,'login','2026-12-18 07:00:05'),(3,1,'login','2026-12-18 07:41:57'),(4,2,'login','2026-12-18 07:46:08'),(5,4,'login','2026-12-18 07:47:59'),(6,2,'login','2026-12-18 07:53:48'),(7,1,'login','2026-12-18 07:55:20'),(8,1,'login','2026-12-18 08:00:08'),(9,1,'/predict {\'id\': \'5\'}','2026-12-18 08:00:17'),(10,4,'login','2026-12-18 08:02:38'),(11,4,'/module {\'code\': \'ITLM_801\', \'title\': \'Machine Learning\', \'credits\': \'10\', \'level\': \'8\', \'year\': \'2026/2027\', \'semester\': \'1\', \'core\': \'1\', \'lecturer\': \'3\'}','2026-12-18 08:05:31'),(12,1,'login','2026-12-18 08:06:52'),(13,1,'/user {\'username\': \'Ntambara\', \'role\': \'lecturer\', \'department\': \'Information Technology\'}','2026-12-18 08:08:36'),(14,1,'/predict {\'id\': \'5\'}','2026-12-18 08:15:59'),(15,4,'Signed in','2026-12-18 09:03:00'),(16,4,'Module updated | {\'id\': \'3\', \'code\': \'ITLM_801\', \'title\': \'Machine Learning\', \'credits\': \'10\', \'level\': \'8\', \'year\': \'2026/2027\', \'semester\': \'1\', \'core\': \'1\', \'lecturer\': \'6\'}','2026-12-18 09:04:11'),(17,1,'Signed in','2026-12-18 09:06:04'),(18,6,'Signed in','2026-12-18 09:07:24'),(19,3,'Signed in','2026-12-18 09:08:18'),(20,2,'Signed in','2026-12-18 09:09:30'),(21,2,'Student account created | {\'username\': \'Ruhuta\', \'reg_no\': \'26rp0001\', \'level\': \'8\', \'department\': \'Information Technology\'}','2026-12-18 09:10:30'),(22,2,'Student record updated | {\'reg_no\': \'\\t26rp0001\', \'attendance\': \'90\', \'repeats\': \'0\', \'reassessments\': \'0\'}','2026-12-18 09:11:31'),(23,2,'Student record updated | {\'reg_no\': \'26rp0001\', \'attendance\': \'98\', \'repeats\': \'0\', \'reassessments\': \'0\'}','2026-12-18 09:13:07'),(24,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:13:16'),(25,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:13:27'),(26,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:13:54'),(27,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:14:09'),(28,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:14:23'),(29,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:14:32'),(30,7,'Signed in','2026-12-18 09:17:20'),(31,7,'Module registered | {\'module\': \'3\'}','2026-12-18 09:17:42'),(32,2,'Signed in','2026-12-18 09:18:30'),(33,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:18:39'),(34,2,'Prediction run finished | {\'id\': \'all\'}','2026-12-18 09:18:45'),(35,6,'Signed in','2026-12-18 09:19:42'),(36,6,'Draft marks saved | {\'id\': \'1\', \'cat\': \'38\', \'sa\': \'52\'}','2026-12-18 09:20:28'),(37,6,'Marks submitted to HoD | {\'id\': \'1\'}','2026-12-18 09:20:42'),(38,4,'Signed in','2026-12-18 09:21:34'),(39,4,'Review recorded | {\'id\': \'1\', \'do\': \'forward\'}','2026-12-18 09:22:23'),(40,2,'Signed in','2026-12-18 09:23:13'),(41,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:23:48'),(42,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:23:58'),(43,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 09:24:36'),(44,4,'Signed in','2026-12-18 09:25:10'),(45,4,'Module updated | {\'id\': \'2\', \'code\': \'ITLDB701\', \'title\': \'Database Management\', \'credits\': \'12\', \'level\': \'7\', \'year\': \'2026/2027\', \'semester\': \'1\', \'core\': \'1\', \'lecturer\': \'3\'}','2026-12-18 09:25:46'),(46,2,'Signed in','2026-12-18 09:26:06'),(47,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:26:12'),(48,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:26:34'),(49,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:26:55'),(50,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:34:37'),(51,7,'Signed in','2026-12-18 09:36:51'),(52,6,'Signed in','2026-12-18 09:37:26'),(53,3,'Signed in','2026-12-18 09:38:20'),(54,4,'Signed in','2026-12-18 09:38:47'),(55,4,'Module updated | {\'id\': \'3\', \'code\': \'ITLM_801\', \'title\': \'Machine Learning\', \'credits\': \'10\', \'level\': \'8\', \'year\': \'2026/2027\', \'semester\': \'1\', \'core\': \'1\', \'lecturer\': \'6\'}','2026-12-18 09:39:36'),(56,1,'Signed in','2026-12-18 09:40:29'),(57,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:40:37'),(58,1,'User account created | {\'username\': \'Dr\', \'role\': \'lecturer\', \'department\': \'Information Technology\'}','2026-12-18 09:42:05'),(59,4,'Signed in','2026-12-18 09:42:45'),(60,4,'Module created and lecturer assigned | {\'code\': \'CCMRM601\', \'title\': \'Research Methodology\', \'credits\': \'10\', \'level\': \'8\', \'year\': \'2026/2027\', \'semester\': \'1\', \'core\': \'1\', \'lecturer\': \'8\'}','2026-12-18 09:44:14'),(61,7,'Signed in','2026-12-18 09:44:41'),(62,7,'Module registered | {\'module\': \'4\'}','2026-12-18 09:44:51'),(63,8,'Signed in','2026-12-18 09:45:15'),(64,8,'Draft marks saved | {\'id\': \'2\', \'cat\': \'34\', \'sa\': \'50\'}','2026-12-18 09:46:15'),(65,8,'Marks submitted to HoD | {\'id\': \'2\'}','2026-12-18 09:46:34'),(66,4,'Signed in','2026-12-18 09:46:47'),(67,4,'Review recorded | {\'id\': \'1\', \'do\': \'return\', \'reason\': \'error\'}','2026-12-18 09:47:12'),(68,4,'Review recorded | {\'id\': \'2\', \'do\': \'forward\'}','2026-12-18 09:47:42'),(69,2,'Signed in','2026-12-18 09:48:02'),(70,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:49:03'),(71,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 09:49:07'),(72,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:49:12'),(73,2,'Prediction run finished | {\'id\': \'all\'}','2026-12-18 09:49:23'),(74,6,'Signed in','2026-12-18 09:49:41'),(75,6,'Marks submitted to HoD | {\'id\': \'1\'}','2026-12-18 09:50:51'),(76,4,'Signed in','2026-12-18 09:51:14'),(77,4,'Review recorded | {\'id\': \'1\', \'do\': \'forward\'}','2026-12-18 09:51:28'),(78,2,'Signed in','2026-12-18 09:51:46'),(79,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:51:57'),(80,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 09:52:02'),(81,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:52:36'),(82,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 09:52:45'),(83,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:00:15'),(84,1,'Signed in','2026-12-18 10:00:45'),(85,1,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:01:08'),(86,1,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:01:17'),(87,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:01:28'),(88,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:01:39'),(89,1,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:01:43'),(90,2,'Signed in','2026-12-18 10:04:14'),(91,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:04:22'),(92,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:08:22'),(93,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:08:29'),(94,3,'Signed in','2026-12-18 10:10:12'),(95,5,'Signed in','2026-12-18 10:11:07'),(96,5,'Module registered | {\'module\': \'1\'}','2026-12-18 10:11:20'),(97,5,'Module registered | {\'module\': \'2\'}','2026-12-18 10:11:34'),(98,3,'Signed in','2026-12-18 10:11:50'),(99,3,'Draft marks saved | {\'id\': \'4\', \'cat\': \'36\', \'sa\': \'55\'}','2026-12-18 10:12:27'),(100,3,'Draft marks saved | {\'id\': \'3\', \'cat\': \'10\', \'sa\': \'20\'}','2026-12-18 10:12:31'),(101,3,'Marks submitted to HoD | {\'id\': \'3\'}','2026-12-18 10:12:35'),(102,3,'Marks submitted to HoD | {\'id\': \'4\'}','2026-12-18 10:12:38'),(103,4,'Signed in','2026-12-18 10:12:55'),(104,4,'Review recorded | {\'id\': \'3\', \'do\': \'forward\'}','2026-12-18 10:13:16'),(105,4,'Review recorded | {\'id\': \'4\', \'do\': \'forward\'}','2026-12-18 10:13:21'),(106,2,'Signed in','2026-12-18 10:13:39'),(107,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:14:08'),(108,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:14:11'),(109,1,'Signed in','2026-12-18 10:16:05'),(110,1,'User status changed | {\'id\': \'2\'}','2026-12-18 10:16:24'),(111,1,'User status changed | {\'id\': \'2\'}','2026-12-18 10:16:32'),(112,1,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:16:45'),(113,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:16:50'),(114,1,'Prediction run finished | {\'id\': \'all\'}','2026-12-18 10:19:21'),(115,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:38:03'),(116,1,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:38:16'),(117,1,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:38:33'),(118,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:38:39'),(119,1,'Prediction run finished | {\'id\': \'all\'}','2026-12-18 10:38:48'),(120,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:39:33'),(121,1,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 10:39:37'),(122,2,'Signed in','2026-12-18 10:42:36'),(123,2,'Decision recorded | {\'id\': \'4\', \'do\': \'CONFIRMED\', \'note\': \'reapt module\'}','2026-12-18 10:43:21'),(124,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:43:47'),(125,1,'Signed in','2026-12-18 10:44:00'),(126,1,'Decision recorded | {\'id\': \'4\', \'do\': \'PUBLISHED\', \'decision\': \'REPEAT\', \'note\': \'repeat\'}','2026-12-18 10:44:50'),(127,3,'Signed in','2026-12-18 10:45:14'),(128,5,'Signed in','2026-12-18 10:46:06'),(129,1,'Signed in','2026-12-18 10:49:44'),(130,2,'Signed in','2026-12-18 10:52:51'),(131,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:53:02'),(132,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:53:06'),(133,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:53:16'),(134,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 10:53:34'),(135,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 11:01:35'),(136,2,'Student record updated | {\'reg_no\': \'\\t26rp0001\', \'attendance\': \'98\', \'repeats\': \'0\', \'reassessments\': \'0\'}','2026-12-18 11:02:23'),(137,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 11:02:41'),(138,1,'Signed in','2026-12-18 11:32:45'),(139,2,'Signed in','2026-12-18 12:13:32'),(140,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 12:13:52'),(141,1,'Signed in','2026-12-18 12:14:18'),(142,1,'Signed in','2026-12-18 13:01:51'),(143,2,'Signed in','2026-12-18 13:02:11'),(144,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 13:02:26'),(145,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 13:02:32'),(146,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 13:02:42'),(147,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 13:18:14'),(148,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 13:18:24'),(149,4,'Signed in','2026-12-18 13:45:32'),(150,2,'Signed in','2026-12-18 13:45:55'),(151,2,'Signed in','2026-12-18 13:51:13'),(152,2,'Signed in','2026-12-18 13:51:19'),(153,2,'Signed in','2026-12-18 13:52:07'),(154,2,'Prediction run finished | {\'id\': \'all\'}','2026-12-18 13:52:11'),(155,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 13:52:58'),(156,2,'Prediction run finished | {\'id\': \'5\'}','2026-12-18 13:53:03'),(157,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 13:53:06'),(158,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 13:53:11'),(159,2,'Signed in','2026-12-18 13:59:15'),(160,2,'Signed in','2026-12-18 14:00:10'),(161,2,'Prediction run finished | {\'id\': \'all\'}','2026-12-18 14:00:17'),(162,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 14:00:53'),(163,1,'Signed in','2026-12-18 14:01:20'),(164,1,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 14:01:39'),(165,7,'Signed in','2026-12-18 14:02:58'),(166,1,'Signed in','2026-12-18 14:03:31'),(167,1,'Prediction run finished | {\'id\': \'all\'}','2026-12-18 14:03:53'),(168,3,'Signed in','2026-12-18 14:04:23'),(169,2,'Signed in','2026-12-18 14:11:11'),(170,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 14:11:20'),(171,1,'Signed in','2026-12-18 14:11:51'),(172,2,'Signed in','2026-12-18 14:29:13'),(173,2,'Prediction run finished | {\'id\': \'7\'}','2026-12-18 14:29:27'),(174,1,'Signed in','2026-12-18 14:29:41'),(175,3,'Signed in','2026-12-18 14:30:01'),(176,6,'Signed in','2026-12-18 14:30:21');
/*!40000 ALTER TABLE `audit_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `departments`
--

DROP TABLE IF EXISTS `departments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `departments` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(60) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `departments`
--

LOCK TABLES `departments` WRITE;
/*!40000 ALTER TABLE `departments` DISABLE KEYS */;
INSERT INTO `departments` VALUES (1,'Information Technology');
/*!40000 ALTER TABLE `departments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `modules`
--

DROP TABLE IF EXISTS `modules`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `modules` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `code` varchar(20) NOT NULL,
  `title` varchar(80) NOT NULL,
  `credits` int(11) NOT NULL CHECK (`credits` > 0),
  `level` int(11) NOT NULL,
  `year` varchar(9) NOT NULL,
  `semester` int(11) NOT NULL CHECK (`semester` in (1,2)),
  `core` tinyint(4) NOT NULL DEFAULT 1,
  `department` varchar(60) NOT NULL,
  `lecturer_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`,`year`),
  KEY `lecturer_id` (`lecturer_id`),
  CONSTRAINT `modules_ibfk_1` FOREIGN KEY (`lecturer_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `modules`
--

LOCK TABLES `modules` WRITE;
/*!40000 ALTER TABLE `modules` DISABLE KEYS */;
INSERT INTO `modules` VALUES (1,'ITLML801','Machine Learning',12,7,'2026/2027',1,1,'Information Technology',3),(2,'ITLDB701','Database Management',12,7,'2026/2027',2,1,'Information Technology',3),(3,'ITLM_801','Machine Learning',10,8,'2026/2027',1,1,'Information Technology',6),(4,'CCMRM601','Research Methodology',10,8,'2026/2027',1,1,'Information Technology',8);
/*!40000 ALTER TABLE `modules` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `predictions`
--

DROP TABLE IF EXISTS `predictions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `predictions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `student_id` int(11) NOT NULL,
  `outcome` varchar(10) DEFAULT NULL,
  `scores` varchar(200) DEFAULT NULL,
  `snapshot` text DEFAULT NULL,
  `hash` char(64) DEFAULT NULL,
  `version` varchar(30) DEFAULT NULL,
  `status` enum('PENDING','CONFIRMED','RETURNED','PUBLISHED','STALE') DEFAULT 'PENDING',
  `decision` varchar(10) DEFAULT NULL,
  `note` varchar(250) DEFAULT NULL,
  `created` timestamp NOT NULL DEFAULT current_timestamp(),
  `confirmed_by` int(11) DEFAULT NULL,
  `confirmed_at` datetime DEFAULT NULL,
  `approved_by` int(11) DEFAULT NULL,
  `approved_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `student_id` (`student_id`),
  CONSTRAINT `predictions_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `predictions`
--

LOCK TABLES `predictions` WRITE;
/*!40000 ALTER TABLE `predictions` DISABLE KEYS */;
INSERT INTO `predictions` VALUES (1,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','STALE',NULL,NULL,'2026-12-18 10:38:16',NULL,NULL,NULL,NULL),(2,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','STALE',NULL,NULL,'2026-12-18 10:38:33',NULL,NULL,NULL,NULL),(3,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','STALE',NULL,NULL,'2026-12-18 10:38:48',NULL,NULL,NULL,NULL),(4,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','PUBLISHED','REPEAT','repeat','2026-12-18 10:39:37',2,'2026-12-18 12:43:21',1,'2026-12-18 12:44:50'),(5,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','STALE',NULL,NULL,'2026-12-18 13:02:32',NULL,NULL,NULL,NULL),(6,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','STALE',NULL,NULL,'2026-12-18 13:52:11',NULL,NULL,NULL,NULL),(7,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','STALE',NULL,NULL,'2026-12-18 13:53:02',NULL,NULL,NULL,NULL),(8,7,'PROMOTED','PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00','[{\"attendance\": 98.0, \"core_modules_failed\": 0, \"credit_rate\": 1.0, \"earned_credits\": 20, \"failed_modules\": 0, \"pass_rate\": 1.0, \"passed_modules\": 2, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 20, \"registered_modules\": 2, \"semester_1_avg\": 87.0, \"semester_2_avg\": NaN, \"semester_change\": NaN}, [[3, 90.0], [4, 84.0]]]','26de0aa7bb8629837f1f0b585b534665c53b028228723cb32e6ee99d1d0d8cc8','v1','STALE',NULL,NULL,'2026-12-18 14:00:16',NULL,NULL,NULL,NULL),(9,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','STALE',NULL,NULL,'2026-12-18 14:00:17',NULL,NULL,NULL,NULL),(10,7,'PROMOTED','PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00','[{\"attendance\": 98.0, \"core_modules_failed\": 0, \"credit_rate\": 1.0, \"earned_credits\": 20, \"failed_modules\": 0, \"pass_rate\": 1.0, \"passed_modules\": 2, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 20, \"registered_modules\": 2, \"semester_1_avg\": 87.0, \"semester_2_avg\": NaN, \"semester_change\": NaN}, [[3, 90.0], [4, 84.0]]]','26de0aa7bb8629837f1f0b585b534665c53b028228723cb32e6ee99d1d0d8cc8','v1','STALE',NULL,NULL,'2026-12-18 14:00:53',NULL,NULL,NULL,NULL),(11,7,'PROMOTED','PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00','[{\"attendance\": 98.0, \"core_modules_failed\": 0, \"credit_rate\": 1.0, \"earned_credits\": 20, \"failed_modules\": 0, \"pass_rate\": 1.0, \"passed_modules\": 2, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 20, \"registered_modules\": 2, \"semester_1_avg\": 87.0, \"semester_2_avg\": NaN, \"semester_change\": NaN}, [[3, 90.0], [4, 84.0]]]','26de0aa7bb8629837f1f0b585b534665c53b028228723cb32e6ee99d1d0d8cc8','v1','STALE',NULL,NULL,'2026-12-18 14:01:39',NULL,NULL,NULL,NULL),(12,7,'PROMOTED','PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00','[{\"attendance\": 98.0, \"core_modules_failed\": 0, \"credit_rate\": 1.0, \"earned_credits\": 20, \"failed_modules\": 0, \"pass_rate\": 1.0, \"passed_modules\": 2, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 20, \"registered_modules\": 2, \"semester_1_avg\": 87.0, \"semester_2_avg\": NaN, \"semester_change\": NaN}, [[3, 90.0], [4, 84.0]]]','26de0aa7bb8629837f1f0b585b534665c53b028228723cb32e6ee99d1d0d8cc8','v1','STALE',NULL,NULL,'2026-12-18 14:03:50',NULL,NULL,NULL,NULL),(13,5,'REPEAT','PROMOTED 0.25, REPEAT 0.69, REVIEW 0.05','[{\"attendance\": 85.0, \"core_modules_failed\": 1, \"credit_rate\": 0.5, \"earned_credits\": 12, \"failed_modules\": 1, \"pass_rate\": 0.5, \"passed_modules\": 1, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 24, \"registered_modules\": 2, \"semester_1_avg\": 30.0, \"semester_2_avg\": 91.0, \"semester_change\": 61.0}, [[1, 30.0], [2, 91.0]]]','8046ef49532daedd296ea1a5628f60ff8dcc9878d3bb9c574bec4052a99cb7a1','v1','PENDING',NULL,NULL,'2026-12-18 14:03:52',NULL,NULL,NULL,NULL),(14,7,'PROMOTED','PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00','[{\"attendance\": 98.0, \"core_modules_failed\": 0, \"credit_rate\": 1.0, \"earned_credits\": 20, \"failed_modules\": 0, \"pass_rate\": 1.0, \"passed_modules\": 2, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 20, \"registered_modules\": 2, \"semester_1_avg\": 87.0, \"semester_2_avg\": NaN, \"semester_change\": NaN}, [[3, 90.0], [4, 84.0]]]','26de0aa7bb8629837f1f0b585b534665c53b028228723cb32e6ee99d1d0d8cc8','v1','STALE',NULL,NULL,'2026-12-18 14:11:20',NULL,NULL,NULL,NULL),(15,7,'PROMOTED','PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00','[{\"attendance\": 98.0, \"core_modules_failed\": 0, \"credit_rate\": 1.0, \"earned_credits\": 20, \"failed_modules\": 0, \"pass_rate\": 1.0, \"passed_modules\": 2, \"previous_repeats\": 0, \"reassessment_modules\": 0, \"registered_credits\": 20, \"registered_modules\": 2, \"semester_1_avg\": 87.0, \"semester_2_avg\": NaN, \"semester_change\": NaN}, [[3, 90.0], [4, 84.0]]]','26de0aa7bb8629837f1f0b585b534665c53b028228723cb32e6ee99d1d0d8cc8','v1','PENDING',NULL,NULL,'2026-12-18 14:29:27',NULL,NULL,NULL,NULL);
/*!40000 ALTER TABLE `predictions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `results`
--

DROP TABLE IF EXISTS `results`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `results` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `student_id` int(11) NOT NULL,
  `module_id` int(11) NOT NULL,
  `cat` decimal(4,1) DEFAULT NULL CHECK (`cat` between 0 and 40),
  `sa` decimal(4,1) DEFAULT NULL CHECK (`sa` between 0 and 60),
  `status` enum('REGISTERED','DRAFT','SUBMITTED','FORWARDED') NOT NULL DEFAULT 'REGISTERED',
  `note` varchar(200) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `student_id` (`student_id`,`module_id`),
  KEY `module_id` (`module_id`),
  CONSTRAINT `results_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`user_id`),
  CONSTRAINT `results_ibfk_2` FOREIGN KEY (`module_id`) REFERENCES `modules` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `results`
--

LOCK TABLES `results` WRITE;
/*!40000 ALTER TABLE `results` DISABLE KEYS */;
INSERT INTO `results` VALUES (1,7,3,38.0,52.0,'FORWARDED','error'),(2,7,4,34.0,50.0,'FORWARDED',NULL),(3,5,1,10.0,20.0,'FORWARDED',NULL),(4,5,2,36.0,55.0,'FORWARDED',NULL);
/*!40000 ALTER TABLE `results` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `students`
--

DROP TABLE IF EXISTS `students`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `students` (
  `user_id` int(11) NOT NULL,
  `reg_no` varchar(20) NOT NULL,
  `level` int(11) NOT NULL,
  `attendance` decimal(5,2) DEFAULT NULL CHECK (`attendance` between 0 and 100),
  `repeats` int(11) NOT NULL DEFAULT 0,
  `reassessments` int(11) NOT NULL DEFAULT 0,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `reg_no` (`reg_no`),
  CONSTRAINT `students_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `students`
--

LOCK TABLES `students` WRITE;
/*!40000 ALTER TABLE `students` DISABLE KEYS */;
INSERT INTO `students` VALUES (5,'26RP99999',7,85.00,0,0),(7,'26rp0001',8,98.00,0,0);
/*!40000 ALTER TABLE `students` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `users` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `username` varchar(40) NOT NULL,
  `password` varchar(255) NOT NULL,
  `role` enum('admin','registrar','lecturer','hod','student') NOT NULL,
  `department` varchar(60) NOT NULL,
  `active` tinyint(4) NOT NULL DEFAULT 1,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'admin','pbkdf2:sha256:1000000$q1PJWoHwFb7eRcDw$c957d97782bebcce2f2e23d0c7b59738b0ea8fbba6346ac157ed252284b1c3f3','admin','Information Technology',1),(2,'registrar','pbkdf2:sha256:1000000$FwcGVj8y8T25Gwr2$f8c171210cbd135539cd8f923cb290c3c0026eecc0e9878cc6a4fc98d96ebcb6','registrar','Information Technology',1),(3,'lecturer','pbkdf2:sha256:1000000$Tj1Uto9hstj0rNT6$6dca7b795165a72866a1a49c24050a5c3f5f3c5b5c90cb3c92cb5e8da1968960','lecturer','Information Technology',1),(4,'hod','pbkdf2:sha256:1000000$U9sRW9hXzLupXoUJ$0c24db5ecc092a487263d81e4541ac1ffa547684e49b631080365b254310310f','hod','Information Technology',1),(5,'student','pbkdf2:sha256:1000000$Ts5RChWjjOBhkkm3$23a009d09e6c3014bb5777d5c235e774bc2f6e1127f2fb3f5233e26c44427c79','student','Information Technology',1),(6,'Ntambara','pbkdf2:sha256:1000000$mwsatlkJAW80iI8b$44f3ed1ce2668574cde044689312c9b9b2c7be027e891328b436cbd356f5aa97','lecturer','Information Technology',1),(7,'Ruhuta','pbkdf2:sha256:1000000$2rkHmXRVnUC0T0pD$7592836ea90f88320a9b6c29a2aa44cf2b1aafa990a289658072801b49c3099b','student','Information Technology',1),(8,'Dr','pbkdf2:sha256:1000000$SNivObPzWIBfdXNW$70dc60c599096fd843323d5a2c637bf9e0c89eb0c5a73ce72c62b005d3d3621e','lecturer','Information Technology',1);
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-18 17:21:44
