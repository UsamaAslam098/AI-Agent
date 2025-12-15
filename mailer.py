import yagmail
import time

class EmailSender:
    def __init__(self, email, app_password):
        try:
            self.yag = yagmail.SMTP(email, app_password)
            print("Login Successful")
        except Exception as e:
            print(f"Failed to login: {e}")
            self.yag = None

    def send_bulk_emails(self, leads, subject, body_template):
        if not self.yag:
            print("Email client not initialized.")
            return

        success_count = 0
        for lead in leads:
            email = lead.get("Emails", "N/A")
            name = lead.get("Business Name", "there")
            
            if email == "N/A" or not email:
                print(f"Skipping {name} (No Email)")
                continue

            # Handle multiple emails, just take the first one found
            target_email = email.split(",")[0].strip()
            
            # Personalize body
            body = body_template.replace("{Business Name}", name)
            
            try:
                print(f"Sending email to {target_email}...")
                self.yag.send(
                    to=target_email,
                    subject=subject,
                    contents=body
                )
                print("Sent!")
                success_count += 1
                time.sleep(2) # Be nice to Gmail limits
            except Exception as e:
                print(f"Failed to send to {target_email}: {e}")
        
        print(f"\nTotal emails sent: {success_count}")

if __name__ == "__main__":
    # Test
    # sender = EmailSender("your_email@gmail.com", "your_app_password")
    # sender.send_bulk_emails([{"Business Name": "Test Biz", "Emails": "test@example.com"}], "Hello", "Hi {Business Name}, test.")
    pass
