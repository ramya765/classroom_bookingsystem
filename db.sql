
USE classroom_booking;

-- Admin table (NO registration from UI)
CREATE TABLE admin (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50),
    password VARCHAR(50)
);

-- Faculty table
CREATE TABLE faculty (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50),
    password VARCHAR(50)
);

-- Classroom table
CREATE TABLE classroom (
    id INT AUTO_INCREMENT PRIMARY KEY,
    block_name VARCHAR(50),
    room_number VARCHAR(10),
    status VARCHAR(10) DEFAULT 'free'
);

-- Booking table
CREATE TABLE booking (
    id INT AUTO_INCREMENT PRIMARY KEY,
    faculty_id INT,
    room_id INT,
    date DATE,
    time_slot VARCHAR(20)
);

-- Pre-created admin (IMPORTANT)
INSERT INTO admin (username, password) VALUES ('admin', 'admin123');

-- Sample faculty
INSERT INTO
    faculty (username, password)
VALUES ('faculty1', 'faculty123');