import re
class Ticket:
    VALID_PRIORITIES = ["Low", "Medium", "High", "Critical"]
    VALID_STATUSES = ["Open", "In Progress", "Resolved", "Closed"]
    def __init__(self, ticket_id, requester_name, issue_description,
                 category, priority, status="Open"):
        # Ticket ID validation
        if not re.fullmatch(r"HD-\d{3}", ticket_id.strip()):
            raise ValueError("Invalid Ticket ID! Use format HD-001.")
        # Empty field validation
        if not requester_name.strip():
            raise ValueError("Requester name cannot be empty.")
        if not issue_description.strip():
            raise ValueError("Issue description cannot be empty.")
        if not category.strip():
            raise ValueError("Category cannot be empty.")
        # Priority validation
        priority = priority.strip().title()
        if priority not in self.VALID_PRIORITIES:
            raise ValueError("Invalid priority! Choose Low, Medium, High or Critical.")
        # Status validation
        status = status.strip().title()
        if status not in self.VALID_STATUSES:
            raise ValueError("Invalid status! Choose Open, In Progress, Resolved or Closed.")
        # Encapsulation: private attributes
        self.__ticket_id = ticket_id.strip()
        self.__requester_name = requester_name.strip()
        self.__issue_description = issue_description.strip()
        self.__category = category.strip()
        self.__priority = priority
        self.__status = status
    # Getter methods
    @property
    def ticket_id(self):
        return self.__ticket_id
    @property
    def requester_name(self):
        return self.__requester_name
    @property
    def issue_description(self):
        return self.__issue_description
    @property
    def category(self):
        return self.__category
    @property
    def priority(self):
        return self.__priority
    @property
    def status(self):
        return self.__status
    # Update status
    def update_status(self, new_status):
        new_status = new_status.strip().title()
        if new_status not in self.VALID_STATUSES:
            raise ValueError("Invalid status!")
        self.__status = new_status
    # Display complete ticket information
    def display_ticket(self):
        print("          TICKET INFORMATION")
        print("Ticket ID:", self.__ticket_id)
        print("Requester Name:", self.__requester_name)
        print("Issue Description:", self.__issue_description)
        print("Category:", self.__category)
        print("Priority:", self.__priority)
        print("Status:", self.__status)
        
    # Convert object into dictionary for JSON
    def to_dict(self):
        return {
            "ticket_id": self.__ticket_id,
            "requester_name": self.__requester_name,
            "issue_description": self.__issue_description,
            "category": self.__category,
            "priority": self.__priority,
            "status": self.__status
        }
    # Convert dictionary into Ticket object
    @classmethod
    def from_dict(cls, data):
        return cls(
            data["ticket_id"],
            data["requester_name"],
            data["issue_description"],
            data["category"],
            data["priority"],
            data["status"]
        )
