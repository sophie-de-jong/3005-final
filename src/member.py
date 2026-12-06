from connect import connection

# Member class.

class Member:
    def __init__(self, member_id, first_name, last_name, email):
        self.member_id = member_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email

    @staticmethod
    def register(first_name, last_name, phone, email, gender, dob):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO Member
                    (FirstName, LastName, PhoneNumber, Email, Gender, DateOfBirth)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING MemberID""", 
                    (first_name, last_name, phone, email, gender, dob)
                )
                member_id = cursor.fetchone()[0]

            connection.commit()
            return Member(member_id, first_name, last_name, email)
        except Exception:
            connection.rollback()
            raise

    @staticmethod
    def login(email):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT MemberID, FirstName, LastName, Email
                FROM Member
                WHERE Email = %s""", 
                (email,)
            )
            result = cursor.fetchone()

        if result is None:
            return None
        member_id, first, last, email = result
        return Member(member_id, first, last, email)

    def update_profile(self, first_name, last_name, phone, email, gender, dob):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE Member
                    SET FirstName = %s,
                        LastName = %s,
                        PhoneNumber = %s,
                        Email = %s,
                        Gender = %s,
                        DateOfBirth = %s
                    WHERE MemberID = %s""",
                    (first_name, last_name, phone, email, gender, dob, self.member_id)
                )

            connection.commit()
            self.first_name = first_name
            self.last_name = last_name
            self.email = email
        except Exception:
            connection.rollback()
            raise

    def add_goal(self, goal_type, target_value):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO FitnessGoal
                    (MemberID, GoalType, TargetValue)
                    VALUES (%s, %s, %s)""", 
                    (self.member_id, goal_type, target_value)
                )

            connection.commit()
        except Exception:
            connection.rollback()
            raise

    def add_health_metric(self, height=None, weight=None, heart_rate=None, blood_pressure=None):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO HealthMetric
                    (MemberID, HeightMetric, WeightMetric, HeartRate, BloodPressure)
                    VALUES (%s, %s, %s, %s, %s)""", 
                    (self.member_id, height, weight, heart_rate, blood_pressure)
                )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

    def get_health_history(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT HeightMetric, WeightMetric, HeartRate, BloodPressure, CreatedAt
                FROM HealthMetric
                WHERE MemberID = %s
                ORDER BY CreatedAt DESC, MetricID DESC""", 
                (self.member_id,)
            )
            return cursor.fetchall()

    def get_available_classes(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT ClassID, ClassName, ClassDate, StartTime, EndTime,
                        Capacity, EnrolledCount, SpotsRemaining
                FROM ClassEnrollmentSummary
                WHERE ClassID NOT IN ( 
                    SELECT ClassID FROM RegistersFor WHERE MemberID = %s
                )
                ORDER BY ClassDate, StartTime""",
                (self.member_id,)
            )
            upcoming_sessions = cursor.fetchall()
            
        return upcoming_sessions

    def add_class(self, class_id):
        try:
            with connection.cursor() as cursor:

                cursor.execute("""
                SELECT Capacity, EnrolledCount FROM ClassEnrollmentSummary
                WHERE ClassID = %s""", 
                (class_id,))
                row = cursor.fetchone()
                if row is None:
                    connection.rollback()
                    return "full"
                capacity, enrolled = row
                if enrolled >= capacity:
                    connection.rollback()
                    return "full"

                cursor.execute("""
                        INSERT INTO RegistersFor (MemberID, ClassID)
                        VALUES (%s, %s)
                        ON CONFLICT DO NOTHING""",
                    (self.member_id, class_id)
                ) 
                added = cursor.rowcount
            
            connection.commit()
            return "added" if added == 1 else "already_registered"
        except Exception:
            connection.rollback()
            raise 

    # Books a personal session after checking trainer availability and conflicts
    def add_personal_session_booking(self, trainer_id, date, start_time, end_time):
        # A session must end after it starts
        if end_time <= start_time:
            print("End time must be after start time.")
            return None
        try:
            with connection.cursor() as cursor:
                #check if trainer has availability for this time
                cursor.execute("""
                    SELECT 1 FROM TrainerAvailability
                    WHERE TrainerID = %s
                    AND AvailabilityDate = %s
                    AND StartTime <= %s
                    AND EndTime >= %s""",
                    (trainer_id, date, start_time, end_time))
                if cursor.fetchone() is None:
                    print("The trainer is has not set their availability for the time.")
                    return None

                #check if trainer is running a group class
                cursor.execute("""
                    SELECT 1 FROM GroupClass
                    WHERE TrainerID = %s
                    AND ClassDate = %s
                    AND StartTime < %s
                    AND EndTime > %s""",
                    (trainer_id, date, end_time, start_time))
                if cursor.fetchone() is not None:
                    print("Trainer is running a group class at the time.")
                    return None

                #check if trainer is running a personal session
                cursor.execute("""
                    SELECT 1 FROM PersonalSession
                    WHERE TrainerID = %s
                    AND SessionDate = %s
                    AND StartTime < %s
                    AND EndTime > %s""",
                    (trainer_id, date, end_time, start_time))
                if cursor.fetchone() is not None:
                    print("Trainer is running a personal session at the time.")
                    return None          

                cursor.execute("""
                    INSERT INTO PersonalSession
                    (MemberID, TrainerID, SessionDate, StartTime, EndTime)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING SessionID""",
                    (self.member_id, trainer_id, date, start_time, end_time)
                )
                session_id = cursor.fetchone()[0]

            connection.commit()
            return session_id
        except Exception:
            connection.rollback()
            raise  

    def get_trainers(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT TrainerID, FirstName, LastName
                FROM Trainer
                ORDER BY TrainerID""")
            return cursor.fetchall()

    # Gets all availability slots for a trainer
    def get_trainer_availability(self, trainer_id):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM TrainerAvailability
                WHERE TrainerID = %s
                ORDER BY AvailabilityDate, StartTime""", (trainer_id,))
            return cursor.fetchall()

    # Deletes one of this member's sessions and returns its old details
    def remove_session(self, session_id):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM PersonalSession
                WHERE memberID = %s AND sessionID = %s""", (self.member_id, session_id))
            result = cursor.fetchone()
            if not result:
                return None
            cursor.execute("""
                DELETE FROM PersonalSession
                WHERE sessionID = %s""", (session_id,))
            connection.commit()
            return result
        
    def get_rooms(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT RoomID, RoomName
                FROM Room
                ORDER BY RoomID""")
            return cursor.fetchall()

    def get_dashboard(self):
        with connection.cursor() as cursor:
            # Latest health metrics
            cursor.execute("""
                SELECT HeightMetric, WeightMetric, HeartRate, BloodPressure, CreatedAt
                FROM HealthMetric
                WHERE MemberID = %s
                ORDER BY CreatedAt DESC, MetricID DESC
                LIMIT 1""", 
                (self.member_id,)
            )
            latest_metrics = cursor.fetchone()

            # Fitness goals
            cursor.execute("""
                SELECT GoalType, TargetValue
                FROM FitnessGoal
                WHERE MemberID = %s
                ORDER BY GoalID DESC""", 
                (self.member_id,)
            )
            goals = cursor.fetchall()

            # Number of past group classes
            cursor.execute("""
                SELECT COUNT(*)
                FROM RegistersFor RF
                JOIN GroupClass GC ON RF.ClassID = GC.ClassID
                WHERE RF.MemberID = %s AND GC.ClassDate < CURRENT_DATE""", 
                (self.member_id,)
            )
            past_classes = cursor.fetchone()[0]

            # Upcoming registered group classes
            cursor.execute("""
                SELECT GC.ClassName, GC.ClassDate,
                       GC.StartTime, GC.EndTime
                FROM RegistersFor RF
                JOIN GroupClass GC ON RF.ClassID = GC.ClassID
                WHERE RF.MemberID = %s AND GC.ClassDate >= CURRENT_DATE
                ORDER BY GC.ClassDate, GC.StartTime""", 
                (self.member_id,)
            )
            upcoming_classes = cursor.fetchall()


            # All registered personal sessions
            cursor.execute("""
                SELECT T.FirstName, T.LastName, PS.SessionDate, PS.StartTime, PS.EndTime, PS.Status
                FROM PersonalSession PS
                JOIN Trainer T ON T.TrainerID = PS.TrainerID
                WHERE PS.MemberID = %s
                ORDER BY PS.SessionDate, PS.StartTime""",
                (self.member_id,))
            
            all_sessions = cursor.fetchall()

        return {
            "latest_metrics": latest_metrics,
            "goals": goals,
            "past_classes": past_classes,
            "upcoming_classes": upcoming_classes,
            "all_sessions": all_sessions
        }

    # Gets every personal session for this member with trainer names
    def get_personal_sessions(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM PersonalSession PS
                JOIN Trainer T ON T.TrainerID = PS.TrainerID
                WHERE PS.MemberID = %s
                ORDER BY PS.SessionDate, PS.StartTime""", (self.member_id,))

            return cursor.fetchall()
