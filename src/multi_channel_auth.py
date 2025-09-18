import os
import json
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import yaml
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ChannelProfile:
    """Represents a YouTube channel profile with authentication"""
    channel_id: str
    channel_name: str
    profile_name: str
    credentials_file: str
    token_file: str
    output_dir: str
    is_authenticated: bool = False
    last_authenticated: Optional[str] = None
    video_count: Optional[int] = None

class MultiChannelAuthManager:
    """Manages authentication and credentials for multiple YouTube channels"""
    
    def __init__(self, config_path: str = "multi_channel_config.yaml"):
        self.config_path = config_path
        self.profiles: Dict[str, ChannelProfile] = {}
        self.scopes = [
            'https://www.googleapis.com/auth/youtube.readonly',
            'https://www.googleapis.com/auth/youtube.force-ssl',
            'https://www.googleapis.com/auth/youtube',  # Full YouTube access
            'https://www.googleapis.com/auth/youtubepartner'  # Partner content access
        ]
        
        # Create profiles directory
        self.profiles_dir = Path("profiles")
        self.profiles_dir.mkdir(exist_ok=True)
        
        self._load_config()
        self._load_existing_profiles()
    
    def _load_config(self):
        """Load configuration from YAML file"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            # Create default config
            self.config = {
                'global_settings': {
                    'captions': {
                        'preferred_languages': ['en', 'en-US'],
                        'download_auto_generated': True,
                        'formats': ['srt', 'vtt', 'txt']
                    },
                    'storage': {
                        'organize_by': 'channel',
                        'filename_format': '{video_id}_{title}_{language}.{format}',
                        'max_title_length': 50
                    }
                },
                'profiles': {}
            }
    
    def _load_existing_profiles(self):
        """Load existing channel profiles from storage"""
        profiles_file = self.profiles_dir / "channel_profiles.json"
        if profiles_file.exists():
            with open(profiles_file, 'r') as f:
                data = json.load(f)
                for profile_name, profile_data in data.items():
                    self.profiles[profile_name] = ChannelProfile(**profile_data)
    
    def _save_profiles(self):
        """Save channel profiles to storage"""
        profiles_file = self.profiles_dir / "channel_profiles.json"
        data = {}
        for profile_name, profile in self.profiles.items():
            data[profile_name] = {
                'channel_id': profile.channel_id,
                'channel_name': profile.channel_name,
                'profile_name': profile.profile_name,
                'credentials_file': profile.credentials_file,
                'token_file': profile.token_file,
                'output_dir': profile.output_dir,
                'is_authenticated': profile.is_authenticated,
                'last_authenticated': profile.last_authenticated,
                'video_count': profile.video_count
            }
        
        with open(profiles_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def add_channel_profile(self, profile_name: str, credentials_file: str, 
                           custom_output_dir: Optional[str] = None) -> bool:
        """Add a new channel profile with credentials"""
        try:
            # Validate credentials file exists
            if not os.path.exists(credentials_file):
                raise FileNotFoundError(f"Credentials file not found: {credentials_file}")
            
            # Copy credentials to profiles directory
            profile_creds_file = self.profiles_dir / f"{profile_name}_credentials.json"
            with open(credentials_file, 'r') as src, open(profile_creds_file, 'w') as dst:
                dst.write(src.read())
            
            # Set up profile paths
            token_file = str(self.profiles_dir / f"{profile_name}_token.json")
            output_dir = custom_output_dir or f"transcripts/{profile_name}"
            
            # Create profile (channel info will be filled during authentication)
            profile = ChannelProfile(
                channel_id="",  # Will be filled during auth
                channel_name="",  # Will be filled during auth
                profile_name=profile_name,
                credentials_file=str(profile_creds_file),
                token_file=token_file,
                output_dir=output_dir
            )
            
            self.profiles[profile_name] = profile
            self._save_profiles()
            
            print(f"✓ Added profile '{profile_name}'. Run authenticate to complete setup.")
            return True
            
        except Exception as e:
            print(f"✗ Error adding profile: {e}")
            return False
    
    def authenticate_profile(self, profile_name: str) -> bool:
        """Authenticate a specific channel profile"""
        if profile_name not in self.profiles:
            print(f"Profile '{profile_name}' not found")
            return False
        
        profile = self.profiles[profile_name]
        
        try:
            creds = None
            
            # Load existing token
            if os.path.exists(profile.token_file):
                with open(profile.token_file, 'rb') as token:
                    creds = pickle.load(token)
            
            # Refresh or get new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    print(f"Refreshing token for {profile_name}...")
                    creds.refresh(Request())
                else:
                    print(f"Starting OAuth flow for {profile_name}...")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        profile.credentials_file, self.scopes
                    )
                    creds = flow.run_local_server(
                        port=8080,
                        prompt='consent',
                        access_type='offline'
                    )
                
                # Save token
                with open(profile.token_file, 'wb') as token:
                    pickle.dump(creds, token)
            
            # Get channel info
            youtube_service = build('youtube', 'v3', credentials=creds)
            channel_response = youtube_service.channels().list(
                part="snippet,contentDetails,statistics",
                mine=True
            ).execute()
            
            if not channel_response.get('items'):
                raise ValueError("No channel found for authenticated user")
            
            channel = channel_response['items'][0]
            profile.channel_id = channel['id']
            profile.channel_name = channel['snippet']['title']
            profile.video_count = int(channel['statistics']['videoCount'])
            profile.is_authenticated = True
            profile.last_authenticated = datetime.now().isoformat()
            
            # Create output directory
            Path(profile.output_dir).mkdir(parents=True, exist_ok=True)
            
            self._save_profiles()
            
            print(f"✓ Authenticated '{profile_name}' -> {profile.channel_name}")
            print(f"  Channel ID: {profile.channel_id}")
            print(f"  Videos: {profile.video_count}")
            
            return True
            
        except Exception as e:
            print(f"✗ Authentication failed for '{profile_name}': {e}")
            profile.is_authenticated = False
            self._save_profiles()
            return False
    
    def authenticate_all_profiles(self) -> Dict[str, bool]:
        """Authenticate all profiles"""
        results = {}
        for profile_name in self.profiles:
            print(f"\n--- Authenticating {profile_name} ---")
            results[profile_name] = self.authenticate_profile(profile_name)
        return results
    
    def get_youtube_service(self, profile_name: str):
        """Get authenticated YouTube service for a profile"""
        if profile_name not in self.profiles:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        profile = self.profiles[profile_name]
        
        if not os.path.exists(profile.token_file):
            raise ValueError(f"Profile '{profile_name}' not authenticated. Run authenticate first.")
        
        with open(profile.token_file, 'rb') as token:
            creds = pickle.load(token)
        
        if not creds.valid:
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                with open(profile.token_file, 'wb') as token:
                    pickle.dump(creds, token)
            else:
                raise ValueError(f"Profile '{profile_name}' credentials expired. Re-authenticate.")
        
        return build('youtube', 'v3', credentials=creds)
    
    def list_profiles(self) -> List[Dict]:
        """List all channel profiles with status"""
        profiles_info = []
        for profile_name, profile in self.profiles.items():
            profiles_info.append({
                'profile_name': profile_name,
                'channel_name': profile.channel_name or 'Not authenticated',
                'channel_id': profile.channel_id or 'Unknown',
                'video_count': profile.video_count or 0,
                'is_authenticated': profile.is_authenticated,
                'last_authenticated': profile.last_authenticated,
                'output_dir': profile.output_dir
            })
        return profiles_info
    
    def remove_profile(self, profile_name: str) -> bool:
        """Remove a channel profile and its files"""
        if profile_name not in self.profiles:
            print(f"Profile '{profile_name}' not found")
            return False
        
        profile = self.profiles[profile_name]
        
        try:
            # Remove files
            if os.path.exists(profile.credentials_file):
                os.remove(profile.credentials_file)
            if os.path.exists(profile.token_file):
                os.remove(profile.token_file)
            
            # Remove from profiles
            del self.profiles[profile_name]
            self._save_profiles()
            
            print(f"✓ Removed profile '{profile_name}'")
            return True
            
        except Exception as e:
            print(f"✗ Error removing profile: {e}")
            return False
    
    def check_authentication_status(self, profile_name: str = None) -> Dict[str, bool]:
        """Check authentication status for profiles"""
        if profile_name:
            if profile_name not in self.profiles:
                return {profile_name: False}
            
            profile = self.profiles[profile_name]
            if not os.path.exists(profile.token_file):
                return {profile_name: False}
            
            try:
                with open(profile.token_file, 'rb') as token:
                    creds = pickle.load(token)
                return {profile_name: creds.valid}
            except:
                return {profile_name: False}
        
        # Check all profiles
        status = {}
        for name in self.profiles:
            status.update(self.check_authentication_status(name))
        
        return status
    
    def revoke_profile_token(self, profile_name: str) -> bool:
        """Revoke authentication token for a profile"""
        if profile_name not in self.profiles:
            print(f"Profile '{profile_name}' not found")
            return False
        
        profile = self.profiles[profile_name]
        
        try:
            if os.path.exists(profile.token_file):
                os.remove(profile.token_file)
                profile.is_authenticated = False
                profile.last_authenticated = None
                self._save_profiles()
                print(f"✓ Revoked token for '{profile_name}'")
                return True
            else:
                print(f"No token found for '{profile_name}'")
                return False
        except Exception as e:
            print(f"✗ Error revoking token: {e}")
            return False