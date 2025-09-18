# Brand Account Private Video Access Guide

## Problem
Brand Accounts have different ownership structures that affect API access to private videos.

## Root Cause
- `kumainenglish@gmail.com` is a **Manager**, not the **Owner** of the Brand Account
- Only the **Owner** can access private videos via `forMine=True` 
- Private videos don't appear in uploads playlist for non-owners

## Solutions

### Solution 1: Use Brand Account Owner Credentials

1. **Find the Owner Account:**
   - Go to YouTube Studio → Settings → Permissions
   - Look for the account with "Owner" role (not "Manager")
   - This is usually the Google account that originally created the Brand Account

2. **Create OAuth with Owner Account:**
   - Login to Google Cloud Console with the **Owner account**
   - Create new OAuth 2.0 credentials
   - Download credentials.json
   - Use these credentials for authentication

3. **Authenticate with Owner:**
   ```bash
   python3 private_video_manager.py add-owner kuma_owner \
       --credentials-file "/path/to/owner/credentials.json" \
       --owner-email "owner@gmail.com" \
       --owner-name "Brand Account Owner"
   
   python3 private_video_manager.py auth kuma_owner
   ```

### Solution 2: Grant API Access to Manager

If you want to keep using `kumainenglish@gmail.com`:

1. **Owner must grant full access:**
   - Owner goes to YouTube Studio → Settings → Permissions
   - Change `kumainenglish@gmail.com` from "Manager" to "Owner"
   - Or add specific API permissions

2. **Re-authenticate with updated permissions:**
   ```bash
   python3 private_video_manager.py revoke kuma_english
   python3 private_video_manager.py auth kuma_english
   ```

### Solution 3: Use Google Brand Account API

For advanced cases, use the Brand Account specific API methods:

1. **List Brand Accounts:**
   ```python
   # Get all Brand Accounts accessible to authenticated user
   brand_accounts = service.channels().list(
       part="snippet,brandingSettings",
       managedByMe=True
   ).execute()
   ```

2. **Act on behalf of Brand Account:**
   ```python
   # Use onBehalfOfContentOwner parameter
   videos = service.videos().list(
       part="snippet,status",
       onBehalfOfContentOwner="OWNER_CHANNEL_ID"
   ).execute()
   ```

## Testing Private Video Access

### Test 1: Check Current Access Level
```bash
python3 debug_private_access.py kuma_english
```

Look for:
- `forMine=True` results: Should find videos if you're owner
- `mine=True` results: Should find your personal channel
- Missing videos in uploads playlist

### Test 2: Direct Video Access Test
Get a private video ID from YouTube Studio, then:
```bash
python3 test_private_video_direct.py kuma_english VIDEO_ID
```

### Test 3: Manual Verification
1. Go to YouTube Studio
2. Content → Videos
3. Filter: Privacy Status → "Private"
4. Copy a video ID
5. Test if API can access it

## Expected Results

### ✅ If Owner Account:
- `forMine=True` finds all videos (including private)
- `mine=True` finds personal channel
- Direct video access works for private videos
- Private videos appear in search results

### ❌ If Manager Account:
- `forMine=True` finds 0 videos
- `mine=True` finds 0 channels  
- Private videos missing from uploads playlist
- Limited API access to private content

## Next Steps

1. **Identify the Brand Account Owner**
2. **Get Owner to create OAuth credentials**
3. **Re-authenticate with Owner account**
4. **Test private video access**

The system is working correctly - we just need the right account permissions for Brand Account private video access.