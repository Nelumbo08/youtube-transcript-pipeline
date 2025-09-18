# Configuration Guide

## 📋 Overview

The YouTube Transcript Pipeline uses three main configuration files to control behavior, authentication, and processing settings. This guide explains each configuration option and how to customize them for your specific needs.

## 🗂️ Configuration Files

| File | Purpose | Scope |
|------|---------|-------|
| `config.yaml` | Basic pipeline settings | Single-channel, basic operations |
| `multi_channel_config.yaml` | Multi-channel profiles | Team collaboration, shared channels |
| `multi_channel_owner_config.yaml` | Owner authentication & private videos | Production pipeline, full access |

---

## ⚙️ `config.yaml` - Basic Configuration

### Purpose
Controls basic pipeline behavior for single-channel operations and simple use cases.

### Structure Overview
```yaml
oauth:              # Authentication settings
video_filters:      # Video filtering criteria  
captions:          # Caption processing options
storage:           # File organization
retry:             # Error handling
logging:           # Debug and monitoring
```

---

### 🔐 OAuth Settings

```yaml
oauth:
  scopes:
    - https://www.googleapis.com/auth/youtube.readonly
    - https://www.googleapis.com/auth/youtube.force-ssl
    - https://www.googleapis.com/auth/youtube        # Optional: for advanced features
    - https://www.googleapis.com/auth/youtubepartner # Optional: for partner features
  token_file: token.json
  redirect_uri: http://localhost:8080
```

**Key Options**:
- **`scopes`**: YouTube API permissions requested
  - `youtube.readonly` - Read-only access (minimum required)
  - `youtube.force-ssl` - Secure connection requirement  
  - `youtube` - Full YouTube access (for uploads, management)
  - `youtubepartner` - Partner-level access (for monetization features)

- **`token_file`**: Location to store authentication tokens
- **`redirect_uri`**: OAuth callback URL (use localhost for desktop apps)

**Security Note**: Only request scopes you actually need. More scopes = more security review required.

---

### 🎬 Video Filtering

```yaml
video_filters:
  privacy_status:
    - private      # Include private videos
    - unlisted     # Include unlisted videos  
    - public       # Include public videos
  fetch_public: false              # Whether to include public videos
  max_videos_per_run: 100         # Limit per execution
  min_duration: 60                # Minimum video length (seconds)
  max_duration: 3600              # Maximum video length (seconds)
  uploaded_after: "2024-01-01"    # ISO date format
  uploaded_before: "2024-12-31"   # ISO date format
  has_captions: true              # Only videos with captions
  exclude_shorts: true            # Exclude YouTube Shorts
```

**Privacy Status Options**:
- `public` - Publicly visible videos
- `unlisted` - Videos with direct link access
- `private` - Owner-only access (requires owner authentication)

**Performance Tips**:
- Set `max_videos_per_run` to avoid quota exhaustion
- Use date filters to process recent content first
- Enable `has_captions` to avoid processing videos without transcripts

---

### 💬 Caption Settings

```yaml
captions:
  preferred_languages:
    - en           # English (primary preference)
    - en-US        # US English (secondary)
    - es           # Spanish (if available)
  formats:
    - srt          # SubRip subtitle format
    - vtt          # WebVTT format
    - txt          # Plain text
    - sbv          # YouTube SubViewer format
  download_auto_generated: true    # Include auto-generated captions
  fallback_to_any_language: false  # Use any available language if preferred not found
  quality_threshold: 0.7          # Minimum confidence score (0.0-1.0)
```

**Language Codes**:
- Use ISO 639-1 codes (`en`, `es`, `fr`, `de`, etc.)
- Specific regional codes supported (`en-US`, `en-GB`, `es-MX`)
- Order matters: first match wins

**Format Details**:
- **SRT**: Industry standard with timestamps
- **VTT**: Web-optimized format with styling
- **TXT**: Simple text with basic timestamps
- **SBV**: YouTube's native format

---

### 📁 Storage Configuration

```yaml
storage:
  organize_by: channel             # Organization method
  filename_format: "{video_id}_{title}_{language}.{format}"
  max_title_length: 50            # Truncate long titles
  sanitize_filenames: true        # Remove invalid filename characters
  create_subdirectories: true     # Organize in subdirectories
  output_base_dir: "private_transcripts"
  backup_existing: true           # Backup before overwriting
```

**Organization Methods** (`organize_by`):
- `channel` - Group by channel name
- `date` - Group by upload date (YYYY/MM/DD)
- `playlist` - Group by playlist name
- `privacy` - Group by privacy status
- `none` - All files in single directory

**Filename Format Variables**:
- `{video_id}` - YouTube video ID
- `{title}` - Video title (sanitized)
- `{channel}` - Channel name
- `{language}` - Caption language
- `{format}` - File format (srt, txt, etc.)
- `{privacy}` - Privacy status
- `{date}` - Upload date (YYYY-MM-DD)

**Example Filenames**:
```
{video_id}_{title}_{language}.{format}
→ abc123_My_Video_Title_en.srt

{channel}_{date}_{video_id}.{format}  
→ MyChannel_2024-09-18_abc123.srt
```

---

### 🔄 Retry & Error Handling

```yaml
retry:
  max_attempts: 3                 # Maximum retry attempts
  delay_seconds: 5                # Initial delay between retries
  exponential_backoff: true       # Increase delay exponentially
  backoff_multiplier: 2           # Backoff multiplier (if enabled)
  retry_on_quota_exceeded: true   # Retry when quota exceeded
  quota_retry_delay: 3600         # Delay for quota errors (seconds)
  
error_handling:
  continue_on_error: true         # Continue processing other videos on error
  log_errors: true               # Log detailed error information
  create_error_report: true      # Generate error summary report
  max_consecutive_errors: 10     # Stop after consecutive errors
```

**Backoff Behavior**:
- Attempt 1: Immediate
- Attempt 2: Wait 5 seconds
- Attempt 3: Wait 10 seconds (if exponential_backoff: true)

---

### 📊 Logging Configuration

```yaml
logging:
  level: INFO                     # Log level (DEBUG, INFO, WARNING, ERROR)
  file: logs/transcript_fetcher.log
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  max_file_size: 10485760        # 10MB
  backup_count: 5                # Keep 5 old log files
  console_output: true           # Also log to console
  
debug:
  api_requests: false            # Log all API requests
  token_details: false           # Log token information (security risk)
  verbose_errors: true           # Detailed error messages
```

**Log Levels**:
- `DEBUG` - All details (development use)
- `INFO` - General information (default)
- `WARNING` - Important notices
- `ERROR` - Errors only

---

## 🏢 `multi_channel_config.yaml` - Multi-Channel Configuration

### Purpose
Manages multiple channel profiles for team collaboration and shared channel access.

### Structure
```yaml
profiles:               # Channel profiles
  [profile_name]:
    name: "Display Name"
    credentials_file: "path/to/credentials.json"
    channels: []        # List of channel IDs
    permissions: []     # Access permissions
    settings: {}        # Profile-specific settings

default_settings:       # Default settings for all profiles
batch_processing:       # Batch operation settings
notifications:          # Notification configuration
```

---

### 👥 Profile Configuration

```yaml
profiles:
  agency_account:
    name: "Marketing Agency"
    description: "Main agency account for client management"
    credentials_file: "credentials/agency_credentials.json"
    channels:
      - UCxxxxxxxxxxxxxxxxxxxxx  # Client Channel 1
      - UCyyyyyyyyyyyyyyyyyyyyyy  # Client Channel 2
    permissions:
      - read               # Read channel data
      - list               # List videos and playlists
      - captions           # Access caption data
    settings:
      max_videos_per_request: 50
      preferred_languages: ["en", "es"]
      output_directory: "client_transcripts"
    
  client_direct:
    name: "Direct Client Access"
    credentials_file: "credentials/client_credentials.json"
    channels:
      - UCzzzzzzzzzzzzzzzzzzzzz   # Client's own channel
    permissions:
      - read
      - manage             # Management permissions
      - private            # Private video access
    settings:
      include_private: true
      quality_control: true
```

**Permission Levels**:
- `read` - Basic read access to public data
- `list` - List videos, playlists, channel information
- `captions` - Access caption and transcript data
- `manage` - Channel management permissions
- `private` - Private video access (requires owner authentication)

---

### ⚙️ Default Settings

```yaml
default_settings:
  timeout_seconds: 120           # API request timeout
  max_concurrent_requests: 3     # Parallel processing limit
  rate_limit_delay: 1.0         # Delay between requests (seconds)
  output_format: "csv"          # Default export format
  include_metadata: true        # Include video metadata
  
  caption_settings:
    preferred_languages: ["en"]
    download_auto_generated: true
    formats: ["srt", "txt"]
    
  error_handling:
    max_retries: 3
    continue_on_error: true
    log_level: "INFO"
```

---

### 🔄 Batch Processing

```yaml
batch_processing:
  enabled: true                  # Enable batch operations
  max_profiles_concurrent: 2     # Process profiles in parallel
  profile_processing_delay: 5    # Delay between profiles (seconds)
  chunk_size: 10                # Videos per processing chunk
  
  scheduling:
    auto_schedule: false         # Automatic scheduling
    schedule_time: "02:00"       # Daily run time (24h format)
    schedule_days: ["monday", "wednesday", "friday"]
    
  reporting:
    generate_reports: true
    report_format: "json"
    email_reports: false
    report_recipients: []
```

---

## 🔒 `multi_channel_owner_config.yaml` - Owner Authentication Configuration

### Purpose
Advanced configuration for owner authentication, private video access, and production pipeline settings.

### Structure
```yaml
channel_owners:         # Owner profiles for full access
private_video_settings: # Private video processing
draft_video_settings:   # Draft/scheduled video handling
security:              # Security and privacy settings
notifications:         # Alert and notification setup
advanced:              # Advanced features (AI, analytics)
```

---

### 👑 Channel Owner Profiles

```yaml
channel_owners:
  production_main:
    owner_name: "Production Team Lead"
    owner_email: "producer@company.com"
    channel_id: "UCxxxxxxxxxxxxxxxxxxxxx"
    channel_name: "Main Production Channel"
    
    # Authentication
    credentials_file: "/secure/path/production_credentials.json"
    token_file: "tokens/production_token.json"
    authenticated: true
    last_authenticated: "2024-09-18T10:30:00"
    
    # Access Control
    content_types:
      - private            # Private videos
      - unlisted          # Unlisted videos
      - draft             # Draft videos
      - scheduled         # Scheduled videos
    
    # Processing Settings
    output_dir: "production_transcripts/main"
    processing_priority: 1        # Higher number = higher priority
    video_count: 150             # Auto-updated
    
    # Quality Control
    qc_settings:
      auto_qc: true
      manual_review_threshold: 0.8
      flag_sensitive_content: true
      
  content_review:
    owner_name: "Content Reviewer"
    owner_email: "reviewer@company.com"
    channel_id: "UCyyyyyyyyyyyyyyyyyyyyyy"
    channel_name: "Review Channel"
    
    credentials_file: "/secure/path/review_credentials.json"
    token_file: "tokens/review_token.json"
    
    content_types:
      - private
      - draft
    
    output_dir: "review_transcripts"
    processing_priority: 2
    
    qc_settings:
      auto_qc: true
      strict_review: true
      content_analysis: true
```

**Authentication Status**:
- `authenticated: true` - Ready for use
- `authenticated: false` - Needs authentication
- `last_authenticated` - ISO timestamp of last auth

---

### 🔒 Private Video Settings

```yaml
private_video_settings:
  # Discovery Filters
  filters:
    privacy_status:
      - private           # Private videos only
      - unlisted         # Unlisted videos
    has_captions: true   # Only videos with captions
    min_duration: 60     # Minimum length (seconds)
    max_age_days: 30     # Only recent videos
    exclude_shorts: true # Exclude YouTube Shorts
    content_categories:  # Specific content types
      - episodes
      - reviews
      - tutorials
      
  # Processing Workflow  
  workflow:
    batch_size: 10              # Videos per batch
    concurrent_channels: 2      # Channels processed simultaneously
    retry_failed: true          # Retry failed extractions
    notification_webhook: "https://hooks.slack.com/..." # Optional
    
  # Quality Control
  transcript_qc:
    enabled: true               # Enable QC checks
    min_confidence: 0.7         # Minimum transcript confidence
    review_threshold: 0.8       # Manual review if below this
    flag_low_quality: true      # Flag poor quality transcripts
    auto_corrections: true      # Apply automatic corrections
    
    quality_metrics:
      - confidence_score        # AI confidence in transcript
      - word_count             # Transcript length
      - speech_clarity         # Audio quality assessment
      - timing_accuracy        # Timestamp precision
```

---

### 📝 Draft Video Settings

```yaml
draft_video_settings:
  # Detection Methods
  detection_methods:
    - unlisted_recent          # Recent unlisted uploads
    - unlisted_no_playlist     # Unlisted not in playlists
    - scheduled_content        # Scheduled for publishing
    - private_workspace        # Private workspace videos
    
  # Processing Rules
  processing:
    treat_unlisted_as_draft: true     # Consider unlisted as drafts
    auto_publish_detection: true      # Detect auto-publish schedule
    draft_review_period: 7           # Days to consider as "draft"
    priority_processing: true        # High priority for drafts
    
  # Review Workflow
  review:
    require_approval: true           # Manual approval required
    approval_workflow: "linear"      # linear, parallel, or custom
    reviewers:
      - "reviewer1@company.com"
      - "reviewer2@company.com"
    auto_approve_threshold: 0.95     # Auto-approve high-quality content
```

---

### 🔐 Security Settings

```yaml
security:
  # Token Management
  token_rotation_days: 90           # Rotate tokens every 90 days
  auto_delete_expired: true         # Delete expired tokens
  encrypt_tokens: false             # Encrypt stored tokens (requires key)
  
  # Access Control
  access_audit_log: true            # Log all access attempts
  failed_auth_lockout: 5           # Lock after failed attempts
  session_timeout: 3600            # Session timeout (seconds)
  
  # API Security
  rate_limits:
    requests_per_minute: 100        # API request rate limit
    daily_quota_limit: 8000         # Daily API quota limit
    burst_allowance: 20             # Temporary burst requests
    
  # Data Protection
  data_retention_days: 365          # Keep data for 1 year
  gdpr_compliance: true             # GDPR compliance mode
  anonymize_logs: false             # Anonymize sensitive log data
  
  # Network Security
  allowed_ips: []                   # IP whitelist (empty = all allowed)
  require_ssl: true                 # Force HTTPS connections
  certificate_validation: true     # Validate SSL certificates
```

---

### 🔔 Notification Settings

```yaml
notifications:
  # Email Notifications
  email:
    enabled: true
    smtp_server: "smtp.company.com"
    smtp_port: 587
    username: "notifications@company.com"
    password_env: "SMTP_PASSWORD"    # Environment variable
    recipients:
      - "team@company.com"
      - "manager@company.com"
    templates:
      processing_complete: "templates/complete.html"
      errors: "templates/error.html"
      
  # Slack Integration
  slack:
    enabled: true
    webhook_url: "https://hooks.slack.com/services/..."
    channel: "#content-production"
    username: "YouTube Pipeline Bot"
    mention_on_errors: true
    mention_users:
      - "@producer"
      - "@tech-lead"
      
  # Webhook Notifications
  webhook:
    enabled: true
    url: "https://api.company.com/youtube-webhook"
    events:
      - processing_complete        # Batch processing finished
      - errors                    # Processing errors
      - qc_alerts                # Quality control alerts
      - quota_warnings           # API quota warnings
    authentication:
      type: "bearer"             # bearer, basic, or api_key
      token_env: "WEBHOOK_TOKEN" # Environment variable
```

---

### 🤖 Advanced Features

```yaml
advanced:
  # AI Quality Control
  ai_qc:
    enabled: false              # Requires AI service setup
    provider: "openai"          # openai, anthropic, or custom
    model: "gpt-3.5-turbo"     # AI model for analysis
    api_key_env: "OPENAI_API_KEY"
    
    features:
      content_summarization: true    # Generate content summaries
      quality_scoring: true          # AI quality assessment
      sentiment_analysis: false      # Content sentiment
      language_detection: true       # Auto-detect languages
      
  # Analytics
  analytics:
    track_processing_time: true      # Performance metrics
    quality_metrics: true           # Quality statistics
    content_type_analysis: true     # Content categorization
    export_reports: true            # Generate analytics reports
    
  # External Integrations
  integrations:
    content_cms: false              # CMS integration
    production_pipeline: false     # Production system integration
    review_system: false           # External review tool
    
    cms_config:
      api_endpoint: ""
      api_key_env: ""
      sync_metadata: true
```

---

## 🛠️ Output Settings

```yaml
output_settings:
  # File Organization
  structure:
    by_channel: true            # Organize by channel
    by_privacy_status: true     # Separate private/public
    by_date: true              # Date-based folders
    
  # Naming Convention
  naming_convention: "{channel_name}_{video_id}_{privacy}_{timestamp}"
  
  # File Formats
  transcript_formats:
    - txt                      # Plain text
    - srt                      # SubRip subtitles
    - vtt                      # WebVTT
    - json                     # JSON with metadata
    
  # Metadata
  include_metadata: true       # Include video metadata
  metadata_format: "json"     # json, yaml, or csv
  
  # Quality Control
  qc_reports: true            # Generate QC reports
  processing_log: "private_video_processing.log"
  low_quality_list: "qc_review_needed.txt"
```

---

## 🔧 Environment Variables

### Security-Sensitive Settings
Use environment variables for sensitive configuration:

```bash
# .env file
OPENAI_API_KEY=sk-...
SMTP_PASSWORD=your_email_password
WEBHOOK_TOKEN=your_webhook_token
ENCRYPTION_KEY=your_encryption_key

# API Settings
YOUTUBE_API_QUOTA_LIMIT=10000
DEBUG=0
LOG_LEVEL=INFO

# Storage Settings
DEFAULT_OUTPUT_DIR=private_transcripts
BACKUP_ENABLED=true
CLEANUP_OLD_FILES=true
```

### Loading Environment Variables
```yaml
# In configuration files, reference env vars:
api_key_env: "OPENAI_API_KEY"
password_env: "SMTP_PASSWORD"

# Or use in code:
import os
api_key = os.getenv('OPENAI_API_KEY')
```

---

## 🎯 Configuration Best Practices

### 1. Security
- Never commit credentials or API keys to version control
- Use environment variables for sensitive data
- Enable token rotation for production use
- Restrict API permissions to minimum required

### 2. Performance  
- Set appropriate rate limits to avoid quota exhaustion
- Use concurrent processing cautiously (3-5 max)
- Configure retry logic for reliability
- Monitor API quota usage

### 3. Quality Control
- Enable QC for production pipelines
- Set confidence thresholds based on content needs
- Configure manual review for important content
- Use notification systems for alerts

### 4. Organization
- Use consistent naming conventions
- Organize files by logical groupings
- Configure backup and archival policies
- Maintain clean log files

---

## 🧪 Testing Configuration

### Test Basic Settings
```bash
# Test configuration loading
python -c "
import yaml
with open('config.yaml') as f:
    config = yaml.safe_load(f)
    print('✅ Configuration valid')
    print('Scopes:', config['oauth']['scopes'])
"
```

### Test Multi-Channel Setup
```bash
# Test profile loading
python multi_channel_manager.py profile list

# Test authentication
python multi_channel_manager.py profile auth [profile_name]
```

### Validate Owner Configuration
```bash
# Test owner authentication
python private_video_manager.py add-owner test_channel

# Verify settings
python private_video_manager.py list test_channel --dry-run
```

---

**Configuration Complete!** ⚙️

Your YouTube Transcript Pipeline is now configured for your specific needs. Continue with [API Reference](API_REFERENCE.md) for technical implementation details.