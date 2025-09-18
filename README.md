# YouTube Playlist Fetcher 📺

A simple, user-friendly tool to automatically fetch and save YouTube playlist data from multiple channels.

## ✨ Features

- **Automatic Playlist Discovery**: Finds all public playlists from YouTube channels
- **Comprehensive Data Collection**: Fetches video titles, views, likes, comments, duration, and more
- **Organized Output**: Creates separate CSV files for each playlist
- **User-Friendly**: No coding knowledge required
- **Batch Processing**: Process multiple channels at once
- **Smart Organization**: Automatically creates folders for each channel

## 📁 Files in This Directory

- `simple_youtube_playlist_fetcher.py` - Main script that does all the work
- `channel_ids.csv` - Your input file with YouTube channel IDs
- `channel_ids_example.csv` - Example channel IDs to test with
- `HOW_TO_USE.md` - Detailed user guide
- `RUN_YOUTUBE_FETCHER.bat` - One-click launcher for Windows
- `run_youtube_fetcher.sh` - One-click launcher for Mac/Linux

## 🚀 Quick Start

### 1️⃣ Get YouTube API Key
1. Visit https://console.cloud.google.com
2. Create a new project
3. Enable "YouTube Data API v3"
4. Create credentials → API Key
5. Copy your API key

### 2️⃣ Add Channel IDs
Edit `channel_ids.csv` and add YouTube channel IDs (one per line):
```
UCddiUEpeqJcYeBxX1IVBKvQ
UC8butISFwT-Wl7EV0hUK0BQ
```

### 3️⃣ Run the Tool

#### Windows:
Double-click `RUN_YOUTUBE_FETCHER.bat`

#### Mac/Linux:
Double-click `run_youtube_fetcher.sh` or run:
```bash
./run_youtube_fetcher.sh
```

#### Command Line:
```bash
python simple_youtube_playlist_fetcher.py
```

### 4️⃣ Find Your Data
Check the `playlist_data` folder for CSV files organized by channel.

## 📊 Output Structure

```
playlist_data/
├── Channel_Name_1/
│   ├── All_Uploads_20250828.csv
│   ├── Playlist_1_20250828.csv
│   └── Playlist_2_20250828.csv
└── Channel_Name_2/
    ├── All_Uploads_20250828.csv
    └── Playlist_1_20250828.csv
```

## 📈 CSV Data Fields

Each CSV file contains:
- Video ID & URL
- Title & Description
- Channel Information
- View, Like, Comment counts
- Duration
- Upload date
- Tags
- Playlist information
- Fetch timestamp

## ⚙️ Requirements

- Python 3.7 or higher
- Internet connection
- YouTube Data API key

Required Python packages (auto-installed):
- google-api-python-client
- pandas
- isodate

## 🔍 Finding Channel IDs

1. Go to any YouTube channel
2. Check the URL:
   - Format: `youtube.com/channel/UCxxxxxx` → Use the UCxxxxxx part
   - Format: `youtube.com/@username` → Click on a video, then the channel name

## 📝 Notes

- **API Quota**: YouTube provides 10,000 units per day (free)
- **Processing Time**: ~1-2 minutes per channel depending on playlist count
- **Rate Limiting**: Built-in to respect API limits
- **Error Handling**: Skips private/deleted content gracefully

## 🆘 Troubleshooting

| Issue | Solution |
|-------|----------|
| "API key invalid" | Check API key is complete and YouTube Data API v3 is enabled |
| "No channel IDs found" | Ensure channel_ids.csv exists with valid IDs |
| "Module not found" | Script will auto-install, or run: `pip install google-api-python-client pandas isodate` |
| "Quota exceeded" | Wait 24 hours for quota reset |

## 💡 Tips

1. Test with 1-2 channels first
2. Save your API key when prompted
3. Monitor API usage at console.cloud.google.com
4. Run periodically for updated data
5. Use channel_ids_example.csv for testing

## 📜 License

Free to use for personal and educational purposes.

## 🤝 Support

For issues or questions:
1. Check HOW_TO_USE.md for detailed instructions
2. Ensure all requirements are met
3. Verify API key and channel IDs are correct

---

**Happy Data Fetching! 🎉**