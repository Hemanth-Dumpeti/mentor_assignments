from helpdesk import Helpdesk
def main():
    try:
        helpdesk = Helpdesk()
    except (OSError, ValueError) as error:
        print("Unable to start Helpdesk application:", error)
        return
    while True:
        try:
            print("\n")
            print("IT HELPDESK TICKET MANAGEMENT")
            
            print("1. Create New Ticket")
            print("2. Display All Tickets")
            print("3. Search Ticket")
            print("4. Update Ticket Status")
            print("5. Delete Ticket")
            print("6. Display High and Critical Tickets")
            print("7. Exit")
            
            choice = input("Enter your choice (1-7): ").strip()
            if choice == "1":
                helpdesk.create_ticket()
            elif choice == "2":
                helpdesk.display_all_tickets()
            elif choice == "3":
                helpdesk.search_ticket()
            elif choice == "4":
                helpdesk.update_ticket()
            elif choice == "5":
                helpdesk.delete_ticket()
            elif choice == "6":
                helpdesk.display_high_priority_tickets()
            elif choice == "7":
                print("\nThank you for using IT Helpdesk!")
                break
            else:
                print("Invalid choice! Please enter a number between 1 and 7.")
        except (EOFError, KeyboardInterrupt):
            print("\nApplication closed.")
            break
        except Exception as error:
            print("Unexpected error:", error)


if __name__ == "__main__":
    main()
