
CREATE DATABASE IF NOT EXISTS dental_db;
USE dental_db;
CREATE TABLE IF NOT EXISTS appointments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  date_slot DATETIME NOT NULL,
  specialization VARCHAR(50) NOT NULL,
  doctor_name VARCHAR(100) NOT NULL,
  is_available BOOLEAN NOT NULL DEFAULT TRUE,
  patient_to_attend VARCHAR(20) NULL,
  UNIQUE KEY uq_doctor_slot (doctor_name, date_slot),
  KEY ix_patient (patient_to_attend)
);
