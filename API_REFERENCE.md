# API Reference Documentation

## 🎯 Overview

This technical reference covers the YouTube Data API v3 integration, authentication flows, data structures, and implementation details for the YouTube Transcript Pipeline. This guide is for developers who need to understand or modify the underlying API interactions.

---

## 🔑 YouTube Data API v3 Integration

### API Base Information
- **Base URL**: `https://www.googleapis.com/youtube/v3/`
- **Protocol**: HTTPS (required)
- **Authentication**: OAuth 2.0
- **Data Format**: JSON
- **Rate Limiting**: 10,000 units/day (default quota)

### Required Scopes
```python
SCOPES = [
    'https://www.googleapis.com/auth/youtube.readonly',        # Read-only access
    'https://www.googleapis.com/auth/youtube.force-ssl',       # Secure connections
    'https://www.googleapis.com/auth/youtube',                 # Full access
    'https://www.googleapis.com/auth/youtubepartner'          # Partner features
]
```

**Scope Breakdown**:
- `youtube.readonly` - Minimum required for public video access
- `youtube.force-ssl` - Required for private video access
- `youtube` - Required for channel management operations
- `youtubepartner` - Required for Content Manager features

---

## 🔐 Authentication Implementation

### OAuth 2.0 Flow

#### 1. Basic Authentication (`src/auth.py`)

```python
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

class YouTubeAuthenticator:
    def __init__(self, credentials_path, scopes):
        self.credentials_path = credentials_path
        self.scopes = scopes
        self.creds = None
        
    def authenticate(self):
        """Standard OAuth 2.0 flow for desktop applications"""
        if os.path.exists('token.json'):
            self.creds = Credentials.from_authorized_user_file('token.json', self.scopes)
            
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.scopes)
                self.creds = flow.run_local_server(port=0)
                
            # Save credentials for next run
            with open('token.json', 'w') as token:
                token.write(self.creds.to_json())
                
        return build('youtube', 'v3', credentials=self.creds)
```

#### 2. Multi-Channel Authentication (`src/multi_channel_auth.py`)

```python
class MultiChannelAuthManager:
    def __init__(self, config_path):
        self.config = self.load_config(config_path)
        self.profiles = {}
        
    def authenticate_profile(self, profile_name):
        """Profile-specific authentication with separate token storage"""
        profile = self.config['profiles'][profile_name]
        credentials_file = profile['credentials_file']
        token_file = f"tokens/{profile_name}_token.json"
        
        creds = None
        if os.path.exists(token_file):
            creds = Credentials.from_authorized_user_file(token_file, self.scopes)
            
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(credentials_file, self.scopes)
                creds = flow.run_local_server(port=0)
                
            with open(token_file, 'w') as token:
                token.write(creds.to_json())
                
        self.profiles[profile_name] = build('youtube', 'v3', credentials=creds)
        return self.profiles[profile_name]
```

#### 3. Owner Authentication (`src/owner_auth_manager.py`)

```python
class OwnerAuthManager:
    def __init__(self, config_path):
        self.config = self.load_owner_config(config_path)
        
    def authenticate_channel_owner(self, owner_profile):
        """Advanced authentication for channel owners with Brand Account support"""
        owner_config = self.config['channel_owners'][owner_profile]
        
        # Use owner-specific credentials
        credentials_file = owner_config['credentials_file']
        token_file = owner_config['token_file']
        
        # Enhanced scope for private video access
        enhanced_scopes = [
            'https://www.googleapis.com/auth/youtube.readonly',
            'https://www.googleapis.com/auth/youtube.force-ssl',
            'https://www.googleapis.com/auth/youtube',
            'https://www.googleapis.com/auth/youtubepartner'
        ]
        
        # Authentication with Brand Account detection
        service = self._authenticate_with_brand_account_support(
            credentials_file, token_file, enhanced_scopes)
            
        # Verify channel ownership
        self._verify_channel_ownership(service, owner_config['channel_id'])
        
        return service
        
    def _verify_channel_ownership(self, service, expected_channel_id):
        """Verify that authentication gives access to the expected channel"""
        try:
            request = service.channels().list(part='snippet', mine=True)
            response = request.execute()
            
            accessible_channels = [item['id'] for item in response.get('items', [])]
            
            if expected_channel_id not in accessible_channels:
                raise AuthenticationError(f"Channel {expected_channel_id} not accessible")
                
            return True
        except Exception as e:
            raise AuthenticationError(f"Channel verification failed: {e}")
```

---

## 🎬 Video Discovery API Calls

### Channel Video Enumeration

```python
def get_channel_videos(youtube_service, channel_id, privacy_filter=None):
    """Get all videos from a channel with privacy filtering"""
    
    # Method 1: Using search (public videos only)
    videos = []
    next_page_token = None
    
    while True:
        request = youtube_service.search().list(
            part='snippet',
            channelId=channel_id,
            type='video',
            maxResults=50,
            pageToken=next_page_token,
            order='date'  # Most recent first
        )
        
        response = request.execute()
        
        for item in response['items']:
            video_id = item['id']['videoId']
            
            # Get detailed video information including privacy status
            video_details = get_video_details(youtube_service, video_id)
            
            if privacy_filter and video_details['privacy_status'] not in privacy_filter:
                continue
                
            videos.append({
                'id': video_id,
                'title': item['snippet']['title'],
                'description': item['snippet']['description'],
                'published_at': item['snippet']['publishedAt'],
                'privacy_status': video_details['privacy_status']
            })
            
        next_page_token = response.get('nextPageToken')
        if not next_page_token:
            break
            
    return videos

def get_video_details(youtube_service, video_id):
    """Get detailed video information including privacy status"""
    request = youtube_service.videos().list(
        part='snippet,status,statistics',
        id=video_id
    )
    
    response = request.execute()
    
    if not response['items']:
        return None
        
    item = response['items'][0]
    return {
        'id': video_id,
        'title': item['snippet']['title'],
        'description': item['snippet']['description'],
        'privacy_status': item['status']['privacyStatus'],
        'upload_status': item['status']['uploadStatus'],
        'view_count': item['statistics'].get('viewCount', 0),
        'like_count': item['statistics'].get('likeCount', 0),
        'duration': item.get('contentDetails', {}).get('duration', '')
    }
```

### Private Video Discovery

```python
def get_private_videos(youtube_service, channel_id):
    """Get private videos using channel ownership authentication"""
    
    # Method 1: Using activities (requires owner authentication)
    try:
        request = youtube_service.activities().list(
            part='snippet,contentDetails',
            channelId=channel_id,
            maxResults=50,
            publishedAfter=(datetime.now() - timedelta(days=30)).isoformat() + 'Z'
        )
        
        response = request.execute()
        private_videos = []
        
        for item in response.get('items', []):
            if item['snippet']['type'] == 'upload':
                video_id = item['contentDetails']['upload']['videoId']
                video_details = get_video_details(youtube_service, video_id)
                
                if video_details and video_details['privacy_status'] in ['private', 'unlisted']:
                    private_videos.append(video_details)
                    
        return private_videos
        
    except HttpError as e:
        if e.resp.status == 403:
            print("Insufficient permissions for private video access")
            return []
        raise e

def get_draft_videos(youtube_service):
    """Get draft/scheduled videos (requires owner authentication)"""
    try:
        # Search for videos with uploadStatus = 'processed' but privacyStatus = 'private'
        # This often indicates draft content
        
        request = youtube_service.search().list(
            part='snippet',
            forMine=True,  # Only videos from authenticated account
            type='video',
            maxResults=50,
            order='date'
        )
        
        response = request.execute()
        draft_videos = []
        
        for item in response.get('items', []):
            video_id = item['id']['videoId']
            video_details = get_video_details(youtube_service, video_id)
            
            # Identify draft content by privacy status and upload status
            if (video_details and 
                video_details['privacy_status'] == 'private' and
                video_details['upload_status'] == 'processed'):
                
                draft_videos.append(video_details)
                
        return draft_videos
        
    except HttpError as e:
        print(f"Error accessing draft videos: {e}")
        return []
```

---

## 📋 Playlist API Operations

### Playlist Video Extraction

```python
def get_playlist_videos(youtube_service, playlist_id):
    """Extract all videos from a playlist"""
    videos = []
    next_page_token = None
    
    while True:
        try:
            request = youtube_service.playlistItems().list(
                part='snippet,contentDetails',
                playlistId=playlist_id,
                maxResults=50,
                pageToken=next_page_token
            )
            
            response = request.execute()
            
            for item in response['items']:
                video_id = item['contentDetails']['videoId']
                
                # Skip deleted/private videos that appear as "Deleted video" or "Private video"
                if 'Deleted video' in item['snippet']['title'] or 'Private video' in item['snippet']['title']:
                    continue
                    
                videos.append({
                    'id': video_id,
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'position': item['snippet']['position'],
                    'published_at': item['snippet']['publishedAt'],
                    'playlist_id': playlist_id
                })
                
            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break
                
        except HttpError as e:
            if e.resp.status == 404:
                print(f"Playlist {playlist_id} not found or not accessible")
                break
            raise e
            
    return videos

def get_channel_playlists(youtube_service, channel_id):
    """Get all playlists from a channel"""
    playlists = []
    next_page_token = None
    
    while True:
        request = youtube_service.playlists().list(
            part='snippet,contentDetails',
            channelId=channel_id,
            maxResults=50,
            pageToken=next_page_token
        )
        
        response = request.execute()
        
        for item in response['items']:
            playlists.append({
                'id': item['id'],
                'title': item['snippet']['title'],
                'description': item['snippet']['description'],
                'video_count': item['contentDetails']['itemCount'],
                'privacy_status': item['status'].get('privacyStatus', 'public')
            })
            
        next_page_token = response.get('nextPageToken')
        if not next_page_token:
            break
            
    return playlists
```

---

## 💬 Caption API Implementation

### Caption Detection

```python
def check_video_captions(youtube_service, video_id):
    """Check available captions for a video"""
    try:
        request = youtube_service.captions().list(
            part='snippet',
            videoId=video_id
        )
        
        response = request.execute()
        
        captions = []
        for item in response.get('items', []):
            captions.append({
                'id': item['id'],
                'language': item['snippet']['language'],
                'name': item['snippet']['name'],
                'is_auto_generated': item['snippet'].get('trackKind') == 'asr',
                'is_draft': item['snippet'].get('isDraft', False),
                'status': item['snippet'].get('status', 'serving')
            })
            
        return {
            'video_id': video_id,
            'has_captions': len(captions) > 0,
            'caption_count': len(captions),
            'captions': captions
        }
        
    except HttpError as e:
        if e.resp.status == 403:
            # May require edit permissions for some private videos
            return {
                'video_id': video_id,
                'has_captions': False,
                'error': 'Permission denied - may need edit permissions'
            }
        raise e
```

### Caption Download (Official API)

```python
def download_caption_official(youtube_service, caption_id, format='srt'):
    """Download captions using official YouTube API"""
    try:
        request = youtube_service.captions().download(
            id=caption_id,
            tfmt=format  # srt, vtt, ttml, sbv
        )
        
        # Execute download
        caption_content = request.execute()
        
        # Handle both bytes and string responses
        if isinstance(caption_content, bytes):
            caption_content = caption_content.decode('utf-8')
            
        return caption_content
        
    except HttpError as e:
        if e.resp.status == 403:
            print("Permission denied. User must have edit permissions for this video.")
            return None
        elif e.resp.status == 404:
            print("Caption not found or video not accessible.")
            return None
        else:
            print(f"Error downloading caption: {e}")
            return None
```

### Caption Download (Unofficial API Fallback)

```python
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound

def download_caption_unofficial(video_id, languages=['en']):
    """Fallback method using youtube-transcript-api"""
    try:
        # Get list of available transcripts
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        
        # Try to find transcript in preferred language
        transcript = None
        for lang in languages:
            try:
                transcript = transcript_list.find_transcript([lang])
                break
            except NoTranscriptFound:
                continue
                
        # Fallback to auto-generated if no manual transcript found
        if not transcript:
            try:
                transcript = transcript_list.find_generated_transcript(languages)
            except NoTranscriptFound:
                pass
                
        # Fallback to any available transcript
        if not transcript:
            available_transcripts = list(transcript_list)
            if available_transcripts:
                transcript = available_transcripts[0]
                
        if transcript:
            transcript_data = transcript.fetch()
            return {
                'video_id': video_id,
                'language': transcript.language,
                'language_code': transcript.language_code,
                'is_generated': transcript.is_generated,
                'transcript': transcript_data
            }
            
        return None
        
    except (TranscriptsDisabled, NoTranscriptFound) as e:
        print(f"No transcripts available for video {video_id}: {e}")
        return None
    except Exception as e:
        print(f"Error fetching transcript for video {video_id}: {e}")
        return None
```

---

## 🔄 Rate Limiting & Quota Management

### Quota Costs

| Operation | Quota Cost |
|-----------|------------|
| `videos.list` | 1 unit |
| `channels.list` | 1 unit |
| `search.list` | 100 units |
| `playlistItems.list` | 1 unit |
| `captions.list` | 50 units |
| `captions.download` | 200 units |

### Rate Limiting Implementation

```python
import time
from functools import wraps

def rate_limit(max_calls_per_minute=100):
    """Decorator to implement rate limiting"""
    min_interval = 60.0 / max_calls_per_minute
    last_called = [0.0]
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = min_interval - elapsed
            if left_to_wait > 0:
                time.sleep(left_to_wait)
            ret = func(*args, **kwargs)
            last_called[0] = time.time()
            return ret
        return wrapper
    return decorator

class QuotaManager:
    def __init__(self, daily_limit=10000):
        self.daily_limit = daily_limit
        self.quota_used = 0
        self.quota_reset_time = self._get_next_reset_time()
        
    def check_quota(self, cost):
        """Check if operation can be performed within quota"""
        if time.time() > self.quota_reset_time:
            self.quota_used = 0
            self.quota_reset_time = self._get_next_reset_time()
            
        if self.quota_used + cost > self.daily_limit:
            raise QuotaExceededError(f"Daily quota exceeded. Used: {self.quota_used}, Limit: {self.daily_limit}")
            
        return True
        
    def use_quota(self, cost):
        """Record quota usage"""
        self.quota_used += cost
        
    def _get_next_reset_time(self):
        """Calculate next quota reset (midnight PT)"""
        import datetime
        now = datetime.datetime.now()
        tomorrow = now + datetime.timedelta(days=1)
        return tomorrow.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()

# Usage example
quota_manager = QuotaManager()

@rate_limit(max_calls_per_minute=100)
def api_call_with_quota(youtube_service, operation, cost, *args, **kwargs):
    """Wrapper for API calls with quota management"""
    quota_manager.check_quota(cost)
    
    try:
        result = operation(*args, **kwargs)
        quota_manager.use_quota(cost)
        return result
    except HttpError as e:
        if e.resp.status == 403 and 'quotaExceeded' in str(e):
            raise QuotaExceededError("API quota exceeded")
        raise e
```

### Exponential Backoff

```python
import random

def exponential_backoff_retry(max_retries=3, base_delay=1.0):
    """Decorator for exponential backoff retry logic"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except HttpError as e:
                    if e.resp.status in [403, 429, 500, 502, 503, 504]:
                        if attempt < max_retries - 1:
                            # Calculate delay with jitter
                            delay = base_delay * (2 ** attempt) + random.uniform(0, 1)
                            print(f"Retry {attempt + 1}/{max_retries} after {delay:.2f}s delay")
                            time.sleep(delay)
                        else:
                            raise e
                    else:
                        # Don't retry for other HTTP errors
                        raise e
            return None
        return wrapper
    return decorator

# Usage
@exponential_backoff_retry(max_retries=3, base_delay=2.0)
def robust_api_call(youtube_service, operation, *args, **kwargs):
    """API call with automatic retry logic"""
    return operation(*args, **kwargs)
```

---

## 📊 Data Structures

### Video Object Structure

```python
{
    'id': 'dQw4w9WgXcQ',
    'title': 'Rick Astley - Never Gonna Give You Up',
    'description': 'Official video description...',
    'channel_id': 'UCuAXFkgsw1L7xaCfnd5JJOw',
    'channel_title': 'Rick Astley',
    'published_at': '2009-10-25T06:57:33Z',
    'duration': 'PT3M33S',  # ISO 8601 duration format
    'privacy_status': 'public',  # public, unlisted, private
    'upload_status': 'processed',  # processed, uploaded, failed
    'view_count': '1234567890',
    'like_count': '12345678',
    'comment_count': '123456',
    'tags': ['music', 'official', 'video'],
    'category_id': '10',  # Music category
    'default_language': 'en',
    'has_captions': True,
    'caption_info': {
        'caption_count': 2,
        'languages': ['en', 'es'],
        'auto_generated': True
    }
}
```

### Caption Object Structure

```python
{
    'video_id': 'dQw4w9WgXcQ',
    'caption_id': 'SwpmuhKNn_9r_NeKOwBbk12345678901234567890',
    'language': 'en',
    'language_code': 'en',
    'name': 'English (auto-generated)',
    'is_auto_generated': True,
    'is_draft': False,
    'status': 'serving',
    'last_updated': '2023-09-18T10:30:00Z',
    'transcript_data': [
        {
            'text': 'We\'re no strangers to love',
            'start': 0.0,
            'duration': 3.12
        },
        {
            'text': 'You know the rules and so do I',
            'start': 3.12,
            'duration': 2.88
        }
    ],
    'formats': {
        'srt': 'SubRip subtitle content...',
        'vtt': 'WebVTT content...',
        'txt': 'Plain text content...'
    }
}
```

### Playlist Object Structure

```python
{
    'id': 'PLQAzfqS-BsuAVJqUUd9FfGhGxfyGr1niB',
    'title': 'Kuma Episodes',
    'description': 'Turkish series episodes in English',
    'channel_id': 'UCfl5FB9RPyr3BOHiR1I9enA',
    'channel_title': 'Kuma - Turkish Series in English',
    'privacy_status': 'public',
    'video_count': 23,
    'created_at': '2024-01-15T08:00:00Z',
    'updated_at': '2024-09-18T12:00:00Z',
    'videos': [
        {
            'video_id': 'abc123',
            'title': 'Episode 1',
            'position': 1,
            'added_at': '2024-01-15T08:00:00Z'
        }
    ]
}
```

---

## ⚠️ Error Handling

### Common HTTP Error Codes

```python
from googleapiclient.errors import HttpError

def handle_youtube_api_errors(func):
    """Decorator for standardized YouTube API error handling"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except HttpError as e:
            error_code = e.resp.status
            error_content = e.content.decode('utf-8')
            
            if error_code == 400:
                raise APIError("Bad Request - Invalid parameters")
            elif error_code == 401:
                raise AuthenticationError("Unauthorized - Invalid or expired credentials")
            elif error_code == 403:
                if 'quotaExceeded' in error_content:
                    raise QuotaExceededError("API quota exceeded")
                elif 'forbidden' in error_content.lower():
                    raise PermissionError("Insufficient permissions for this resource")
                else:
                    raise APIError(f"Forbidden - {error_content}")
            elif error_code == 404:
                raise NotFoundError("Resource not found")
            elif error_code == 429:
                raise RateLimitError("Rate limit exceeded")
            elif error_code >= 500:
                raise ServerError(f"YouTube API server error: {error_code}")
            else:
                raise APIError(f"Unexpected API error: {error_code} - {error_content}")
        except Exception as e:
            # Handle non-HTTP errors (network, etc.)
            raise APIError(f"API call failed: {str(e)}")
    return wrapper

# Custom exception classes
class APIError(Exception):
    pass

class AuthenticationError(APIError):
    pass

class QuotaExceededError(APIError):
    pass

class PermissionError(APIError):
    pass

class NotFoundError(APIError):
    pass

class RateLimitError(APIError):
    pass

class ServerError(APIError):
    pass
```

### Retry Logic for Specific Errors

```python
def smart_retry(max_retries=3):
    """Intelligent retry logic based on error type"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except HttpError as e:
                    error_code = e.resp.status
                    
                    # Don't retry authentication or permission errors
                    if error_code in [401, 403]:
                        if 'quotaExceeded' not in str(e):
                            raise e
                    
                    # Don't retry client errors (except rate limiting)
                    if 400 <= error_code < 500 and error_code != 429:
                        raise e
                    
                    # Retry server errors and rate limiting
                    if error_code in [429, 500, 502, 503, 504] or 'quotaExceeded' in str(e):
                        if attempt < max_retries - 1:
                            # Special handling for quota exceeded
                            if 'quotaExceeded' in str(e):
                                delay = 3600  # Wait 1 hour for quota reset
                            elif error_code == 429:
                                delay = 60    # Wait 1 minute for rate limit
                            else:
                                delay = 2 ** attempt  # Exponential backoff for server errors
                                
                            print(f"Retrying in {delay} seconds (attempt {attempt + 1}/{max_retries})")
                            time.sleep(delay)
                        else:
                            raise e
                    else:
                        raise e
        return wrapper
    return decorator
```

---

## 🔍 Brand Account Detection

### Brand Account vs Personal Channel

```python
def detect_brand_account(youtube_service):
    """Detect if authenticated account is a Brand Account"""
    try:
        # Get channel information
        request = youtube_service.channels().list(part='snippet,brandingSettings', mine=True)
        response = request.execute()
        
        if not response['items']:
            return None
            
        channel = response['items'][0]
        
        # Brand Account indicators
        brand_indicators = {
            'is_brand_account': False,
            'channel_id': channel['id'],
            'channel_title': channel['snippet']['title'],
            'custom_url': channel['snippet'].get('customUrl', ''),
            'brand_name': None
        }
        
        # Check for Brand Account characteristics
        branding_settings = channel.get('brandingSettings', {})
        
        # Brand Accounts often have different naming patterns
        if 'channel' in branding_settings:
            brand_name = branding_settings['channel'].get('title')
            if brand_name and brand_name != channel['snippet']['title']:
                brand_indicators['is_brand_account'] = True
                brand_indicators['brand_name'] = brand_name
                
        # Additional Brand Account detection
        snippet = channel['snippet']
        
        # Brand Accounts typically don't have profile images linked to Google+ profiles
        if 'thumbnails' in snippet:
            thumbnail_url = snippet['thumbnails'].get('default', {}).get('url', '')
            if 'yt3.ggpht.com' in thumbnail_url:
                # This pattern often indicates Brand Account
                brand_indicators['is_brand_account'] = True
                
        return brand_indicators
        
    except HttpError as e:
        print(f"Error detecting Brand Account: {e}")
        return None

def verify_channel_access(youtube_service, expected_channel_id):
    """Verify access to specific channel and detect account type"""
    try:
        # Method 1: Check direct channel access
        request = youtube_service.channels().list(part='snippet', id=expected_channel_id)
        response = request.execute()
        
        if response['items']:
            channel = response['items'][0]
            return {
                'has_access': True,
                'access_type': 'direct',
                'channel_title': channel['snippet']['title']
            }
            
        # Method 2: Check through 'mine=True' (for owned channels)
        request = youtube_service.channels().list(part='snippet', mine=True)
        response = request.execute()
        
        owned_channels = [item['id'] for item in response.get('items', [])]
        
        if expected_channel_id in owned_channels:
            return {
                'has_access': True,
                'access_type': 'owner',
                'channel_title': next(item['snippet']['title'] for item in response['items'] 
                                    if item['id'] == expected_channel_id)
            }
            
        # Method 3: Check managed channels (for Content Manager accounts)
        try:
            request = youtube_service.channels().list(
                part='snippet',
                managedByMe=True,
                maxResults=50
            )
            response = request.execute()
            
            managed_channels = [item['id'] for item in response.get('items', [])]
            
            if expected_channel_id in managed_channels:
                return {
                    'has_access': True,
                    'access_type': 'managed',
                    'channel_title': next(item['snippet']['title'] for item in response['items'] 
                                        if item['id'] == expected_channel_id)
                }
        except HttpError as e:
            # managedByMe requires Content Manager account
            pass
            
        return {
            'has_access': False,
            'access_type': None,
            'error': 'Channel not accessible with current authentication'
        }
        
    except HttpError as e:
        return {
            'has_access': False,
            'access_type': None,
            'error': f'Access verification failed: {e}'
        }
```

---

## 📈 Performance Optimization

### Batch Operations

```python
def batch_video_details(youtube_service, video_ids, batch_size=50):
    """Get video details in batches for efficiency"""
    all_videos = []
    
    for i in range(0, len(video_ids), batch_size):
        batch_ids = video_ids[i:i + batch_size]
        
        request = youtube_service.videos().list(
            part='snippet,status,statistics,contentDetails',
            id=','.join(batch_ids)  # Comma-separated IDs
        )
        
        response = request.execute()
        
        for item in response['items']:
            video_data = {
                'id': item['id'],
                'title': item['snippet']['title'],
                'privacy_status': item['status']['privacyStatus'],
                'view_count': item['statistics'].get('viewCount', 0),
                'duration': item['contentDetails']['duration']
            }
            all_videos.append(video_data)
            
        # Rate limiting between batches
        time.sleep(0.1)
        
    return all_videos

def concurrent_caption_check(youtube_service, video_ids, max_workers=5):
    """Check captions for multiple videos concurrently"""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    def check_single_video(video_id):
        return check_video_captions(youtube_service, video_id)
    
    results = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_video = {
            executor.submit(check_single_video, video_id): video_id 
            for video_id in video_ids
        }
        
        # Collect results as they complete
        for future in as_completed(future_to_video):
            video_id = future_to_video[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                print(f"Error checking captions for {video_id}: {e}")
                results.append({
                    'video_id': video_id,
                    'has_captions': False,
                    'error': str(e)
                })
                
    return results
```

### Caching Strategy

```python
import json
import hashlib
from datetime import datetime, timedelta

class APICache:
    def __init__(self, cache_dir='cache', ttl_seconds=3600):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.ttl = timedelta(seconds=ttl_seconds)
        
    def _get_cache_key(self, endpoint, params):
        """Generate cache key from endpoint and parameters"""
        key_string = f"{endpoint}_{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(key_string.encode()).hexdigest()
        
    def get(self, endpoint, params):
        """Get cached response if available and not expired"""
        cache_key = self._get_cache_key(endpoint, params)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        if cache_file.exists():
            with open(cache_file, 'r') as f:
                cached_data = json.load(f)
                
            cached_time = datetime.fromisoformat(cached_data['timestamp'])
            if datetime.now() - cached_time < self.ttl:
                return cached_data['data']
                
        return None
        
    def set(self, endpoint, params, data):
        """Cache API response"""
        cache_key = self._get_cache_key(endpoint, params)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        cached_data = {
            'timestamp': datetime.now().isoformat(),
            'data': data
        }
        
        with open(cache_file, 'w') as f:
            json.dump(cached_data, f, indent=2)

# Usage with caching
cache = APICache(ttl_seconds=1800)  # 30 minute cache

def cached_api_call(youtube_service, endpoint, **params):
    """API call with caching"""
    # Check cache first
    cached_result = cache.get(endpoint, params)
    if cached_result:
        return cached_result
        
    # Make API call
    if endpoint == 'videos.list':
        request = youtube_service.videos().list(**params)
    elif endpoint == 'channels.list':
        request = youtube_service.channels().list(**params)
    # Add other endpoints as needed
    
    response = request.execute()
    
    # Cache the result
    cache.set(endpoint, params, response)
    
    return response
```

---

## 📋 Testing & Debugging

### API Testing Framework

```python
import unittest
from unittest.mock import Mock, patch

class YouTubeAPITest(unittest.TestCase):
    def setUp(self):
        self.mock_service = Mock()
        self.video_id = 'test_video_id'
        
    def test_get_video_details(self):
        """Test video details retrieval"""
        # Mock API response
        mock_response = {
            'items': [{
                'id': self.video_id,
                'snippet': {
                    'title': 'Test Video',
                    'description': 'Test Description'
                },
                'status': {
                    'privacyStatus': 'public'
                }
            }]
        }
        
        self.mock_service.videos().list().execute.return_value = mock_response
        
        # Test function
        result = get_video_details(self.mock_service, self.video_id)
        
        # Assertions
        self.assertEqual(result['id'], self.video_id)
        self.assertEqual(result['title'], 'Test Video')
        self.assertEqual(result['privacy_status'], 'public')
        
    def test_caption_check_no_captions(self):
        """Test caption check for video without captions"""
        mock_response = {'items': []}
        self.mock_service.captions().list().execute.return_value = mock_response
        
        result = check_video_captions(self.mock_service, self.video_id)
        
        self.assertFalse(result['has_captions'])
        self.assertEqual(result['caption_count'], 0)

# Debug utilities
def debug_api_response(response, title="API Response"):
    """Pretty print API response for debugging"""
    print(f"\n=== {title} ===")
    print(json.dumps(response, indent=2, ensure_ascii=False))
    print("=" * (len(title) + 8))

def trace_api_calls(youtube_service):
    """Add logging to API calls for debugging"""
    original_execute = youtube_service._http.request
    
    def logged_execute(uri, method='GET', body=None, headers=None, **kwargs):
        print(f"API Call: {method} {uri}")
        if body:
            print(f"Body: {body}")
        
        response = original_execute(uri, method, body, headers, **kwargs)
        print(f"Response Status: {response[0]['status']}")
        
        return response
    
    youtube_service._http.request = logged_execute
    return youtube_service
```

---

**API Reference Complete!** 🔧

This comprehensive guide covers all technical aspects of the YouTube Data API v3 integration in the YouTube Transcript Pipeline. For implementation details, refer to the source code files and configuration guides.