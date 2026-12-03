-- HeyDoctor Normalized Database Schema (3NF) & Seed Data
-- Normalized from legacy denormalized schema:
--   1NF: hospital.TREAT_SBJECT_CONT_INFO -> departments + hospital_departments (M:N)
--        hospital.HOS_TIME -> open_time, close_time
--   2NF: hospital_departments composite PK (hospital_id, department_id)
--   3NF: regions master table, doctors.department_id -> departments,
--        enterprises.hospital_id -> hospitals, users.rr_blind_index UNIQUE

CREATE DATABASE IF NOT EXISTS HeyDoctor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE HeyDoctor;

CREATE TABLE regions (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  CONSTRAINT uq_regions_name UNIQUE (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE departments (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  CONSTRAINT uq_departments_name UNIQUE (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE hospitals (
  id INT PRIMARY KEY AUTO_INCREMENT,
  region_id INT NOT NULL,
  name VARCHAR(200) NOT NULL,
  road_address VARCHAR(300) NULL,
  latitude DECIMAL(10, 7) NULL,
  longitude DECIMAL(10, 7) NULL,
  phone_number VARCHAR(30) NULL,
  open_time VARCHAR(5) NULL,
  close_time VARCHAR(5) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_hospitals_region FOREIGN KEY (region_id) REFERENCES regions (id) ON DELETE RESTRICT,
  INDEX idx_hospitals_region_name (region_id, name),
  INDEX idx_hospitals_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE hospital_departments (
  hospital_id INT NOT NULL,
  department_id INT NOT NULL,
  PRIMARY KEY (hospital_id, department_id),
  CONSTRAINT fk_hd_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals (id) ON DELETE CASCADE,
  CONSTRAINT fk_hd_department FOREIGN KEY (department_id) REFERENCES departments (id) ON DELETE CASCADE,
  INDEX idx_hd_department_id (department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE users (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  phone_number VARCHAR(20) NOT NULL,
  rr_number_encrypted VARCHAR(255) NOT NULL,
  rr_blind_index VARCHAR(64) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_users_phone UNIQUE (phone_number),
  CONSTRAINT uq_users_rr_blind_index UNIQUE (rr_blind_index),
  INDEX idx_users_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE enterprises (
  id INT PRIMARY KEY AUTO_INCREMENT,
  hospital_id INT NULL,
  name VARCHAR(200) NOT NULL,
  login_id VARCHAR(100) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_enterprises_login_id UNIQUE (login_id),
  CONSTRAINT fk_enterprises_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL,
  INDEX idx_enterprises_name (name),
  INDEX idx_enterprises_hospital_id (hospital_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE doctors (
  id INT PRIMARY KEY AUTO_INCREMENT,
  enterprise_id INT NOT NULL,
  department_id INT NOT NULL,
  name VARCHAR(100) NOT NULL,
  specialty TEXT NULL,
  off_schedule VARCHAR(100) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_doctors_enterprise FOREIGN KEY (enterprise_id) REFERENCES enterprises (id) ON DELETE CASCADE,
  CONSTRAINT fk_doctors_department FOREIGN KEY (department_id) REFERENCES departments (id) ON DELETE RESTRICT,
  INDEX idx_doctors_enterprise_dept (enterprise_id, department_id),
  INDEX idx_doctors_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE reservations (
  id INT PRIMARY KEY AUTO_INCREMENT,
  user_id INT NOT NULL,
  doctor_id INT NOT NULL,
  reservation_time VARCHAR(32) NOT NULL,
  is_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_reservations_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_reservations_doctor FOREIGN KEY (doctor_id) REFERENCES doctors (id) ON DELETE CASCADE,
  INDEX idx_reservations_doctor_time (doctor_id, reservation_time),
  INDEX idx_reservations_user_confirmed (user_id, is_confirmed)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed: regions
INSERT INTO regions (id, name) VALUES (1, '시흥시');

-- Seed: departments
INSERT INTO departments (id, name) VALUES (1, '가정의학과');
INSERT INTO departments (id, name) VALUES (2, '한방내과');
INSERT INTO departments (id, name) VALUES (3, '한방부인과');
INSERT INTO departments (id, name) VALUES (4, '한방소아과');
INSERT INTO departments (id, name) VALUES (5, '한방안·이비인후·피부과');
INSERT INTO departments (id, name) VALUES (6, '한방신경정신과');
INSERT INTO departments (id, name) VALUES (7, '한방재활의학과');
INSERT INTO departments (id, name) VALUES (8, '사상체질과');
INSERT INTO departments (id, name) VALUES (9, '침구과');
INSERT INTO departments (id, name) VALUES (10, '마취통증의학과');
INSERT INTO departments (id, name) VALUES (11, '정형외과');
INSERT INTO departments (id, name) VALUES (12, '재활의학과');
INSERT INTO departments (id, name) VALUES (13, '내과');
INSERT INTO departments (id, name) VALUES (14, '외과');
INSERT INTO departments (id, name) VALUES (15, '신경외과');
INSERT INTO departments (id, name) VALUES (16, '피부과');
INSERT INTO departments (id, name) VALUES (17, '치과');
INSERT INTO departments (id, name) VALUES (18, '구강악안면외과');
INSERT INTO departments (id, name) VALUES (19, '치과보철과');
INSERT INTO departments (id, name) VALUES (20, '치과교정과');
INSERT INTO departments (id, name) VALUES (21, '소아치과');
INSERT INTO departments (id, name) VALUES (22, '치주과');
INSERT INTO departments (id, name) VALUES (23, '치과보존과');
INSERT INTO departments (id, name) VALUES (24, '영상의학과');
INSERT INTO departments (id, name) VALUES (25, '비뇨의학과');
INSERT INTO departments (id, name) VALUES (26, '성형외과');
INSERT INTO departments (id, name) VALUES (27, '신경과');
INSERT INTO departments (id, name) VALUES (28, '심장혈관흉부외과');
INSERT INTO departments (id, name) VALUES (29, '소아청소년과');
INSERT INTO departments (id, name) VALUES (30, '응급의학과');
INSERT INTO departments (id, name) VALUES (31, '이비인후과');
INSERT INTO departments (id, name) VALUES (32, '정신건강의학과');
INSERT INTO departments (id, name) VALUES (33, '산부인과');
INSERT INTO departments (id, name) VALUES (34, '진단검사의학과');
INSERT INTO departments (id, name) VALUES (35, '직업환경의학과');
INSERT INTO departments (id, name) VALUES (36, '예방의학과');
INSERT INTO departments (id, name) VALUES (37, '통합치의학과');
INSERT INTO departments (id, name) VALUES (38, '안과');
INSERT INTO departments (id, name) VALUES (39, '구강내과');
INSERT INTO departments (id, name) VALUES (40, '영상치의학과');
INSERT INTO departments (id, name) VALUES (41, '구강병리과');
INSERT INTO departments (id, name) VALUES (42, '예방치과');
INSERT INTO departments (id, name) VALUES (43, '한방응급과');

-- Seed: hospitals
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (1, 1, '경희도담한방병원', '경기도 시흥시 서울대학로264번길 26-16, 해든메디컬센터 7층 (배곧동)', 37.3669339731, 126.7256690253, '031-313-0312', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (2, 1, '경희한방병원', '경기도 시흥시 은행로173번길 17 (대야동)', 37.4447079, 126.7967953, '319-1075', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (3, 1, '누리한방병원', '경기도 시흥시 수인로3325번길 5, 강남병원 (신천동)', 37.4384494234, 126.7890375230, '031-311-8077', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (4, 1, '다나은의료생활협동조합 다나은한방병원', '경기도 시흥시 신천3길 5-1 (신천동,지1~3층)', 37.4397949, 126.7853508, NULL, '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (5, 1, '다온한방병원', '경기도 시흥시 삼미시장1길 5, 지하1지상2,4,5층 (신천동)', 37.4397624314, 126.7855547167, '031-365-5432', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (6, 1, '대원병원', '경기도 시흥시 중심상가4길 10 지하1층~지상4층 (정왕동)', 37.3444172, 126.7381937, '031-432-0345', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (7, 1, '대원한방병원', '경기도 시흥시 협력로 281, 메가폴리스 2층 C-201~C-204호 (정왕동)', 37.3520978048, 126.7147788697, '031-490-2400', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (8, 1, '로이요양병원', '경기도 시흥시 평안상가5길 20, 로이요양병원 1층~2층 (정왕동)', 37.3354453, 126.7473879, '031-496-9010', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (9, 1, '로이요양병원', '경기도 시흥시 평안상가5길 20, 1층 일부, 2층 일부 (정왕동)', 37.3354453, 126.7473879, '031-496-9010', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (10, 1, '모아치과병원', '경기도 시흥시 수인로 3372, 10층 (신천동, 신천프라자)', 37.4411251667, 126.7843434953, '031-314-2275', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (11, 1, '배곧한방병원', '경기도 시흥시 서울대학로264번길 26-32, 배곧중앙프라자 6층 601,616,618,625호 (정왕동)', 37.3666139281, 126.7277276688, '031-431-2119', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (12, 1, '베드로요양병원', '경기도 시흥시 평안상가5길 19, 스마일요양병원 본관동 (정왕동)', 37.3358363471, 126.7479559003, '031-484-2500', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (13, 1, '베스트한방병원', '경기도 시흥시 거북섬1길 6, 가람타워 (정왕동)', 37.3256923042, 126.6769939531, '031-504-7575', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (14, 1, '삼성본어스병원', '경기도 시흥시 은계중앙로306번길 82(대야동)', 37.4511118046, 126.7947741442, '1522-5211', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (15, 1, '세안한방병원', '경기도 시흥시 은행로 154, 반도프라자 2~3층 (은행동)', 37.4447408301, 126.7995933280, '031-315-5995', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (16, 1, '수앤수병원', '경기도 시흥시 중심상가4길 10 (정왕동)', 37.3444172, 126.7381937, '031-319-0119', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (17, 1, '스마일요양병원', '경기도 시흥시 평안상가5길 19 (정왕동)', 37.3357796, 126.7478042, '031-497-9988', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (18, 1, '시화한방병원', '경기도 시흥시 마유로 320 (정왕동)', 37.3447555310, 126.7346239130, '031-497-7571', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (19, 1, '시흥21세기 병원', '경기도 시흥시 비둘기공원1길 7 (대야동)', 37.4421267, 126.7892765, '8084-9500', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (20, 1, '시흥대야한방병원', '경기도 시흥시 복지로 90, 4층 (대야동, CGV)', 37.4469062882, 126.7916587465, '031-312-4100', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (21, 1, '시흥더봄요양병원', '경기도 시흥시 비둘기공원1길 7, 시흥21세기병원 1, 2, 4-8층 (대야동)', 37.4422280039, 126.7893522131, '031-317-9990', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (22, 1, '시흥미소한방병원', '경기도 시흥시 신천3길 5-1 (신천동)', 37.4397949, 126.7853508, '031-365-5432', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (23, 1, '시흥미소한방병원', '경기도 시흥시 삼미시장1길 5-1 (신천동)', 37.4399149017, 126.7854289209, '031-365-4255', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (24, 1, '시흥배곧병원', '경기도 시흥시 서울대학로264번길 44-4, 에스프라자 3,4,5층 301~311, 401~412, 509~511호 (정왕동)', 37.3671759068, 126.7282075179, '031-435-7575', '00:00', '23:59');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (25, 1, '의료법인 나누리의료재단 효성한방병원', '경기도 시흥시 비둘기공원6길 13-1, 월드프라자 8층 (대야동)', 37.4422499113, 126.7914998721, '031-315-2577', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (26, 1, '시흥서울대효요양병원', '경기도 시흥시 승지로59번길 12, 시티타워 5~8층 (능곡동)', 37.3688925451, 126.8090289918, '031-8099-9114', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (27, 1, '의료법인 남촌의료재단 시화병원', '경기도 시흥시 군자천로 381, 시화병원 (정왕동)', 37.3499087489, 126.7370103825, '1811-7000', '00:00', '23:59');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (28, 1, '시흥성모병원', '경기도 시흥시 수인로3325번길 5 (신천동)', 37.4383778, 126.7888804, NULL, '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (29, 1, '의료법인 녹향의료재단 신천연합병원', '경기도 시흥시 복지로 57, 복지로 61, 2층 (대야동)', 37.4449686532, 126.7894393407, '031-310-6300', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (30, 1, '시흥솔병원', '경기도 시흥시 비둘기공원로 10, 301,501,601,701.801호 (대야동)', 37.4439490409, 126.7907603419, '031-314-7582', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (31, 1, '의료법인 능곡의료재단 능곡요양병원', '경기도 시흥시 승지로60번길 36, 월드프라자 301호,303호,304호,401호501호601호 (능곡동)', 37.3686500595, 126.8107252432, '031-404-2888', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (32, 1, '시흥신천제일병원', '경기도 시흥시 호현로10번길 7-1 1층 일부,3,4,5층6층 일부 (신천동)', 37.4413518, 126.7843293, '031-312-1125', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (33, 1, '의료법인 대아의료재단 시흥한도병원', '경기도 시흥시 장곡로37번길 20 (장곡동)', 37.3775156140, 126.7842706690, '031-463-7114', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (34, 1, '시흥은계한방병원', '경기도 시흥시 복지로 90, CGV 2,4층 203호, 4층전체호 (대야동)', 37.4470010817, 126.7916698675, '031-312-4100', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (35, 1, '의료법인 석경의료재단 센트럴병원', '경기도 시흥시 공단1대로 237 (정왕동, 센트럴 병원)', 37.3368704199, 126.7279758655, '031-8041-3000', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (36, 1, '시흥자인한방병원', '경기도 시흥시 비둘기공원7길 33, 5~6층 (대야동)', 37.4430055784, 126.7927588701, '031-404-1075', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (37, 1, '의료법인 소애의료재단 한울노인요양병원', '경기도 시흥시 정왕대로 74 (정왕동)', 37.3534522826, 126.7247122889, '031-433-8577', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (38, 1, '시흥중앙한방병원', '경기도 시흥시 신천로 103 (신천동)', 37.4393553, 126.7863804, '031-404-1122', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (39, 1, '의료법인 에스앤케이의료재단 시흥에스앤케이요양병원', '경기도 시흥시 호현로40번길 5, 지1층, 1~5층 (대야동)', 37.4437668230, 126.7859462233, '031-507-8080', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (40, 1, '시흥한방병원', '경기도 시흥시 중심상가4길 10 (정왕동)', 37.3444723305, 126.7382282481, '031-364-8275', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (41, 1, '의료법인 영명의료재단 시흥요양병원', '경기도 시흥시 군자로 526 (거모동)', 37.3433773231, 126.7851931663, '031-508-0208', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (42, 1, '시흥한성병원', '경기도 시흥시 비둘기공원1길 7 1층 일부,2~8층 (대야동)', 37.4421267, 126.7892765, '031-310-1000', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (43, 1, '의료법인 영명의료재단 혜민한방병원', '경기도 시흥시 군자로 526, 도일그랜드프라자 302,401,501호 (거모동)', 37.3433773231, 126.7851931663, '031-504-7272', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (44, 1, '신천제일요양병원', '경기도 시흥시 호현로10번길 7-1, 시흥신천제일병원 (신천동)', 37.4414045713, 126.7843408342, '031-311-0220', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (45, 1, '의료법인 자운의료재단 강남요양병원', '경기도 시흥시 수인로3325번길 10, 3층 301호, 302호, 306~309호 (신천동, 우명프라자)', 37.4382099813, 126.7881919920, '031-311-0700', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (46, 1, '아름다운한방병원', '경기도 시흥시 장현능곡로 178 (능곡동, 3층 301호)', 37.3694959, 126.8098821, NULL, '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (47, 1, '의료법인 정심의료재단 한마음요양병원', '경기도 시흥시 월곶해안로 97 (월곶동)', 37.3900058583, 126.7348983813, '031-317-6400', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (48, 1, '에스한방병원', '경기도 시흥시 서울대학로264번길 44-4, 에스프라자 3,4층 401~405호 (배곧동)', 37.3671759068, 126.7282075179, '031-316-0044', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (49, 1, '의료법인 조은의료재단 제일조은요양병원', '경기도 시흥시 역전로 220 (정왕동)', 37.3491664289, 126.7467545492, '031-407-1122', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (50, 1, '연성중앙병원', '경기도 시흥시 장곡로37번길 20 (장곡동)', 37.3774431, 126.7841310, '031-317-8600', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (51, 1, '의료법인 참사랑 의료재단 시흥 참사랑 요양병원', '경기도 시흥시 군자로 507 (거모동)', 37.3447661065, 126.7853041907, '031-492-7119', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (52, 1, '연세더바로병원', '경기도 시흥시 수인로 3330, 4~8층 (대야동)', 37.4394213382, 126.7887796369, '1599-5588', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (53, 1, '의료법인 풍진의료재단 스마트허브병원', '경기도 시흥시 공단1대로 263, 스마트허브 N-CITY 지하01호, 121호, 127호, 153호 (정왕동)', 37.3355169750, 126.7305296305, '031-431-0119', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (54, 1, '예치과병원', '경기도 시흥시 마유로 330, 대하빌딩 3층 (정왕동)', 37.3455261708, 126.7353160708, '031-432-0600', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (55, 1, '우리요양병원', '경기도 시흥시 비둘기공원7길 33 (대야동, 6층(601~606호))', 37.4430970, 126.7927655, NULL, '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (56, 1, '의료법인 현대의료재단 시흥현대요양병원', '경기도 시흥시 평안상가5길 19 (정왕동)', 37.3357796, 126.7478042, '031-496-6600', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (57, 1, '우리한방병원', '경기도 시흥시 비둘기공원7길 33 (대야동, 6층(601~605호))', 37.4430970, 126.7927655, NULL, '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (58, 1, '의료법인석경의료재단 센트럴요양병원', '경기도 시흥시 공단1대로 237, 제B동 3층,4층,5층,6층일부,7층 (정왕동)', 37.3366662115, 126.7284520798, '031-8041-3521', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (59, 1, '원한방병원', '경기도 시흥시 협력로 281, C동 2층 (정왕동, 태남메가폴리스)', 37.3520301, 126.7147587, '031-497-1100', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (60, 1, '장현한방병원', '경기도 시흥시 황고개로 526, 6~7층전체호, 8층 801호 (장곡동)', 37.3776625525, 126.7892051236, '031-507-0055', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (61, 1, '월곶한방병원', '경기도 시흥시 월곶중앙로14번길 68, 4층 401~410호 (월곶동, 나보나시티)', 37.3921319647, 126.7417227491, '031-311-7588', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (62, 1, '제일한방병원', '경기도 시흥시 신천3길 5-1 (신천동,지하1층 일부,지상1층 일부,2~3층)', 37.4397949, 126.7853508, NULL, '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (63, 1, '은혜병원', '경기도 시흥시 평안상가5길 20 (정왕동)', 37.3354453, 126.7473879, '031-496-6200', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (64, 1, '참조은병원', '경기도 시흥시 수인로3325번길 5 (신천동)', 37.4383778, 126.7888804, NULL, '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (65, 1, '참조은한방병원', '경기도 시흥시 은행로 154, 2,3층 (은행동, 반도프라자)', 37.4446586, 126.7995527, '031-315-5995', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (66, 1, '하나한방병원', '경기도 시흥시 은행로 154, 반도프라자 2-3층 (은행동)', 37.4447408301, 126.7995933280, '031-315-5995', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (67, 1, '효성요양병원', '경기도 시흥시 비둘기공원6길 13-1, 8층 (대야동, 월드프라자)', 37.4422499113, 126.7914998721, '031-315-9977', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (68, 1, '흥케이병원', '경기도 시흥시 능곡번영길 22, 5~7층 전체호 (능곡동)', 37.3699045006, 126.8079016338, '031-314-7575', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (69, 1, '강남병원', '경기도 시흥시 수인로3325번길 5 (신천동)', 37.4383778, 126.7888804, '031-311-0700', '09:00', '00:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (70, 1, '경기도립노인전문시흥병원', '경기도 시흥시 하중로 285, 경기도립 노인전문 시흥병원 (광석동)', 37.3862686231, 126.8070960635, '031-500-7100', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (71, 1, '경인국민의료소비자생활협동조합모두애한방병원', '경기도 시흥시 중심상가로 51, 3~5층 (정왕동)', 37.3521153, 126.7239795, '031-507-3377', '09:00', '18:00');
INSERT INTO hospitals (id, region_id, name, road_address, latitude, longitude, phone_number, open_time, close_time) VALUES (72, 1, '경회한방병원', '경기도 시흥시 은행로173번길 17, 4층 (대야동)', 37.4447079, 126.7967953, '031-319-1075', '09:00', '18:00');

-- Seed: hospital_departments (M:N)
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (1, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (2, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (3, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (4, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (5, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (6, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (6, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (6, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (7, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (8, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (9, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (9, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (9, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (9, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (9, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (9, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (10, 17);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (10, 18);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (10, 19);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (10, 20);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (10, 21);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (10, 22);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (10, 23);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (11, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (12, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (12, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (12, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (12, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (12, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (12, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (13, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (14, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (14, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (14, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (14, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (14, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (14, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (15, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 25);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 26);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (16, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (17, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (17, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (17, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (17, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (17, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (17, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (17, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (18, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (19, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (19, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (19, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (19, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (19, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (19, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (20, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 28);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 30);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (21, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (22, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (23, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 31);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 25);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (24, 30);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (25, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (26, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (26, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (26, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (26, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (26, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (26, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (26, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 32);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 28);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 33);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 34);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 35);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 30);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 36);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (27, 37);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 30);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 33);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 26);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 38);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 31);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (28, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 32);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 33);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 34);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 35);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 30);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 17);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (29, 22);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (30, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (30, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (30, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (30, 31);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (30, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (30, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (31, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (31, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (31, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (31, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (32, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (32, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (32, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (32, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (32, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (33, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (33, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (33, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (33, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (34, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 33);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 38);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 31);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 25);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 34);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 35);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 30);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 19);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (35, 23);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (36, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (37, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (37, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (37, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (38, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (38, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (38, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (38, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (38, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (39, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (39, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (39, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (39, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (39, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (40, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (41, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (41, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (41, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (41, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (41, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (41, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (41, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (42, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (42, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (42, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (42, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (42, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (43, 32);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (43, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (43, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (43, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (43, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 33);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (44, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 32);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (45, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (46, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 33);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 38);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 31);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 25);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (47, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (48, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (49, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (49, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (49, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (49, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (49, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (49, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (49, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (50, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (50, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (50, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (50, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (50, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (51, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 34);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (52, 35);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 25);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (53, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 17);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 18);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 19);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 20);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 21);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 22);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 23);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 39);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 40);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 41);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (54, 42);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 43);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (55, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (56, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (56, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (56, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (56, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (57, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (58, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (59, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (60, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (61, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (62, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (63, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (63, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (63, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (64, 34);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (64, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (64, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (64, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (64, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (65, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (65, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (65, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (65, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (65, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 29);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (66, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 32);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 31);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 25);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (67, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (68, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (69, 1);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (69, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (69, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (69, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (69, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (69, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 13);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 27);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 14);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 11);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 15);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 10);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 33);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 38);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 31);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 16);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 25);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 24);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (70, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 12);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 2);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (71, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 4);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 6);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 9);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 7);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 8);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 5);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 3);
INSERT INTO hospital_departments (hospital_id, department_id) VALUES (72, 2);

-- Seed: users (development seed rows; auto-upgraded to AES-256-GCM + blind index on first login)
INSERT INTO users (id, name, phone_number, rr_number_encrypted) VALUES (1, '조준호', '01011112222', '9911112222333');
INSERT INTO users (id, name, phone_number, rr_number_encrypted) VALUES (2, '박영식', '01033334444', '9900224411223');
INSERT INTO users (id, name, phone_number, rr_number_encrypted) VALUES (3, '안윤주', '01055556666', '0011920112322');

-- Seed: enterprises (development seed rows; auto-upgraded to PBKDF2-HMAC-SHA256 on first login)
INSERT INTO enterprises (id, hospital_id, name, login_id, password_hash) VALUES (1, 27, '의료법인 남촌의료재단 시화병원', '123123', '123123');
INSERT INTO enterprises (id, hospital_id, name, login_id, password_hash) VALUES (2, 24, '시흥배곧병원', '123', '123');

-- Seed: doctors
INSERT INTO doctors (id, enterprise_id, department_id, name, specialty, off_schedule) VALUES (1, 1, 13, '이다연', '서울대학교 졸업, 호흡기 내과, 진료분야 : 비결핵항산균증, 폐결핵', '매주 일요일 휴무');
INSERT INTO doctors (id, enterprise_id, department_id, name, specialty, off_schedule) VALUES (2, 1, 13, '이승규', '서울대학교 졸업, 순환기내과, 진료분야 : 협심증, 흉통, 관상동맥, 심근경색, 심장', '매주 토요일 휴무');
INSERT INTO doctors (id, enterprise_id, department_id, name, specialty, off_schedule) VALUES (3, 1, 13, '노성훈', '고려대학교 졸업, 소화기내과, 진료분야 : 염증성 장질환(크론병, 궤양성대장염), 장결핵, 베체트장염', '매주 금요일 휴무');
INSERT INTO doctors (id, enterprise_id, department_id, name, specialty, off_schedule) VALUES (4, 2, 31, '김선혜', '서울대학교 졸업, 이비인후과, 진료분야 : 비중격성형, 비염, 코성형, 코종양', '매주 일요일 휴무');
INSERT INTO doctors (id, enterprise_id, department_id, name, specialty, off_schedule) VALUES (5, 2, 31, '이영탁', '연세대학교 졸업, 이비인후과, 진료분야 : 유전성난청질환', '매주 토요일 휴무');
INSERT INTO doctors (id, enterprise_id, department_id, name, specialty, off_schedule) VALUES (6, 2, 31, '이홍규', '고려대학교 졸업, 이비인후과, 진료분야 : 비과학, 수면의학, 수면호흡장애 (코골이/폐쇄성 수면무호흡증 등)', '매주 금요일 휴무');

-- Seed: reservations
INSERT INTO reservations (id, user_id, doctor_id, reservation_time, is_confirmed) VALUES (1, 3, 5, '20:00', TRUE);
INSERT INTO reservations (id, user_id, doctor_id, reservation_time, is_confirmed) VALUES (2, 2, 5, '20:00', TRUE);
INSERT INTO reservations (id, user_id, doctor_id, reservation_time, is_confirmed) VALUES (3, 1, 5, '20:00', FALSE);
INSERT INTO reservations (id, user_id, doctor_id, reservation_time, is_confirmed) VALUES (4, 1, 5, '20:30', FALSE);
