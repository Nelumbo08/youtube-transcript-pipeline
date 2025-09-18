import os
import json
import pickle
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import logging

class OwnerAuthManager:
    """
    Enhanced authentication manager for channel owner access to private videos
    Supports multiple channel owners with individual OAuth credentials
    """
    
    def __init__(self, config_path: str = "multi_channel_owner_config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        self.scopes = [
            'https://www.googleapis.com/auth/youtube.readonly',
            'https://www.googleapis.com/auth/youtube.force-ssl',
            'https://www.googleapis.com/auth/youtube',
            'https://www.googleapis.com/auth/youtubepartner'
        ]
        
        # Setup directories
        self._setup_directories()
        self._setup_logging()
        
    def _load_config(self) -> dict:
        """Load configuration from YAML file"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        else:
            raise FileNotFoundError(f"Configuration file {self.config_path} not found")
    
    def _setup_directories(self):
        """Create necessary directories"""
        directories = ['credentials', 'tokens', 'private_transcripts', 'logs', 'qc_reports']
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
    
    def _setup_logging(self):
        """Setup logging for authentication and processing"""
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.FileHandler('logs/owner_auth.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def add_channel_owner(self, profile_name: str, owner_details: dict) -> bool:
        """Add a new channel owner profile"""
        try:
            # Validate required fields
            required_fields = ['owner_name', 'owner_email', 'channel_name', 'credentials_file']
            for field in required_fields:
                if field not in owner_details:
                    raise ValueError(f"Missing required field: {field}")
            
            # Setup profile paths
            if 'token_file' not in owner_details:
                owner_details['token_file'] = f"tokens/{profile_name}_token.json"
            if 'output_dir' not in owner_details:
                owner_details['output_dir'] = f"private_transcripts/{profile_name}"
            if 'content_types' not in owner_details:
                owner_details['content_types'] = ['private', 'unlisted']
            
            # Add to config
            if 'channel_owners' not in self.config:
                self.config['channel_owners'] = {}
            
            self.config['channel_owners'][profile_name] = owner_details
            
            # Save updated config
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False, indent=2)
            
            self.logger.info(f"Added channel owner profile: {profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding channel owner {profile_name}: {e}")
            return False
    
    def authenticate_owner(self, profile_name: str) -> bool:
        """Authenticate a channel owner for private video access"""
        if profile_name not in self.config['channel_owners']:
            self.logger.error(f"Profile {profile_name} not found")
            return False
        
        profile = self.config['channel_owners'][profile_name]
        
        try:
            creds = None
            
            # Load existing token
            if os.path.exists(profile['token_file']):
                with open(profile['token_file'], 'rb') as token:
                    creds = pickle.load(token)
            
            # Refresh or get new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    self.logger.info(f"Refreshing token for {profile_name}")
                    creds.refresh(Request())
                else:
                    self.logger.info(f"Starting OAuth flow for {profile_name}")
                    print(f"\\n🔐 AUTHENTICATION REQUIRED FOR: {profile['channel_name']}")
                    print(f"Channel Owner: {profile['owner_name']} ({profile['owner_email']})")
                    print(f"This will grant access to PRIVATE and DRAFT videos")
                    print(f"Please ensure the channel owner ({profile['owner_name']}) completes this authentication\\n")
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        profile['credentials_file'], self.scopes
                    )
                    creds = flow.run_local_server(
                        port=8080 + hash(profile_name) % 1000,  # Different port per profile
                        prompt='consent',
                        access_type='offline'
                    )
                
                # Save token
                with open(profile['token_file'], 'wb') as token:
                    pickle.dump(creds, token)
            
            # Verify access and get channel info
            youtube_service = build('youtube', 'v3', credentials=creds)
            
            # First try to get personal channel
            channel_response = youtube_service.channels().list(
                part="snippet,contentDetails,statistics",
                mine=True
            ).execute()
            
            # If no personal channel found, try to search for known Brand Account channels
            if not channel_response.get('items'):
                self.logger.info(f"No personal channel found for {profile_name}, searching for Brand Account channels...")
                
                try:
                    # Search for channels that might be Brand Accounts
                    search_queries = ["kumaturkishseriesinenglish", "Kuma Turkish Series in English"]
                    
                    for query in search_queries:
                        search_response = youtube_service.search().list(
                            part="snippet",
                            q=query,
                            type="channel",
                            maxResults=10
                        ).execute()
                        
                        for item in search_response.get('items', []):
                            channel_id = item['id']['channelId']
                            
                            # Try to get detailed info about this channel
                            try:
                                channel_details = youtube_service.channels().list(
                                    part="snippet,contentDetails,statistics",
                                    id=channel_id
                                ).execute()
                                
                                if channel_details.get('items'):
                                    channel = channel_details['items'][0]
                                    video_count = int(channel['statistics']['videoCount'])
                                    
                                    # Test if we can access its uploads playlist
                                    uploads_playlist = channel['contentDetails']['relatedPlaylists']['uploads']
                                    playlist_response = youtube_service.playlistItems().list(
                                        part="snippet",
                                        playlistId=uploads_playlist,
                                        maxResults=1
                                    ).execute()
                                    
                                    if playlist_response.get('items'):
                                        # Prioritize the exact channel we're looking for
                                        custom_url = channel.get('snippet', {}).get('customUrl', '')
                                        channel_title = channel['snippet']['title']
                                        
                                        if ('kumaturkishseriesinenglish' in custom_url.lower() or 
                                            'kuma - turkish series in english' in channel_title.lower()):
                                            self.logger.info(f"Found target channel: {channel_title} ({video_count} videos)")
                                            channel_response = channel_details
                                            break
                                        elif video_count > 100:
                                            self.logger.info(f"Found accessible Brand Account: {channel_title} ({video_count} videos)")
                                            channel_response = channel_details
                                            # Don't break here, continue looking for the exact match
                                        
                            except Exception as detail_error:
                                continue
                        
                        if channel_response.get('items'):
                            break
                    
                    if not channel_response.get('items'):
                        raise ValueError("No accessible channels found for authenticated user")
                
                except Exception as search_error:
                    self.logger.error(f"Error searching for Brand Account channels: {search_error}")
                    raise ValueError("No channel found for authenticated user")
            
            if not channel_response.get('items'):
                raise ValueError("No channel found for authenticated user")
            
            channel = channel_response['items'][0]
            
            # Update profile with channel info
            profile['channel_id'] = channel['id']
            profile['channel_name'] = channel['snippet']['title']
            profile['video_count'] = int(channel['statistics']['videoCount'])
            profile['last_authenticated'] = datetime.now().isoformat()
            profile['authenticated'] = True
            
            # Save updated config
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False, indent=2)
            
            # Create output directory
            Path(profile['output_dir']).mkdir(parents=True, exist_ok=True)
            
            self.logger.info(f"Successfully authenticated {profile_name} -> {channel['snippet']['title']}")
            
            # Test private video access
            self._test_private_access(youtube_service, profile_name)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Authentication failed for {profile_name}: {e}")
            return False
    
    def _test_private_access(self, youtube_service, profile_name: str):
        """Test if we can access private videos"""
        try:
            # Test private video search
            search_response = youtube_service.search().list(
                part="snippet",
                forMine=True,
                type="video",
                maxResults=5
            ).execute()
            
            videos_found = len(search_response.get('items', []))
            self.logger.info(f"Private access test for {profile_name}: {videos_found} videos accessible")
            
            # Check for private videos specifically
            if videos_found > 0:
                for video in search_response['items'][:3]:
                    video_id = video['id']['videoId']
                    
                    # Get video details including privacy status
                    video_details = youtube_service.videos().list(
                        part="status",
                        id=video_id
                    ).execute()
                    
                    if video_details.get('items'):
                        privacy = video_details['items'][0]['status']['privacyStatus']
                        title = video['snippet']['title']
                        self.logger.info(f"  Video: {title[:50]}... - Privacy: {privacy}")
            
        except Exception as e:
            self.logger.warning(f"Private access test failed for {profile_name}: {e}")
    
    def get_youtube_service(self, profile_name: str):
        """Get authenticated YouTube service for a profile"""
        if profile_name not in self.config['channel_owners']:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        profile = self.config['channel_owners'][profile_name]
        
        if not os.path.exists(profile['token_file']):
            raise ValueError(f"Profile '{profile_name}' not authenticated. Run authenticate first.")
        
        with open(profile['token_file'], 'rb') as token:
            creds = pickle.load(token)
        
        if not creds.valid:
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                with open(profile['token_file'], 'wb') as token:
                    pickle.dump(creds, token)
            else:
                raise ValueError(f"Profile '{profile_name}' credentials expired. Re-authenticate.")
        
        return build('youtube', 'v3', credentials=creds)
    
    def list_authenticated_owners(self) -> List[dict]:
        """List all authenticated channel owners"""
        authenticated_owners = []
        
        for profile_name, profile in self.config.get('channel_owners', {}).items():
            is_authenticated = self.check_authentication_status(profile_name)
            
            owner_info = {
                'profile_name': profile_name,
                'owner_name': profile.get('owner_name', 'Unknown'),
                'channel_name': profile.get('channel_name', 'Not authenticated'),
                'channel_id': profile.get('channel_id', 'Unknown'),
                'video_count': profile.get('video_count', 0),
                'content_types': profile.get('content_types', []),
                'is_authenticated': is_authenticated,
                'last_authenticated': profile.get('last_authenticated'),
                'output_dir': profile.get('output_dir')
            }
            
            authenticated_owners.append(owner_info)
        
        return authenticated_owners
    
    def check_authentication_status(self, profile_name: str) -> bool:
        """Check if a profile is authenticated"""
        if profile_name not in self.config['channel_owners']:
            return False
        
        profile = self.config['channel_owners'][profile_name]
        token_file = profile.get('token_file')
        
        if not token_file or not os.path.exists(token_file):
            return False
        
        try:
            with open(token_file, 'rb') as token:
                creds = pickle.load(token)
            return creds.valid or (creds.expired and creds.refresh_token)
        except:
            return False
    
    def revoke_owner_authentication(self, profile_name: str) -> bool:
        """Revoke authentication for a channel owner"""
        if profile_name not in self.config['channel_owners']:
            return False
        
        profile = self.config['channel_owners'][profile_name]
        
        try:
            if os.path.exists(profile['token_file']):
                os.remove(profile['token_file'])
                
            profile['authenticated'] = False
            profile['last_authenticated'] = None
            
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False, indent=2)
            
            self.logger.info(f"Revoked authentication for {profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error revoking authentication for {profile_name}: {e}")
            return False
    
    def get_private_video_candidates(self, profile_name: str, filters: dict = None) -> List[dict]:
        """Get list of private/draft videos for processing"""
        youtube_service = self.get_youtube_service(profile_name)
        profile = self.config['channel_owners'][profile_name]
        
        if filters is None:
            filters = self.config.get('private_video_settings', {}).get('filters', {})
        
        privacy_statuses = filters.get('privacy_status', ['private', 'unlisted'])
        max_results = filters.get('max_results', 50)
        
        candidates = []
        
        try:
            # For Brand Accounts, forMine=True often doesn't work, so we use a comprehensive approach
            self.logger.info(f"Starting comprehensive video discovery for {profile_name}...")
            
            # Get the channel ID for this profile
            profile = self.config['channel_owners'][profile_name]
            channel_id = profile.get('channel_id')
            
            all_video_ids = []
            
            if channel_id:
                # Method 1: Try forMine=True first (works for personal channels)
                try:
                    search_response = youtube_service.search().list(
                        part="snippet",
                        forMine=True,
                        type="video",
                        maxResults=max_results,
                        order="date"
                    ).execute()
                    
                    formine_videos = len(search_response.get('items', []))
                    if formine_videos > 0:
                        self.logger.info(f"forMine=True found {formine_videos} videos")
                        for item in search_response.get('items', []):
                            all_video_ids.append(item['id']['videoId'])
                    else:
                        self.logger.info(f"forMine=True found 0 videos (expected for Brand Accounts)")
                        
                except Exception as formine_error:
                    self.logger.warning(f"forMine=True failed: {formine_error}")
                
                # Method 2: Use comprehensive channel video discovery
                self.logger.info(f"Using comprehensive channel video discovery for Brand Account...")
                
                # Get channel details
                channel_details = youtube_service.channels().list(
                    part="contentDetails,statistics",
                    id=channel_id
                ).execute()
                
                if channel_details.get('items'):
                    channel = channel_details['items'][0]
                    total_videos = int(channel['statistics']['videoCount'])
                    uploads_playlist_id = channel['contentDetails']['relatedPlaylists']['uploads']
                    
                    self.logger.info(f"Channel has {total_videos} total videos")
                    self.logger.info(f"Using uploads playlist: {uploads_playlist_id}")
                    
                    # Get videos from uploads playlist (this gets public videos)
                    uploads_video_ids = []
                    next_page_token = None
                    pages_collected = 0
                    max_pages = 20  # Increase to get more videos
                    
                    while pages_collected < max_pages:
                        playlist_params = {
                            'part': 'contentDetails',
                            'playlistId': uploads_playlist_id,
                            'maxResults': 50
                        }
                        
                        if next_page_token:
                            playlist_params['pageToken'] = next_page_token
                        
                        playlist_response = youtube_service.playlistItems().list(**playlist_params).execute()
                        
                        items = playlist_response.get('items', [])
                        for item in items:
                            uploads_video_ids.append(item['contentDetails']['videoId'])
                        
                        next_page_token = playlist_response.get('nextPageToken')
                        pages_collected += 1
                        
                        if not next_page_token:
                            break
                    
                    self.logger.info(f"Uploads playlist contains {len(uploads_video_ids)} videos")
                    
                    # Method 3: Use search to find ALL channel videos (including private ones)
                    # This is the key method that can find private videos
                    try:
                        all_channel_videos = []
                        search_next_token = None
                        search_pages = 0
                        max_search_pages = 25  # Increase to find more videos
                        
                        while search_pages < max_search_pages:
                            search_params = {
                                'part': 'snippet',
                                'channelId': channel_id,
                                'type': 'video',
                                'maxResults': 50,
                                'order': 'date'
                            }
                            
                            if search_next_token:
                                search_params['pageToken'] = search_next_token
                            
                            channel_search = youtube_service.search().list(**search_params).execute()
                            
                            items = channel_search.get('items', [])
                            for item in items:
                                video_id = item['id']['videoId']
                                if video_id not in all_channel_videos:
                                    all_channel_videos.append(video_id)
                            
                            search_next_token = channel_search.get('nextPageToken')
                            search_pages += 1
                            
                            if not search_next_token:
                                break
                        
                        self.logger.info(f"Channel search found {len(all_channel_videos)} videos")
                        
                        # Combine all methods
                        all_video_ids.extend(uploads_video_ids)
                        all_video_ids.extend(all_channel_videos)
                        
                        # Remove duplicates while preserving order
                        seen = set()
                        unique_video_ids = []
                        for vid_id in all_video_ids:
                            if vid_id not in seen:
                                seen.add(vid_id)
                                unique_video_ids.append(vid_id)
                        
                        all_video_ids = unique_video_ids[:max_results * 2]  # Get more videos to analyze
                        
                        self.logger.info(f"Total unique videos found: {len(all_video_ids)}")
                        
                    except Exception as search_error:
                        self.logger.warning(f"Channel search failed: {search_error}")
                        # Fall back to uploads playlist only
                        all_video_ids = uploads_video_ids
                
                # Convert to search response format for compatibility
                search_response = {'items': []}
                for video_id in all_video_ids[:max_results]:
                    search_response['items'].append({
                        'id': {'videoId': video_id},
                        'snippet': {'title': 'Video from comprehensive search'}
                    })
            
            for item in search_response.get('items', []):
                video_id = item['id']['videoId']
                
                # Get detailed video information
                video_details = youtube_service.videos().list(
                    part="status,contentDetails,snippet",
                    id=video_id
                ).execute()
                
                if video_details.get('items'):
                    video = video_details['items'][0]
                    privacy_status = video['status']['privacyStatus']
                    
                    # Check if video matches our criteria
                    if privacy_status in privacy_statuses:
                        # Apply additional filters
                        if 'has_captions' in filters:
                            video_has_captions = video['contentDetails'].get('caption') == 'true'
                            if filters['has_captions'] != video_has_captions:
                                continue
                        
                        if filters.get('min_duration'):
                            # Parse duration and check minimum length
                            # YouTube duration format: PT#M#S
                            duration_str = video['contentDetails']['duration']
                            # Simple duration parsing (could be enhanced)
                            if 'M' in duration_str:
                                minutes = int(duration_str.split('PT')[1].split('M')[0])
                                if minutes * 60 < filters['min_duration']:
                                    continue
                        
                        candidate = {
                            'video_id': video_id,
                            'title': video['snippet']['title'],
                            'privacy_status': privacy_status,
                            'published_at': video['snippet']['publishedAt'],
                            'duration': video['contentDetails']['duration'],
                            'has_captions': video['contentDetails'].get('caption') == 'true',
                            'channel_id': video['snippet']['channelId'],
                            'profile_name': profile_name
                        }
                        
                        candidates.append(candidate)
            
            self.logger.info(f"Found {len(candidates)} private/draft video candidates for {profile_name}")
            return candidates
            
        except Exception as e:
            self.logger.error(f"Error getting private video candidates for {profile_name}: {e}")
            return []