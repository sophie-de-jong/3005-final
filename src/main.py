from decimal import Decimal, InvalidOperation
from connect import connection
from member import Member
from admin import Admin
from trainer import Trainer
import datetime


def main():
    try:
        while True:
            print("\n========== FITNESS SYSTEM ==========")
            print("1. Login")
            print("2. Register")
            print("3. Exit")

            choice = input("\nChoose an option: ")
            if choice == "1":
                user = login_ui()
                if type(user) is Member:
                    member_menu(user)
                if type(user) is Admin:
                    admin_menu(user)
                if type(user) is Trainer:
                    trainer_menu(user)
            elif choice == "2":
                member = register_ui()
                if member:
                    member_menu(member)
            elif choice == "3":
                print("Goodbye!")
                break
            else:
                print("Invalid choice. Try again.")
    finally:
        connection.close()

def member_menu(member):
    while True:
        print("\n========== MEMBER MENU ==========")
        print("1. View Dashboard")
        print("2. Update Profile")
        print("3. Add Fitness Goal")
        print("4. Add Health Metrics")
        print("5. View Health History")
        print("6. Register for Group Class" )
        print("7. Book a Personal Session")
        print("8. Reschedule a Personal Session")
        print("9. Logout")

        choice = input("\nChoose an option: ")
        if choice == "1":
            dashboard_ui(member)
        elif choice == "2":
            profile_ui(member)
        elif choice == "3":
            goal_ui(member)
        elif choice == "4":
            health_ui(member)
        elif choice == "5":
            health_history_ui(member)
        elif choice == "6":
            group_class_registration_ui(member)
        elif choice == "7":
            personal_session_booking_ui(member)
        elif choice == "8":
            reschedule_session_ui(member)
        elif choice == "9":
            print("Logging out...")
            break
        else:
            print("Invalid choice. Try again.")

# The ui section for rescheduling a personal session from the member's perspective
def reschedule_session_ui(member):
    # Displaying the user's upcoming scheduled sessions
    print("====== Current Sessions ======")
    sessions = [session for session in member.get_personal_sessions()
                if session[6] == "Scheduled" and session[3] >= datetime.date.today()]
    if not sessions:
        print("No upcoming scheduled sessions found.")
        return
    print(" Session ID |    Trainer Name    | Trainer Surname |     Date     |   Start Time   | End Time   ")
    for session in sessions:
        print(f" {session[0]:^10} | {session[8]:^18} | {session[9]:^15} | {str(session[3]):^12} | {str(session[4]):^14} | {str(session[5])}")

    # Get the id of the session the user wants to update
    try:
        session_id = int(input("Enter the id of the session you would like to update: "))
    except ValueError:
        print("Invalid session id.")
        return

    # Make sure the id belongs to this member before doing anything
    if session_id not in [session[0] for session in sessions]:
        print("Session not found.")
        return

    # Displaying the possible trainers
    print("\n--- SELECT TRAINER ---")
    trainers = member.get_trainers()
    for i, (trainer_id, first, last) in enumerate(trainers, start=1):
        print(f"{i}. {first} {last}")
    choice = input("Choose a trainer: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(trainers):
        print("Invalid choice.")
        return
    trainer_id = trainers[int(choice) - 1][0]

    # Displaying the selected trainer's availability
    avails = member.get_trainer_availability(trainer_id)
    print("Current Availability")
    print("       Date       |   Start Time   | End Time")
    for avail in avails:
        print(f" {str(avail[2]):^16} | {str(avail[3]):^14} | {str(avail[4])}")

    # Getting and validating the new date and time info
    try:
        date = datetime.datetime.strptime(input("Date (YYYY-MM-DD): "), "%Y-%m-%d").date()
        start_time = datetime.datetime.strptime(input("Start Time (HH:MM): "), "%H:%M").time()
        end_time = datetime.datetime.strptime(input("End Time (HH:MM): "), "%H:%M").time()
    except ValueError as e:
        print(f"Error: {e}")
        return
    if end_time <= start_time:
        print("End time must be after start time.")
        return
    if datetime.datetime.combine(date, start_time) < datetime.datetime.now():
        print("Date and time cannot be in the past.")
        return

    # Remove the old session only once the new details are valid
    details = member.remove_session(session_id)
    if details is None:
        print("Session not found.")
        return

    # Book the new session; if it fails, put the original session back
    try:
        new_id = member.add_personal_session_booking(trainer_id, date, start_time, end_time)
    except Exception as e:
        print(f"Rescheduling error: {e}")
        new_id = None

    if new_id is None:
        restored = member.add_personal_session_booking(details[2], details[3], details[4], details[5])
        if restored is None:
            print("Rescheduling failed and the original session could not be restored.")
        else:
            print("Rescheduling unsuccessful. Original session restored.")
        return

    print(f"Session rescheduled successfully (new session id: {new_id}).")



def admin_menu(admin):
    while True:
        print("\n========== ADMIN MENU ==========")
        print("1. Define new Group Class Booking")
        print("2. Change a Room Booking")
        print("3. Billing")
        print("4. Logout")

        choice = input("\nChoose an option: ")
        if choice == "1":
            group_class_booking_ui(admin)
        if choice == "2":
            modify_managed_booking_ui(admin)
        if choice == "3":
            billing_menu(admin)
        if choice == "4":
            return

def billing_menu(admin):
    while True:
        print("\n========== BILLING MENU ==========")
        print("1. Generate Bill")
        print("2. Add Line Item")
        print("3. Record Payment")
        print("4. View Bills")
        print("5. Back")

        choice = input("\nChoose an option: ")
        if choice == "1":
            generate_bill_ui(admin)
        elif choice == "2":
            add_line_item_ui(admin)
        elif choice == "3":
            record_payment_ui(admin)
        elif choice == "4":
            view_bills_ui(admin)
        elif choice == "5":
            return
        else:
            print("Invalid choice. Try again.")

# All the options for the trainers
def trainer_menu(trainer):
    while True:
        print("\n========== TRAINER MENU ==========")
        print("1. Set Availability")
        print("2. Schedule View")
        print("3. Member Lookup")
        print("4. Logout")

        # what to do based off the user selectiosn
        choice = input("\nChoose an option: ")
        if choice == "1":
            set_availability_ui(trainer)
        elif choice == "2":
            schedule_view_ui(trainer)
        elif choice == "3":
            member_lookup_ui()
        elif choice == "4":
            return
        else:
            print("Invalid choice. Try again.")

# ui screen for setting the trainer's availability
def set_availability_ui(trainer):
    print("===== SET AVAILABILITY =====")
    while True:
        # Displaying current availabilities so that the user knows what to avoid
        avails = trainer.get_availability()
        print ("Current Availability")
        print("       Date       |   Start Time   | End Time")
        for avail in avails: 
            print(f" {str(avail[2]):^16} | {str(avail[3]):^14} | {str(avail[4])}")

        # Choice of recurring or individual timeslot
        print("1. Set Recurring Weekly Timeslot")
        print("2. Set Individual Time Interval")
        print("3. Done")
        choice = input("Choose an option: ")

        # Recurring schedule
        if choice == "1":
            print("++++ SET RECURRING TIMESLOT")
            try:
                # Getting date and time info and checking to make sure that the entries are valid
                day_string = input("Enter the first day of the recurring timeslot (yyyy-mm-dd): ")
                day = datetime.datetime.strptime(day_string, "%Y-%m-%d")
                if day.date() < datetime.date.today():
                    print("Date entered has already passed, canceling...")
                    continue

                start_string = input("Enter the availability start time (hh:mm): ")
                start = datetime.datetime.strptime(start_string, "%H:%M")
                if datetime.datetime.combine(day.date(), start.time()) < datetime.datetime.now():
                    print("Date and time entered has already passed | Canaceling...")
                    continue 

                end_string = input("Enter the availability end time (hh:mm): ")
                end = datetime.datetime.strptime(end_string, "%H:%M")
                if end < start:
                    print("End time is earlier than start time, canceling...")
                    continue
                # Number of times the timeslot will repeat
                recurrences = int(input("Enter the number of weeks to repeat this timeslot: "))
                if recurrences <= 0:
                    print("Number of weeks must be greater than 0, canceling...")
                    continue

                # call the function that will make the query
                success = trainer.set_recurring_availability(day, start, end, recurrences)
                if success:
                    print("Availability set successfully")
                else:
                    print("Availabilty not set successfully")
            except Exception as e:
                print(f"Error: {e}| Canceling...")


        # Individual timeslot option
        elif choice == "2":
            print("++++ SET INDIVIDUAL TIMESLOT ++++")
           
            try:
                # Getting date and time info and checking to make sure that the entries are valid
                day_string = input("Enter the date (yyyy-mm-dd): ")
                day = datetime.datetime.strptime(day_string, "%Y-%m-%d")
                if day.date() < datetime.date.today():
                    print("Date entered has already passed, canceling...")
                    continue

                start_string = input("Enter the availability start time (hh:mm): ")
                start = datetime.datetime.strptime(start_string, "%H:%M")
                if datetime.datetime.combine(day.date(), start.time()) < datetime.datetime.now():
                    print("Date and time entered has already passed | Canaceling...")
                    continue 
                end_string = input("Enter the availability end time (hh:mm): ")
                end = datetime.datetime.strptime(end_string, "%H:%M")
                if end < start:
                    print("End time is earlier than start time, canceling...")
                    continue

                # call the function that qill make the query
                success = trainer.set_individual_availability(day.date(), start.time(), end.time())
                if success:
                    print("Availability set successfully")
                else:
                    print("Availabilty not set successfully")
                input("Click Enter to continue...")
            except Exception as e:
                print(f"Error: {e}| Canceling...")

        # The exit option
        elif choice == "3":
            break
        else:
            print("Invalid choice. Try again.")

                                    
# ui section for view the trainer's schedule
def schedule_view_ui(trainer):
    # Get the trainer's schedule
    group_classes, personal_sessions = trainer.schedule_view()

    # Displaying the classes the trainer will teach
    if group_classes:
        print("\n\n===== YOUR CLASSES =====")
        print("       Class  Name       |     Date     |  Start Time  |   End Time   | Capacity ")
        for gclass in group_classes:
            print(f" {gclass[3]:^25} | {str(gclass[4]):12} | {str(gclass[5]):^12} | {str(gclass[6]):^12} | { gclass[7]}")
    # Displaying the personal sessions the trainer will coach
    if personal_sessions:
        print("\n\n===== YOUR Sessions =====")
        print(" Session ID |     Date     |  Start Time  |   End Time   |    Status    |    Member Name    | Member Surname ")
        for session in personal_sessions:
            print(f" {session[0][0]:^10} | {str(session[0][3]):12} | {str(session[0][4]):^12} | {str(session[0][5]):^12} | {str(session[0][6]):^12} | { session[1][0]:^17} | {session[1][1]}")
 

    input("\n\n\nClick Enter to continue...")

# Ui screen for the trainer when they want to look up a member's stats
def member_lookup_ui():
    print("==== MEMBER LOOKUP ====")
    # get the member info
    first = input("Enter Member's first name: ")
    last = input("Enter Member's last name: ")

    # function will query the db for the member
    goals, metric = Trainer.member_lookup(first, last)

    # Display the member's goals
    if goals:
        print("Goal # |        Goal Type        | Target Value")
        for goal in goals:
            print(f"{goal[0]:^7}|{goal[2]:^25}|{goal[3]}")

    # display the member's latest metric
    if metric:
        print("\n\n\nHeight (cm) | Weight (kg) | Heart Rate (Bpm) | Blood Pressure | Date")
        print(f"{metric[2]:^12}|{metric[3]:^13}|{metric[4]:^18}|{metric[5]:^16}|{metric[6]}")

    # Nice little way of pausing the program for the user as they read the displayed info
    input("\n\n\nClick Enter to continue...")


def register_ui():
    print("\n--- MEMBER REGISTRATION ---")
    first = input("First name: ")
    last = input("Last name: ")
    phone = input("Phone number: ")
    email = input("Email: ")
    gender = input("Gender: ")
    dob = input("Date of birth (YYYY-MM-DD): ")

    try:
        member = Member.register(first, last, phone, email, gender, dob)
        print("\nRegistration successful!")
        print(f"Welcome, {member.first_name}!")
        return member
    except Exception as e:
        print(f"\nRegistration failed: {e}")
        return None

def login_ui():
    print("\n========== FITNESS SYSTEM ==========")
    print("1. Login as Member")
    print("2. Login as Trainer")
    print("3. Login as Administrator")

    choice = input("\nChoose an option: ")
    if choice == "1":
        return member_login_ui()
    elif choice == "2":
        return trainer_login_ui()
    elif choice == "3":
        return admin_login_ui()
    else:
        print("Invalid choice. Try again.")

def member_login_ui():
    print("\n--- MEMBER LOGIN ---")
    email = input("Email: ").strip()
    member = Member.login(email)

    if member:
        print(f"\nWelcome back, {member.first_name}!")
        return member

    print("\nInvalid email or password.")
    return None

# Ui screen for trainer logins
def trainer_login_ui():
    print("\n--- TRAINER LOGIN ---")
    first = input("First name: ").strip()
    last = input("Last name: ").strip()
    # Get the trainer with the associated names 
    trainer = Trainer.login(first, last)

    if trainer:
        print(f"\nWelcome back, {trainer.first_name}!")
        return trainer

    print("\nInvalid first name or last name.")
    return None

def admin_login_ui():
    print("\n--- ADMIN LOGIN ---")
    first = input("First name: ").strip()
    last = input("Last name: ").strip()
    admin = Admin.login(first, last)

    if admin:
        print(f"\nWelcome back, {admin.first_name}!")
        return admin

    print("\nInvalid first name or last name.")
    return None

def profile_ui(member):
    print("\n--- UPDATE PROFILE ---")
    first = input("First name: ")
    last = input("Last name: ")
    phone = input("Phone number: ")
    email = input("Email: ")
    gender = input("Gender: ")
    dob = input("Date of birth (YYYY-MM-DD): ")

    try:
        member.update_profile(first, last, phone, email, gender, dob)
        print("Profile updated successfully!")
    except Exception as e:
        print(f"Profile update failed: {e}")

def goal_ui(member):
    print("\n--- ADD FITNESS GOAL ---")
    goal_type = input("Goal type (e.g. Target Weight): ")

    try:
        target = float(input("Target value: "))
        member.add_goal(goal_type, target)
        print("Fitness goal added successfully!")
    except ValueError:
        print("Invalid target value. Please enter a number.")
    except Exception as e:
        print(f"Could not add goal: {e}")

def health_ui(member):
    print("\n--- ADD HEALTH METRICS ---")
    height = input("Height (leave blank to skip): ")
    weight = input("Weight (leave blank to skip): ")
    heart_rate = input("Heart rate (leave blank to skip): ")
    blood_pressure = input("Blood pressure (leave blank to skip): ")

    try:
        member.add_health_metric(
            height=float(height) if height else None,
            weight=float(weight) if weight else None,
            heart_rate=float(heart_rate) if heart_rate else None,
            blood_pressure=float(blood_pressure) if blood_pressure else None
        )
        print("Health metrics saved successfully!")
    except Exception as e:
        print(f"Could not save health metrics: {e}")

def health_history_ui(member):
    print("\n--- HEALTH HISTORY ---")

    history = member.get_health_history()

    if not history:
        print("No health records found.")
        return

    for record in history:
        height, weight, heart_rate, bp, created_at = record
        print(f"\nDate: {created_at}")
        print(f"Height: {height}")
        print(f"Weight: {weight}")
        print(f"Heart Rate: {heart_rate}")
        print(f"Blood Pressure: {bp}")

def group_class_registration_ui(member):
    print("\n--- GROUP CLASS SIGNUP ---")

    classes = member.get_available_classes()
    
    if classes:
        for i, (class_id, name, date, start, end, capacity, enrolled, spots) in enumerate(classes, start = 1):
            print(f"{i}. {name} | {date} | {start} - {end} | Capacity: {capacity} | Enrolled: {enrolled} | Spots left: {spots}")

        back_option = len(classes) + 1
        print(f"{back_option}. Return to Menu.")
        
        choice = input("\nChoose an option: ").strip()
        if not choice.isdigit():
            print("Invalid choice. Please enter a number.")
            return
        choice = int(choice)

        if 1 <= choice <= len(classes):
            class_id, name, *_ = classes[choice - 1]
            result = member.add_class(class_id)
            if result == "added":
                print(f"Added {name}!")
            elif result == "full":
                print(f"Sorry, {name} is full.")
            else:
                print(f"You're already registered for {name}.")
        elif choice == back_option:
            print("Returning to Menu...")
        else:
            print("Invalid choice.")
    else:
        print("No upcoming sessions.")

    print("\n======================================")  

def group_class_booking_ui(admin):
    print("\n========== GROUP CLASS BOOKING FORM ==========")

    name = input("Class Name: ")

    print("\n--- SELECT TRAINER ---")
    trainers =  admin.get_trainers()
    for i, (trainer_id, first, last) in enumerate(trainers, start=1):
        print(f"{i}. {first} {last}")
    choice = input("Choose a trainer: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(trainers):
        print("Invalid choice.")
        return
    trainer_id = trainers[int(choice) - 1][0]

    print("\n--- SELECT ROOM ---")
    rooms =  admin.get_rooms()
    for i, (room_id, room_name) in enumerate(rooms, start=1):
        print(f"{i}. {room_name}")
    choice = input("Choose a room: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(rooms):
        print("Invalid choice.")
        return
    room_id = rooms[int(choice) - 1][0]
    
    try:
        capacity = int(input("Capacity: "))
    except ValueError:
        print("Invalid capacity. Please enter a whole number.")
        return
    date = input("Date (YYYY-MM-DD): ")
    start_time = input("Start Time (24h): ")
    end_time = input("End Time (24h): ")

    try:
        class_id = admin.add_group_class_booking(name, trainer_id, room_id, capacity, date, start_time, end_time)
        if class_id is not None:
            print(f"Group Class {name} successfully created!")
        else:
            print("Group Class Booking Failed.")
        return admin
    except Exception as e:
        print(f"Group Class Booking Error: {e}")
        return None

# UI for booking a new personal session
def personal_session_booking_ui(member):

    print("\n========== PERSONAL SESSION BOOKING FORM ==========")

    print("\n--- SELECT TRAINER ---")
    trainers =  member.get_trainers()
    for i, (trainer_id, first, last) in enumerate(trainers, start=1):
        print(f"{i}. {first} {last}")
    choice = input("Choose a trainer: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(trainers):
        print("Invalid choice.")
        return
    trainer_id = trainers[int(choice) - 1][0]
    avails = member.get_trainer_availability(trainer_id)
    print ("Current Availability")
    print("       Date       |   Start Time   | End Time")
    for avail in avails: 
        print(f" {str(avail[2]):^16} | {str(avail[3]):^14} | {str(avail[4])}")
    # Getting and validating the requested date and time
    try:
        date_string = input("Date (YYYY-MM-DD): ")
        date = datetime.datetime.strptime(date_string, "%Y-%m-%d")
        start_string = input("Start Time(HH:MM): ")
        start_time = datetime.datetime.strptime(start_string, "%H:%M")
        end_string = input("End Time (HH:MM): ")
        end_time = datetime.datetime.strptime(end_string, "%H:%M")
    except Exception as e:
        print(f"Error: {e}")
        return
    if end_time <= start_time:
        print("End time must be after start time.")
        return
    if datetime.datetime.combine(date.date(), start_time.time()) < datetime.datetime.now():
        print("Date and time cannot be in the past.")
        return
    try:
        session_id = member.add_personal_session_booking(trainer_id, date.date(), start_time.time(), end_time.time())
        if session_id is not None:
            print("Personal Session successfully created!")
        else:
            print("Personal Session Booking Failed.")
        return member
    except Exception as e:
        print(f"Personal Session Booking Error: {e}")
        return None

def modify_managed_booking_ui(admin):

    print("\n========== MODIFY MANAGED BOOKING ==========")

    print("\n--- SELECT BOOKING ---")
    bookings = admin.get_managed_bookings()
    if not bookings:
        print("No bookings to change.")
        return

    print("\n--- SELECT BOOKING ---")
    for i, (booking_id, room_name, date, start, end) in enumerate(bookings, start=1):
        print(f"{i}. {room_name} | {date} | {start} - {end}")
    choice = input("Choose a booking: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(bookings):
        print("Invalid choice.")
        return
    booking_id = bookings[int(choice) - 1][0]

    print("\n--- SELECT NEW ROOM ---")
    rooms = admin.get_rooms()
    for i, (room_id, room_name) in enumerate(rooms, start=1):
        print(f"{i}. {room_name}")
    choice = input("Choose a room: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(rooms):
        print("Invalid choice.")
        return
    room_id = rooms[int(choice) - 1][0]

    try:
        if admin.change_booking_room(booking_id, room_id) is not None:
            print("Room booking successfully changed!")
        else:
            print("Room booking change failed.")
    except Exception as e:
        print(f"Room booking change error: {e}")

def generate_bill_ui(admin):
    print("\n--- GENERATE BILL ---")
    members = admin.get_members()
    for i, (member_id, first, last) in enumerate(members, start=1):
        print(f"{i}. {first} {last}")
    choice = input("Choose a member: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(members):
        print("Invalid choice.")
        return
    member_id = members[int(choice) - 1][0]

    try:
        bill_id = admin.create_bill(member_id)
        print(f"Bill #{bill_id} created. Use 'Add Line Item' to add charges.")
    except Exception as e:
        print(f"Could not create bill: {e}")

def add_line_item_ui(admin):
    print("\n--- ADD LINE ITEM ---")
    
    bills = admin.get_bills()
    if not bills:
        print("No bills found.")
        return None
    for i, (bill_id, first, last, bill_date, desc, total, paid, status) in enumerate(bills, start=1):
        print(f"{i}. {bill_date} | {first} {last} | {desc} | ${paid}/${total} | {status}")
    choice = input("Choose a bill: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(bills):
        print("Invalid choice.")
        return None
    
    bill_id = bills[int(choice) - 1][0]
    if bill_id is None:
        return
    
    description = input("Description: ").strip()
    if not description:
        print("Description is required.")
        return
    
    try:
        amount = Decimal(input("Amount: "))
    except InvalidOperation:
        print("Invalid amount.")
        return
    if amount <= 0:
        print("Amount must be greater than 0.")
        return
    if amount is None:
        return

    try:
        if admin.add_line_item(bill_id, description, amount):
            print("Line item added!")
        else:
            print("Could not add line item.")
    except Exception as e:
        print(f"Could not add line item: {e}")

def record_payment_ui(admin):
    print("\n--- RECORD PAYMENT ---")

    bills = admin.get_bills()
    if not bills:
        print("No bills found.")
        return None
    for i, (bill_id, first, last, bill_date, desc, total, paid, status) in enumerate(bills, start=1):
        print(f"{i}. {bill_date} | {first} {last} | {desc} | ${paid}/${total} | {status}")
    choice = input("Choose a bill: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(bills):
        print("Invalid choice.")
        return None
    bill_id = bills[int(choice) - 1][0]

    if bill_id is None:
        return
    try:
        amount = Decimal(input("Amount: "))
    except InvalidOperation:
        print("Invalid amount.")
        return
    if amount <= 0:
        print("Amount must be greater than 0.")
        return
    if amount is None:
        return

    try:
        if admin.record_payment(bill_id, amount):
            print("Payment recorded!")
        else:
            print("Payment rejected: it is more than the balance owing.")
    except Exception as e:
        print(f"Could not record payment: {e}")

def view_bills_ui(admin):
    print("\n--- VIEW ALL BILLS ---")
    bills = admin.get_bills()
    if not bills:
        print("No bills found.")
        return
    for bill_id, first, last, bill_date, desc, total, paid, status in bills:
        print(f"{bill_date} | {first} {last} | Bill#:{bill_id} \nLine Items: {desc} \nPayment: ${paid} of ${total} paid | {status}\n")

def dashboard_ui(member):
    print("\n========== MEMBER DASHBOARD ==========")
    print(f"Welcome, {member.first_name} {member.last_name}!")

    dashboard = member.get_dashboard()

    # Latest health metrics
    print("\n--- LATEST HEALTH STATISTICS ---")
    metrics = dashboard["latest_metrics"]
    if metrics:
        height, weight, heart_rate, bp, created_at = metrics
        print(f"Height: {height}")
        print(f"Weight: {weight}")
        print(f"Heart Rate: {heart_rate}")
        print(f"Blood Pressure: {bp}")
        print(f"Last updated: {created_at}")
    else:
        print("No health metrics recorded.")

    # Fitness goals
    print("\n--- FITNESS GOALS ---")
    goals = dashboard["goals"]
    if goals:
        for goal_type, target in goals:
            print(f"{goal_type}: {target}")
    else:
        print("No fitness goals set.")

    # Past classes
    print("\n--- CLASS HISTORY ---")
    print(f"Past classes attended: {dashboard['past_classes']}")

    # Upcoming classes
    print("\n--- UPCOMING CLASSES ---")
    classes = dashboard["upcoming_classes"]
    if classes:
        for name, date, start, end in classes:
            print(f"{name} | {date} | {start} - {end}")
    else:
        print("No upcoming classes.")

        # Upcoming sessions (This currently is set to show past sessions for debugging)
    print("\n--- ALL SESSIONS ---")
    sessions = dashboard["all_sessions"]
    if sessions:
        for firstname, lastname, date, start, end, status in sessions:
            print(f"{status} | {firstname} {lastname} | {date} | {start} - {end}")
    else:
        print("No sessions.")

    print("\n======================================")

if __name__ == "__main__":
    main()
