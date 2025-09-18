import os
import yaml
from typing import List, Dict, Optional
from datetime import datetime
from googleapiclient.errors import HttpError
from tqdm import tqdm
import time

class VideoDiscovery:
    def __init__(self, youtube_service, config_path: str = "config.yaml"):
        self.youtube = youtube_service
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.max_results = int(os.getenv('MAX_RESULTS_PER_PAGE', 50))
        self.video_filters = self.config['video_filters']
        self.retry_config = self.config['retry']
    
    def get_channel_info(self) -> Dict:
        try:
            response = self.youtube.channels().list(
                part="snippet,contentDetails,statistics",
                mine=True
            ).execute()
            
            if not response.get('items'):
                raise ValueError("No channel found for authenticated user")
            
            channel = response['items'][0]
            return {
                'id': channel['id'],
                'title': channel['snippet']['title'],
                'uploads_playlist': channel['contentDetails']['relatedPlaylists']['uploads'],
                'video_count': channel['statistics']['videoCount']
            }
        except HttpError as e:
            print(f"Error fetching channel info: {e}")
            raise
    
    def fetch_user_videos(self, privacy_filter: Optional[List[str]] = None) -> List[Dict]:
        if privacy_filter is None:
            privacy_filter = self.video_filters['privacy_status']
        
        videos = []
        
        try:
            channel_info = self.get_channel_info()
            print(f"Fetching videos from channel: {channel_info['title']}")
            print(f"Total videos in channel: {channel_info['video_count']}")
            
            videos.extend(self._fetch_via_search(privacy_filter))
            
            uploads_playlist_id = channel_info['uploads_playlist']
            playlist_videos = self._fetch_via_playlist(uploads_playlist_id)
            
            for video in playlist_videos:
                if video['id'] not in [v['id'] for v in videos]:
                    videos.append(video)
            
            if self.video_filters.get('max_videos_per_run'):
                videos = videos[:self.video_filters['max_videos_per_run']]
            
            return videos
            
        except Exception as e:
            print(f"Error fetching videos: {e}")
            return videos
    
    def _fetch_via_search(self, privacy_filter: List[str]) -> List[Dict]:
        videos = []
        next_page_token = None
        
        print("Searching for user's videos...")
        
        while True:
            try:
                request = self.youtube.search().list(
                    part="snippet",
                    forMine=True,
                    type="video",
                    maxResults=self.max_results,
                    pageToken=next_page_token
                )
                
                response = self._execute_with_retry(request)
                
                for item in response.get('items', []):
                    video_id = item['id']['videoId']
                    video_details = self._get_video_details(video_id)
                    
                    if video_details and video_details['privacy_status'] in privacy_filter:
                        videos.append({
                            'id': video_id,
                            'title': item['snippet']['title'],
                            'description': item['snippet']['description'],
                            'published_at': item['snippet']['publishedAt'],
                            'channel_id': item['snippet']['channelId'],
                            'privacy_status': video_details['privacy_status'],
                            'duration': video_details.get('duration'),
                            'has_captions': False
                        })
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
                    
            except HttpError as e:
                print(f"Error during search: {e}")
                break
        
        return videos
    
    def _fetch_via_playlist(self, playlist_id: str) -> List[Dict]:
        videos = []
        next_page_token = None
        
        print(f"Fetching videos from uploads playlist...")
        
        with tqdm(desc="Fetching playlist items") as pbar:
            while True:
                try:
                    request = self.youtube.playlistItems().list(
                        part="snippet,status",
                        playlistId=playlist_id,
                        maxResults=self.max_results,
                        pageToken=next_page_token
                    )
                    
                    response = self._execute_with_retry(request)
                    
                    for item in response.get('items', []):
                        if item['status']['privacyStatus'] in self.video_filters['privacy_status']:
                            video_id = item['snippet']['resourceId']['videoId']
                            video_details = self._get_video_details(video_id)
                            
                            videos.append({
                                'id': video_id,
                                'title': item['snippet']['title'],
                                'description': item['snippet'].get('description', ''),
                                'published_at': item['snippet']['publishedAt'],
                                'channel_id': item['snippet']['channelId'],
                                'privacy_status': item['status']['privacyStatus'],
                                'duration': video_details.get('duration') if video_details else None,
                                'has_captions': False
                            })
                        
                        pbar.update(1)
                    
                    next_page_token = response.get('nextPageToken')
                    if not next_page_token:
                        break
                        
                except HttpError as e:
                    print(f"Error fetching playlist items: {e}")
                    break
        
        return videos
    
    def _get_video_details(self, video_id: str) -> Optional[Dict]:
        try:
            request = self.youtube.videos().list(
                part="status,contentDetails",
                id=video_id
            )
            
            response = self._execute_with_retry(request)
            
            if response.get('items'):
                item = response['items'][0]
                return {
                    'privacy_status': item['status']['privacyStatus'],
                    'duration': item['contentDetails']['duration'],
                    'has_caption': item['contentDetails'].get('caption', 'false') == 'true'
                }
            return None
            
        except HttpError as e:
            print(f"Error fetching video details for {video_id}: {e}")
            return None
    
    def _execute_with_retry(self, request):
        max_attempts = self.retry_config['max_attempts']
        delay = self.retry_config['delay_seconds']
        
        for attempt in range(max_attempts):
            try:
                return request.execute()
            except HttpError as e:
                if e.resp.status in [403, 429]:
                    if attempt < max_attempts - 1:
                        wait_time = delay * (2 ** attempt if self.retry_config['exponential_backoff'] else 1)
                        print(f"Rate limited. Waiting {wait_time} seconds...")
                        time.sleep(wait_time)
                    else:
                        raise
                else:
                    raise
    
    def filter_videos_by_date(self, videos: List[Dict], start_date: str = None, end_date: str = None) -> List[Dict]:
        filtered = videos
        
        if start_date:
            start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            filtered = [v for v in filtered if datetime.fromisoformat(v['published_at'].replace('Z', '+00:00')) >= start]
        
        if end_date:
            end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            filtered = [v for v in filtered if datetime.fromisoformat(v['published_at'].replace('Z', '+00:00')) <= end]
        
        return filtered