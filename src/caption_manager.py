import os
import yaml
import time
from typing import List, Dict, Optional, Tuple
from googleapiclient.errors import HttpError
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
from tqdm import tqdm

class CaptionManager:
    def __init__(self, youtube_service, config_path: str = "config.yaml"):
        self.youtube = youtube_service
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.caption_settings = self.config['captions']
        self.retry_config = self.config['retry']
    
    def check_video_captions(self, video_id: str) -> Dict:
        try:
            request = self.youtube.captions().list(
                part="snippet",
                videoId=video_id
            )
            
            response = self._execute_with_retry(request)
            
            captions = []
            for item in response.get('items', []):
                captions.append({
                    'id': item['id'],
                    'language': item['snippet']['language'],
                    'name': item['snippet']['name'],
                    'is_auto_generated': item['snippet'].get('trackKind') == 'asr',
                    'is_draft': item['snippet'].get('isDraft', False)
                })
            
            return {
                'video_id': video_id,
                'has_captions': len(captions) > 0,
                'caption_count': len(captions),
                'captions': captions
            }
            
        except HttpError as e:
            if e.resp.status == 403:
                print(f"Permission denied for video {video_id}. May need edit permissions.")
            else:
                print(f"Error checking captions for video {video_id}: {e}")
            return {
                'video_id': video_id,
                'has_captions': False,
                'caption_count': 0,
                'captions': [],
                'error': str(e)
            }
    
    def check_videos_for_captions(self, videos: List[Dict]) -> List[Dict]:
        videos_with_caption_info = []
        
        print(f"Checking {len(videos)} videos for captions...")
        
        for video in tqdm(videos, desc="Checking captions"):
            caption_info = self.check_video_captions(video['id'])
            video['has_captions'] = caption_info['has_captions']
            video['caption_info'] = caption_info
            videos_with_caption_info.append(video)
            
            time.sleep(0.1)
        
        videos_with_captions = [v for v in videos_with_caption_info if v['has_captions']]
        print(f"Found {len(videos_with_captions)} videos with captions out of {len(videos)} total videos")
        
        return videos_with_caption_info
    
    def download_caption_official_api(self, video_id: str, caption_id: str, format: str = 'srt') -> Optional[str]:
        try:
            request = self.youtube.captions().download(
                id=caption_id,
                tfmt=format
            )
            
            response = request.execute()
            return response
            
        except HttpError as e:
            if e.resp.status == 403:
                print(f"Permission denied. User must have edit permissions for video {video_id}")
            else:
                print(f"Error downloading caption {caption_id}: {e}")
            return None
    
    def download_caption_unofficial(self, video_id: str, languages: Optional[List[str]] = None) -> Optional[Dict]:
        try:
            if languages is None:
                languages = self.caption_settings['preferred_languages']
            
            try:
                transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            except (TranscriptsDisabled, NoTranscriptFound) as e:
                print(f"No transcripts available for video {video_id}: {e}")
                return None
            
            transcript = None
            
            for lang in languages:
                try:
                    transcript = transcript_list.find_transcript([lang])
                    break
                except NoTranscriptFound:
                    continue
            
            if not transcript:
                try:
                    generated = transcript_list.find_generated_transcript(languages)
                    if generated and self.caption_settings['download_auto_generated']:
                        transcript = generated
                except NoTranscriptFound:
                    pass
            
            if not transcript:
                available = list(transcript_list)
                if available:
                    transcript = available[0]
            
            if transcript:
                transcript_data = transcript.fetch()
                return {
                    'video_id': video_id,
                    'language': transcript.language,
                    'language_code': transcript.language_code,
                    'is_generated': transcript.is_generated,
                    'transcript': transcript_data,
                    'text': ' '.join([item['text'] for item in transcript_data])
                }
            
            return None
            
        except Exception as e:
            print(f"Error downloading transcript for video {video_id}: {e}")
            return None
    
    def select_best_caption(self, captions: List[Dict]) -> Optional[Dict]:
        if not captions:
            return None
        
        preferred_langs = self.caption_settings['preferred_languages']
        
        for lang in preferred_langs:
            for caption in captions:
                if caption['language'] == lang and not caption['is_auto_generated']:
                    return caption
        
        for lang in preferred_langs:
            for caption in captions:
                if caption['language'] == lang and caption['is_auto_generated']:
                    if self.caption_settings['download_auto_generated']:
                        return caption
        
        non_auto = [c for c in captions if not c['is_auto_generated']]
        if non_auto:
            return non_auto[0]
        
        if self.caption_settings['download_auto_generated'] and captions:
            return captions[0]
        
        return None
    
    def download_video_transcript(self, video: Dict) -> Optional[Dict]:
        video_id = video['id']
        
        transcript = self.download_caption_unofficial(video_id)
        if transcript:
            return transcript
        
        if video.get('caption_info') and video['caption_info'].get('captions'):
            best_caption = self.select_best_caption(video['caption_info']['captions'])
            
            if best_caption:
                for format in self.caption_settings['formats']:
                    if format in ['srt', 'vtt', 'ttml', 'sbv', 'scc']:
                        content = self.download_caption_official_api(
                            video_id, 
                            best_caption['id'], 
                            format
                        )
                        if content:
                            return {
                                'video_id': video_id,
                                'language': best_caption['language'],
                                'is_generated': best_caption['is_auto_generated'],
                                'format': format,
                                'content': content
                            }
        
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
                        time.sleep(wait_time)
                    else:
                        raise
                else:
                    raise