"""
WritersLab Bidding Agent - Account Setup Tool
A CLI utility to add and manage multiple WritersLab accounts.
"""

import sys
import getpass
import database as db

def main():
    db.init_database()
    print("=" * 60)
    print("   WritersLab Bidding Agent — Account Setup")
    print("=" * 60)

    while True:
        print("\n[1] Add/Update Account")
        print("[2] List Accounts")
        print("[3] Deactivate Account")
        print("[4] Exit")
        choice = input("\nSelect an option: ")

        if choice == '1':
            email = input("WritersLab Email: ").strip()
            password = getpass.getpass("WritersLab Password: ").strip()
            telegram_chat_id = input("Telegram Chat ID (optional): ").strip() or None
            telegram_bot_token = input("Telegram Bot Token (optional): ").strip() or None
            whatsapp_phone = input("WhatsApp Phone (optional): ").strip() or None
            whatsapp_api_key = input("WhatsApp API Key (optional): ").strip() or None

            if db.add_account(email, password, telegram_chat_id, telegram_bot_token, whatsapp_phone, whatsapp_api_key):
                print(f"\nAccount {email} added/updated successfully.")
            else:
                print(f"\nFailed to add/update account {email}.")

        elif choice == '2':
            accounts = db.get_active_accounts()
            if not accounts:
                print("\nNo active accounts found.")
            else:
                print("\nACTIVE ACCOUNTS:")
                print("-" * 60)
                for acc in accounts:
                    print(f"Email: {acc['email']} | Telegram: {acc['telegram_chat_id'] or 'N/A'}")

        elif choice == '3':
            email = input("Enter email of account to deactivate: ").strip()
            db.deactivate_account(email)
            print(f"\nAccount {email} deactivated.")

        elif choice == '4':
            print("\nExiting setup tool.")
            break
        else:
            print("\nInvalid choice. Please try again.")

if __name__ == "__main__":
    main()
