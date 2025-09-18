import os
import json
import sqlite3
import yaml
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

class StorageManager:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.transcripts_dir = os.getenv('TRANSCRIPTS_DIR', 'transcripts')
        self.database_path = os.getenv('DATABASE_PATH', 'data/youtube_transcripts.db')
        self.storage_settings = self.config['storage']
        
        self._initialize_storage()
    
    def _initialize_storage(self):
        Path(self.transcripts_dir).mkdir(parents=True, exist_ok=True)
        Path(os.path.dirname(self.database_path)).mkdir(parents=True, exist_ok=True)
        
        self._initialize_database()
    
    def _initialize_database(self):
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS videos (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                channel_id TEXT,
                published_at TEXT,
                privacy_status TEXT,
                duration TEXT,
                has_captions BOOLEAN,
                last_checked TEXT,
                UNIQUE(id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transcripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT NOT NULL,
                language TEXT,
                language_code TEXT,
                is_generated BOOLEAN,
                format TEXT,
                file_path TEXT,
                downloaded_at TEXT,
                file_size INTEGER,
                FOREIGN KEY (video_id) REFERENCES videos(id),
                UNIQUE(video_id, language_code, format)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processing_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT,
                action TEXT,
                status TEXT,
                message TEXT,
                timestamp TEXT,
                FOREIGN KEY (video_id) REFERENCES videos(id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_video_info(self, video: Dict):
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO videos 
                (id, title, description, channel_id, published_at, privacy_status, duration, has_captions, last_checked)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                video['id'],
                video['title'],
                video.get('description', ''),
                video.get('channel_id', ''),
                video.get('published_at', ''),
                video.get('privacy_status', ''),
                video.get('duration', ''),
                video.get('has_captions', False),
                datetime.now().isoformat()
            ))
            
            conn.commit()
        except Exception as e:
            print(f"Error saving video info: {e}")
        finally:
            conn.close()
    
    def save_transcript(self, video: Dict, transcript_data: Dict) -> str:
        sanitized_title = self._sanitize_filename(video['title'])[:self.storage_settings['max_title_length']]
        
        organize_by = self.storage_settings['organize_by']
        if organize_by == 'channel':
            subfolder = video.get('channel_id', 'unknown_channel')
        elif organize_by == 'date':
            date = video.get('published_at', '')[:10] if video.get('published_at') else 'unknown_date'
            subfolder = date
        else:
            subfolder = ''
        
        dir_path = os.path.join(self.transcripts_dir, subfolder)
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        
        if 'transcript' in transcript_data:
            format_ext = 'txt'
            content = self._format_transcript_text(transcript_data['transcript'])
        elif 'content' in transcript_data:
            format_ext = transcript_data.get('format', 'txt')
            content = transcript_data['content']
            # Handle bytes content from official API
            if isinstance(content, bytes):
                content = content.decode('utf-8')
        else:
            format_ext = 'txt'
            content = transcript_data.get('text', '')
        
        filename = self.storage_settings['filename_format'].format(
            video_id=video['id'],
            title=sanitized_title,
            language=transcript_data.get('language', 'unknown'),
            format=format_ext
        )
        
        file_path = os.path.join(dir_path, filename)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        metadata_path = file_path.replace(f'.{format_ext}', '_metadata.json')
        metadata = {
            'video_id': video['id'],
            'video_title': video['title'],
            'video_url': f"https://www.youtube.com/watch?v={video['id']}",
            'published_at': video.get('published_at', ''),
            'privacy_status': video.get('privacy_status', ''),
            'language': transcript_data.get('language', ''),
            'language_code': transcript_data.get('language_code', ''),
            'is_generated': transcript_data.get('is_generated', False),
            'downloaded_at': datetime.now().isoformat(),
            'transcript_file': filename
        }
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        self._save_transcript_to_db(video['id'], transcript_data, file_path)
        
        return file_path
    
    def _save_transcript_to_db(self, video_id: str, transcript_data: Dict, file_path: str):
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        try:
            file_size = os.path.getsize(file_path)
            
            cursor.execute('''
                INSERT OR REPLACE INTO transcripts 
                (video_id, language, language_code, is_generated, format, file_path, downloaded_at, file_size)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                video_id,
                transcript_data.get('language', ''),
                transcript_data.get('language_code', ''),
                transcript_data.get('is_generated', False),
                transcript_data.get('format', 'txt'),
                file_path,
                datetime.now().isoformat(),
                file_size
            ))
            
            conn.commit()
        except Exception as e:
            print(f"Error saving transcript to database: {e}")
        finally:
            conn.close()
    
    def log_processing(self, video_id: str, action: str, status: str, message: str = ""):
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO processing_log (video_id, action, status, message, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                video_id,
                action,
                status,
                message,
                datetime.now().isoformat()
            ))
            
            conn.commit()
        except Exception as e:
            print(f"Error logging processing: {e}")
        finally:
            conn.close()
    
    def check_if_transcript_exists(self, video_id: str, language_code: Optional[str] = None) -> bool:
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        try:
            if language_code:
                cursor.execute('''
                    SELECT COUNT(*) FROM transcripts 
                    WHERE video_id = ? AND language_code = ?
                ''', (video_id, language_code))
            else:
                cursor.execute('''
                    SELECT COUNT(*) FROM transcripts 
                    WHERE video_id = ?
                ''', (video_id,))
            
            count = cursor.fetchone()[0]
            return count > 0
        except Exception as e:
            print(f"Error checking transcript existence: {e}")
            return False
        finally:
            conn.close()
    
    def get_statistics(self) -> Dict:
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT COUNT(*) FROM videos')
            total_videos = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM videos WHERE has_captions = 1')
            videos_with_captions = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM transcripts')
            total_transcripts = cursor.fetchone()[0]
            
            cursor.execute('SELECT SUM(file_size) FROM transcripts')
            total_size = cursor.fetchone()[0] or 0
            
            cursor.execute('SELECT COUNT(DISTINCT language_code) FROM transcripts')
            unique_languages = cursor.fetchone()[0]
            
            return {
                'total_videos': total_videos,
                'videos_with_captions': videos_with_captions,
                'total_transcripts': total_transcripts,
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2) if total_size else 0,
                'unique_languages': unique_languages
            }
        except Exception as e:
            print(f"Error getting statistics: {e}")
            return {}
        finally:
            conn.close()
    
    def _sanitize_filename(self, filename: str) -> str:
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filename = filename.strip('. ')
        return filename
    
    def _format_transcript_text(self, transcript_items: List[Dict]) -> str:
        formatted_lines = []
        for item in transcript_items:
            start_time = self._format_time(item.get('start', 0))
            text = item.get('text', '').strip()
            formatted_lines.append(f"[{start_time}] {text}")
        return '\n'.join(formatted_lines)
    
    def _format_time(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"