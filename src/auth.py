import os
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import yaml
from typing import Optional

class YouTubeAuthenticator:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.scopes = self.config['oauth']['scopes']
        self.token_file = self.config['oauth']['token_file']
        self.credentials_file = os.getenv('CLIENT_SECRETS_FILE', 'credentials.json')
        self.creds = None
        
    def authenticate(self) -> Credentials:
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                self.creds = pickle.load(token)
        
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                print("Refreshing expired token...")
                self.creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(
                        f"Client secrets file '{self.credentials_file}' not found. "
                        "Please download it from Google Cloud Console and place it in the project root."
                    )
                
                print("Starting OAuth2 authentication flow...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, self.scopes
                )
                self.creds = flow.run_local_server(
                    port=8080,
                    prompt='consent',
                    access_type='offline'
                )
            
            with open(self.token_file, 'wb') as token:
                pickle.dump(self.creds, token)
            print("Authentication successful! Token saved.")
        
        return self.creds
    
    def get_youtube_service(self):
        if not self.creds:
            self.authenticate()
        
        return build('youtube', 'v3', credentials=self.creds)
    
    def revoke_token(self):
        if os.path.exists(self.token_file):
            os.remove(self.token_file)
            print(f"Token file '{self.token_file}' has been removed.")
        else:
            print("No token file found.")
    
    def check_authentication_status(self) -> bool:
        if not os.path.exists(self.token_file):
            return False
        
        try:
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)
            return creds.valid
        except:
            return False

class APIKeyAuthenticator:
    def __init__(self):
        self.api_key = os.getenv('YOUTUBE_API_KEY')
        if not self.api_key:
            raise ValueError("YOUTUBE_API_KEY not found in environment variables")
    
    def get_youtube_service(self):
        return build('youtube', 'v3', developerKey=self.api_key)