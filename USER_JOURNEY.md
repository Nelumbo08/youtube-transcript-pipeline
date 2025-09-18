# User Journey Guide

## 🎯 Overview

This guide walks you through the two main use cases of the YouTube Transcript Pipeline:
1. **📋 Playlist Data Fetching** - Extract playlist metadata and video information
2. **📝 Transcript Extraction** - Extract video transcripts with multiple format options

Each use case supports **public**, **private**, and **all video types** within the scope of your authenticated account.

---

## 🔐 Authentication Levels

Before starting, understand the three authentication levels:

| Authentication Type | Access Level | Best For |
|-------------------|-------------|----------|
| **Basic Auth** | Your own public videos + limited private | Personal use |
| **Multi-Channel Auth** | Shared channels with permissions | Team collaboration |
| **Owner Auth** | Full private/draft access | Production pipelines |

---

## 📋 Use Case 1: Playlist Data Fetching

### Scenario A: Public Playlist Data Fetching

**Goal**: Extract video metadata, titles, descriptions from public playlists

#### Step 1: Quick Setup
```bash
# Ensure authentication
python extract_with_new_credentials.py

# Or use multi-channel manager
python multi_channel_manager.py profile list
```

#### Step 2: Fetch Public Playlist
```bash
# Method 1: Direct extraction (modify script with playlist URL)
python extract_with_new_credentials.py

# Method 2: Multi-channel CLI
python multi_channel_manager.py fetch playlists --profiles default_profile
```

#### Step 3: Access Results
```bash
# Check generated CSV
ls -la *.csv
head kuma_episodes_transcripts_pipe_separated.csv

# Browse transcript files
ls private_transcripts/
```

**Output Example**:
```csv
Episode,YouTube Link,Transcript
Episode 01,https://youtube.com/watch?v=abc123,"[00:00:12] Video content here"
Episode 02,https://youtube.com/watch?v=def456,"[00:00:08] More content here"
```

---

### Scenario B: Private Playlist Data Fetching

**Goal**: Access playlists from channels you own or have been granted access to

#### Step 1: Owner Authentication Setup
```bash
# Add channel owner profile
python private_video_manager.py add-owner my_channel

# Follow authentication prompts
# Grant all requested permissions in browser
```

#### Step 2: Verify Private Access
```bash
# List accessible videos
python private_video_manager.py list my_channel

# Should show private/unlisted videos
```

#### Step 3: Extract Private Playlist Data
```bash
# Search for specific playlist
python private_video_manager.py search my_channel --playlist-id PLxxxxxxxxxxxxxx

# Extract playlist data
python private_video_manager.py extract my_channel --playlist-mode
```

**Expected Output**:
- Private video metadata
- Draft video information  
- Scheduled content details
- Unlisted video access

---

### Scenario C: Multi-Channel Playlist Fetching

**Goal**: Process playlists across multiple channels simultaneously

#### Step 1: Multi-Channel Profile Setup
```bash
# Add multiple profiles
python multi_channel_manager.py profile add agency_account
python multi_channel_manager.py profile add client_channel_1
python multi_channel_manager.py profile add client_channel_2

# Authenticate each profile
python multi_channel_manager.py profile auth agency_account
```

#### Step 2: Batch Playlist Processing
```bash
# Fetch playlists from multiple channels
python multi_channel_manager.py fetch playlists \
    --profiles agency_account,client_channel_1,client_channel_2 \
    --output-format csv

# Monitor progress
tail -f logs/multi_channel_processing.log
```

#### Step 3: Consolidated Results
```bash
# Check combined output
ls -la multi_channel_results/
cat multi_channel_playlists_combined.csv
```

---

## 📝 Use Case 2: Transcript Extraction

### Scenario A: Public Video Transcript Extraction

**Goal**: Extract transcripts from public videos with captions

#### Step 1: Single Video/Playlist Extraction
```bash
# Extract from public playlist (hardcoded URL method)
python extract_with_new_credentials.py

# Check available transcript formats
ls private_transcripts/new_credentials_extraction/
```

**Generated Files per Video**:
- `video_id_clean.srt` - Standard subtitle format
- `video_id_timestamped.txt` - `[HH:MM:SS] text` format  
- `video_id_range.txt` - `[start --> end] text` format
- `video_id_simple.txt` - `[MM:SS] text` format
- `video_id_plain.txt` - Raw text without timestamps

#### Step 2: Quality Review
```bash
# Check transcript quality
head private_transcripts/new_credentials_extraction/*_timestamped.txt

# Verify timestamp accuracy
grep "\[00:" private_transcripts/new_credentials_extraction/*_timestamped.txt
```

#### Step 3: Export for Analysis
```bash
# Generate CSV for spreadsheet analysis
# CSV automatically created with pipe-separated transcripts
open kuma_episodes_transcripts_pipe_separated.csv
```

---

### Scenario B: Private Video Transcript Extraction

**Goal**: Extract transcripts from private/draft videos you own

#### Step 1: Owner Authentication (if not done)
```bash
# Set up owner authentication for private access
python private_video_manager.py add-owner production_channel

# Authenticate as channel owner
python private_video_manager.py auth production_channel
```

#### Step 2: Discover Private Videos
```bash
# List all private videos
python private_video_manager.py list production_channel

# Search for specific content
python private_video_manager.py search production_channel \
    --privacy private \
    --has-captions \
    --min-duration 300
```

#### Step 3: Extract Private Video Transcripts
```bash
# Extract transcripts from private videos
python private_video_manager.py extract production_channel \
    --limit 10 \
    --formats srt,txt,json

# Monitor extraction progress
python private_video_manager.py extract production_channel \
    --limit 50 \
    --concurrent 3 \
    --verbose
```

#### Step 4: Quality Control Review
```bash
# Run quality control check
python private_video_manager.py qc production_channel

# Review flagged content
cat qc_review_needed.txt

# Check QC reports
ls qc_reports/
```

---

### Scenario C: Draft Video Transcript Extraction (Production Pipeline)

**Goal**: Extract transcripts from draft/scheduled videos for production review

#### Step 1: Configure Draft Video Settings
```bash
# Edit owner configuration for draft detection
nano multi_channel_owner_config.yaml
```

**Configuration for Draft Videos**:
```yaml
draft_video_settings:
  detection_methods:
    - unlisted_recent        # Recently uploaded unlisted videos
    - unlisted_no_playlist   # Unlisted videos not in any playlist  
    - scheduled_content      # Scheduled for future publishing
  processing:
    treat_unlisted_as_draft: true
    auto_publish_detection: true
    draft_review_period: 7   # Days to consider as "draft"
```

#### Step 2: Discover Draft Content
```bash
# Search for draft/scheduled videos
python private_video_manager.py search production_channel \
    --privacy unlisted \
    --draft-detection \
    --max-age-days 7

# List videos needing review
python private_video_manager.py list production_channel --draft-only
```

#### Step 3: Production Transcript Extraction
```bash
# Extract transcripts for production review
python private_video_manager.py extract production_channel \
    --draft-only \
    --formats srt,txt \
    --include-metadata \
    --qc-enabled

# Bulk processing for production pipeline
python bulk_private_video_processor.py \
    --channel production_channel \
    --video-ids-file draft_video_ids.txt
```

#### Step 4: Production Review Workflow
```bash
# Generate production reports
python private_video_manager.py qc production_channel \
    --report-format json \
    --export-reports

# Check content ready for publishing
grep "READY_FOR_PUBLISH" qc_reports/production_channel_qc.json

# Flag content needing review
grep "NEEDS_REVIEW" qc_reports/production_channel_qc.json
```

---

## 🔄 Advanced Workflows

### Workflow 1: Multi-Channel Production Pipeline

**Goal**: Process multiple production channels simultaneously

#### Setup Multi-Channel Production
```bash
# Configure multiple production channels
nano multi_channel_owner_config.yaml
```

```yaml
channel_owners:
  main_production:
    channel_id: UCxxxxxxxxxxxxxxxxxxxxx
    owner_email: producer1@example.com
    processing_priority: 1
    
  secondary_production:
    channel_id: UCyyyyyyyyyyyyyyyyyyyyyy  
    owner_email: producer2@example.com
    processing_priority: 2
    
  draft_review:
    channel_id: UCzzzzzzzzzzzzzzzzzzzzz
    owner_email: reviewer@example.com
    processing_priority: 3
```

#### Execute Multi-Channel Processing
```bash
# Process all production channels
for channel in main_production secondary_production draft_review; do
    echo "Processing $channel..."
    python private_video_manager.py extract $channel --draft-only --concurrent 2
    python private_video_manager.py qc $channel --auto-flag
done

# Generate consolidated reports
python generate_production_report.py --all-channels --format csv
```

---

### Workflow 2: Scheduled Content Processing

**Goal**: Automatically process scheduled videos before publication

#### Setup Scheduled Processing
```bash
# Create scheduled processing script
cat > process_scheduled_content.sh << 'EOF'
#!/bin/bash
# Daily scheduled content processing

echo "=== Processing Scheduled Content $(date) ==="

# Find scheduled videos for next 3 days
python private_video_manager.py search production_channel \
    --scheduled \
    --publish-within 3 \
    --output scheduled_videos.txt

# Extract transcripts for review
python private_video_manager.py extract production_channel \
    --video-ids-file scheduled_videos.txt \
    --qc-enabled \
    --urgent-review

# Send notifications
python send_review_notifications.py --scheduled-content
EOF

chmod +x process_scheduled_content.sh
```

#### Automated Execution
```bash
# Run daily (add to cron)
./process_scheduled_content.sh

# Check results
ls scheduled_content_reports/
cat urgent_review_needed.txt
```

---

## 📊 Output Analysis & Integration

### CSV Analysis for Spreadsheets
```bash
# Generated CSV format
head -3 kuma_episodes_transcripts_pipe_separated.csv
```

**Output**:
```csv
Episode,YouTube Link,Transcript
Episode 01,https://youtube.com/watch?v=abc123,"[00:00:12] Welcome to our show|[00:00:15] Today we discuss..."
Episode 02,https://youtube.com/watch?v=def456,"[00:00:08] Previously on our show|[00:00:12] We covered..."
```

### Integration with External Tools
```bash
# Convert to JSON for API integration
python convert_csv_to_json.py kuma_episodes_transcripts_pipe_separated.csv

# Generate subtitle files for video editing
python extract_subtitles.py --format srt --output-dir subtitles/

# Create content summaries
python analyze_transcripts.py --input private_transcripts/ --summarize
```

---

## 🚨 Troubleshooting Common User Journey Issues

### Issue 1: Authentication Problems
```bash
# Symptom: 403 Forbidden errors
# Solution: Check authentication type

# For private videos, use owner authentication
python private_video_manager.py add-owner my_channel
# Not multi-channel authentication
```

### Issue 2: Missing Private Videos
```bash
# Symptom: No private videos found
# Solution: Verify Brand Account authentication

# Check which account you're authenticated as
python private_video_manager.py list my_channel --debug

# Should show correct channel name and owner email
```

### Issue 3: Quota Exceeded
```bash
# Symptom: API quota limit reached
# Solution: Use alternative credentials

# Switch to alternative credentials
cp credentialkuma2.json credentials.json

# Or modify script to use specific credentials
python extract_with_new_credentials.py --credentials credentialkuma2.json
```

### Issue 4: No Transcripts Available  
```bash
# Symptom: Videos found but no transcripts
# Solution: Check caption availability

# Verify captions exist
python private_video_manager.py search my_channel --has-captions

# Check caption settings
grep -A5 "captions:" config.yaml
```

---

## 🎯 Success Metrics

### Playlist Data Fetching Success
- ✅ CSV generated with all playlist videos
- ✅ Video metadata correctly extracted
- ✅ YouTube links functional and complete
- ✅ Privacy status accurately identified

### Transcript Extraction Success
- ✅ Multiple format files generated per video
- ✅ Timestamps properly formatted
- ✅ Text content accurate and complete
- ✅ Quality control flags appropriate content

### Production Pipeline Success
- ✅ Draft/scheduled videos identified
- ✅ Transcripts extracted before publication
- ✅ Quality issues flagged for review
- ✅ Production reports generated

---

## 📚 Next Steps

After completing your user journey:

1. **Review [Configuration Guide](CONFIGURATION_GUIDE.md)** - Optimize settings for your use case
2. **Check [API Reference](API_REFERENCE.md)** - Understand technical details
3. **Explore Advanced Features** - Multi-channel processing, quality control, automation
4. **Set Up Production Workflows** - Automated processing, scheduled runs, team collaboration

---

**User Journey Complete!** 🎉

You now understand how to use both main use cases of the YouTube Transcript Pipeline for public, private, and all video types within your authenticated scope.