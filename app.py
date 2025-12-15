import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import asyncio
import os
import subprocess
from scraper import GoogleMapsScraper
from mailer import EmailSender

# Auto-install Playwright browsers if not found (Hack for Streamlit Cloud)
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            p.chromium.launch(headless=True)
        except Exception:
            print("Installing Playwright browsers...")
            subprocess.run(["playwright", "install", "chromium"])
except Exception as e:
    print(f"Browser check failed: {e}")


st.set_page_config(page_title="AI Lead Generator", page_icon="📍", layout="wide")

st.title("📍 Google Maps Lead Generator & Mailer")

# Advertisement
components.html(
    """
    <script async="async" data-cfasync="false" src="https://solicitorvalvemade.com/70ec9964a808ea862ad70ac47463d120/invoke.js"></script>
    <div id="container-70ec9964a808ea862ad70ac47463d120"></div>
    """,
    height=250,
)


with st.sidebar:
    st.header("Search Parameters")
    keyword = st.text_input("Keyword", placeholder="e.g. Plumbers")
    location = st.text_input("Location", placeholder="e.g. New York")
    max_results = st.number_input("Max Results", min_value=1, max_value=50, value=5)
    headless = st.checkbox("Headless Mode", value=True, help="Run browser in background")
    
    st.divider()
    st.header("Email Configuration")
    email_user = st.text_input("Gmail Address")
    email_pass = st.text_input("App Password", type="password", help="Use a Gmail App Password")
    
    st.info("Note: To send emails, you need a Gmail App Password. Regular passwords won't work.")

tab1, tab2 = st.tabs(["🕵️ Scraper", "📧 Mailer"])

if "leads" not in st.session_state:
    st.session_state.leads = []

with tab1:
    if st.button("Start Scraping", type="primary"):
        if not keyword or not location:
            st.error("Please enter both Keyword and Location.")
        else:
            with st.spinner(f"Deep Scraping '{keyword}' in '{location}'... (Parallel Mode Enabled 🚀)"):
                scraper = GoogleMapsScraper(headless=headless)
                try:
                    results = asyncio.run(scraper.scrape_async(keyword, location, max_results))
                    st.session_state.leads = results
                except Exception as e:
                    st.error(f"An error occurred: {e}")
                    results = []
                
            if results:
                st.success(f"Found {len(results)} leads!")
            else:
                st.warning("No leads found. Try a different search.")

    if st.session_state.leads:
        df = pd.DataFrame(st.session_state.leads)
        
        # Reorder columns if they exist
        cols = ["Business Name", "Phone", "Emails", "Social Media", "Website", "Address"]
        existing_cols = [c for c in cols if c in df.columns]
        df = df[existing_cols]
        
        st.dataframe(df, use_container_width=True)
        
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"leads_{keyword}_{location}.csv",
            mime="text/csv",
        )

with tab2:
    st.subheader("Bulk Email Sender")
    
    if not st.session_state.leads:
        st.info("Please scrape some leads first.")
    else:
        st.write(f"Targeting {len(st.session_state.leads)} leads.")
        
        email_subject = st.text_input("Subject", placeholder="Collaboration Opportunity")
        email_body = st.text_area("Body", height=200, placeholder="Hi {Business Name},\n\nWe would like to offer...")
        
        st.caption("Available placeholders: `{Business Name}`, `{Phone}`, `{Website}`")
        
        if st.button("Send Emails"):
            if not email_user or not email_pass:
                st.error("Please configure your Email Credentials in the sidebar.")
            elif not email_subject or not email_body:
                st.error("Please fill in Subject and Body.")
            else:
                sender = EmailSender(email_user, email_pass)
                if sender.yag:
                    with st.status("Sending emails...") as status:
                        sender.send_bulk_emails(st.session_state.leads, email_subject, email_body)
                        status.update(label="Emails Sent!", state="complete", expanded=False)
                    st.success("Bulk sending process completed.")
                else:
                    st.error("Authentication failed. Check your App Password.")
