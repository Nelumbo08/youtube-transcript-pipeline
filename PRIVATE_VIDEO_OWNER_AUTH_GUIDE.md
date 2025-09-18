# Private Video Owner Authentication & Transcript Extraction Guide

## Overview
This system enables channel owners to authenticate directly and extract transcripts from their private, unlisted, and draft YouTube videos for production workflows with quality control.

## 🔑 Owner Authentication Process

### Step 1: Generate OAuth Credentials for Channel Owner
Each channel owner must generate their own OAuth credentials:

1. **Channel Owner Actions:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable YouTube Data API v3
   - Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
   - Choose "Desktop Application" (NOT Web Application)
   - Download the `credentials.json` file
   - Share the `credentials.json` file securely with the automation team

2. **Required Scopes for Private Access:**
   ```
   https://www.googleapis.com/auth/youtube.readonly
   https://www.googleapis.com/auth/youtube.force-ssl
   https://www.googleapis.com/auth/youtube
   https://www.googleapis.com/auth/youtubepartner
   ```

### Step 2: Add Channel Owner Profile
```bash
# Interactive mode (recommended for first-time setup)
python3 private_video_manager.py add-owner my_channel --interactive

# Or provide details directly
python3 private_video_manager.py add-owner my_channel \
    --owner-name "John Smith" \
    --owner-email "john@example.com" \
    --channel-name "My Production Channel" \
    --credentials-file "/path/to/credentials.json" \
    --content-types private unlisted draft
```

### Step 3: Authenticate Channel Owner
```bash
# This will open browser for OAuth consent
python3 private_video_manager.py auth my_channel
```

**Important Notes:**
- The channel owner must personally complete the OAuth flow
- Browser authentication ensures only the actual channel owner can access private content
- Token is saved locally for future automated access
- Authentication typically lasts 90 days before refresh needed

### Step 4: Verify Authentication
```bash
# List all authenticated channel owners
python3 private_video_manager.py list
```

## 📹 Private Video Discovery & Processing

### Step 5: Search for Private/Draft Videos
```bash
# Basic search for private and unlisted videos
python3 private_video_manager.py search my_channel

# Advanced filtering
python3 private_video_manager.py search my_channel \
    --privacy-status private unlisted \
    --has-captions true \
    --min-duration 60 \
    --max-results 100
```

**Search Filters Available:**
- `--privacy-status`: `private`, `unlisted`, `public` (focus on private/unlisted)
- `--has-captions`: Only videos with captions available
- `--min-duration`: Minimum video length in seconds
- `--max-results`: Maximum videos to find (default: 50)

### Step 6: Extract Transcripts
```bash
# Extract transcripts from discovered videos
python3 private_video_manager.py extract my_channel
```

**Extraction Process:**
1. Loads previously discovered private videos
2. Filters only videos with available captions
3. Extracts captions using official YouTube API
4. Saves in multiple formats (TXT, SRT)
5. Organizes by channel profile in separate directories
6. Generates detailed extraction report

### Step 7: Quality Control Review
```bash
# Perform QC analysis on extracted transcripts
python3 private_video_manager.py qc my_channel
```

**QC Process:**
1. Analyzes all extracted transcript files
2. Calculates quality scores based on:
   - Word count and content length
   - Average word length
   - Sentence structure
   - Common issues detection
3. Flags transcripts needing manual review
4. Generates comprehensive QC report

## 🏗️ Production Workflow

### Complete Workflow Example
```bash
# 1. Setup channel owner
python3 private_video_manager.py add-owner production_channel --interactive

# 2. Authenticate (owner completes OAuth)
python3 private_video_manager.py auth production_channel

# 3. Search for scheduled/draft content
python3 private_video_manager.py search production_channel \
    --privacy-status private unlisted \
    --has-captions true

# 4. Extract transcripts for QC
python3 private_video_manager.py extract production_channel

# 5. Quality control review
python3 private_video_manager.py qc production_channel

# 6. Review QC report and process approved transcripts
```

## 📁 File Organization

### Directory Structure
```
private_transcripts/
├── production_channel/
│   ├── VIDEO_ID_private_en.txt
│   ├── VIDEO_ID_private_en.srt
│   └── ...
├── secondary_channel/
│   └── ...
qc_reports/
├── qc_report_production_channel_20240312_143022.json
└── ...
processing_logs/
└── owner_auth.log
```

### File Naming Convention
```
{video_id}_{privacy_status}_{language}.{format}
Example: dQw4w9WgXcQ_private_en.txt
```

## 🔧 Configuration Management

### Multi-Channel Owner Config (`multi_channel_owner_config.yaml`)

Key configuration sections:

#### Channel Owner Profiles
```yaml
channel_owners:
  production_channel:
    owner_name: "Production Team Lead"
    owner_email: "lead@company.com"
    channel_name: "Main Production Channel"
    credentials_file: "credentials/production_credentials.json"
    token_file: "tokens/production_token.json"
    output_dir: "private_transcripts/production"
    content_types: ["private", "unlisted", "draft"]
    processing_priority: 1
```

#### Private Video Processing Settings
```yaml
private_video_settings:
  filters:
    privacy_status: ["private", "unlisted"]
    has_captions: true
    min_duration: 60
    max_age_days: 30
    exclude_shorts: true
  
  transcript_qc:
    enabled: true
    min_confidence: 0.7
    flag_low_quality: true
    review_threshold: 0.8
  
  workflow:
    batch_size: 10
    concurrent_channels: 2
    retry_failed: true
```

#### Security Settings
```yaml
security:
  encrypt_tokens: false  # Set to true for production
  token_rotation_days: 90
  access_audit_log: true
  
  rate_limits:
    requests_per_minute: 100
    daily_quota_limit: 8000
    
  data_retention_days: 365
  gdpr_compliance: true
  auto_delete_expired: true
```

## 🚨 Important Limitations & Notes

### Draft Video Access
- **True Draft Videos**: Videos that are completely unpublished (never had any status) are NOT accessible via YouTube API
- **Accessible "Drafts"**: Unlisted videos and scheduled videos are accessible and often used as production drafts
- **Workaround**: The system focuses on `unlisted` and `private` videos which cover most production workflow needs

### Authentication Requirements
- **Personal OAuth**: Each channel owner must personally authenticate (cannot be done on their behalf)
- **Token Expiration**: OAuth tokens typically expire after 90 days, requiring re-authentication
- **Scope Requirements**: Full YouTube access scopes are required for private content

### API Rate Limits
- **Daily Quota**: YouTube API has daily quotas (default 10,000 units)
- **Per-Minute Limits**: Configure appropriate rate limiting
- **Cost Per Operation**: Video searches and caption downloads consume quota units

## 🔍 Quality Control Workflow

### QC Scoring Criteria
1. **Content Length**: Minimum word count thresholds
2. **Language Quality**: Average word length and sentence structure
3. **Technical Issues**: Detection of audio descriptions, music markers
4. **Confidence Score**: Overall transcript reliability

### Review Process
1. **Automated QC**: System flags transcripts below quality thresholds
2. **Manual Review**: Human review of flagged transcripts
3. **Approval Workflow**: Mark transcripts as approved for production use
4. **Rejection Handling**: Re-process or manual transcript creation for rejected content

### QC Report Fields
```json
{
  "file": "VIDEO_ID_private_en.txt",
  "word_count": 1250,
  "quality_score": 0.85,
  "needs_review": false,
  "issues": [],
  "timestamp": "2024-03-12T14:30:22"
}
```

## 🛡️ Security Best Practices

### Credential Management
1. **Secure Storage**: Store credentials.json files securely
2. **Token Protection**: Protect OAuth tokens from unauthorized access
3. **Access Logging**: Enable audit logging for all authentication events
4. **Regular Rotation**: Rotate tokens according to security policy

### Production Environment
1. **Environment Separation**: Use separate credentials for development/production
2. **Backup Strategy**: Regular backup of configuration and tokens
3. **Monitoring**: Monitor API usage and authentication failures
4. **Compliance**: Follow GDPR and data retention policies

## 📊 Monitoring & Reporting

### Key Metrics to Track
- **Authentication Success Rate**: Failed vs successful authentications
- **Video Discovery Rate**: Private videos found vs expected
- **Transcript Quality**: QC pass/fail rates
- **Processing Time**: Time from discovery to QC completion
- **API Usage**: Quota consumption patterns

### Automated Reporting
- **Daily Processing Summary**: Videos processed, transcripts extracted
- **QC Status Reports**: Transcripts pending review
- **Error Reports**: Failed extractions, authentication issues
- **Usage Analytics**: API quota usage, rate limiting incidents

## 🚀 Advanced Features

### Batch Processing
- Process multiple channels simultaneously
- Queue-based processing for high volume
- Retry mechanisms for failed extractions

### Integration Options
- **Content Management Systems**: Export transcripts to CMS
- **Review Systems**: Integration with manual review tools
- **Notification Systems**: Slack/email alerts for QC completion

### AI-Powered QC (Optional)
- **Quality Scoring**: ML-based transcript quality assessment
- **Content Summarization**: Automatic content summaries
- **Issue Detection**: Advanced technical issue identification

This system provides a complete solution for channel owners to securely access their private video content, extract transcripts, and maintain quality control in production workflows.