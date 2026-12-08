Sample_tickets=[{
    "ticket_id": "k1001",
    "customer_name": "Harini",
    "issue": "Unable to login to account",
    "category":"Access",
    "priority": "High",
    "status": "Open",
},
{
    "ticket_id": "k1002",
    "customer_name": "Nikitha",
    "issue": "Request for new software license",
    "category": "Hardware",
    "priority": "Medium",
    "status": "In Progress"
},
{
    "ticket_id": "k1003",
    "customer_name": "Ojashwini",
    "issue": "System crash during data processing",
    "category": "Software",
    "priority": "High",
    "status": "Resolved"
},
{
    "ticket_id": "k1004",
    "customer_name": "Gowthami",
    "issue": "Request for hardware upgrade",
    "category": "Hardware",
    "priority": "Low",
    "status": "Closed"
},
{
    "ticket_id": "k1005",
    "customer_name": "Pattewar",
    "issue": "Laptop is not connecting to office Wi-Fi. ",
    "category": "Network",
    "priority": "Medium",
    "status": "In Progress"
},{
    "ticket_id": "k1006",
    "customer_name": "Sairam",
    "issue": "VPN is disconnecting frequently while working remotely.",
    "category": "Network",
    "priority": "High",
    "status": "Open"
},{
    "ticket_id": "k1007",
    "customer_name": "Sravani",
    "issue": "Outlook application is not opening.",
    "category": "Software",
    "priority": "Low",
    "status": "Closed"
},{
    "ticket_id": "k1008",
    "customer_name": "Manasa",
    "issue": "Request for password reset",
    "category": "Software",
    "priority": "Medium",
    "status": "In Progress"
},{
    "ticket_id": "k1009",
    "customer_name": "Charmi",
    "issue": "Printer not working",
    "category": "Hardware",
    "priority": "High",
    "status": "Resolved"
},{
    "ticket_id": "k1010",
    "customer_name": "Hemanth",
    "issue": "	Email account access has been denied",
    "category": "Access",
    "priority": "Medium",
    "status": "In Progress"
}
]
for ticket in Sample_tickets:
    print("Ticket_id:",ticket["ticket_id"])
    print("Customer_name:",ticket["customer_name"])
    print("Issue:",ticket["issue"])
    print("Category:",ticket["category"])
    print("Priority:",ticket["priority"])
    print("Status:",ticket["status"])
    print(" ")

ticket_id = input("Enter Ticket ID: ")
found = False
for ticket in Sample_tickets:
    if ticket["ticket_id"] == ticket_id:
        print("\nTicket Found!")
        print("Ticket ID:", ticket["ticket_id"])
        print("Requester:", ticket["customer_name"])
        print("Issue Description:", ticket["issue"])
        print("Category:", ticket["category"])
        print("Status:", ticket["status"])
        found = True
        break
if not found:
    print("Ticket ID does not exist.")

choice = input("Search tickets by (Status/Priority/Category): ")
if choice == "status":
    value = input("Enter Status (Open/In Progress/Resolved/Closed): ")
elif choice == "priority":
    value = input("Enter Priority (Low/Medium/High/Critical): ")
elif choice == "category":
    value = input("Enter Category (Network/Hardware/Software/Access): ")
else:
    print("Invalid choice")
    value = None
if value is not None:
    found = False
    for ticket in Sample_tickets:
            if ticket[choice] == value:
                print(ticket)
                found = True

    if not found:
        print("No tickets found.")

ticket_id = input("Enter Ticket ID: ")
found = False
for ticket in Sample_tickets:
    if ticket["ticket_id"] == ticket_id:
        found = True
        print("Ticket Found!")
        print("Current Status:", ticket["status"])
        new_status = input("Enter New Status: ").title()
        if new_status in ["Open", "In Progress", "Resolved", "Closed"]:
            ticket["status"] = new_status

            print("\nTicket Updated Successfully!")
            print("Updated Ticket Details:")
            print(ticket)
        else:
            print("Invalid Status! Please enter Open, In Progress, Resolved or Closed.")
        break
if not found:
    print("Ticket ID does not exist.")

total_tickets = len(Sample_tickets)
print("Total Number of Tickets:", total_tickets)

open_tickets = 0
resolved_tickets = 0
for ticket in Sample_tickets:
    if ticket["status"] == "Open":
        open_tickets += 1
    elif ticket["status"] == "Resolved":
        resolved_tickets += 1
print("Open Tickets:", open_tickets)
print("Resolved Tickets:", resolved_tickets)

priorities = ["Low", "Medium", "High", "Critical"]
print("\nTickets Based on Priority:")
for priority in priorities:
    count = 0
    for ticket in Sample_tickets:
        if ticket["priority"] == priority:
            count += 1
    print(priority, ":", count)

categories = ["Network", "Hardware", "Software", "Access"]
print("\nTickets Based on Category:")
for category in categories:
    count = 0
    for ticket in Sample_tickets:
        if ticket["category"] == category:
            count += 1
    print(category, ":", count)

#alternative 
def search_ticket(ticket_id):
    for ticket in Sample_tickets:
        if ticket["ticket_id"] == ticket_id:
            return ticket

    return None


def update_status(ticket_id, new_status):

    valid_status = ["Open", "In Progress", "Resolved", "Closed"]

    if new_status not in valid_status:
        print("Invalid Status")
        return

    ticket = search_ticket(ticket_id)

    if ticket:
        ticket["status"] = new_status
        print("Ticket Updated Successfully")
        print(ticket)

    else:
        print("Ticket Not Found")


ticket_id = input("Enter Ticket ID: ")
new_status = input("Enter New Status: ").title()

update_status(ticket_id, new_status)