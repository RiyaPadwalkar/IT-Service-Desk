-- MySQL dump 10.13  Distrib 8.0.46, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: it_service_desk
-- ------------------------------------------------------
-- Server version	8.0.46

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
-- Table structure for table `feedback`
--

DROP TABLE IF EXISTS `feedback`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `feedback` (
  `id` int NOT NULL AUTO_INCREMENT,
  `ticket_id` int NOT NULL,
  `user_id` int NOT NULL,
  `rating` int NOT NULL,
  `comment` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ticket_id` (`ticket_id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `feedback_ibfk_1` FOREIGN KEY (`ticket_id`) REFERENCES `tickets` (`id`),
  CONSTRAINT `feedback_ibfk_2` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `feedback`
--

LOCK TABLES `feedback` WRITE;
/*!40000 ALTER TABLE `feedback` DISABLE KEYS */;
INSERT INTO `feedback` VALUES (1,1,2,5,'The issue was resolved quickly and professionally.','2026-08-19 19:06:01');
/*!40000 ALTER TABLE `feedback` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `roles`
--

DROP TABLE IF EXISTS `roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `roles` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `roles`
--

LOCK TABLES `roles` WRITE;
/*!40000 ALTER TABLE `roles` DISABLE KEYS */;
INSERT INTO `roles` VALUES (3,'admin'),(2,'agent'),(1,'employee');
/*!40000 ALTER TABLE `roles` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sla_rules`
--

DROP TABLE IF EXISTS `sla_rules`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sla_rules` (
  `id` int NOT NULL AUTO_INCREMENT,
  `priority` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `response_hours` int NOT NULL,
  `resolution_hours` int NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `priority` (`priority`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sla_rules`
--

LOCK TABLES `sla_rules` WRITE;
/*!40000 ALTER TABLE `sla_rules` DISABLE KEYS */;
INSERT INTO `sla_rules` VALUES (1,'low',24,72,1),(2,'medium',8,48,1),(3,'high',4,24,1),(4,'critical',1,8,1);
/*!40000 ALTER TABLE `sla_rules` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ticket_assignments`
--

DROP TABLE IF EXISTS `ticket_assignments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ticket_assignments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `ticket_id` int NOT NULL,
  `agent_id` int NOT NULL,
  `assigned_by` int NOT NULL,
  `assigned_at` datetime NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ticket_id` (`ticket_id`),
  KEY `agent_id` (`agent_id`),
  KEY `assigned_by` (`assigned_by`),
  CONSTRAINT `ticket_assignments_ibfk_1` FOREIGN KEY (`ticket_id`) REFERENCES `tickets` (`id`),
  CONSTRAINT `ticket_assignments_ibfk_2` FOREIGN KEY (`agent_id`) REFERENCES `users` (`id`),
  CONSTRAINT `ticket_assignments_ibfk_3` FOREIGN KEY (`assigned_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ticket_assignments`
--

LOCK TABLES `ticket_assignments` WRITE;
/*!40000 ALTER TABLE `ticket_assignments` DISABLE KEYS */;
INSERT INTO `ticket_assignments` VALUES (1,1,2,1,'2026-08-19 17:30:32',1),(2,3,2,1,'2026-08-20 09:34:55',1),(3,5,2,1,'2026-08-21 15:42:25',1),(4,9,2,1,'2026-08-21 20:29:12',1);
/*!40000 ALTER TABLE `ticket_assignments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ticket_attachments`
--

DROP TABLE IF EXISTS `ticket_attachments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ticket_attachments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `ticket_id` int NOT NULL,
  `uploaded_by` int NOT NULL,
  `original_filename` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `stored_filename` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `file_path` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `content_type` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `file_size` int NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `stored_name` (`stored_filename`),
  KEY `ticket_id` (`ticket_id`),
  KEY `uploaded_by` (`uploaded_by`),
  CONSTRAINT `ticket_attachments_ibfk_1` FOREIGN KEY (`ticket_id`) REFERENCES `tickets` (`id`),
  CONSTRAINT `ticket_attachments_ibfk_2` FOREIGN KEY (`uploaded_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ticket_attachments`
--

LOCK TABLES `ticket_attachments` WRITE;
/*!40000 ALTER TABLE `ticket_attachments` DISABLE KEYS */;
INSERT INTO `ticket_attachments` VALUES (1,4,1,'msa.pdf','6e42f389e17f47f8a53c4533f056652c.pdf','uploads\\6e42f389e17f47f8a53c4533f056652c.pdf','application/pdf',91996,'2026-08-20 20:19:17'),(2,4,1,'1773135385645-Semanticsandlogicforms.pdf','c82e0eb1714e49dcbd3c644e61ede2d8.pdf','uploads\\c82e0eb1714e49dcbd3c644e61ede2d8.pdf','application/pdf',4275735,'2026-08-20 21:09:21');
/*!40000 ALTER TABLE `ticket_attachments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ticket_categories`
--

DROP TABLE IF EXISTS `ticket_categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ticket_categories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ticket_categories`
--

LOCK TABLES `ticket_categories` WRITE;
/*!40000 ALTER TABLE `ticket_categories` DISABLE KEYS */;
INSERT INTO `ticket_categories` VALUES (1,'Hardware','Laptop, desktop, printer and device issues',1),(2,'Software','Application and operating system issues',1),(3,'Network','Internet, VPN and connectivity issues',1),(4,'Access','Account, password and permission issues',1),(5,'Security','Security related IT incidents',1);
/*!40000 ALTER TABLE `ticket_categories` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ticket_comments`
--

DROP TABLE IF EXISTS `ticket_comments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ticket_comments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `ticket_id` int NOT NULL,
  `user_id` int NOT NULL,
  `comment` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ticket_id` (`ticket_id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `ticket_comments_ibfk_1` FOREIGN KEY (`ticket_id`) REFERENCES `tickets` (`id`),
  CONSTRAINT `ticket_comments_ibfk_2` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ticket_comments`
--

LOCK TABLES `ticket_comments` WRITE;
/*!40000 ALTER TABLE `ticket_comments` DISABLE KEYS */;
INSERT INTO `ticket_comments` VALUES (1,1,2,'I am checking the network connection and router configuration.','2026-08-19 18:59:42'),(2,10,3,'Piles of documents are to be printed.','2026-08-21 08:31:25'),(3,10,3,'The office printer is currently not working, preventing employees from printing important documents and reports. This issue is affecting daily operations and needs to be resolved as soon as possible.','2026-08-21 08:37:22'),(4,5,2,'I have started investigating the reported VPN issue.','2026-08-21 15:46:43'),(5,5,2,'I am checking the VPN configuration and connectivity.','2026-08-21 15:47:25');
/*!40000 ALTER TABLE `ticket_comments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ticket_history`
--

DROP TABLE IF EXISTS `ticket_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ticket_history` (
  `id` int NOT NULL AUTO_INCREMENT,
  `ticket_id` int NOT NULL,
  `user_id` int NOT NULL,
  `action` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `old_value` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `new_value` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ticket_id` (`ticket_id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `ticket_history_ibfk_1` FOREIGN KEY (`ticket_id`) REFERENCES `tickets` (`id`),
  CONSTRAINT `ticket_history_ibfk_2` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=42 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ticket_history`
--

LOCK TABLES `ticket_history` WRITE;
/*!40000 ALTER TABLE `ticket_history` DISABLE KEYS */;
INSERT INTO `ticket_history` VALUES (1,1,3,'ticket_created',NULL,'open','2026-08-19 17:29:16'),(2,2,3,'ticket_created',NULL,'open','2026-08-19 17:29:30'),(3,3,3,'ticket_created',NULL,'open','2026-08-19 17:29:40'),(4,4,3,'ticket_created',NULL,'open','2026-08-19 17:29:56'),(5,5,3,'ticket_created',NULL,'open','2026-08-19 17:30:06'),(6,1,1,'ticket_assigned','open','assigned_to:2','2026-08-19 17:30:32'),(7,1,3,'status_changed','assigned','in_progress','2026-08-19 17:37:35'),(8,1,2,'comment_added',NULL,'I am checking the network connection and router configuration.','2026-08-19 18:59:42'),(9,1,2,'status_changed','in_progress','resolved','2026-08-19 19:02:06'),(10,1,2,'status_changed','resolved','closed','2026-08-19 19:03:21'),(11,1,2,'feedback_submitted',NULL,'5','2026-08-19 19:06:01'),(12,2,1,'status_changed','open','assigned','2026-08-20 08:26:59'),(13,2,1,'status_changed','assigned','in_progress','2026-08-20 08:30:14'),(14,2,1,'status_changed','in_progress','resolved','2026-08-20 08:36:57'),(15,2,1,'status_changed','resolved','closed','2026-08-20 08:37:51'),(16,3,1,'ticket_assigned','open','assigned_to:2','2026-08-20 09:34:55'),(17,3,2,'status_changed','assigned','in_progress','2026-08-20 09:39:03'),(18,6,3,'ticket_created',NULL,'open','2026-08-20 09:55:09'),(19,7,3,'ticket_created',NULL,'open','2026-08-20 09:56:54'),(20,8,3,'ticket_created',NULL,'open','2026-08-20 09:57:45'),(21,9,3,'ticket_created',NULL,'open','2026-08-20 09:58:21'),(22,4,1,'ticket_escalated','0','1','2026-08-20 17:14:13'),(23,9,1,'ticket_escalated','0','1','2026-08-20 17:14:13'),(24,4,1,'ticket_escalated','1','2','2026-08-20 17:18:41'),(25,9,1,'ticket_escalated','1','2','2026-08-20 17:18:41'),(26,4,1,'ticket_escalated','2','3','2026-08-20 17:19:26'),(27,9,1,'ticket_escalated','2','3','2026-08-20 17:19:26'),(28,4,1,'ticket_escalated','0','1','2026-08-20 17:37:20'),(29,5,1,'ticket_escalated','0','1','2026-08-20 17:37:20'),(30,9,1,'ticket_escalated','0','1','2026-08-20 17:37:20'),(31,4,1,'attachment_uploaded',NULL,'msa.pdf','2026-08-20 20:19:17'),(32,4,1,'attachment_uploaded',NULL,'1773135385645-Semanticsandlogicforms.pdf','2026-08-20 21:09:21'),(33,10,3,'ticket_created',NULL,'open','2026-08-21 05:07:22'),(34,10,3,'comment_added',NULL,'Piles of documents are to be printed.','2026-08-21 08:31:25'),(35,10,3,'comment_added',NULL,'The office printer is currently not working, preventing employees from printing important documents and reports. This issue is affecting daily operations and needs to be resolved as soon as possible.','2026-08-21 08:37:22'),(36,5,1,'ticket_assigned','open','assigned_to:2','2026-08-21 15:42:25'),(37,5,2,'status_changed','assigned','in_progress','2026-08-21 15:43:12'),(38,5,2,'comment_added',NULL,'I have started investigating the reported VPN issue.','2026-08-21 15:46:43'),(39,5,2,'comment_added',NULL,'I am checking the VPN configuration and connectivity.','2026-08-21 15:47:25'),(40,5,2,'status_changed','in_progress','resolved','2026-08-21 15:49:13'),(41,9,1,'ticket_assigned','open','assigned_to:2','2026-08-21 20:29:12');
/*!40000 ALTER TABLE `ticket_history` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tickets`
--

DROP TABLE IF EXISTS `tickets`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tickets` (
  `id` int NOT NULL AUTO_INCREMENT,
  `ticket_number` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `title` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `category_id` int NOT NULL,
  `priority` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `severity` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_by` int NOT NULL,
  `assigned_to` int DEFAULT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  `due_at` datetime DEFAULT NULL,
  `resolved_at` datetime DEFAULT NULL,
  `closed_at` datetime DEFAULT NULL,
  `escalation_level` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_tickets_ticket_number` (`ticket_number`),
  KEY `category_id` (`category_id`),
  KEY `ix_tickets_assigned_to` (`assigned_to`),
  KEY `ix_tickets_created_by` (`created_by`),
  KEY `ix_tickets_priority` (`priority`),
  KEY `ix_tickets_status` (`status`),
  CONSTRAINT `tickets_ibfk_1` FOREIGN KEY (`category_id`) REFERENCES `ticket_categories` (`id`),
  CONSTRAINT `tickets_ibfk_2` FOREIGN KEY (`created_by`) REFERENCES `users` (`id`),
  CONSTRAINT `tickets_ibfk_3` FOREIGN KEY (`assigned_to`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tickets`
--

LOCK TABLES `tickets` WRITE;
/*!40000 ALTER TABLE `tickets` DISABLE KEYS */;
INSERT INTO `tickets` VALUES (1,'INC-20260819-0001','WiFi connection problem','My laptop cannot connect to the office WiFi.',3,'high','high','closed',3,2,'2026-08-19 17:29:15','2026-08-19 19:03:21','2026-08-20 17:29:15','2026-08-19 19:02:06','2026-08-19 19:03:21',0),(2,'INC-20260819-0002','Laptop keyboard not working','Several keys on my laptop keyboard are not responding.',1,'medium','medium','closed',3,NULL,'2026-08-19 17:29:30','2026-08-20 08:37:51','2026-08-21 17:29:30','2026-08-20 08:36:57','2026-08-20 08:37:51',0),(3,'INC-20260819-0003','Email application not opening','The company email application does not open.',2,'low','low','in_progress',3,2,'2026-08-19 17:29:40','2026-08-20 09:39:03','2026-08-22 17:29:40',NULL,NULL,0),(4,'INC-20260819-0004','Password reset required','I have forgotten my system password and need assistance resetting it.',4,'critical','critical','open',3,NULL,'2026-08-19 17:29:56','2026-08-20 17:37:20','2026-08-20 01:29:56',NULL,NULL,1),(5,'INC-20260819-0005','VPN connection failure','Unable to connect to the company VPN from my home network.',2,'high','high','resolved',3,2,'2026-08-19 17:30:06','2026-08-21 15:49:13','2026-08-20 17:30:06','2026-08-21 15:49:13',NULL,1),(6,'INC-20260820-0006','Low priority printer issue','The printer is occasionally printing slowly.',1,'low','low','open',3,NULL,'2026-08-20 09:55:09','2026-08-20 09:55:09','2026-08-23 09:55:09',NULL,NULL,0),(7,'INC-20260820-0007','Medium priority software issue','A business application occasionally freezes.',2,'medium','medium','open',3,NULL,'2026-08-20 09:56:54','2026-08-20 09:56:54','2026-08-22 09:56:54',NULL,NULL,0),(8,'INC-20260820-0008','High priority network issue','The employee cannot reliably connect to the office network.',3,'high','high','open',3,NULL,'2026-08-20 09:57:45','2026-08-20 09:57:45','2026-08-21 09:57:45',NULL,NULL,0),(9,'INC-20260820-0009','Critical production access issue','Critical system access is unavailable and business operations are affected.',4,'critical','critical','assigned',3,2,'2026-08-20 09:58:21','2026-08-21 20:29:12','2026-08-20 09:08:28',NULL,NULL,1),(10,'INC-20260821-0010','Printer not working','The printer near my workstation is not printing documents.',1,'medium','medium','open',3,NULL,'2026-08-21 05:07:22','2026-08-21 05:07:22','2026-08-23 05:07:22',NULL,NULL,0);
/*!40000 ALTER TABLE `tickets` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role_id` int NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `approval_status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'approved',
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_users_email` (`email`),
  KEY `role_id` (`role_id`),
  CONSTRAINT `users_ibfk_1` FOREIGN KEY (`role_id`) REFERENCES `roles` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'Admin User','admin@example.com','scrypt:32768:8:1$Kr8V1jcG7ZzkYGAB$b35a31e30847934cc7b847cd0760a488b1c9e3407f765521d1b6e115677209ce6c4d0166d51e6a0a0155330f9d3c9ec574e0d1a304f1646ab5b402b304010964',3,1,'approved','2026-08-19 17:25:24'),(2,'Support Agent','agent@example.com','scrypt:32768:8:1$vvkahHlKeI0KtfYO$6bfcfb42fbd1cab0e66a8a6b54100146b9500a4553ab8cb4816a94d8d7d3aecb1f17f715e6b1200f4165321bf2862b72bc7211e7e5c7db34427e75dd786628e1',2,1,'approved','2026-08-19 17:25:24'),(3,'Employee User','employee@example.com','scrypt:32768:8:1$kSFa9pRUj0PVj0Oj$c18ed1959e9355128231d4014f4fec776b58edccbed1543419762fa32e93642e14dd74a21516e4426b0ebde03c88e30c3a7862fd16a2261f6c22138c016b35de',1,1,'approved','2026-08-19 17:25:24'),(4,'Second Support Agent','agent2@example.com','scrypt:32768:8:1$Nbfk7v2fdATE1SqF$6332709cb70ee25c4f6c6e9e656c610b8385bfadf4a5b16f0e63b808c51f351dd5dd1a2faceb104e94db9a051dc3535a93232b06b0d4e8e989438eff1ff1c86a',2,1,'approved','2026-08-21 18:06:13');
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

-- Dump completed on 2026-08-22  9:31:42
