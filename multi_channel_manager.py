#!/usr/bin/env python3

import click
import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv
from colorama import init, Fore, Style
from datetime import datetime
from tabulate import tabulate

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.multi_channel_auth import MultiChannelAuthManager
from src.multi_channel_fetcher import MultiChannelContentFetcher

init(autoreset=True)
load_dotenv()

@click.group()
def cli():
    """Multi-Channel YouTube API Manager - Unified access to multiple YouTube channels"""
    pass

# ================== PROFILE MANAGEMENT ==================

@cli.group()
def profile():
    """Manage channel profiles and authentication"""
    pass

@profile.command('add')
@click.argument('profile_name')
@click.argument('credentials_file')
@click.option('--output-dir', help='Custom output directory for this profile')
def add_profile(profile_name, credentials_file, output_dir):
    """Add a new channel profile"""
    try:
        auth_manager = MultiChannelAuthManager()
        
        if auth_manager.add_channel_profile(profile_name, credentials_file, output_dir):
            print(f"{Fore.GREEN}✓ Profile '{profile_name}' added successfully!{Style.RESET_ALL}")
            print(f"Next step: Run 'python multi_channel_manager.py profile auth {profile_name}' to authenticate")
        else:
            print(f"{Fore.RED}✗ Failed to add profile{Style.RESET_ALL}")
            sys.exit(1)
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

@profile.command('auth')
@click.argument('profile_name', required=False)
@click.option('--all', 'auth_all', is_flag=True, help='Authenticate all profiles')
def authenticate_profile(profile_name, auth_all):
    """Authenticate channel profile(s)"""
    try:
        auth_manager = MultiChannelAuthManager()
        
        if auth_all:
            print(f"{Fore.CYAN}Authenticating all profiles...{Style.RESET_ALL}")
            results = auth_manager.authenticate_all_profiles()
            
            success_count = sum(1 for r in results.values() if r)
            total_count = len(results)
            
            print(f"\n{Fore.GREEN}Authentication Summary: {success_count}/{total_count} successful{Style.RESET_ALL}")
            
        elif profile_name:
            print(f"{Fore.CYAN}Authenticating profile '{profile_name}'...{Style.RESET_ALL}")
            if auth_manager.authenticate_profile(profile_name):
                print(f"{Fore.GREEN}✓ Authentication successful!{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}✗ Authentication failed{Style.RESET_ALL}")
                sys.exit(1)
        else:
            print(f"{Fore.YELLOW}Please specify a profile name or use --all{Style.RESET_ALL}")
            
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

@profile.command('list')
def list_profiles():
    """List all channel profiles"""
    try:
        auth_manager = MultiChannelAuthManager()
        profiles = auth_manager.list_profiles()
        
        if not profiles:
            print(f"{Fore.YELLOW}No profiles found. Add profiles using 'profile add' command.{Style.RESET_ALL}")
            return
        
        print(f"\n{Fore.CYAN}=== Channel Profiles ==={Style.RESET_ALL}")
        
        table_data = []
        for profile in profiles:
            status = f"{Fore.GREEN}✓{Style.RESET_ALL}" if profile['is_authenticated'] else f"{Fore.RED}✗{Style.RESET_ALL}"
            table_data.append([
                profile['profile_name'],
                profile['channel_name'],
                profile['channel_id'][:15] + '...' if len(profile['channel_id']) > 15 else profile['channel_id'],
                profile['video_count'],
                status,
                profile['last_authenticated'][:19] if profile['last_authenticated'] else 'Never'
            ])
        
        headers = ['Profile', 'Channel Name', 'Channel ID', 'Videos', 'Auth', 'Last Auth']
        print(tabulate(table_data, headers=headers, tablefmt='grid'))
        
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")

@profile.command('remove')
@click.argument('profile_name')
@click.confirmation_option(prompt='Are you sure you want to remove this profile?')
def remove_profile(profile_name):
    """Remove a channel profile"""
    try:
        auth_manager = MultiChannelAuthManager()
        
        if auth_manager.remove_profile(profile_name):
            print(f"{Fore.GREEN}✓ Profile '{profile_name}' removed successfully{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}✗ Failed to remove profile{Style.RESET_ALL}")
            sys.exit(1)
            
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

@profile.command('status')
@click.argument('profile_name', required=False)
def profile_status(profile_name):
    """Check authentication status of profiles"""
    try:
        auth_manager = MultiChannelAuthManager()
        
        if profile_name:
            status = auth_manager.check_authentication_status(profile_name)
            is_auth = status.get(profile_name, False)
            color = Fore.GREEN if is_auth else Fore.RED
            status_text = "Authenticated" if is_auth else "Not Authenticated"
            print(f"{color}{profile_name}: {status_text}{Style.RESET_ALL}")
        else:
            status = auth_manager.check_authentication_status()
            
            print(f"\n{Fore.CYAN}=== Authentication Status ==={Style.RESET_ALL}")
            for name, is_auth in status.items():
                color = Fore.GREEN if is_auth else Fore.RED
                status_text = "✓ Authenticated" if is_auth else "✗ Not Authenticated"
                print(f"{color}{name}: {status_text}{Style.RESET_ALL}")
                
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")

@profile.command('revoke')
@click.argument('profile_name')
def revoke_profile(profile_name):
    """Revoke authentication token for a profile"""
    try:
        auth_manager = MultiChannelAuthManager()
        
        if auth_manager.revoke_profile_token(profile_name):
            print(f"{Fore.GREEN}✓ Token revoked for '{profile_name}'{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}✗ Failed to revoke token{Style.RESET_ALL}")
            
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")

# ================== CONTENT FETCHING ==================

@cli.group()
def fetch():
    """Fetch content from YouTube channels"""
    pass

@fetch.command('videos')
@click.option('--profiles', help='Comma-separated list of profile names (default: all)')
@click.option('--privacy', type=click.Choice(['private', 'unlisted', 'public', 'all']), 
              default='all', help='Filter videos by privacy status')
@click.option('--limit', type=int, help='Limit number of videos per channel')
@click.option('--export', help='Export results to JSON file')
def fetch_videos(profiles, privacy, limit, export):
    """Fetch videos from multiple channels"""
    try:
        auth_manager = MultiChannelAuthManager()
        fetcher = MultiChannelContentFetcher(auth_manager)
        
        profile_names = profiles.split(',') if profiles else None
        
        if privacy == 'all':
            privacy_filter = ['private', 'unlisted', 'public']
        else:
            privacy_filter = [privacy]
        
        print(f"{Fore.CYAN}Fetching videos from channels...{Style.RESET_ALL}")
        results = fetcher.fetch_all_videos(profile_names, privacy_filter, limit)
        
        # Display results
        total_videos = 0
        total_channels = 0
        for profile_name, data in results.items():
            if 'error' in data:
                print(f"{Fore.RED}❌ {profile_name}: {data['error']}{Style.RESET_ALL}")
            else:
                count = data.get('total_found', 0)
                channels_count = data.get('total_channels', 0)
                total_videos += count
                total_channels += channels_count
                
                print(f"{Fore.GREEN}✅ {profile_name}: {count} videos from {channels_count} channels{Style.RESET_ALL}")
                
                # Show breakdown by channel if multiple channels found
                if channels_count > 1 and 'channels_info' in data:
                    for channel_info in data['channels_info']:
                        access_type = channel_info.get('access_type', 'unknown')
                        print(f"   📺 {channel_info['name']} ({access_type}): {channel_info['videos_found']} videos")
        
        print(f"\n{Fore.CYAN}Total: {total_videos} videos from {total_channels} channels{Style.RESET_ALL}")
        
        # Export if requested
        if export:
            with open(export, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"{Fore.GREEN}✓ Results exported to {export}{Style.RESET_ALL}")
        
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

@fetch.command('transcripts')
@click.option('--profiles', help='Comma-separated list of profile names (default: all)')
@click.option('--privacy', type=click.Choice(['private', 'unlisted', 'public', 'all']), 
              default='all', help='Filter videos by privacy status')
@click.option('--limit', type=int, help='Limit number of videos per channel')
@click.option('--skip-existing', is_flag=True, help='Skip videos with existing transcripts')
def fetch_transcripts(profiles, privacy, limit, skip_existing):
    """Fetch transcripts from multiple channels"""
    try:
        auth_manager = MultiChannelAuthManager()
        fetcher = MultiChannelContentFetcher(auth_manager)
        
        profile_names = profiles.split(',') if profiles else None
        
        if privacy == 'all':
            privacy_filter = ['private', 'unlisted', 'public']
        else:
            privacy_filter = [privacy]
        
        print(f"{Fore.CYAN}Fetching transcripts from channels...{Style.RESET_ALL}")
        results = fetcher.fetch_all_transcripts(profile_names, privacy_filter, limit, skip_existing)
        
        # Display results
        total_success = 0
        total_failed = 0
        
        for profile_name, data in results.items():
            if 'error' in data:
                print(f"{Fore.RED}❌ {profile_name}: {data['error']}{Style.RESET_ALL}")
            elif 'message' in data:
                print(f"{Fore.YELLOW}⚠️  {profile_name}: {data['message']}{Style.RESET_ALL}")
            else:
                success = data.get('success_count', 0)
                failed = data.get('failed_count', 0)
                total_success += success
                total_failed += failed
                
                channel_name = data.get('channel_info', {}).get('name', 'Unknown')
                print(f"{Fore.GREEN}✅ {profile_name} ({channel_name}): {success} successful, {failed} failed{Style.RESET_ALL}")
                print(f"   📁 Output: {data.get('output_dir', 'Unknown')}")
        
        print(f"\n{Fore.CYAN}=== Summary ==={Style.RESET_ALL}")
        print(f"Total successful: {total_success}")
        print(f"Total failed: {total_failed}")
        
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

@fetch.command('playlists')
@click.option('--profiles', help='Comma-separated list of profile names (default: all)')
@click.option('--export', help='Export results to JSON file')
def fetch_playlists(profiles, export):
    """Fetch playlists from multiple channels"""
    try:
        auth_manager = MultiChannelAuthManager()
        fetcher = MultiChannelContentFetcher(auth_manager)
        
        profile_names = profiles.split(',') if profiles else None
        
        print(f"{Fore.CYAN}Fetching playlists from channels...{Style.RESET_ALL}")
        results = fetcher.fetch_all_playlists(profile_names)
        
        # Display results
        total_playlists = 0
        for profile_name, data in results.items():
            if 'error' in data:
                print(f"{Fore.RED}❌ {profile_name}: {data['error']}{Style.RESET_ALL}")
            else:
                count = data.get('total_found', 0)
                total_playlists += count
                print(f"{Fore.GREEN}✅ {profile_name}: {count} playlists{Style.RESET_ALL}")
                
                # Show playlist details
                for playlist in data.get('playlists', []):
                    print(f"   📋 {playlist['title']} ({playlist['video_count']} videos)")
        
        print(f"\n{Fore.CYAN}Total playlists found: {total_playlists}{Style.RESET_ALL}")
        
        # Export if requested
        if export:
            with open(export, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"{Fore.GREEN}✓ Results exported to {export}{Style.RESET_ALL}")
        
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

@fetch.command('playlist-videos')
@click.argument('playlist_id')
@click.argument('profile_name')
@click.option('--limit', type=int, help='Limit number of videos')
@click.option('--export', help='Export results to JSON file')
def fetch_playlist_videos(playlist_id, profile_name, limit, export):
    """Fetch videos from a specific playlist"""
    try:
        auth_manager = MultiChannelAuthManager()
        fetcher = MultiChannelContentFetcher(auth_manager)
        
        print(f"{Fore.CYAN}Fetching videos from playlist {playlist_id}...{Style.RESET_ALL}")
        results = fetcher.fetch_playlist_videos(playlist_id, profile_name, limit)
        
        if 'error' in results:
            print(f"{Fore.RED}❌ Error: {results['error']}{Style.RESET_ALL}")
            sys.exit(1)
        
        videos = results.get('videos', [])
        print(f"{Fore.GREEN}✅ Found {len(videos)} videos in playlist{Style.RESET_ALL}")
        
        # Show video details
        for i, video in enumerate(videos[:10]):  # Show first 10
            print(f"   {i+1}. {video['title']}")
        
        if len(videos) > 10:
            print(f"   ... and {len(videos) - 10} more videos")
        
        # Export if requested
        if export:
            with open(export, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"{Fore.GREEN}✓ Results exported to {export}{Style.RESET_ALL}")
        
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

# ================== SEARCH AND ANALYSIS ==================

@cli.group()
def search():
    """Search and analyze content across channels"""
    pass

@search.command('videos')
@click.argument('query')
@click.option('--profiles', help='Comma-separated list of profile names (default: all)')
@click.option('--limit', type=int, default=50, help='Max results per channel')
@click.option('--export', help='Export results to JSON file')
def search_videos(query, profiles, limit, export):
    """Search for videos across multiple channels"""
    try:
        auth_manager = MultiChannelAuthManager()
        fetcher = MultiChannelContentFetcher(auth_manager)
        
        profile_names = profiles.split(',') if profiles else None
        
        print(f"{Fore.CYAN}Searching for '{query}' across channels...{Style.RESET_ALL}")
        results = fetcher.search_videos_across_channels(query, profile_names, limit)
        
        total_found = 0
        for profile_name, data in results.items():
            if 'error' in data:
                print(f"{Fore.RED}❌ {profile_name}: {data['error']}{Style.RESET_ALL}")
            else:
                count = data.get('total_found', 0)
                total_found += count
                print(f"{Fore.GREEN}✅ {profile_name}: {count} videos found{Style.RESET_ALL}")
                
                # Show first few results
                for video in data.get('videos', [])[:3]:
                    print(f"   📹 {video['title']}")
        
        print(f"\n{Fore.CYAN}Total results: {total_found}{Style.RESET_ALL}")
        
        # Export if requested
        if export:
            with open(export, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"{Fore.GREEN}✓ Results exported to {export}{Style.RESET_ALL}")
        
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

# ================== STATISTICS AND REPORTING ==================

@cli.command('stats')
@click.option('--profiles', help='Comma-separated list of profile names (default: all)')
@click.option('--export', help='Export statistics to JSON file')
def channel_stats(profiles, export):
    """Get comprehensive statistics for channels"""
    try:
        auth_manager = MultiChannelAuthManager()
        fetcher = MultiChannelContentFetcher(auth_manager)
        
        profile_names = profiles.split(',') if profiles else None
        
        print(f"{Fore.CYAN}Gathering channel statistics...{Style.RESET_ALL}")
        results = fetcher.get_channel_statistics(profile_names)
        
        print(f"\n{Fore.CYAN}=== Channel Statistics ==={Style.RESET_ALL}")
        
        total_videos = 0
        total_subs = 0
        total_views = 0
        
        for profile_name, data in results.items():
            if 'error' in data:
                print(f"{Fore.RED}❌ {profile_name}: {data['error']}{Style.RESET_ALL}")
                continue
            
            channel_info = data.get('channel_info', {})
            youtube_stats = data.get('youtube_stats', {})
            local_stats = data.get('local_stats', {})
            
            print(f"\n{Fore.GREEN}📺 {channel_info.get('name', 'Unknown Channel')}{Style.RESET_ALL}")
            print(f"   Profile: {profile_name}")
            print(f"   Channel ID: {channel_info.get('id', 'Unknown')}")
            print(f"   Videos: {youtube_stats.get('video_count', 0):,}")
            print(f"   Subscribers: {youtube_stats.get('subscriber_count', 0):,}")
            print(f"   Views: {youtube_stats.get('view_count', 0):,}")
            
            if local_stats:
                print(f"   Local transcripts: {local_stats.get('total_transcripts', 0)}")
                print(f"   Storage used: {local_stats.get('total_size_mb', 0)} MB")
            
            total_videos += youtube_stats.get('video_count', 0)
            total_subs += youtube_stats.get('subscriber_count', 0)
            total_views += youtube_stats.get('view_count', 0)
        
        print(f"\n{Fore.CYAN}=== Totals ==={Style.RESET_ALL}")
        print(f"Total Videos: {total_videos:,}")
        print(f"Total Subscribers: {total_subs:,}")
        print(f"Total Views: {total_views:,}")
        
        # Export if requested
        if export:
            with open(export, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"{Fore.GREEN}✓ Statistics exported to {export}{Style.RESET_ALL}")
        
    except Exception as e:
        print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

# ================== UTILITY COMMANDS ==================

@cli.command('setup')
def setup_wizard():
    """Interactive setup wizard for first-time users"""
    print(f"{Fore.CYAN}🚀 Multi-Channel YouTube Manager Setup Wizard{Style.RESET_ALL}\n")
    
    print("This wizard will help you set up your first channel profile.")
    print("You'll need:")
    print("1. A credentials.json file from Google Cloud Console")
    print("2. YouTube Data API v3 enabled for your project")
    print("3. OAuth2 Desktop Application credentials\n")
    
    # Get profile name
    profile_name = click.prompt("Enter a name for your channel profile", type=str)
    
    # Get credentials file
    while True:
        creds_file = click.prompt("Path to your credentials.json file", type=str)
        if os.path.exists(creds_file):
            break
        print(f"{Fore.RED}File not found. Please check the path.{Style.RESET_ALL}")
    
    # Optional output directory
    output_dir = click.prompt("Custom output directory (press Enter for default)", 
                             type=str, default="", show_default=False)
    output_dir = output_dir if output_dir else None
    
    try:
        auth_manager = MultiChannelAuthManager()
        
        # Add profile
        if auth_manager.add_channel_profile(profile_name, creds_file, output_dir):
            print(f"\n{Fore.GREEN}✓ Profile '{profile_name}' added successfully!{Style.RESET_ALL}")
            
            # Authenticate
            if click.confirm("\nWould you like to authenticate this profile now?"):
                if auth_manager.authenticate_profile(profile_name):
                    print(f"\n{Fore.GREEN}🎉 Setup complete! Your profile is ready to use.{Style.RESET_ALL}")
                    print(f"\nTry these commands:")
                    print(f"  python multi_channel_manager.py fetch videos --profiles {profile_name}")
                    print(f"  python multi_channel_manager.py fetch transcripts --profiles {profile_name}")
                else:
                    print(f"\n{Fore.YELLOW}Setup completed but authentication failed.{Style.RESET_ALL}")
                    print(f"Run: python multi_channel_manager.py profile auth {profile_name}")
        else:
            print(f"\n{Fore.RED}✗ Failed to add profile{Style.RESET_ALL}")
            
    except Exception as e:
        print(f"\n{Fore.RED}✗ Setup failed: {e}{Style.RESET_ALL}")

if __name__ == '__main__':
    cli()