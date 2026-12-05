-- This is the DDL file for the Final Project of TEAM 10 (Alex De Meo, Sophie De Jong, Justin Koops)
CREATE TABLE Member(
    MemberID SERIAL UNIQUE PRIMARY KEY,
    FirstName TEXT,
    LastName TEXT,
    PhoneNumber TEXT UNIQUE,
    Email TEXT UNIQUE,
    Gender TEXT,
    DateOfBirth DATE 
);

CREATE TABLE Trainer(
    TrainerID SERIAL UNIQUE PRIMARY KEY,
    FirstName TEXT,
    LastName TEXT
);

CREATE TABLE Administrator(
    AdministratorID SERIAL UNIQUE PRIMARY KEY,
    FirstName TEXT,
    LastName TEXT
);

CREATE TABLE Room(
    RoomID SERIAL UNIQUE PRIMARY KEY,
    RoomName TEXT 
);

CREATE TABLE FitnessGoal(
    GoalID SERIAL UNIQUE PRIMARY KEY,
    MemberID INT,
    GoalType TEXT,
    TargetValue NUMERIC,
    FOREIGN KEY (MemberID) REFERENCES Member (MemberID)
);

CREATE TABLE PersonalSession(
    SessionID SERIAL UNIQUE PRIMARY KEY,
    MemberID INT,
    TrainerID INT,
    SessionDate DATE,
    StartTime TIME,
    EndTime TIME,
    Status TEXT DEFAULT 'Scheduled',
    FOREIGN KEY (MemberID) REFERENCES Member (MemberID),
    FOREIGN KEY (TrainerID) REFERENCES Trainer (TrainerID) 
);

CREATE TABLE TrainerAvailability(
    AvailabilityID SERIAL UNIQUE PRIMARY KEY,
    TrainerID INT,
    AvailabilityDate DATE,
    StartTime TIME,
    EndTime TIME,
    FOREIGN KEY (TrainerID) REFERENCES Trainer (TrainerID)
);

CREATE TABLE RoomBooking(
    BookingID SERIAL UNIQUE PRIMARY KEY,
    RoomID INT,
    BookingDate DATE,
    StartTime TIME,
    EndTime TIME,
    FOREIGN KEY (RoomID) REFERENCES Room (RoomID)
);

CREATE TABLE Manages(
    AdministratorID INT,
    BookingID INT,
    FOREIGN KEY (AdministratorID) REFERENCES Administrator (AdministratorID),
    FOREIGN KEY (BookingID) REFERENCES RoomBooking (BookingID)
);

CREATE TABLE HealthMetric(
    MetricID SERIAL UNIQUE PRIMARY KEY,
    MemberID INT,
    HeightMetric NUMERIC,
    WeightMetric NUMERIC,
    HeartRate NUMERIC,
    BloodPressure NUMERIC,
    CreatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (MemberID) REFERENCES Member (MemberID)
);

CREATE TABLE GroupClass(
    ClassID SERIAL UNIQUE PRIMARY KEY,
    TrainerID INT,
    AdministratorID INT,
    ClassName TEXT,
    ClassDate DATE,
    StartTime TIME,
    EndTime TIME,
    Capacity INT,
    FOREIGN KEY (TrainerID) REFERENCES Trainer (TrainerID),
    FOREIGN KEY (AdministratorID) REFERENCES Administrator (AdministratorID)
);

CREATE TABLE RegistersFor(
    MemberID INT,
    ClassID INT,
    PRIMARY KEY (MemberID, ClassID),
    FOREIGN KEY (MemberID) REFERENCES Member (MemberID),
    FOREIGN KEY (ClassID) REFERENCES GroupClass (ClassID)
);

CREATE TABLE Bill(
    BillID SERIAL PRIMARY KEY,
    MemberID INT NOT NULL,
    BillDate DATE DEFAULT CURRENT_DATE,
    Description TEXT DEFAULT '',
    Total NUMERIC(10,2) DEFAULT 0,
    AmountPaid NUMERIC(10,2) DEFAULT 0,
    Status TEXT DEFAULT 'Unpaid',
    FOREIGN KEY (MemberID) REFERENCES Member (MemberID)
);

-- view
CREATE VIEW ClassEnrollmentSummary AS
SELECT
    gc.ClassID,
    gc.ClassName,
    gc.ClassDate,
    gc.StartTime,
    gc.EndTime,
    gc.Capacity,
    t.FirstName || ' ' || t.LastName AS TrainerName,
    a.FirstName || ' ' || a.LastName AS AdministratorName,
    COUNT(rf.MemberID) AS EnrolledCount,
    gc.Capacity - COUNT(rf.MemberID) AS SpotsRemaining
FROM GroupClass gc
    LEFT JOIN Trainer t ON t.TrainerID = gc.TrainerID
    LEFT JOIN Administrator a ON a.AdministratorID = gc.AdministratorID
    LEFT JOIN RegistersFor rf ON rf.ClassID = gc.ClassID
GROUP BY gc.ClassID, gc.ClassName, gc.ClassDate, gc.StartTime, gc.EndTime,
         gc.Capacity, t.FirstName, t.LastName, a.FirstName, a.LastName;

-- index
CREATE INDEX registersfor_classid_index 
ON RegistersFor (ClassID);

-- trigger function
CREATE FUNCTION set_bill_status()
RETURNS TRIGGER
LANGUAGE plpgsql
AS
$$
BEGIN
    IF NEW.AmountPaid >= NEW.Total AND NEW.Total > 0 THEN
        NEW.Status := 'Paid';
    ELSIF NEW.AmountPaid > 0 THEN
        NEW.Status := 'Partially Paid';
    ELSE
        NEW.Status := 'Unpaid';
    END IF;
    RETURN NEW;
END;
$$;

-- trigger
CREATE TRIGGER bill_status
    BEFORE INSERT OR UPDATE OF Total, AmountPaid 
    ON Bill
    FOR EACH ROW
    EXECUTE PROCEDURE set_bill_status();
