# Private YouTube Video Transcript Fetching Process

## Overview

This document provides a comprehensive step-by-step guide for fetching auto-generated transcripts from private YouTube videos using the existing YouTube Transcript Fetcher codebase. The system uses OAuth2 authentication to access private/unlisted videos and multiple fallback methods to retrieve transcripts.

## System Architecture

The codebase consists of four main components:

1. **Authentication Module** (`src/auth.py`) - Handles OAuth2 authentication
2. **Video Discovery Module** (`src/video_discovery.py`) - Discovers and filters user's videos
3. **Caption Management Module** (`src/caption_manager.py`) - Manages transcript downloading
4. **Storage Management Module** (`src/storage_manager.py`) - Handles file storage and database operations

## Prerequisites

### 1. Google Cloud Console Setup
- Create/select a Google Cloud Project
- Enable YouTube Data API v3
- Create OAuth 2.0 credentials (Desktop application)
- Download `credentials.json` file

### 2. Environment Setup
- Python 3.8+ installed
- Required dependencies from `requirements.txt`
- Project configured with `config.yaml`

## Step-by-Step Process

### Phase 1: Authentication Setup

#### Step 1: Initialize Authentication (`src/auth.py:21-51`)
```python
# YouTubeAuthenticator.authenticate()
```
1. **Token Check**: System checks for existing `token.json`
2. **Token Validation**: If token exists, validates its status
3. **Token Refresh**: If expired but has refresh_token, attempts refresh
4. **OAuth Flow**: If no valid token, initiates OAuth2 flow:
   - Opens browser to Google OAuth consent screen
   - User grants permissions for YouTube Data API access
   - Receives authorization code and exchanges for access token
   - Stores refresh token for future use

#### Step 2: Service Initialization (`src/auth.py:53-57`)
```python
# YouTubeAuthenticator.get_youtube_service()
```
- Creates authenticated YouTube Data API v3 service object
- Uses stored credentials for API calls

### Phase 2: Video Discovery

#### Step 3: Channel Information Retrieval (`src/video_discovery.py:19-38`)
```python
# VideoDiscovery.get_channel_info()
```
1. **Channel Query**: Calls `channels().list(mine=True)` to get authenticated user's channel
2. **Data Extraction**: Extracts channel ID, title, uploads playlist ID, and video count
3. **Validation**: Ensures channel exists for authenticated user

#### Step 4: Video Collection (`src/video_discovery.py:40-67`)
```python
# VideoDiscovery.fetch_user_videos()
```
The system uses two parallel methods to ensure complete video discovery:

**Method A: Search API (`src/video_discovery.py:69-111`)**
1. **Search Query**: Uses `search().list(forMine=True)` to find user's videos
2. **Pagination**: Processes all pages of results using `nextPageToken`
3. **Detail Fetching**: For each video, calls `_get_video_details()` to get privacy status
4. **Filtering**: Filters videos based on privacy status (private, unlisted, public)

**Method B: Uploads Playlist (`src/video_discovery.py:113-157`)**
1. **Playlist Query**: Uses `playlistItems().list()` on the uploads playlist
2. **Status Check**: Direct access to privacy status from playlist items
3. **Detail Enhancement**: Fetches additional video details for duration, captions

#### Step 5: Video Metadata Enhancement (`src/video_discovery.py:159-179`)
```python
# VideoDiscovery._get_video_details()
```
For each discovered video:
1. **API Call**: `videos().list(part="status,contentDetails")`
2. **Data Collection**: Extracts privacy status, duration, and caption availability
3. **Deduplication**: Combines results from both discovery methods, removing duplicates

### Phase 3: Caption Detection and Processing

#### Step 6: Caption Availability Check (`src/caption_manager.py:57-73`)
```python
# CaptionManager.check_videos_for_captions()
```
1. **Batch Processing**: Iterates through all discovered videos
2. **Caption Query**: For each video, calls `captions().list()` API
3. **Caption Analysis**: Identifies available caption tracks:
   - Language information
   - Auto-generated vs manual captions
   - Draft status
4. **Rate Limiting**: Implements delays between API calls

#### Step 7: Individual Caption Check (`src/caption_manager.py:18-55`)
```python
# CaptionManager.check_video_captions()
```
For each video:
1. **API Request**: `youtube.captions().list(videoId=video_id)`
2. **Track Analysis**: Processes each caption track:
   ```python
   {
       'id': caption_id,
       'language': language_name,
       'name': track_name,
       'is_auto_generated': track_kind == 'asr',
       'is_draft': is_draft_status
   }
   ```
3. **Error Handling**: Manages permission errors for videos requiring edit access

### Phase 4: Transcript Download

The system implements multiple fallback methods for transcript retrieval:

#### Step 8: Primary Method - Unofficial API (`src/caption_manager.py:92-141`)
```python
# CaptionManager.download_caption_unofficial()
```
1. **Library Usage**: Uses `youtube-transcript-api` library
2. **Language Priority**: Attempts download in preferred language order
3. **Fallback Logic**:
   - First: Manual transcripts in preferred languages
   - Second: Auto-generated transcripts in preferred languages (if enabled)
   - Third: Any available transcript
4. **Data Processing**: Formats transcript data with timestamps and text

#### Step 9: Secondary Method - Official API (`src/caption_manager.py:75-90`)
```python
# CaptionManager.download_caption_official_api()
```
1. **Permission Check**: Requires edit permissions on the video
2. **Format Selection**: Downloads in requested format (SRT, VTT, TTML, etc.)
3. **API Call**: `youtube.captions().download(id=caption_id)`
4. **Error Handling**: Manages 403 permission errors

#### Step 10: Caption Selection Logic (`src/caption_manager.py:142-166`)
```python
# CaptionManager.select_best_caption()
```
Priority order for caption selection:
1. **Manual captions** in preferred languages
2. **Auto-generated captions** in preferred languages (if enabled in config)
3. **Any manual captions** in any language
4. **Any auto-generated captions** (if enabled)

### Phase 5: Data Storage

#### Step 11: Database Storage (`src/storage_manager.py:77-102`)
```python
# StorageManager.save_video_info()
```
Video metadata stored in SQLite database:
```sql
-- videos table
INSERT INTO videos (id, title, description, channel_id, published_at, 
                   privacy_status, duration, has_captions, last_checked)
```

#### Step 12: File System Storage (`src/storage_manager.py:104-160`)
```python
# StorageManager.save_transcript()
```
1. **File Organization**: Creates directory structure based on config:
   - By channel: `/transcripts/{channel_id}/`
   - By date: `/transcripts/{YYYY-MM-DD}/`
2. **File Naming**: Uses configurable format:
   ```
   {video_id}_{title}_{language}.{format}
   ```
3. **Content Formatting**: Converts transcript data to readable format:
   ```
   [00:00] First subtitle text
   [00:15] Second subtitle text
   [01:30] Third subtitle text
   ```
4. **Metadata File**: Creates accompanying JSON metadata file:
   ```json
   {
     "video_id": "VIDEO_ID",
     "video_title": "Video Title",
     "video_url": "https://www.youtube.com/watch?v=VIDEO_ID",
     "published_at": "2024-01-01T10:00:00Z",
     "privacy_status": "private",
     "language": "English",
     "language_code": "en",
     "is_generated": true,
     "downloaded_at": "2024-01-01T12:00:00Z",
     "transcript_file": "VIDEO_ID_Title_en.txt"
   }
   ```

#### Step 13: Database Tracking (`src/storage_manager.py:162-188`)
```python
# StorageManager._save_transcript_to_db()
```
Transcript records stored in database:
```sql
-- transcripts table
INSERT INTO transcripts (video_id, language, language_code, is_generated,
                        format, file_path, downloaded_at, file_size)
```

### Phase 6: Process Monitoring

#### Step 14: Processing Logs (`src/storage_manager.py:190-210`)
```python
# StorageManager.log_processing()
```
All operations logged for tracking:
- **Action**: download, check, error
- **Status**: success, failed, error
- **Message**: Detailed status information
- **Timestamp**: ISO format timestamp

#### Step 15: Statistics and Reporting (`src/storage_manager.py:236-268`)
```python
# StorageManager.get_statistics()
```
System provides comprehensive statistics:
- Total videos processed
- Videos with captions available
- Total transcripts downloaded
- Storage space used
- Unique languages found

## Key Configuration Options

### Privacy Filtering (`config.yaml:12-17`)
```yaml
video_filters:
  privacy_status:
    - private      # Only private videos
    - unlisted     # Include unlisted videos
  max_videos_per_run: 100
```

### Caption Preferences (`config.yaml:19-28`)
```yaml
captions:
  preferred_languages:
    - en
    - en-US
  download_auto_generated: true  # Include auto-generated transcripts
  formats:
    - srt
    - vtt
    - txt
```

### Storage Organization (`config.yaml:30-34`)
```yaml
storage:
  organize_by: channel  # Options: channel, date
  filename_format: "{video_id}_{title}_{language}.{format}"
  max_title_length: 50
```

## Error Handling and Retry Logic

### Rate Limiting (`src/video_discovery.py:181-197`, `src/caption_manager.py:197-212`)
```python
# Exponential backoff for API rate limits
for attempt in range(max_attempts):
    try:
        return request.execute()
    except HttpError as e:
        if e.resp.status in [403, 429]:  # Rate limited
            wait_time = delay * (2 ** attempt)
            time.sleep(wait_time)
```

### Permission Handling
- **403 Errors**: Logged but not fatal, continues with next video
- **Edit Permissions**: Official API requires edit access to captions
- **Fallback Methods**: Unofficial API used when official API fails

## Command Line Usage Examples

### Complete Process Execution
```bash
# Authenticate (first time only)
python youtube_transcript_fetcher.py auth

# Fetch all private video transcripts
python youtube_transcript_fetcher.py fetch --privacy private

# Fetch with date filtering
python youtube_transcript_fetcher.py fetch --start-date 2024-01-01 --end-date 2024-12-31

# Check processing status
python youtube_transcript_fetcher.py status

# Single video processing
python youtube_transcript_fetcher.py fetch-single VIDEO_ID
```

## Output Structure

### File System Layout
```
transcripts/
├── {channel_id}/
│   ├── VIDEO_ID_Title_en.txt
│   ├── VIDEO_ID_Title_en_metadata.json
│   ├── VIDEO_ID_Title2_en.txt
│   └── VIDEO_ID_Title2_en_metadata.json
└── database/
    └── youtube_transcripts.db
```

### Database Schema
```sql
-- Videos table
CREATE TABLE videos (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    privacy_status TEXT,
    has_captions BOOLEAN,
    last_checked TEXT
);

-- Transcripts table
CREATE TABLE transcripts (
    video_id TEXT,
    language_code TEXT,
    is_generated BOOLEAN,
    file_path TEXT,
    downloaded_at TEXT
);

-- Processing logs
CREATE TABLE processing_log (
    video_id TEXT,
    action TEXT,
    status TEXT,
    message TEXT,
    timestamp TEXT
);
```

## Limitations and Considerations

1. **Draft Videos**: Cannot access unpublished draft videos through any YouTube API
2. **Edit Permissions**: Official caption API requires edit permissions on videos
3. **Rate Limits**: YouTube API has daily quota limits (10,000 units default)
4. **Caption Availability**: Not all videos have captions or auto-generated transcripts
5. **Language Support**: Limited to languages supported by YouTube's auto-captioning
6. **Network Dependencies**: Requires stable internet connection for API calls

## Security Notes

- OAuth2 tokens stored locally in `token.json`
- Refresh tokens enable automatic re-authentication
- API credentials in `credentials.json` should never be committed to version control
- All API communication uses HTTPS encryption

This process ensures comprehensive extraction of auto-generated transcripts from private YouTube videos while handling various edge cases and providing robust error recovery mechanisms.