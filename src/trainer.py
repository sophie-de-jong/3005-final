from connect import connection
import datetime

#Trainer class
class Trainer:
    # init function is used for defining an instance of the Trainer class
    def __init__(self, trainer_id, first_name, last_name):
        self.trainer_id = trainer_id
        self.first_name = first_name
        self.last_name = last_name

    # Login function querys the trainer table for the given nams and returns the row that corresponds
    @staticmethod
    def login(first_name, last_name):
        with connection.cursor() as cursor:
            # Gets the trainer based off the names
            cursor.execute("""
                SELECT trainerID, FirstName, LastName
                FROM Trainer
                WHERE FirstName = %s AND LastName = %s""", 
                (first_name, last_name)
            )
            result = cursor.fetchone()

        if result is None:
            return None
        trainer_id, first_name, last_name = result
        return Trainer(trainer_id, first_name, last_name)

    # Function adds a row to the TrainerAvailability table
    def set_individual_availability(self, day, start, end):
        # Normalize datetimes to a date and times so both UI and direct calls work
        if isinstance(day, datetime.datetime):
            day = day.date()
        if isinstance(start, datetime.datetime):
            start = start.time()
        if isinstance(end, datetime.datetime):
            end = end.time()
        if start >= end:
            print("ERROR: END TIME MUST BE AFTER START TIME")
            return False

        with connection.cursor() as cursor:
            # Checking to see if there is an availability that is already set that may overlap with the new one
            cursor.execute("""
                SELECT *
                FROM TrainerAvailability
                WHERE TrainerID = %s
                AND AvailabilityDate = %s
                AND StartTime < %s AND EndTime > %s
            """, (self.trainer_id, day, end, start))
            result = cursor.fetchone()
            # An overlap means the new timeslot cannot be added
            if result:
                print("ERROR: OVERLAPPING TIMESLOTS")
                print(result)
                return False
            # If we've gotten this far, then the schedule is all clear, and we can add a new availability for the trainer
            cursor.execute("""
                INSERT INTO TrainerAvailability (TrainerID, AvailabilityDate, StartTime, EndTime)
                VALUES (%s, %s, %s, %s)
                """, (self.trainer_id, day, start, end)
            )
            connection.commit()

            return True

    # A small helper function to get the all the trainer's availability timeslots
    def get_availability(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM TrainerAvailability
                WHERE TrainerID = %s
                ORDER BY AvailabilityDate, StartTime""", (self.trainer_id,))
            return cursor.fetchall()

    # The logic for setting a recurring availability
    def set_recurring_availability(self, day, start, end, recurrences):
        # Normalize datetimes to a date and times so both UI and direct calls work
        if isinstance(day, datetime.datetime):
            day = day.date()
        if isinstance(start, datetime.datetime):
            start = start.time()
        if isinstance(end, datetime.datetime):
            end = end.time()
        if recurrences <= 0:
            print("ERROR: NUMBER OF RECURRENCES MUST BE GREATER THAN 0")
            return False
        if start >= end:
            print("ERROR: END TIME MUST BE AFTER START TIME")
            return False

        with connection.cursor() as cursor:
            # Check every week first so a partial schedule is never saved
            for i in range(recurrences):
                cursor.execute("""
                    SELECT *
                    FROM TrainerAvailability
                    WHERE TrainerID = %s
                    AND AvailabilityDate = %s
                    AND StartTime < %s AND EndTime > %s
                """, (self.trainer_id, day + datetime.timedelta(days=(7 * i)), end, start))
                result = cursor.fetchone()
                # If the query returns anything, then it means theres an overlap and we exit without adding anything to the db
                if result:
                    print("ERROR: OVERLAPPING TIMESLOTS")
                    print(result)
                    return False
            # If we've gotten this far, then we are clear and can add all the availability timeslots
            for i in range(recurrences):
                cursor.execute("""
                    INSERT INTO TrainerAvailability (TrainerID, AvailabilityDate, StartTime, EndTime)
                    VALUES (%s, %s, %s, %s)
                """, (self.trainer_id, day + datetime.timedelta(days=(7 * i)), start, end))
            connection.commit()

        return True

    # The logic for displaying the trainer's schedule
    def schedule_view(self):
        with connection.cursor() as cursor:
            # Getting the group classes that the trainer will be teaching
            cursor.execute("""
                SELECT * 
                FROM GroupClass
                WHERE trainerID = %s AND classDate >= CURRENT_DATE
                """, (self.trainer_id,))
            group_classes = cursor.fetchall()

            # Getting the personal sessions that the trainer will be coaching
            cursor.execute("""
                SELECT * 
                FROM PersonalSession
                WHERE trainerID = %s AND sessionDate >= CURRENT_DATE""", (self.trainer_id,))
            personal_sessions = cursor.fetchall()
            sessions = []
            # Getting the names of the members for each personal session
            for session in personal_sessions:
                cursor.execute("""
                    SELECT FirstName, LastName
                    FROM Member
                    WHERE memberID = %s""", (session[1],))
                name = cursor.fetchone()
                sessions.append((session, name))
            # return the list of classes and sessions
            return (group_classes, sessions)

    # The logic for looking up the stats of a member
    @staticmethod
    def member_lookup(first_name, last_name):
        with connection.cursor() as cursor:
            # Get the Member's id
            cursor.execute("""
                SELECT memberID
                FROM Member
                WHERE firstname = %s AND lastname = %s""",
                (first_name, last_name)
            )
            memberID = cursor.fetchone()

            # given names didn't return a valid member
            if memberID is None:
                print(f"Could not locate member: {first_name} {last_name}")
                return (None, None)

            # get all the Member's fitness goals
            cursor.execute("""
                SELECT *
                FROM FitnessGoal
                WHERE memberID = %s
                """, memberID)
            goals = cursor.fetchall()

            # Get the member's latest Health metric
            cursor.execute("""
                SELECT *
                FROM HealthMetric
                WHERE memberID = %s
                ORDER BY createdat DESC
                LIMIT 1
                """, memberID) 
            latest_metric = cursor.fetchone()

            return (goals, latest_metric)