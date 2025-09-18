# YouTube Transcript Fetcher

Automated transcript extraction tool for private, unlisted, and public YouTube videos using OAuth2 authentication.

## Important Note on Draft Videos

**This tool CANNOT access true draft/unpublished videos.** The YouTube API only provides access to videos with the following privacy statuses:
- `public` - Visible to everyone
- `private` - Only visible to the owner (accessible with OAuth2)
- `unlisted` - Accessible via direct link (accessible with OAuth2)

Draft videos that haven't been published yet are not exposed through any YouTube API endpoints.

## Features

- OAuth2 authentication for accessing private/unlisted videos
- Bulk transcript download from your YouTube channel
- Fallback to youtube-transcript-api for public videos
- SQLite database for tracking processed videos
- Organized file storage with metadata
- Support for multiple caption languages and formats
- CLI interface with progress tracking
- Automatic retry with exponential backoff

## Prerequisites

1. **Google Cloud Console Setup:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable YouTube Data API v3
   - Create OAuth 2.0 credentials (Desktop application type)
   - Download the credentials as `credentials.json`

2. **Python Requirements:**
   - Python 3.8 or higher
   - pip package manager

## Installation

1. Clone the repository:
```bash
cd youtube_playlist_fetcher
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Place your `credentials.json` file in the project root

## Configuration

Edit `config.yaml` to customize:
- OAuth scopes and settings
- Video filtering options
- Caption preferences (languages, formats)
- Storage organization
- Retry settings

## Usage

### First-time Authentication
```bash
python youtube_transcript_fetcher.py auth
```
This will open a browser window for OAuth2 authentication. Grant the necessary permissions.

### Fetch All Transcripts
```bash
python youtube_transcript_fetcher.py fetch
```

### Fetch with Options
```bash
# Only private videos
python youtube_transcript_fetcher.py fetch --privacy private

# Limit to 10 videos
python youtube_transcript_fetcher.py fetch --limit 10

# Skip already downloaded transcripts
python youtube_transcript_fetcher.py fetch --skip-existing

# Filter by date range
python youtube_transcript_fetcher.py fetch --start-date 2024-01-01 --end-date 2024-12-31
```

### Fetch Single Video
```bash
python youtube_transcript_fetcher.py fetch-single VIDEO_ID
```

### Check Status
```bash
python youtube_transcript_fetcher.py status
```

### List Videos in Database
```bash
python youtube_transcript_fetcher.py list-videos
```

### Export Metadata
```bash
python youtube_transcript_fetcher.py export-metadata
```

### Revoke Authentication
```bash
python youtube_transcript_fetcher.py revoke
```

## File Structure

```
youtube_playlist_fetcher/
├── src/
│   ├── auth.py              # OAuth2 authentication
│   ├── video_discovery.py   # Video fetching logic
│   ├── caption_manager.py   # Caption/transcript handling
│   └── storage_manager.py   # File and database storage
├── transcripts/             # Downloaded transcripts
├── data/                    # SQLite database
├── logs/                    # Application logs
├── credentials.json         # Google OAuth2 credentials (you provide)
├── token.json              # Stored authentication token (auto-generated)
├── config.yaml             # Configuration settings
└── .env                    # Environment variables
```

## Output Format

Transcripts are saved as:
- Text files with timestamps
- Metadata JSON files with video information
- Organized by channel/date/playlist (configurable)

Example transcript format:
```
[00:00] Introduction to the topic
[00:15] Main points discussion
[01:30] Conclusion
```

## Limitations

1. **Cannot access draft videos** - Only published videos (public/private/unlisted)
2. **Requires edit permissions** - For official API caption download
3. **API Quota limits** - Default 10,000 units/day
4. **Caption availability** - Not all videos have captions

## Troubleshooting

### Authentication Issues
- Ensure `credentials.json` is in the correct location
- Check that YouTube Data API v3 is enabled in Google Cloud Console
- Verify OAuth2 consent screen is configured

### No Transcripts Found
- Video might not have captions enabled
- Check if captions are in draft status
- Try the unofficial API fallback method

### Rate Limiting
- The tool implements automatic retry with exponential backoff
- Adjust `retry` settings in `config.yaml` if needed

## Security Notes

- Never commit `credentials.json` or `token.json` to version control
- Keep your API credentials secure
- The tool stores refresh tokens locally for convenience

## License

MIT License - See LICENSE file for details