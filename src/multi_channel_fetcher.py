import os
import json
import time
from typing import Dict, List, Optional, Union, Any
from datetime import datetime
from pathlib import Path
from tqdm import tqdm
from googleapiclient.errors import HttpError

from .multi_channel_auth import MultiChannelAuthManager, ChannelProfile
from .caption_manager import CaptionManager
from .storage_manager import StorageManager

class MultiChannelContentFetcher:
    """Unified fetcher for videos, playlists, and transcripts across multiple channels"""
    
    def __init__(self, auth_manager: MultiChannelAuthManager):
        self.auth_manager = auth_manager
        self.results = {}
    
    def fetch_all_videos(self, profile_names: Optional[List[str]] = None, 
                        privacy_filter: List[str] = None, limit: int = None) -> Dict[str, Any]:
        """Fetch videos from multiple channels"""
        if profile_names is None:
            profile_names = list(self.auth_manager.profiles.keys())
        
        if privacy_filter is None:
            privacy_filter = ['private', 'unlisted', 'public']
        
        results = {}
        
        for profile_name in profile_names:
            if not self.auth_manager.check_authentication_status(profile_name).get(profile_name, False):
                print(f"⚠️  Profile '{profile_name}' not authenticated. Skipping...")
                continue
            
            print(f"\n📹 Fetching videos from {profile_name}...")
            
            try:
                youtube_service = self.auth_manager.get_youtube_service(profile_name)
                profile = self.auth_manager.profiles[profile_name]
                
                # Get all channels (owned + managed)
                all_channels = self._get_all_accessible_channels(youtube_service)
                
                if not all_channels:
                    print(f"❌ No channels found for {profile_name}")
                    continue
                
                # Process videos from all accessible channels
                all_videos = []
                channel_info_list = []
                
                for channel in all_channels:
                    uploads_playlist_id = channel['contentDetails']['relatedPlaylists']['uploads']
                    
                    channel_videos = self._fetch_channel_videos(
                        youtube_service, uploads_playlist_id, privacy_filter, limit
                    )
                    
                    # Add channel context to each video
                    for video in channel_videos:
                        video['source_channel_id'] = channel['id']
                        video['source_channel_name'] = channel['snippet']['title']
                    
                    all_videos.extend(channel_videos)
                    
                    channel_info_list.append({
                        'id': channel['id'],
                        'name': channel['snippet']['title'],
                        'video_count': channel['statistics']['videoCount'],
                        'videos_found': len(channel_videos)
                    })
                
                videos = all_videos
                
                results[profile_name] = {
                    'channels_info': channel_info_list,
                    'total_channels': len(all_channels),
                    'videos': videos,
                    'total_found': len(videos)
                }
                
                print(f"✅ Found {len(videos)} videos for {profile_name}")
                
            except Exception as e:
                print(f"❌ Error fetching videos for {profile_name}: {e}")
                results[profile_name] = {'error': str(e)}
        
        return results
    
    def fetch_all_playlists(self, profile_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """Fetch playlists from multiple channels"""
        if profile_names is None:
            profile_names = list(self.auth_manager.profiles.keys())
        
        results = {}
        
        for profile_name in profile_names:
            if not self.auth_manager.check_authentication_status(profile_name).get(profile_name, False):
                print(f"⚠️  Profile '{profile_name}' not authenticated. Skipping...")
                continue
            
            print(f"\n📋 Fetching playlists from {profile_name}...")
            
            try:
                youtube_service = self.auth_manager.get_youtube_service(profile_name)
                
                playlists = self._fetch_channel_playlists(youtube_service)
                
                results[profile_name] = {
                    'playlists': playlists,
                    'total_found': len(playlists)
                }
                
                print(f"✅ Found {len(playlists)} playlists for {profile_name}")
                
            except Exception as e:
                print(f"❌ Error fetching playlists for {profile_name}: {e}")
                results[profile_name] = {'error': str(e)}
        
        return results
    
    def fetch_playlist_videos(self, playlist_id: str, profile_name: str, 
                             limit: int = None) -> Dict[str, Any]:
        """Fetch videos from a specific playlist"""
        if not self.auth_manager.check_authentication_status(profile_name).get(profile_name, False):
            return {'error': f"Profile '{profile_name}' not authenticated"}
        
        try:
            youtube_service = self.auth_manager.get_youtube_service(profile_name)
            videos = self._fetch_playlist_items(youtube_service, playlist_id, limit)
            
            return {
                'playlist_id': playlist_id,
                'profile_name': profile_name,
                'videos': videos,
                'total_found': len(videos)
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def fetch_all_transcripts(self, profile_names: Optional[List[str]] = None,
                             privacy_filter: List[str] = None, limit: int = None,
                             skip_existing: bool = True) -> Dict[str, Any]:
        """Fetch transcripts from multiple channels"""
        # First fetch all videos
        videos_data = self.fetch_all_videos(profile_names, privacy_filter, limit)
        
        transcript_results = {}
        
        for profile_name, data in videos_data.items():
            if 'error' in data:
                transcript_results[profile_name] = data
                continue
            
            videos = data.get('videos', [])
            if not videos:
                transcript_results[profile_name] = {'message': 'No videos found'}
                continue
            
            print(f"\n📝 Processing transcripts for {profile_name}...")
            
            try:
                youtube_service = self.auth_manager.get_youtube_service(profile_name)
                profile = self.auth_manager.profiles[profile_name]
                
                # Initialize caption manager and storage for this profile
                caption_manager = CaptionManager(youtube_service)
                storage_manager = StorageManager()
                storage_manager.transcripts_dir = profile.output_dir
                
                # Check for captions
                videos_with_captions = caption_manager.check_videos_for_captions(videos)
                
                # Filter videos that have captions
                videos_to_process = []
                for video in videos_with_captions:
                    if video['has_captions']:
                        if skip_existing and storage_manager.check_if_transcript_exists(video['id']):
                            continue
                        videos_to_process.append(video)
                
                if not videos_to_process:
                    transcript_results[profile_name] = {'message': 'No videos with captions to process'}
                    continue
                
                # Download transcripts
                success_count = 0
                failed_count = 0
                
                for video in tqdm(videos_to_process, desc=f"Downloading transcripts for {profile_name}"):
                    try:
                        storage_manager.save_video_info(video)
                        
                        transcript = caption_manager.download_video_transcript(video)
                        
                        if transcript:
                            file_path = storage_manager.save_transcript(video, transcript)
                            storage_manager.log_processing(video['id'], 'download', 'success', 
                                                         f"Saved to {file_path}")
                            success_count += 1
                        else:
                            storage_manager.log_processing(video['id'], 'download', 'failed', 
                                                         "No transcript available")
                            failed_count += 1
                    
                    except Exception as e:
                        storage_manager.log_processing(video['id'], 'download', 'error', str(e))
                        failed_count += 1
                        print(f"Error processing {video['title']}: {e}")
                
                transcript_results[profile_name] = {
                    'channel_info': data['channel_info'],
                    'total_videos': len(videos),
                    'videos_with_captions': len(videos_to_process),
                    'success_count': success_count,
                    'failed_count': failed_count,
                    'output_dir': profile.output_dir
                }
                
                print(f"✅ {profile_name}: {success_count} successful, {failed_count} failed")
                
            except Exception as e:
                print(f"❌ Error processing transcripts for {profile_name}: {e}")
                transcript_results[profile_name] = {'error': str(e)}
        
        return transcript_results
    
    def search_videos_across_channels(self, query: str, profile_names: Optional[List[str]] = None,
                                     max_results: int = 50) -> Dict[str, Any]:
        """Search for videos across multiple channels"""
        if profile_names is None:
            profile_names = list(self.auth_manager.profiles.keys())
        
        results = {}
        
        for profile_name in profile_names:
            if not self.auth_manager.check_authentication_status(profile_name).get(profile_name, False):
                continue
            
            try:
                youtube_service = self.auth_manager.get_youtube_service(profile_name)
                
                search_response = youtube_service.search().list(
                    part="snippet",
                    forMine=True,
                    type="video",
                    q=query,
                    maxResults=max_results
                ).execute()
                
                videos = []
                for item in search_response.get('items', []):
                    videos.append({
                        'video_id': item['id']['videoId'],
                        'title': item['snippet']['title'],
                        'description': item['snippet']['description'],
                        'published_at': item['snippet']['publishedAt'],
                        'thumbnail': item['snippet']['thumbnails']['default']['url']
                    })
                
                results[profile_name] = {
                    'query': query,
                    'videos': videos,
                    'total_found': len(videos)
                }
                
            except Exception as e:
                results[profile_name] = {'error': str(e)}
        
        return results
    
    def get_channel_statistics(self, profile_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """Get comprehensive statistics for channels"""
        if profile_names is None:
            profile_names = list(self.auth_manager.profiles.keys())
        
        results = {}
        
        for profile_name in profile_names:
            if not self.auth_manager.check_authentication_status(profile_name).get(profile_name, False):
                continue
            
            try:
                youtube_service = self.auth_manager.get_youtube_service(profile_name)
                profile = self.auth_manager.profiles[profile_name]
                
                # Get channel statistics
                channel_response = youtube_service.channels().list(
                    part="snippet,contentDetails,statistics",
                    mine=True
                ).execute()
                
                if channel_response.get('items'):
                    channel = channel_response['items'][0]
                    stats = channel['statistics']
                    
                    # Get storage statistics if available
                    storage_stats = {}
                    try:
                        storage_manager = StorageManager()
                        storage_manager.transcripts_dir = profile.output_dir
                        storage_stats = storage_manager.get_statistics()
                    except:
                        pass
                    
                    results[profile_name] = {
                        'channel_info': {
                            'name': channel['snippet']['title'],
                            'id': channel['id'],
                            'description': channel['snippet']['description'][:200] + '...',
                            'published_at': channel['snippet']['publishedAt']
                        },
                        'youtube_stats': {
                            'video_count': int(stats.get('videoCount', 0)),
                            'subscriber_count': int(stats.get('subscriberCount', 0)),
                            'view_count': int(stats.get('viewCount', 0))
                        },
                        'local_stats': storage_stats,
                        'output_dir': profile.output_dir
                    }
                
            except Exception as e:
                results[profile_name] = {'error': str(e)}
        
        return results
    
    def _fetch_channel_videos(self, youtube_service, uploads_playlist_id: str,
                             privacy_filter: List[str], limit: int = None) -> List[Dict]:
        """Fetch videos from uploads playlist"""
        videos = []
        next_page_token = None
        fetched_count = 0
        
        while True:
            try:
                request = youtube_service.playlistItems().list(
                    part="snippet,status",
                    playlistId=uploads_playlist_id,
                    maxResults=min(50, limit - fetched_count if limit else 50),
                    pageToken=next_page_token
                )
                
                response = request.execute()
                
                for item in response.get('items', []):
                    if item['status']['privacyStatus'] in privacy_filter:
                        video_id = item['snippet']['resourceId']['videoId']
                        
                        videos.append({
                            'id': video_id,
                            'title': item['snippet']['title'],
                            'description': item['snippet'].get('description', ''),
                            'published_at': item['snippet']['publishedAt'],
                            'channel_id': item['snippet']['channelId'],
                            'privacy_status': item['status']['privacyStatus'],
                            'has_captions': False  # Will be checked later
                        })
                        
                        fetched_count += 1
                        if limit and fetched_count >= limit:
                            return videos
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
                    
            except HttpError as e:
                print(f"Error fetching videos: {e}")
                break
        
        return videos
    
    def _fetch_channel_playlists(self, youtube_service) -> List[Dict]:
        """Fetch all playlists for a channel"""
        playlists = []
        next_page_token = None
        
        while True:
            try:
                request = youtube_service.playlists().list(
                    part="snippet,contentDetails",
                    mine=True,
                    maxResults=50,
                    pageToken=next_page_token
                )
                
                response = request.execute()
                
                for item in response.get('items', []):
                    playlists.append({
                        'id': item['id'],
                        'title': item['snippet']['title'],
                        'description': item['snippet'].get('description', ''),
                        'published_at': item['snippet']['publishedAt'],
                        'video_count': item['contentDetails']['itemCount']
                    })
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
                    
            except HttpError as e:
                print(f"Error fetching playlists: {e}")
                break
        
        return playlists
    
    def _fetch_playlist_items(self, youtube_service, playlist_id: str, 
                             limit: int = None) -> List[Dict]:
        """Fetch videos from a specific playlist"""
        videos = []
        next_page_token = None
        fetched_count = 0
        
        while True:
            try:
                request = youtube_service.playlistItems().list(
                    part="snippet",
                    playlistId=playlist_id,
                    maxResults=min(50, limit - fetched_count if limit else 50),
                    pageToken=next_page_token
                )
                
                response = request.execute()
                
                for item in response.get('items', []):
                    video_id = item['snippet']['resourceId']['videoId']
                    
                    videos.append({
                        'id': video_id,
                        'title': item['snippet']['title'],
                        'description': item['snippet'].get('description', ''),
                        'published_at': item['snippet']['publishedAt'],
                        'position': item['snippet']['position']
                    })
                    
                    fetched_count += 1
                    if limit and fetched_count >= limit:
                        return videos
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
                    
            except HttpError as e:
                print(f"Error fetching playlist items: {e}")
                break
        
        return videos
    
    def _get_all_accessible_channels(self, youtube_service) -> List[Dict]:
        """Get all channels the user owns or has access to"""
        all_channels = []
        
        # Get owned channels (mine=True)
        try:
            owned_response = youtube_service.channels().list(
                part="snippet,contentDetails,statistics",
                mine=True
            ).execute()
            
            owned_channels = owned_response.get('items', [])
            for channel in owned_channels:
                channel['access_type'] = 'owned'
            all_channels.extend(owned_channels)
            
            print(f"Found {len(owned_channels)} owned channels")
            
        except HttpError as e:
            print(f"Error getting owned channels: {e}")
        
        # Try direct channel ID access (for channels we have manager access to)
        # Load channel IDs from configuration
        managed_channel_ids = self._get_managed_channel_ids()
        
        if managed_channel_ids:
            print(f"Testing access to {len(managed_channel_ids)} configured managed channels...")
            
            for channel_id in managed_channel_ids:
                try:
                    # Test direct access to specific channel
                    channel_response = youtube_service.channels().list(
                        part="snippet,contentDetails,statistics",
                        id=channel_id
                    ).execute()
                    
                    if channel_response.get('items'):
                        channel = channel_response['items'][0]
                        
                        # Test if we can access videos from this channel
                        try:
                            videos_response = youtube_service.search().list(
                                part="snippet",
                                channelId=channel_id,
                                maxResults=1,
                                type="video"
                            ).execute()
                            
                            # If we can search videos, we likely have some level of access
                            channel['access_type'] = 'managed_direct'
                            all_channels.append(channel)
                            print(f"✅ Access confirmed for: {channel['snippet']['title']}")
                            
                        except HttpError as search_error:
                            # Can get channel info but not search - limited access
                            channel['access_type'] = 'limited_access'
                            all_channels.append(channel)
                            print(f"⚠️  Limited access to: {channel['snippet']['title']} - {search_error}")
                            
                except HttpError as e:
                    print(f"❌ Cannot access channel {channel_id}: {e}")
        
        # Alternative: Try to find channels through uploads/activities
        if len(all_channels) <= 1:  # Only found personal channel or none
            all_channels.extend(self._discover_channels_via_activities(youtube_service))
        
        # Print summary of found channels
        if all_channels:
            print(f"\n📺 Total accessible channels: {len(all_channels)}")
            for i, channel in enumerate(all_channels, 1):
                access_type = channel.get('access_type', 'unknown')
                video_count = channel['statistics'].get('videoCount', 0)
                print(f"  {i}. {channel['snippet']['title']} ({access_type}) - {video_count} videos")
        else:
            print("❌ No accessible channels found")
            print("💡 Consider adding managed channel IDs to configuration")
        
        return all_channels
    
    def _get_managed_channel_ids(self) -> List[str]:
        """Get list of managed channel IDs from configuration"""
        # This can be loaded from config file, environment variables, or database
        # For now, return empty list - user can configure this
        
        # Check if there's a managed channels config file
        import os
        config_file = "managed_channels.txt"
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    channel_ids = [line.strip() for line in f if line.strip() and not line.startswith('#')]
                print(f"Loaded {len(channel_ids)} managed channel IDs from {config_file}")
                return channel_ids
            except Exception as e:
                print(f"Error reading {config_file}: {e}")
        
        return []
    
    def _discover_channels_via_activities(self, youtube_service) -> List[Dict]:
        """Try to discover accessible channels through activities"""
        discovered_channels = []
        
        try:
            # Check recent activities to find channels we might have access to
            activities_response = youtube_service.activities().list(
                part="snippet,contentDetails",
                mine=True,
                maxResults=20
            ).execute()
            
            channel_ids_found = set()
            for activity in activities_response.get('items', []):
                # Extract channel IDs from activities
                channel_id = activity['snippet'].get('channelId')
                if channel_id:
                    channel_ids_found.add(channel_id)
            
            print(f"Found {len(channel_ids_found)} unique channels in activities")
            
            # Get details for discovered channels
            if channel_ids_found:
                for channel_id in list(channel_ids_found)[:10]:  # Limit to first 10
                    try:
                        channel_response = youtube_service.channels().list(
                            part="snippet,contentDetails,statistics",
                            id=channel_id
                        ).execute()
                        
                        if channel_response.get('items'):
                            channel = channel_response['items'][0]
                            channel['access_type'] = 'discovered'
                            discovered_channels.append(channel)
                            
                    except HttpError:
                        continue
        
        except HttpError as e:
            print(f"Activities discovery failed: {e}")
        
        return discovered_channels