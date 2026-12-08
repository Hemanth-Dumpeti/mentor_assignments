import json
from pathlib import Path
from ticket import Ticket
class Helpdesk:
    def __init__(self):
        self.tickets = []
        # Store JSON file in the same folder as this Python file
        self.file_path = Path(__file__).parent / "tickets.json"
        self.load_tickets()
    # Save all tickets into JSON file
    def save_tickets(self):
        try:
            ticket_data = []
            for ticket in self.tickets:
                ticket_data.append(ticket.to_dict())
            with open(self.file_path, "w") as file:
                json.dump(ticket_data, file, indent=4)
        except (OSError, TypeError, ValueError) as error:
            print("Error saving tickets:", error)
            raise
        else:
            print("Ticket data saved successfully.")
        finally:
            print("Save operation completed.")
    # Load previously saved tickets
    def load_tickets(self):
        try:
            with open(self.file_path, "r") as file:
                ticket_data = json.load(file)
            if not isinstance(ticket_data, list):
                raise ValueError("Invalid JSON format. Expected a list of tickets.")
            loaded_tickets = []
            for data in ticket_data:
                if not isinstance(data, dict):
                    raise ValueError("Invalid ticket record in JSON file.")
                ticket = Ticket.from_dict(data)
                # Check for duplicate IDs in the file
                for existing_ticket in loaded_tickets:
                    if existing_ticket.ticket_id == ticket.ticket_id:
                        raise ValueError("Duplicate Ticket ID found in JSON file.")
                loaded_tickets.append(ticket)
            self.tickets = loaded_tickets
        except FileNotFoundError:
            print("Ticket file not found. Creating a new file.")
            self.tickets = []
            self.save_tickets()
        except json.JSONDecodeError:
            raise ValueError("The tickets.json file contains invalid JSON.")
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Unable to load ticket data: " + str(error))
        else:
            print("Tickets loaded successfully.")
        finally:
            print("Load operation completed.")
    # Validate Ticket ID
    def validate_ticket_id(self, ticket_id):
        ticket_id = ticket_id.strip()
        if len(ticket_id) != 6 or not ticket_id.startswith("HD-") or not ticket_id[3:].isdigit():
            raise ValueError("Invalid Ticket ID! Use format HD-001.")
        # Check uniqueness
        for ticket in self.tickets:
            if ticket.ticket_id == ticket_id:
                raise ValueError("Ticket ID already exists.")
        return ticket_id
    # Find ticket using ID
    def find_ticket(self, ticket_id):
        ticket_id = ticket_id.strip()
        if len(ticket_id) != 6 or not ticket_id.startswith("HD-") or not ticket_id[3:].isdigit():
            raise ValueError("Invalid Ticket ID! Use format HD-001.")
        for ticket in self.tickets:
            if ticket.ticket_id == ticket_id:
                return ticket
        raise LookupError("Ticket not found!")
    # Create a new ticket
    def create_ticket(self):
        try:
            print("\n CREATE NEW TICKET ")
            ticket_id = input("Enter Ticket ID (HD-001): ")
            requester_name = input("Enter Requester Name: ")
            issue_description = input("Enter Issue Description: ")
            category = input("Enter Category: ")
            priority = input("Enter Priority (Low/Medium/High/Critical): ")
            ticket_id = self.validate_ticket_id(ticket_id)
            new_ticket = Ticket(
                ticket_id,
                requester_name,
                issue_description,
                category,
                priority
            )
            self.tickets.append(new_ticket)
            try:
                self.save_tickets()
            except (OSError, TypeError, ValueError):
                self.tickets.remove(new_ticket)
                raise
        except ValueError as error:
            print("Validation Error:", error)
        except (EOFError, KeyboardInterrupt):
            print("\nTicket creation cancelled.")
        except (OSError, TypeError) as error:
            print("Unable to create ticket:", error)
        else:
            print("Ticket created successfully!")
        finally:
            print("Create operation completed.")
    # Display all tickets
    def display_all_tickets(self):
        if not self.tickets:
            print("\nNo tickets available.")
            return
        print("\n ALL TICKETS ")
        for ticket in self.tickets:
            ticket.display_ticket()
    # Search ticket
    def search_ticket(self):
        try:
            ticket_id = input("\nEnter Ticket ID to search: ")
            ticket = self.find_ticket(ticket_id)
        except ValueError as error:
            print("Validation Error:", error)
        except LookupError as error:
            print(error)
        else:
            print("\nTicket Found!")
            ticket.display_ticket()
        finally:
            print("Search operation completed.")
    # Update ticket status
    def update_ticket(self):
        try:
            ticket_id = input("\nEnter Ticket ID to update: ")
            ticket = self.find_ticket(ticket_id)
            print("Current Status:", ticket.status)
            new_status = input(
                "Enter New Status (Open/In Progress/Resolved/Closed): "
            )
            old_status = ticket.status
            ticket.update_status(new_status)
            try:
                self.save_tickets()
            except (OSError, TypeError, ValueError):
                ticket.update_status(old_status)
                raise
        except ValueError as error:
            print("Validation Error:", error)
        except LookupError as error:
            print(error)
        except (OSError, TypeError) as error:
            print("Unable to update ticket:", error)
        else:
            print("Ticket status updated successfully!")
        finally:
            print("Update operation completed.")
    # Delete ticket
    def delete_ticket(self):
        try:
            ticket_id = input("\nEnter Ticket ID to delete: ")
            ticket = self.find_ticket(ticket_id)
            ticket.display_ticket()
            confirmation = input("Are you sure you want to delete? (yes/no): ")
            if confirmation.strip().lower() != "yes":
                print("Deletion cancelled.")
                return
            original_index = self.tickets.index(ticket)
            self.tickets.remove(ticket)
            try:
                self.save_tickets()
            except (OSError, TypeError, ValueError):
                self.tickets.insert(original_index, ticket)
                raise
        except ValueError as error:
            print("Validation Error:", error)
        except LookupError as error:
            print(error)
        except (OSError, TypeError) as error:
            print("Unable to delete ticket:", error)
        else:
            print("Ticket deleted successfully!")
        finally:
            print("Delete operation completed.")
    # Display High and Critical priority tickets
    def display_high_priority_tickets(self):
        high_priority_tickets = []
        for ticket in self.tickets:
            if ticket.priority in ["High", "Critical"]:
                high_priority_tickets.append(ticket)
        if not high_priority_tickets:
            print("\nNo High or Critical priority tickets found.")
            return
        print("\nHIGH AND CRITICAL PRIORITY TICKETS ")
        for ticket in high_priority_tickets:
            ticket.display_ticket()
