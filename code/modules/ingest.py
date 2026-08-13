"""
ingest.py - Loads and validates dataset CSV files.
"""
import os
import pandas as pd
from typing import Dict

class DatasetLoader:
    def __init__(self, dataset_dir: str):
        self.dataset_dir = dataset_dir
        self.messages = None
        self.users = None
        self.groups = None
        self.group_members = None
        self.business_accounts = None
        self.user_business_history = None
        self.message_history = None
        self.message_events = None
        self.images = None
        self.voice_notes = None
        self.daily_summary = None

    def load_all(self):
        """Loads all dataset CSV files into DataFrames."""
        self.messages = pd.read_csv(os.path.join(self.dataset_dir, "messages.csv"))
        self.users = pd.read_csv(os.path.join(self.dataset_dir, "users.csv"))
        self.groups = pd.read_csv(os.path.join(self.dataset_dir, "groups.csv"))
        self.group_members = pd.read_csv(os.path.join(self.dataset_dir, "group_members.csv"))
        self.business_accounts = pd.read_csv(os.path.join(self.dataset_dir, "business_accounts.csv"))
        self.user_business_history = pd.read_csv(os.path.join(self.dataset_dir, "user_business_history.csv"))
        self.message_history = pd.read_csv(os.path.join(self.dataset_dir, "message_history.csv"))
        self.message_events = pd.read_csv(os.path.join(self.dataset_dir, "message_events.csv"))
        self.images = pd.read_csv(os.path.join(self.dataset_dir, "images.csv"))
        self.voice_notes = pd.read_csv(os.path.join(self.dataset_dir, "voice_notes.csv"))
        self.daily_summary = pd.read_csv(os.path.join(self.dataset_dir, "daily_notification_summary.csv"))
        return self
