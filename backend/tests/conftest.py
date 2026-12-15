"""Test defaults: never depend on a developer's local `.env` or database file."""

import os

os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-only-session-secret-not-for-real-use"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
