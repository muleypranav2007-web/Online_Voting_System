# PRMCEAM Electronic Voting System

A web-based electronic voting application built using Python, Flask, SQLite, HTML, CSS, and JavaScript.

## Features

### Voter Features
- Voter registration and login.
- Unique voter ID and email validation.
- View available election candidates.
- Cast a vote for a selected candidate.
- One-vote-per-user application rule.
- View election results.
- Live result updates every 30 seconds.
- Secure session-based authentication.

### Admin Features
- Admin login.
- Admin dashboard.
- Add new candidates.
- Remove candidates.
- View registered voters.
- Monitor voter participation.
- View total votes and candidate statistics.
- Reset election votes.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| SQLite | Database |
| HTML | Website structure |
| CSS | Website styling |
| JavaScript | Frontend interactions |
| Jinja2 | Dynamic HTML templates |

## Project Folder Structure

```text
voting_system/
│
├── app.py                       # Main Flask application
│                                  (Backend logic, routing, authentication,
│                                   voting operations, and database handling)
│
├── requirements.txt             # Python dependencies
├── README.md                    # Project documentation
├── voting.db                    # SQLite database
│                                  (Users, candidates, and voting records)
│
├── .vscode/
│   └── settings.json            # Visual Studio Code configuration
│
├── templates/
│   ├── base.html                # Common website layout, navigation,
│   │                              styles, and footer
│   │
│   ├── login.html               # Voter and administrator login page
│   │
│   ├── register.html            # New voter registration page
│   │
│   ├── dashboard.html           # Voter dashboard with candidate listing
│   │                              and voting interface
│   │
│   ├── results.html             # Election results, vote statistics,
│   │                              and candidate standings
│   │
│   ├── admin.html               # Administrator dashboard for candidate
│   │                              management and voter monitoring
│   │
│   └── Untitled-1.html          # Additional standalone Missing Value
│                                  Checker HTML page
│
└── static/
    ├── css/
    │   └── Website stylesheets
    │
    └── js/
        └── JavaScript files for frontend interactions
```


## Installation

### 1. Clone or Download the Project

Extract the project ZIP file and open its directory.

### 2. Create a Virtual Environment

\`\`\`bash
```
python -m venv venv
```
\`\`\`

### 3. Activate Virtual Environment

**Windows:**

\`\`\`bash
```
venv\\Scripts\\activate
```
\`\`\`

**Linux / macOS:**

\`\`\`bash
```
source venv/bin/activate
```
\`\`\`

### 4. Install Dependencies

\`\`\`bash
```
pip install -r requirements.txt
```
\`\`\`

## Run the Application

Execute:

\`\`\`bash
```
python app.py
```
\`\`\`

Open your browser and visit:

\`\`\`text
```
http://127.0.0.1:5000
```
\`\`\`

## Default Admin Credentials

| Field | Value |
|---|---|
| Voter ID | ADMIN001 |
| Password | admin123 |
| Email | admin@election.gov |

**Note:** These are development credentials. Change them before deployment.

## Website Routes

| Route | Method | Description |
|---|---|---|
| `/` | GET | Home / Login redirect |
| `/register` | GET, POST | Voter registration |
| `/login` | GET, POST | User login |
| `/logout` | GET | Logout |
| `/dashboard` | GET | Voter dashboard |
| `/vote` | POST | Submit vote |
| `/results` | GET | Election results |
| `/api/live-results` | GET | Live results API |
| `/admin` | GET | Admin dashboard |
| `/admin/add-candidate` | POST | Add candidate |
| `/admin/delete-candidate/<cid>` | POST | Delete candidate |
| `/admin/reset-votes` | POST | Reset election votes |

## Database Structure

The application uses SQLite with three main tables.

### 1. Users Table

Stores voter and administrator information.

- id
- full_name
- email
- voter_id
- password
- has_voted
- is_admin
- created_at

### 2. Candidates Table

Stores election candidate information.

- id
- name
- party
- symbol
- description
- votes
- created_at

### 3. Votes Table

Stores submitted votes.

- id
- user_id
- candidate_id
- voted_at

## Voting Process

1. Voter registers on the website.
2. Voter logs in using their voter ID and password.
3. The dashboard displays available candidates.
4. Voter selects a candidate.
5. Voter confirms the vote.
6. The application stores the vote in SQLite.
7. The voter's voting status is updated.
8. The voter is redirected to the results page.
9. Election results refresh automatically.

## Live Results

The application provides a live results API:

\`\`\`http
```
GET /api/live-results
```
\`\`\`

It returns candidate information, vote counts, and the total number of votes in JSON format.

The frontend requests updated results every 30 seconds.

## Security Considerations

The current project is intended for educational and demonstration purposes.

Before production deployment:

- Replace the default Flask secret key.
- Change the default administrator password.
- Use secure password hashing such as Argon2 or Werkzeug password hashing.
- Implement CSRF protection.
- Enforce vote uniqueness at database level.
- Add proper input validation.
- Disable Flask debug mode.
- Configure HTTPS.
- Implement proper election auditing and privacy protections.

This application should not be used for real or legally binding elections without substantial security improvements.

## Future Improvements

- Email verification.
- OTP-based authentication.
- Election scheduling.
- Candidate profile management.
- Export election results to PDF or Excel.
- Advanced analytics dashboard.
- Improved mobile responsiveness.
- Secure administrator password management.
- Election audit logs.

## License

No license was included in the supplied project. Add an appropriate LICENSE file before redistribution.

---

**Developed using Python, Flask, SQLite, HTML, CSS, and JavaScript.**
