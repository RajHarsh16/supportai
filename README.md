# SupportAI

A college team project for an e-commerce customer support chatbot. Built with Flask, SQLite, HTML, CSS and JavaScript.

## Features

- Customer registration and login with hashed passwords
- Intent and order-code detection for support messages
- Persistent conversation threads and sample order lookups
- Support ticket creation and an administrative dashboard

## Run locally

Use Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 run.py
```

Open http://127.0.0.1:5001. The SQLite database is created and seeded with sample orders on startup. Register a customer account to use the chat.

For a persistent session secret, set `SUPPORTAI_SECRET_KEY` to a strong random value in your environment. The development server is for local use only. Admin access requires the account's `is_admin` database field to be set by the local database owner.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Contributors

Raj Harsh, Kushagra Vishnoi and Mohd Shaqib Khan.
