import pandas as pd
import os
from scraper import GoogleMapsScraper
from mailer import EmailSender

def main():
    print("=== Google Maps Lead Generator & Mailer Agent ===")
    
    # Input
    keyword = input("Enter Keyword (e.g., Plumbers): ").strip()
    location = input("Enter Location (e.g., New York): ").strip()
    max_results = int(input("Number of leads to scrape (default 5): ") or 5)
    
    # Scrape
    print("\nStarting Scraper...")
    scraper = GoogleMapsScraper(headless=False) # Headless=False to see the action (easier for debugging/demo)
    leads = scraper.scrape(keyword, location, max_results)
    
    if not leads:
        print("No leads found.")
        return

    # Save Data
    df = pd.DataFrame(leads)
    filename = f"leads_{keyword}_{location}.csv".replace(" ", "_")
    df.to_csv(filename, index=False)
    print(f"\nLeads saved to {filename}")
    print(df[["Business Name", "Emails"]])

    # Email
    send_now = input("\nDo you want to send emails to these leads now? (y/n): ").lower()
    if send_now == 'y':
        email = input("Enter your Gmail address: ").strip()
        password = input("Enter your Gmail App Password: ").strip()
        
        subject = input("Enter Email Subject: ").strip()
        print("Enter Email Body (use {Business Name} for placeholder). Press Enter twice to finish:")
        lines = []
        while True:
            line = input()
            if line:
                lines.append(line)
            else:
                break
        body = "\n".join(lines)
        
        sender = EmailSender(email, password)
        sender.send_bulk_emails(leads, subject, body)

if __name__ == "__main__":
    main()
