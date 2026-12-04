from connect import connection

# Admin class.
class Admin:
    def __init__(self, admin_id, first_name, last_name):
        self.admin_id = admin_id
        self.first_name = first_name
        self.last_name = last_name


    @staticmethod
    def login(first_name, last_name):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT AdministratorID, FirstName, LastName
                FROM Administrator
                WHERE FirstName = %s AND LastName = %s""", 
                (first_name, last_name)
            )
            result = cursor.fetchone()

        if result is None:
            return None
        admin_id, first_name, last_name = result
        return Admin(admin_id, first_name, last_name)

    def add_group_class_booking(self, name, trainer_id, room_id, capacity, date, start_time, end_time):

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

                #check if room is booked 
                cursor.execute("""
                    SELECT 1 FROM RoomBooking
                    WHERE RoomID = %s
                    AND BookingDate = %s
                    AND StartTime < %s
                    AND EndTime > %s""",
                    (room_id, date, end_time, start_time))
                if cursor.fetchone() is not None:
                    print("The room is booked for a different class at the time.")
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
                    INSERT INTO RoomBooking (RoomID, BookingDate, StartTime, EndTime)
                    VALUES (%s, %s, %s, %s)
                    RETURNING BookingID""",
                    (room_id, date, start_time, end_time))
                booking_id = cursor.fetchone()[0]

                cursor.execute("""
                    INSERT INTO Manages (AdministratorID, BookingID)
                    VALUES (%s, %s)""",
                    (self.admin_id, booking_id))
                
                cursor.execute("""
                    INSERT INTO GroupClass
                    (TrainerID, AdministratorID, ClassName, ClassDate, StartTime, EndTime, Capacity)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING ClassID""",
                    (trainer_id, self.admin_id, name, date, start_time, end_time, capacity)
                )
                class_id = cursor.fetchone()[0]


            connection.commit()
            return class_id
        except Exception:
            connection.rollback()
            raise

    def modify_personal_session_room_booking(self, personal_session_id, room_id):
        return

    def get_trainers(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT TrainerID, FirstName, LastName
                FROM Trainer
                ORDER BY TrainerID""")
            return cursor.fetchall()


    def get_personal_sessions(self, member_id):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT SessionDate, StartTime, EndTime
                WHERE MemberID = %s
                FROM PersonalSession
                ORDER BY SessionDate""",
                (member_id,))
            return cursor.fetchall()

    def get_rooms(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT RoomID, RoomName
                FROM Room
                ORDER BY RoomID""")
            return cursor.fetchall()

    def get_members(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT MemberID, FirstName, LastName
                FROM Member
                ORDER BY MemberID""")
            return cursor.fetchall()