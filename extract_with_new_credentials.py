#!/usr/bin/env python3
"""
Extract transcripts using new credentials file with fresh quota
"""
import sys
import os
import time
import re
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# YouTube API scope
SCOPES = [
    'https://www.googleapis.com/auth/youtube.readonly',
    'https://www.googleapis.com/auth/youtube.force-ssl',
    'https://www.googleapis.com/auth/youtube',
    'https://www.googleapis.com/auth/youtubepartner'
]

class NewCredentialManager:
    def __init__(self, credentials_path):
        self.credentials_path = credentials_path
        self.token_path = credentials_path.replace('.json', '_token.pickle')
        
    def get_youtube_service(self):
        """Get authenticated YouTube service with new credentials"""
        creds = None
        
        # Load existing token if available
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Token refresh failed: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(self.credentials_path):
                    print(f"❌ Credentials file not found: {self.credentials_path}")
                    return None
                    
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials for next run
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        return build('youtube', 'v3', credentials=creds)

def parse_srt_properly(srt_content):
    """Parse SRT content and return structured data"""
    blocks = re.split(r'\n\s*\n', srt_content.strip())
    srt_entries = []
    
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) < 3:
            continue
            
        try:
            sequence = lines[0].strip()
            if not sequence.isdigit():
                continue
                
            timestamp_line = lines[1].strip()
            if ' --> ' not in timestamp_line:
                continue
                
            start_time, end_time = timestamp_line.split(' --> ')
            subtitle_text = ' '.join(lines[2:]).strip()
            subtitle_text = re.sub(r'<[^>]+>', '', subtitle_text)
            
            if subtitle_text:
                srt_entries.append({
                    'sequence': int(sequence),
                    'start': start_time,
                    'end': end_time,
                    'text': subtitle_text
                })
                
        except Exception:
            continue
    
    return srt_entries

def create_all_formats(srt_entries, title, video_id, lang, privacy):
    """Create all transcript formats"""
    formats = {}
    
    # Header info
    header = f"""Title: {title}
Video ID: {video_id}
Language: {lang}
Privacy: {privacy}
Total Entries: {len(srt_entries)}
"""

    # 1. Clean SRT
    srt_lines = []
    for i, entry in enumerate(srt_entries, 1):
        srt_lines.extend([
            str(i),
            f"{entry['start']} --> {entry['end']}",
            entry['text'],
            ""
        ])
    formats['clean_srt'] = '\n'.join(srt_lines)
    
    # 2. Timestamped [HH:MM:SS,mmm]
    timestamped = [f"[{entry['start']}] {entry['text']}" for entry in srt_entries]
    formats['timestamped'] = header + "Format: [HH:MM:SS,mmm] text\n" + "="*60 + "\n\n" + '\n'.join(timestamped)
    
    # 3. Range format
    range_format = [f"[{entry['start']} --> {entry['end']}] {entry['text']}" for entry in srt_entries]
    formats['range'] = header + "Format: [start --> end] text\n" + "="*60 + "\n\n" + '\n'.join(range_format)
    
    # 4. Simple [MM:SS]
    simple_lines = []
    for entry in srt_entries:
        time_parts = entry['start'].split(':')
        if len(time_parts) >= 3:
            hours = int(time_parts[0])
            minutes = int(time_parts[1])
            seconds = time_parts[2].split(',')[0]
            total_minutes = hours * 60 + minutes
            simple_time = f"{total_minutes:02d}:{seconds}"
            simple_lines.append(f"[{simple_time}] {entry['text']}")
    formats['simple'] = header + "Format: [MM:SS] text\n" + "="*60 + "\n\n" + '\n'.join(simple_lines)
    
    # 5. Plain text
    plain_text = [entry['text'] for entry in srt_entries]
    formats['plain'] = header + "Format: Plain text\n" + "="*60 + "\n\n" + '\n'.join(plain_text)
    
    return formats

def extract_video_transcript(youtube_service, video_id, output_dir):
    """Extract transcript for a single video"""
    try:
        # Get video details
        video_request = youtube_service.videos().list(
            part='snippet,status',
            id=video_id
        )
        video_response = video_request.execute()
        
        if not video_response['items']:
            print(f'❌ Video {video_id} not found')
            return False
            
        video = video_response['items'][0]
        title = video['snippet']['title']
        privacy = video['status']['privacyStatus']
        
        print(f'    📺 {title[:60]}...')
        print(f'    🔒 Privacy: {privacy}')
        
        # Check for captions
        captions_request = youtube_service.captions().list(
            part='snippet',
            videoId=video_id
        )
        captions_response = captions_request.execute()
        
        if not captions_response['items']:
            print('    ❌ No captions available')
            return False
            
        # Download transcript
        caption = captions_response['items'][0]
        caption_id = caption['id']
        lang = caption['snippet']['language']
        
        print(f'    📥 Downloading {lang} captions...')
        
        # Download SRT
        download_request = youtube_service.captions().download(
            id=caption_id,
            tfmt='srt'
        )
        transcript_content = download_request.execute()
        
        if isinstance(transcript_content, bytes):
            transcript_content = transcript_content.decode('utf-8')
        
        # Parse and create formats
        srt_entries = parse_srt_properly(transcript_content)
        
        if not srt_entries:
            print('    ❌ No valid subtitle entries found')
            return False
            
        print(f'    ✅ Parsed {len(srt_entries)} subtitle entries')
        
        # Create all formats
        formats = create_all_formats(srt_entries, title, video_id, lang, privacy)
        
        # Save files
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()[:50]
        base_filename = f'{video_id}_{safe_title}_{lang}'
        
        file_extensions = {
            'clean_srt': '_clean.srt',
            'timestamped': '_timestamped.txt',
            'range': '_range.txt', 
            'simple': '_simple.txt',
            'plain': '_plain.txt'
        }
        
        saved_files = []
        for format_name, content in formats.items():
            filename = base_filename + file_extensions[format_name]
            filepath = os.path.join(output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            saved_files.append(filename)
        
        print(f'    ✅ Created {len(saved_files)} files')
        return True
        
    except Exception as e:
        print(f'    ❌ Error: {str(e)}')
        return False

def extract_playlist_transcripts(credentials_path, playlist_url):
    """Extract transcripts from playlist using new credentials"""
    
    # Extract playlist ID
    if 'list=' in playlist_url:
        playlist_id = playlist_url.split('list=')[1].split('&')[0]
    else:
        playlist_id = playlist_url
    
    print(f'🔑 Using credentials: {credentials_path}')
    print(f'📋 Playlist ID: {playlist_id}')
    print('=' * 60)
    
    # Initialize new credential manager
    cred_manager = NewCredentialManager(credentials_path)
    youtube_service = cred_manager.get_youtube_service()
    
    if not youtube_service:
        print('❌ Failed to authenticate with new credentials')
        return False
    
    print('✅ Authentication successful with new credentials')
    
    # Get playlist info
    try:
        playlist_request = youtube_service.playlists().list(
            part='snippet',
            id=playlist_id
        )
        playlist_response = playlist_request.execute()
        
        if not playlist_response['items']:
            print('❌ Playlist not found')
            return False
            
        playlist_title = playlist_response['items'][0]['snippet']['title']
        print(f'📺 Playlist: {playlist_title}')
        
    except Exception as e:
        print(f'❌ Error getting playlist info: {e}')
        return False
    
    # Get all videos from playlist
    print('\n🔍 Getting playlist videos...')
    videos = []
    next_page_token = None
    
    while True:
        try:
            request = youtube_service.playlistItems().list(
                part='snippet',
                playlistId=playlist_id,
                maxResults=50,
                pageToken=next_page_token
            )
            response = request.execute()
            
            for item in response['items']:
                video_id = item['snippet']['resourceId']['videoId']
                title = item['snippet']['title']
                videos.append({'video_id': video_id, 'title': title})
                
            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break
                
        except Exception as e:
            print(f'❌ Error getting playlist items: {e}')
            break
    
    print(f'📊 Found {len(videos)} videos in playlist')
    
    # Create output directory
    output_dir = 'private_transcripts/new_credentials_extraction'
    os.makedirs(output_dir, exist_ok=True)
    
    # Process videos
    print(f'\n📥 Extracting transcripts to: {output_dir}')
    print('=' * 60)
    
    successful = 0
    failed = 0
    
    for i, video in enumerate(videos, 1):
        print(f'\n📥 [{i:2d}/{len(videos)}] Processing: {video["video_id"]}')
        
        try:
            if extract_video_transcript(youtube_service, video['video_id'], output_dir):
                successful += 1
            else:
                failed += 1
                
            # Pause to respect API limits
            time.sleep(0.5)
            
        except Exception as e:
            print(f'    ❌ Error: {str(e)}')
            failed += 1
            continue
    
    print(f'\n📊 Extraction Complete:')
    print(f'    ✅ Successful: {successful} videos')
    print(f'    ❌ Failed: {failed} videos')
    print(f'    📄 Total files created: {successful * 5}')
    print(f'    📁 Output directory: {output_dir}')
    
    return successful > 0

def main():
    credentials_path = "/media/padmanabha/ade2c7d4-c787-4bd9-a703-e5c5ce766129/GC_VidAn/credential_kuma2.json"
    playlist_url = "https://www.youtube.com/playlist?list=PLQAzfqS-BsuAVJqUUd9FfGhGxfyGr1niB"
    
    print('🎬 YouTube Playlist Transcript Extractor - New Credentials')
    print('=' * 60)
    
    success = extract_playlist_transcripts(credentials_path, playlist_url)
    
    if success:
        print('\n✅ Transcript extraction completed successfully!')
        return 0
    else:
        print('\n❌ Transcript extraction failed')
        return 1

if __name__ == '__main__':
    exit(main())