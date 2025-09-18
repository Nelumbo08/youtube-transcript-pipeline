# YouTube Playlist Fetcher - User Guide

## 📋 What This Tool Does

This tool automatically:
1. Reads YouTube channel IDs from a CSV file
2. Explores each channel to find all playlists
3. Downloads video information from each playlist
4. Saves each playlist's data to a separate CSV file

## 🚀 Quick Start Guide

### Step 1: Get a YouTube API Key (One-time setup)

1. Go to: https://console.cloud.google.com
2. Click "Create Project" (or select an existing one)
3. Search for "YouTube Data API v3" and enable it
4. Go to "Credentials" → "Create Credentials" → "API Key"
5. Copy your API key (looks like: `AIzaSyA...`)

### Step 2: Prepare Your Channel IDs

Create a file named `channel_ids.csv` with YouTube channel IDs:

```
UCddiUEpeqJcYeBxX1IVBKvQ
UC4POpdrJVUoczd1KIOUiMTA
UCxxxxxxxxxxxxxxxxxxxxxx
```

**How to find a Channel ID:**
1. Go to any YouTube channel
2. Look at the URL:
   - If it shows `/channel/UCxxxxxx` - copy the UCxxxxxx part
   - If it shows `/@username` - click on any video, then click the channel name, the URL will show the channel ID

### Step 3: Run the Tool

#### For Windows Users:
1. Double-click `RUN_YOUTUBE_FETCHER.bat`
2. Follow the prompts

#### For Mac/Linux Users:
1. Open Terminal
2. Navigate to the folder: `cd /path/to/Script_Gen`
3. Run: `python3 simple_youtube_playlist_fetcher.py`

#### Alternative Method:
1. Open terminal/command prompt
2. Navigate to the Script_Gen folder
3. Run: `python simple_youtube_playlist_fetcher.py`

### Step 4: Enter Your API Key

When prompted:
1. Paste your YouTube API key
2. Choose 'y' to save it (you won't need to enter it again)

### Step 5: Wait for Processing

The tool will:
- Show progress for each channel
- Display how many playlists it found
- Save data as it processes each playlist

### Step 6: Find Your Data

Your data will be saved in the `playlist_data` folder:

```
playlist_data/
├── Channel Name 1/
│   ├── All Uploads_20250828.csv
│   ├── Playlist Name_20250828.csv
│   └── Another Playlist_20250828.csv
├── Channel Name 2/
│   ├── All Uploads_20250828.csv
│   └── Playlist Name_20250828.csv
```

## 📊 CSV File Contents

Each CSV file contains:
- **video_id**: YouTube video ID
- **title**: Video title
- **video_url**: Direct link to video
- **channel_name**: Channel that uploaded the video
- **published_at**: Upload date
- **duration**: Video length in minutes
- **view_count**: Number of views
- **like_count**: Number of likes
- **comment_count**: Number of comments
- **tags**: Video tags
- **description**: Video description (first 500 characters)
- **playlist_title**: Name of the playlist
- **fetch_date**: When the data was collected

## 🔧 Troubleshooting

### "API key is invalid"
- Check that you copied the entire API key
- Make sure YouTube Data API v3 is enabled in Google Cloud Console

### "No channel IDs found"
- Check that channel_ids.csv exists
- Make sure each channel ID starts with "UC"
- One channel ID per line

### "Error fetching playlist"
- The channel might be private or deleted
- API quota might be exceeded (wait 24 hours)

### "Module not found" error
- The script will try to install required packages automatically
- If it fails, run: `pip install google-api-python-client pandas isodate`

## 📈 API Quotas

YouTube API has daily quotas:
- Free tier: 10,000 units per day
- Each playlist fetch uses ~3 units
- Each batch of 50 videos uses ~3 units

Approximate limits:
- ~100 channels with 10 playlists each per day
- The tool automatically handles rate limits

## 💡 Tips

1. **Start Small**: Test with 1-2 channels first
2. **Save Your API Key**: Choose 'y' when prompted to save
3. **Check Quotas**: Monitor usage at console.cloud.google.com
4. **Regular Updates**: Run weekly/monthly for fresh data
5. **Large Channels**: Channels with many playlists may take longer

## 📝 Example Use Cases

- **Content Analysis**: Analyze video performance across playlists
- **Competitor Research**: Track upload frequency and engagement
- **Trend Analysis**: Monitor view counts and popularity over time
- **Content Planning**: Study successful video titles and tags
- **Academic Research**: Collect data for YouTube studies

## ❓ Need Help?

If you encounter issues:
1. Check the error message carefully
2. Ensure your API key is valid
3. Verify channel IDs are correct
4. Check your internet connection
5. Wait 24 hours if quota exceeded

## 📊 Sample channel_ids.csv

Create a file named `channel_ids.csv` with content like:

```
UCddiUEpeqJcYeBxX1IVBKvQ
UC4POpdrJVUoczd1KIOUiMTA
UC8butISFwT-Wl7EV0hUK0BQ
UCBJycsmduvYEL83R_U4JriQ
```

---

**Note**: This tool respects YouTube's Terms of Service and API quotas. Use responsibly and only for legitimate purposes.