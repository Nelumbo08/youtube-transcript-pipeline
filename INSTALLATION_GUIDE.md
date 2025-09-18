# Installation & Setup Guide

## 📋 Prerequisites

### System Requirements
- **Python**: 3.8 or higher
- **Operating System**: Windows, macOS, or Linux
- **Internet Connection**: Required for API access
- **Storage**: Minimum 1GB free space (more for large transcript collections)

### Google Cloud Requirements
- **Google Account**: Personal or GSuite account
- **Google Cloud Console**: Access to create projects
- **YouTube Data API v3**: Must be enabled
- **OAuth2 Credentials**: Desktop Application type

---

## 🚀 Step 1: Environment Setup

### Clone Repository
```bash
# Download the pipeline
git clone <repository-url>
cd youtube_playlist_fetcher

# Verify structure
ls -la
```

### Python Virtual Environment Setup
```bash
# Create virtual environment
python -m venv youtube

# Activate virtual environment
# Linux/macOS:
source youtube/bin/activate

# Windows:
youtube\Scripts\activate

# Verify activation (should show virtual env path)
which python
```

### Install Dependencies
```bash
# Install all required packages
pip install -r requirements.txt

# Verify installation
pip list | grep google
```

**Expected Packages:**
- google-auth==2.23.4
- google-auth-oauthlib==1.1.0
- google-api-python-client==2.108.0
- youtube-transcript-api==0.6.1

---

## 🔑 Step 2: Google Cloud Console Setup

### Create Google Cloud Project

1. **Go to Google Cloud Console**
   - Visit: https://console.cloud.google.com/
   - Sign in with your Google account

2. **Create New Project**
   ```
   Project Name: YouTube Transcript Pipeline
   Project ID: youtube-transcript-[random-string]
   Location: No organization (for personal use)
   ```

3. **Enable YouTube Data API v3**
   - Go to "APIs & Services" → "Library"
   - Search for "YouTube Data API v3"
   - Click "Enable"

### Configure OAuth2 Consent Screen

1. **Navigate to OAuth Consent Screen**
   - "APIs & Services" → "OAuth consent screen"

2. **User Type Selection**
   ```
   External: For personal/public use
   Internal: For GSuite organization only
   ```

3. **App Information**
   ```
   App Name: YouTube Transcript Pipeline
   User Support Email: [your-email]
   Developer Contact: [your-email]
   ```

4. **Scopes (Add these specific scopes)**
   ```
   https://www.googleapis.com/auth/youtube.readonly
   https://www.googleapis.com/auth/youtube.force-ssl
   ```

5. **Test Users (for development)**
   - Add your email address
   - Add any collaborator email addresses

### Create OAuth2 Credentials

1. **Navigate to Credentials**
   - "APIs & Services" → "Credentials"

2. **Create Credentials**
   - Click "+ CREATE CREDENTIALS"
   - Select "OAuth 2.0 Client IDs"

3. **Application Type Configuration**
   ```
   Application Type: Desktop Application
   Name: YouTube Transcript Desktop Client
   ```

4. **Download Credentials**
   - Click "Download JSON"
   - Save as `credentials.json` in project root

**⚠️ Important**: Use "Desktop Application" type, NOT "Web Application"

---

## 🔧 Step 3: Initial Configuration

### Basic Configuration File
```bash
# Copy example configuration
cp config.yaml.example config.yaml  # If exists, or create new

# Edit configuration
nano config.yaml
```

**Basic `config.yaml` setup:**
```yaml
# OAuth2 Settings
oauth:
  scopes:
    - https://www.googleapis.com/auth/youtube.readonly
    - https://www.googleapis.com/auth/youtube.force-ssl
  token_file: token.json

# Video Filtering
video_filters:
  privacy_status:
    - private
    - unlisted
  fetch_public: true
  max_videos_per_run: 50

# Caption Settings
captions:
  preferred_languages:
    - en
    - en-US
  download_auto_generated: true
  
# Storage Settings
storage:
  organize_by: channel
  filename_format: "{video_id}_{title}_{language}.{format}"
```

### Create Output Directories
```bash
# Create necessary directories
mkdir -p private_transcripts
mkdir -p logs
mkdir -p tokens
mkdir -p credentials

# Set permissions (Linux/macOS)
chmod 755 private_transcripts logs tokens
chmod 700 credentials  # More restrictive for credentials
```

---

## ✅ Step 4: Authentication Test

### Test Basic Authentication
```bash
# Test single playlist extraction
python extract_with_new_credentials.py

# Expected: Browser opens for OAuth flow
# Grant permissions and return to terminal
```

### Test Multi-Channel CLI
```bash
# List available commands
python multi_channel_manager.py --help

# Test profile management
python multi_channel_manager.py profile list
```

### Test Private Video Manager
```bash
# Check private video management
python private_video_manager.py --help

# Add owner profile (will prompt for authentication)
python private_video_manager.py add-owner test_channel
```

---

## 🔐 Step 5: Advanced Authentication Setup

### For Multiple Channels

1. **Create Channel-Specific Credentials**
   - Repeat Google Cloud Console steps for each channel owner
   - Save credentials as `credentials_channel1.json`, etc.

2. **Configure Multi-Channel Settings**
   ```bash
   # Edit multi-channel configuration
   nano multi_channel_owner_config.yaml
   ```

3. **Add Channel Owners**
   ```yaml
   channel_owners:
     channel1:
       owner_email: owner1@example.com
       credentials_file: credentials_channel1.json
       channel_id: UCxxxxxxxxxxxxxxxxxxxxx
       output_dir: private_transcripts/channel1
   ```

### For Brand Accounts

1. **Brand Account Identification**
   - Ensure credentials are created by Brand Account owner
   - Use owner email (not manager email)

2. **Test Brand Account Access**
   ```bash
   python private_video_manager.py auth channel_name
   # Should authenticate to correct Brand Account
   ```

---

## 🧪 Step 6: Verification & Testing

### Quick System Test
```bash
# Test complete pipeline
./run_tests.sh  # If available

# Or manual tests:
python -c "import googleapiclient.discovery; print('✅ Google API Client installed')"
python -c "import youtube_transcript_api; print('✅ YouTube Transcript API installed')"
```

### Test with Public Playlist
```bash
# Test with a public playlist
python extract_with_new_credentials.py \
  --playlist "https://www.youtube.com/playlist?list=PLxxxxxxxxxxxxxxxxxxxxxx" \
  --credentials "credentials.json"
```

### Verify Output
```bash
# Check generated files
ls -la private_transcripts/
ls -la *.csv

# Check logs for errors
tail -f logs/transcript_fetcher.log
```

---

## 🔧 Step 7: Environment Variables (Optional)

### Create `.env` File
```bash
# Copy example
cp .env.example .env

# Edit with your settings
nano .env
```

**Recommended `.env` settings:**
```bash
# Debug and logging
DEBUG=0
LOG_LEVEL=INFO

# API settings
YOUTUBE_API_QUOTA_LIMIT=10000
CONCURRENT_REQUESTS=3

# Storage settings
DEFAULT_OUTPUT_DIR=private_transcripts
ARCHIVE_OLD_FILES=true

# Security settings
ENCRYPT_TOKENS=false
AUTO_TOKEN_REFRESH=true
```

---

## 🚨 Troubleshooting Installation

### Common Issues & Solutions

#### 1. Python/Pip Issues
```bash
# Python version check
python --version  # Should be 3.8+

# Virtual environment not activating
deactivate
rm -rf youtube
python -m venv youtube
source youtube/bin/activate

# Pip upgrade
pip install --upgrade pip
```

#### 2. Google API Issues
```bash
# Check API credentials
python -c "
import json
with open('credentials.json') as f:
    creds = json.load(f)
    print('Type:', creds.get('installed', {}).get('client_id', 'MISSING'))
"

# Should show client ID, not 'MISSING'
```

#### 3. OAuth2 Errors
```bash
# Common fix: Delete existing tokens
rm -f token.json tokens/*.json

# Re-authenticate
python extract_with_new_credentials.py
```

#### 4. Permission Errors
```bash
# Linux/macOS permission fix
chmod +x *.py
chmod 755 run_*.sh

# Credentials permissions
chmod 600 credentials*.json
```

#### 5. Import Errors
```bash
# Check Python path
python -c "import sys; print('\n'.join(sys.path))"

# Reinstall dependencies
pip uninstall -y google-auth google-auth-oauthlib google-api-python-client
pip install -r requirements.txt
```

---

## 🎯 Step 8: First Use Cases

### Use Case 1: Extract Public Playlist
```bash
# Simple public playlist extraction
python extract_with_new_credentials.py
# Follow prompts to enter playlist URL
```

### Use Case 2: Private Video Access
```bash
# Set up owner authentication
python private_video_manager.py add-owner my_channel

# List private videos
python private_video_manager.py list my_channel

# Extract transcripts
python private_video_manager.py extract my_channel --limit 5
```

---

## 📚 Next Steps

After successful installation:

1. **Read [User Journey Guide](USER_JOURNEY.md)** - Learn the two main use cases
2. **Review [Configuration Guide](CONFIGURATION_GUIDE.md)** - Customize settings
3. **Check [File Reference](FILE_REFERENCE.md)** - Understand all components
4. **Explore [API Reference](API_REFERENCE.md)** - Advanced usage

---

## 🆘 Getting Help

### Self-Diagnosis
```bash
# Run system check
python -m pip check

# Test API access
python -c "
from googleapiclient.discovery import build
print('✅ Google API Client working')
"

# Check file permissions
ls -la credentials*.json
```

### Log Analysis
```bash
# Enable debug logging
export DEBUG=1
python private_video_manager.py --verbose

# Check for common error patterns
grep -i error logs/*.log
grep -i "403\|401\|quota" logs/*.log
```

### Reset Installation
```bash
# Complete reset (backup important files first)
deactivate
rm -rf youtube
rm -f token*.json tokens/*.json
# Then restart from Step 1
```

---

**Installation Complete!** 🎉

Your YouTube Transcript Pipeline is ready to use. Continue with the [User Journey Guide](USER_JOURNEY.md) to start extracting transcripts.