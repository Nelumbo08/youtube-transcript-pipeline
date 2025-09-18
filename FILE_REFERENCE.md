# File Reference Guide

## 📂 Complete Directory Structure

```
📁 youtube_playlist_fetcher/
├── 🔧 Core Executable Scripts
├── 📂 src/ - Source Code Modules  
├── ⚙️ Configuration Files
├── 🔑 Credentials & Tokens
├── 📊 Output & Data
├── 📋 Documentation
└── 🗄️ _archive/ - Archived Files
```

---

## 🔧 Core Executable Scripts

### `extract_with_new_credentials.py`
**Purpose**: Single-purpose playlist transcript extraction  
**Type**: Main executable script  
**Usage**: `python extract_with_new_credentials.py`

**Features**:
- Hardcoded playlist URL for quick extraction
- Fresh credentials support (quota management)
- Multiple transcript formats (SRT, TXT, plain text)
- Automatic file organization by video ID and title

**Key Functions**:
- `NewCredentialManager.get_youtube_service()` - Authentication with new credentials
- `extract_playlist_transcripts()` - Main playlist processing
- `extract_video_transcript()` - Individual video extraction
- `create_all_formats()` - Generate multiple transcript formats

**Output**: Creates `private_transcripts/new_credentials_extraction/` with 5 formats per video

---

### `private_video_manager.py`
**Purpose**: CLI for private video management and owner authentication  
**Type**: Command-line interface  
**Usage**: `python private_video_manager.py [command] [options]`

**Commands**:
```bash
add-owner <profile>     # Add new channel owner profile
auth <profile>          # Authenticate existing profile  
list <profile>          # List private videos
search <profile>        # Search videos with filters
extract <profile>       # Extract transcripts
qc <profile>           # Quality control review
revoke <profile>       # Revoke authentication
```

**Key Features**:
- Owner authentication for Brand Accounts
- Private/draft video discovery
- Quality control workflow
- Batch processing with progress tracking

**Configuration**: Uses `multi_channel_owner_config.yaml`

---

### `multi_channel_manager.py`
**Purpose**: Multi-channel automation and profile management  
**Type**: Command-line interface with Click  
**Usage**: `python multi_channel_manager.py [group] [command] [options]`

**Command Groups**:
```bash
profile                 # Profile management
fetch                  # Content fetching
auth                   # Authentication
analytics              # Usage analytics
```

**Example Commands**:
```bash
# Profile management
python multi_channel_manager.py profile add agency_account
python multi_channel_manager.py profile list
python multi_channel_manager.py profile auth agency_account

# Content fetching
python multi_channel_manager.py fetch videos --profiles agency_account --limit 10
python multi_channel_manager.py fetch playlists --profiles agency_account
```

**Configuration**: Uses `multi_channel_config.yaml`

---

### `bulk_private_video_processor.py`
**Purpose**: High-volume private video processing  
**Type**: Batch processing script  
**Usage**: `python bulk_private_video_processor.py`

**Features**:
- Bulk transcript extraction from video ID lists
- Concurrent processing for performance
- Error recovery and retry mechanisms
- Detailed progress reporting

**Input**: Reads video IDs from `private_video_ids.txt`  
**Output**: Organized transcript files with metadata

---

## 📂 Source Code Modules (`src/`)

### `auth.py`
**Purpose**: Basic YouTube API authentication  
**Dependencies**: google-auth, google-auth-oauthlib  
**Key Classes**: `YouTubeAuthenticator`

**Functions**:
- `authenticate()` - OAuth2 flow for single account
- `get_authenticated_service()` - Returns authenticated YouTube service
- `refresh_token()` - Token refresh handling

**Usage**: Basic authentication for single-channel access

---

### `caption_manager.py`
**Purpose**: Caption detection, download, and processing  
**Dependencies**: googleapiclient, youtube-transcript-api  
**Key Classes**: `CaptionManager`

**Core Methods**:
- `check_video_captions(video_id)` - Detect available captions
- `download_caption_official_api()` - Official API transcript download  
- `download_caption_unofficial()` - youtube-transcript-api fallback
- `select_best_caption()` - Language/quality preference logic

**Features**:
- Multiple format support (SRT, VTT, TXT)
- Language preference handling
- Auto-generated vs manual caption detection
- Retry mechanisms for API failures

---

### `storage_manager.py`
**Purpose**: File organization and data export  
**Dependencies**: pathlib, yaml, csv  
**Key Classes**: `StorageManager`

**Functions**:
- `organize_files()` - Directory structure creation
- `export_to_csv()` - Structured data export
- `create_metadata()` - Video metadata generation
- `cleanup_old_files()` - Archive management

**Organization Modes**:
- By channel (`organize_by: channel`)
- By date (`organize_by: date`)  
- By playlist (`organize_by: playlist`)

---

### `video_discovery.py`
**Purpose**: Video search, filtering, and discovery  
**Dependencies**: googleapiclient  
**Key Classes**: `VideoDiscovery`

**Methods**:
- `search_channel_videos()` - Channel video enumeration
- `get_playlist_videos()` - Playlist content extraction
- `filter_private_videos()` - Privacy status filtering
- `get_video_details()` - Metadata retrieval

**Filtering Options**:
- Privacy status (public, unlisted, private)
- Video duration limits
- Upload date ranges
- Caption availability

---

### `multi_channel_auth.py`
**Purpose**: Multi-channel authentication management  
**Dependencies**: google-auth, pathlib  
**Key Classes**: `MultiChannelAuthManager`

**Features**:
- Profile-based authentication
- Multiple credential file management
- Token storage per profile
- Channel access verification

**Profile Management**:
- `add_profile()` - New channel profile creation
- `authenticate_profile()` - OAuth flow per profile
- `get_service()` - Authenticated service retrieval
- `list_profiles()` - Profile enumeration

---

### `multi_channel_fetcher.py`
**Purpose**: Content fetching across multiple channels  
**Dependencies**: googleapiclient, concurrent.futures  
**Key Classes**: `MultiChannelContentFetcher`

**Capabilities**:
- Concurrent multi-channel processing
- Video and playlist extraction
- Progress tracking with tqdm
- Error handling per channel

**Methods**:
- `fetch_channel_videos()` - Channel content extraction
- `fetch_multiple_channels()` - Batch channel processing
- `export_results()` - Consolidated data export

---

### `owner_auth_manager.py`
**Purpose**: Advanced owner authentication for private videos  
**Dependencies**: google-auth, yaml  
**Key Classes**: `OwnerAuthManager`

**Features**:
- Brand Account authentication
- Private video access verification
- Owner permission validation
- Enhanced security for production use

**Brand Account Support**:
- Automatic Brand Account detection
- Channel ownership verification
- Private video enumeration
- Draft video access

---

## ⚙️ Configuration Files

### `config.yaml`
**Purpose**: Basic pipeline configuration  
**Scope**: Single-channel and basic operations

**Key Sections**:
```yaml
oauth:                  # Authentication settings
  scopes: [...]         # YouTube API scopes
  token_file: token.json

video_filters:          # Video filtering criteria
  privacy_status: [...]
  max_videos_per_run: 100

captions:              # Caption processing settings
  preferred_languages: [en, en-US]
  download_auto_generated: true
  formats: [srt, vtt, txt]

storage:               # File organization
  organize_by: channel
  filename_format: "{video_id}_{title}_{language}.{format}"

retry:                 # Error handling
  max_attempts: 3
  exponential_backoff: true
```

---

### `multi_channel_config.yaml`
**Purpose**: Multi-channel profile management  
**Scope**: Team collaboration and shared channel access

**Structure**:
```yaml
profiles:
  agency_account:
    name: "Marketing Agency"
    credentials_file: "credentials_agency.json"
    channels: [UCxxxxx, UCyyyyy]
    permissions: ["read", "list"]
    
  client_channel:
    name: "Client Channel"
    credentials_file: "credentials_client.json"
    channels: [UCzzzzz]
    permissions: ["read", "manage"]
```

---

### `multi_channel_owner_config.yaml`
**Purpose**: Owner authentication and private video settings  
**Scope**: Production pipeline with private video access

**Major Sections**:
```yaml
channel_owners:         # Owner profiles
  kuma_english:
    owner_email: kumainenglish@gmail.com
    channel_id: UCfl5FB9RPyr3BOHiR1I9enA
    credentials_file: credentials_kuma_eng.json
    authenticated: true
    
private_video_settings: # Private video processing
  filters:
    privacy_status: [private, unlisted]
    has_captions: true
    min_duration: 60
    
  transcript_qc:        # Quality control
    enabled: true
    min_confidence: 0.7
    flag_low_quality: true

security:              # Security settings
  token_rotation_days: 90
  rate_limits:
    daily_quota_limit: 8000
```

---

## 🔑 Credentials & Authentication Files

### `credentials.json`
**Purpose**: Main OAuth2 credentials (Desktop Application type)  
**Source**: Google Cloud Console → APIs & Services → Credentials  
**Security**: Never commit to version control

**Structure**:
```json
{
  "installed": {
    "client_id": "xxxxx.apps.googleusercontent.com",
    "client_secret": "xxxxx",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token"
  }
}
```

### `credentials_kuma_eng.json`
**Purpose**: Channel-specific credentials for Kuma English channel  
**Usage**: Owner authentication for private video access

### `credentialkuma2.json`
**Purpose**: Alternative credentials for quota management  
**Usage**: Secondary credentials when primary quota is exhausted

### Token Files (`tokens/`)
**Purpose**: Stored authentication tokens  
**Security**: Auto-generated, encrypted storage recommended  
**Lifetime**: 90 days (configurable)

**Examples**:
- `token.json` - Main authentication token
- `kuma_english_token.json` - Channel-specific token
- `tokens/[profile]_token.json` - Multi-channel profile tokens

---

## 📊 Output & Data Files

### `private_transcripts/`
**Structure**: Organized transcript storage
```
private_transcripts/
├── kuma_english/           # Channel-organized
│   ├── episode_01_clean.srt
│   ├── episode_01_timestamped.txt
│   └── episode_01_plain.txt
├── new_credentials_extraction/  # Special extraction runs
└── [channel_name]/         # Additional channels
```

### `kuma_episodes_transcripts_pipe_separated.csv`
**Purpose**: Master data export in CSV format  
**Columns**: Episode, YouTube Link, Transcript  
**Format**: Pipe-separated transcripts for spreadsheet compatibility

**Sample**:
```csv
Episode,YouTube Link,Transcript
Episode 01,https://youtube.com/watch?v=xxxxx,"[00:00:12] Welcome to Kuma|[00:00:15] Turkish series in English"
```

### Processing Reports
- `private_video_processing.log` - Detailed processing logs
- `qc_review_needed.txt` - Quality control queue
- `processing_reports/` - Batch processing summaries

---

## 📋 Documentation Files

### `README.md`
**Purpose**: Project overview and quick start guide  
**Audience**: New users and repository visitors

### `HOW_TO_USE.md`
**Purpose**: Basic usage instructions  
**Scope**: Simple use cases and common operations

### `PRIVATE_VIDEO_TRANSCRIPT_PROCESS.md`
**Purpose**: Single-channel private video process documentation  
**Scope**: Original single-channel workflow

### `MULTI_CHANNEL_SYSTEM_DOCUMENTATION.md`
**Purpose**: Multi-channel system architecture  
**Scope**: Advanced multi-channel features and team workflows

### `PRIVATE_VIDEO_OWNER_AUTH_GUIDE.md`
**Purpose**: Owner authentication setup guide  
**Scope**: Brand Account authentication and private video access

### Documentation Set (This Guide)
- `PIPELINE_DOCUMENTATION.md` - Master overview
- `INSTALLATION_GUIDE.md` - Setup instructions
- `FILE_REFERENCE.md` - This file
- `USER_JOURNEY.md` - Use case walkthroughs
- `CONFIGURATION_GUIDE.md` - Configuration details
- `API_REFERENCE.md` - Technical implementation

---

## 🗄️ Archive Structure (`_archive/`)

### `_archive/virtual_env/`
**Content**: Archived Python virtual environment (127M)  
**Purpose**: Backup of working environment

### `_archive/redundant_scripts/`
**Content**: 17 deprecated/duplicate scripts  
**Examples**:
- `extract_demo.py` - Demonstration script
- `debug_auth.py` - Authentication debugging
- `youtube_transcript_fetcher.py` - Original single-purpose script

### `_archive/backup_files/`
**Content**: Old CSV files and processing reports  
**Examples**:
- `kuma_episodes_transcripts.csv` - Original CSV (broken links)
- `processing_report_*.json` - Historical processing data

### `_archive/test_data/`
**Content**: Individual episode transcripts and test directories  
**Examples**:
- `01_prXW2Zf4Zw0_KUMA_Full_Episode_01_en.txt` - Single episode files
- `test_transcripts/` - Testing data

### `_archive/legacy_directories/`
**Content**: Old directory structures  
**Examples**:
- `youtube_automation/` - Original automation scripts
- `playlist_data/` - Legacy playlist storage
- `transcripts/` - Old transcript organization

### `_archive/cache_files/`
**Content**: Python cache and temporary files  
**Examples**:
- `__pycache__/` - Python bytecode cache
- `token.json` - Old authentication tokens

---

## 🔍 File Usage Patterns

### Development Workflow
1. **Development**: Edit source files in `src/`
2. **Configuration**: Modify YAML config files
3. **Testing**: Use CLI scripts for verification
4. **Production**: Run main executable scripts

### Data Flow
1. **Input**: Credentials + Configuration
2. **Processing**: Source modules + CLI scripts
3. **Authentication**: Token management
4. **Output**: Transcript files + CSV exports
5. **Archive**: Historical data preservation

### Security Considerations
- **Credentials**: Never commit `credentials*.json` files
- **Tokens**: Automatic rotation and secure storage
- **Logs**: May contain sensitive data, review before sharing
- **Archive**: Contains historical tokens, keep secure

---

## 🧩 Module Dependencies

### Core Dependencies
```
auth.py ← google-auth, google-auth-oauthlib
caption_manager.py ← googleapiclient, youtube-transcript-api
storage_manager.py ← pathlib, yaml, csv
video_discovery.py ← googleapiclient
```

### Advanced Dependencies  
```
multi_channel_auth.py ← auth.py + profile management
multi_channel_fetcher.py ← caption_manager.py + storage_manager.py
owner_auth_manager.py ← auth.py + Brand Account support
```

### CLI Dependencies
```
private_video_manager.py ← owner_auth_manager.py + argparse
multi_channel_manager.py ← multi_channel_*.py + click
```

---

## 📈 File Sizes & Performance

### Large Files
- `_archive/virtual_env/` - 127M (archived)
- `kuma_episodes_transcripts_pipe_separated.csv` - 1.5M
- `private_transcripts/` - 13M (growing)

### Performance Files
- Configuration files - Instant loading
- Source modules - Fast imports
- CLI scripts - Seconds to initialize
- Transcript extraction - Minutes (depends on video count)

### Storage Optimization
- Archive large files not in active use
- Compress old transcript collections
- Regular cleanup of temporary tokens
- Monitor API quota usage files

---

**File Reference Complete** 📚

This guide covers all files in the YouTube Transcript Pipeline. Each file has a specific purpose in the system architecture, from basic authentication to advanced multi-channel processing.