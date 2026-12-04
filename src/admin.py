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

    def get_trainers(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT TrainerID, FirstName, LastName
                FROM Trainer
                ORDER BY TrainerID""")
            return cursor.fetchall()

    def get_managed_bookings(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT RB.BookingID, R.RoomName, RB.BookingDate, RB.StartTime, RB.EndTime
                FROM Manages M
                JOIN RoomBooking RB ON RB.BookingID = M.BookingID
                JOIN Room R ON R.RoomID = RB.RoomID
                WHERE M.AdministratorID = %s
                ORDER BY RB.BookingDate, RB.StartTime""",
                (self.admin_id,))
            return cursor.fetchall()

    def get_rooms(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT RoomID, RoomName
                FROM Room
                ORDER BY RoomID""")
            return cursor.fetchall()

    def change_booking_room(self, booking_id, new_room_id):
        try:
            with connection.cursor() as cursor:
                # only the managing admin may change this booking
                cursor.execute("""
                    SELECT rb.BookingDate, rb.StartTime, rb.EndTime
                    FROM RoomBooking rb
                    JOIN Manages m ON m.BookingID = rb.BookingID
                    WHERE rb.BookingID = %s
                    AND m.AdministratorID = %s""",
                    (booking_id, self.admin_id))
                row = cursor.fetchone()
                if row is None:
                    print("You can only change bookings you manage.")
                    connection.rollback()
                    return None
                date, start, end = row

                # is the new room free at that time? ignore this booking itself
                cursor.execute("""
                    SELECT 1 FROM RoomBooking
                    WHERE RoomID = %s
                    AND BookingDate = %s
                    AND StartTime < %s
                    AND EndTime > %s
                    AND BookingID <> %s""",
                    (new_room_id, date, end, start, booking_id))
                if cursor.fetchone() is not None:
                    print("The room is already booked at that time.")
                    connection.rollback()
                    return None

                cursor.execute("""
                    UPDATE RoomBooking SET RoomID = %s
                    WHERE BookingID = %s""",
                    (new_room_id, booking_id))

            connection.commit()
            return booking_id
        except Exception:
            connection.rollback()
            raise

    def create_bill(self, member_id):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO Bill (MemberID) VALUES (%s)
                    RETURNING BillID""", (member_id,))
                bill_id = cursor.fetchone()[0]
            connection.commit()
            return bill_id
        except Exception:
            connection.rollback()
            raise

    def add_line_item(self, bill_id, description, amount):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE Bill
                    SET Description = Description || %s || '; ',
                    Total = Total + %s
                    WHERE BillID = %s""",
                    (description, amount, bill_id))
                updated = cursor.rowcount
                self._update_status(cursor, bill_id)

            connection.commit()
            return updated == 1
        except Exception:
            connection.rollback()
            raise

    def record_payment(self, bill_id, amount):
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE Bill SET AmountPaid = AmountPaid + %s
                    WHERE BillID = %s AND AmountPaid + %s <= Total""",
                    (amount, bill_id, amount))
                updated = cursor.rowcount
                self._update_status(cursor, bill_id)
            connection.commit()
            return updated == 1
        except Exception:
            connection.rollback()
            raise

    def _update_status(self, cursor, bill_id):
        cursor.execute("""
            UPDATE Bill SET Status = CASE
            WHEN AmountPaid >= Total AND Total > 0 THEN 'Paid'
            WHEN AmountPaid > 0 THEN 'Partially Paid'
            ELSE 'Unpaid' END
            WHERE BillID = %s""", (bill_id,))

    def get_bills(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT B.BillID, m.FirstName, m.LastName, B.BillDate,
                       B.Description, B.Total, B.AmountPaid, B.Status
                FROM Bill B
                JOIN Member m ON m.MemberID = B.MemberID
                ORDER BY B.BillDate ASC, B.BillID ASC""")
            return cursor.fetchall()