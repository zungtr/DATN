-- CÂU LỆNH SQL TẠO CÁC BẢNG CỦA HUSTAttend (PostgreSQL)
-- File này chỉ để THAM KHẢO / đưa vào báo cáo. Được sinh tự động từ backend/app/models.py.
-- Cách tạo bảng thật: chạy  python -m app.seed  trong thư mục backend.

CREATE TABLE classrooms (
	room_code VARCHAR(20) NOT NULL, 
	building VARCHAR(50) NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	radius_m INTEGER NOT NULL, 
	PRIMARY KEY (room_code)
);

CREATE TABLE courses (
	course_code VARCHAR(20) NOT NULL, 
	course_name VARCHAR(150) NOT NULL, 
	credits SMALLINT NOT NULL, 
	PRIMARY KEY (course_code)
);

CREATE TABLE terms (
	code VARCHAR(5) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	start_date DATE NOT NULL, 
	total_weeks SMALLINT NOT NULL, 
	PRIMARY KEY (code)
);

CREATE TABLE users (
	id UUID NOT NULL, 
	username VARCHAR(20) NOT NULL, 
	password_hash VARCHAR(100) NOT NULL, 
	role VARCHAR(10) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_users_role CHECK (role IN ('STUDENT', 'INSTRUCTOR', 'ADMIN')), 
	UNIQUE (username)
);

CREATE TABLE instructors (
	id UUID NOT NULL, 
	user_id UUID NOT NULL, 
	instructor_code VARCHAR(20) NOT NULL, 
	full_name VARCHAR(100) NOT NULL, 
	gender VARCHAR(10) NOT NULL, 
	date_of_birth DATE NOT NULL, 
	citizen_id VARCHAR(12) NOT NULL, 
	phone VARCHAR(15) NOT NULL, 
	email VARCHAR(100) NOT NULL, 
	department VARCHAR(150) NOT NULL, 
	academic_title VARCHAR(20), 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (instructor_code), 
	UNIQUE (citizen_id), 
	UNIQUE (email)
);

CREATE TABLE students (
	id UUID NOT NULL, 
	user_id UUID NOT NULL, 
	student_code VARCHAR(20) NOT NULL, 
	full_name VARCHAR(100) NOT NULL, 
	gender VARCHAR(10) NOT NULL, 
	date_of_birth DATE NOT NULL, 
	citizen_id VARCHAR(12) NOT NULL, 
	phone VARCHAR(15) NOT NULL, 
	school_email VARCHAR(100) NOT NULL, 
	personal_email VARCHAR(100), 
	training_unit VARCHAR(150) NOT NULL, 
	education_program VARCHAR(100) NOT NULL, 
	major VARCHAR(150) NOT NULL, 
	training_class VARCHAR(50) NOT NULL, 
	cohort VARCHAR(10) NOT NULL, 
	photo_file VARCHAR(100), 
	main_vector_image FLOAT[], 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (student_code), 
	UNIQUE (citizen_id), 
	UNIQUE (school_email)
);

CREATE TABLE class_schedules (
	class_code VARCHAR(10) NOT NULL, 
	term_code VARCHAR(5) NOT NULL, 
	course_code VARCHAR(20) NOT NULL, 
	instructor_id UUID NOT NULL, 
	room_code VARCHAR(20) NOT NULL, 
	class_type VARCHAR(10) NOT NULL, 
	weekday SMALLINT NOT NULL, 
	start_time TIME WITHOUT TIME ZONE NOT NULL, 
	end_time TIME WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (class_code), 
	CONSTRAINT ck_class_schedules_weekday CHECK (weekday BETWEEN 1 AND 7), 
	CONSTRAINT ck_class_schedules_time CHECK (end_time > start_time), 
	FOREIGN KEY(term_code) REFERENCES terms (code), 
	FOREIGN KEY(course_code) REFERENCES courses (course_code), 
	FOREIGN KEY(instructor_id) REFERENCES instructors (id), 
	FOREIGN KEY(room_code) REFERENCES classrooms (room_code)
);

CREATE TABLE attendances (
	id SERIAL NOT NULL, 
	class_code VARCHAR(10) NOT NULL, 
	student_id UUID NOT NULL, 
	lesson_date DATE NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	check_in_time TIMESTAMP WITH TIME ZONE, 
	check_in_latitude FLOAT, 
	check_in_longitude FLOAT, 
	check_out_time TIMESTAMP WITH TIME ZONE, 
	check_out_latitude FLOAT, 
	check_out_longitude FLOAT, 
	leave_reason TEXT, 
	leave_evidence TEXT, 
	recorded_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_by_user_id UUID, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_attendances_lesson_student UNIQUE (class_code, student_id, lesson_date), 
	CONSTRAINT ck_attendances_status CHECK (status IN ('PRESENT', 'LATE', 'ABSENT', 'EXCUSED')), 
	FOREIGN KEY(class_code) REFERENCES class_schedules (class_code), 
	FOREIGN KEY(student_id) REFERENCES students (id), 
	FOREIGN KEY(updated_by_user_id) REFERENCES users (id)
);
CREATE INDEX idx_attendances_class_date ON attendances (class_code, lesson_date);

CREATE TABLE checkout_qr_codes (
	id SERIAL NOT NULL, 
	class_code VARCHAR(10) NOT NULL, 
	lesson_date DATE NOT NULL, 
	code VARCHAR(50) NOT NULL, 
	opened_by_user_id UUID NOT NULL, 
	opened_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_checkout_qr_codes_lesson UNIQUE (class_code, lesson_date), 
	FOREIGN KEY(class_code) REFERENCES class_schedules (class_code), 
	FOREIGN KEY(opened_by_user_id) REFERENCES users (id)
);

CREATE TABLE enrollments (
	id SERIAL NOT NULL, 
	class_code VARCHAR(10) NOT NULL, 
	student_id UUID NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_enrollments_class_student UNIQUE (class_code, student_id), 
	FOREIGN KEY(class_code) REFERENCES class_schedules (class_code), 
	FOREIGN KEY(student_id) REFERENCES students (id)
);
CREATE INDEX idx_enrollments_student ON enrollments (student_id);

CREATE TABLE attendance_histories (
	id SERIAL NOT NULL, 
	attendance_id INTEGER NOT NULL, 
	changed_by_user_id UUID NOT NULL, 
	changed_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	old_status VARCHAR(10), 
	new_status VARCHAR(10) NOT NULL, 
	description TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(attendance_id) REFERENCES attendances (id), 
	FOREIGN KEY(changed_by_user_id) REFERENCES users (id)
);
