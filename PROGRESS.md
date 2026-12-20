# Daily progress
Run python test_progress_smoke.py in a separate process with Flask installed. It creates a disposable SQLite database. Start the web app as usual. Startup creates six additional tables and populates the practice library. Back up production before deploying. The existing PC snapshot excludes these new tables.

## Owner setup
Sign up or sign in with your personal account and verify its identity in the trusted database console. Use SELECT id, display_name, email FROM users WHERE email = 'your-account@example.com' with your own email. Set GROWTH_OWNER_ID to that verified numeric ID in the server environment and restart. Never choose an ID based on signup order. With the variable unset the inbox and event publishing stay closed. Changing owners transfers access to past questions. Replies are read on the Fitness page. No email alerts are sent.

## Visibility
Reflections are account-private in the interface. Clear and save to delete. Database operators can access stored text. Questions and replies are visible to the author and designated owner. Avoid sensitive medical information. Meetups display details and counts to all authenticated members. Use public venues or moderated meeting rooms. The app does not provide clinical care, live calling or emergency support.
