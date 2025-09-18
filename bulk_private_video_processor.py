#!/usr/bin/env python3
"""
Bulk Private Video Processor - Process private videos using video IDs
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from owner_auth_manager import OwnerAuthManager
from caption_manager import CaptionManager
from storage_manager import StorageManager

class BulkPrivateVideoProcessor:
    """Process private videos in bulk using video IDs"""
    
    def __init__(self):
        self.auth_manager = OwnerAuthManager()
        self.storage_manager = StorageManager()
    
    def load_video_ids(self, file_path: str) -> List[str]:
        """Load video IDs from a file"""
        if not os.path.exists(file_path):
            print(f"❌ File not found: {file_path}")
            return []
        
        video_ids = []
        with open(file_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    # Extract video ID from various formats
                    if 'youtube.com/watch?v=' in line:
                        video_id = line.split('v=')[1].split('&')[0]
                    elif 'youtu.be/' in line:
                        video_id = line.split('youtu.be/')[1].split('?')[0]
                    else:
                        video_id = line
                    
                    if video_id and len(video_id) == 11:  # YouTube video IDs are 11 characters
                        video_ids.append(video_id)
                    else:
                        print(f"⚠️ Invalid video ID skipped: {line}")
        
        return video_ids
    
    def get_video_details(self, profile_name: str, video_ids: List[str]) -> List[Dict]:
        """Get details for multiple videos"""
        youtube_service = self.auth_manager.get_youtube_service(profile_name)
        video_details = []
        
        # Process videos in batches of 50 (API limit)
        batch_size = 50
        for i in range(0, len(video_ids), batch_size):
            batch_ids = video_ids[i:i+batch_size]
            
            try:
                response = youtube_service.videos().list(
                    part="snippet,status,contentDetails",
                    id=','.join(batch_ids)
                ).execute()
                
                for video in response.get('items', []):
                    video_details.append({
                        'video_id': video['id'],
                        'title': video['snippet']['title'],
                        'privacy_status': video['status']['privacyStatus'],
                        'published_at': video['snippet']['publishedAt'],
                        'duration': video['contentDetails']['duration'],
                        'has_captions': video['contentDetails'].get('caption') == 'true',
                        'channel_id': video['snippet']['channelId']
                    })
                
            except Exception as e:
                print(f"❌ Error getting details for batch {i//batch_size + 1}: {e}")
        
        return video_details
    
    def filter_videos(self, videos: List[Dict], filters: Dict) -> List[Dict]:
        """Filter videos based on criteria"""
        filtered = []
        
        for video in videos:
            # Privacy status filter
            if 'privacy_status' in filters:
                if video['privacy_status'] not in filters['privacy_status']:
                    continue
            
            # Captions filter
            if filters.get('has_captions') is not None:
                if video['has_captions'] != filters['has_captions']:
                    continue
            
            # Duration filter (basic)
            if 'min_duration' in filters:
                duration_str = video['duration']
                # Simple duration parsing for PT#M#S format
                if 'M' in duration_str:
                    try:
                        minutes = int(duration_str.split('PT')[1].split('M')[0])
                        if minutes * 60 < filters['min_duration']:
                            continue
                    except:
                        continue
            
            filtered.append(video)
        
        return filtered
    
    def extract_transcripts(self, profile_name: str, videos: List[Dict]) -> Dict:
        """Extract transcripts from videos"""
        youtube_service = self.auth_manager.get_youtube_service(profile_name)
        caption_manager = CaptionManager(youtube_service)
        
        profile_config = self.auth_manager.config['channel_owners'][profile_name]
        output_dir = Path(profile_config['output_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {
            'successful': [],
            'failed': [],
            'no_captions': [],
            'total_files': 0
        }
        
        for i, video in enumerate(videos, 1):
            print(f"\n📥 [{i}/{len(videos)}] Processing: {video['title'][:50]}...")
            print(f"   Video ID: {video['video_id']}")
            print(f"   Privacy: {video['privacy_status']}")
            print(f"   Captions: {'Yes' if video['has_captions'] else 'No'}")
            
            if not video['has_captions']:
                print(f"   ⚠️ No captions available")
                results['no_captions'].append(video)
                continue
            
            try:
                # Extract captions
                captions = caption_manager.get_video_captions(
                    video['video_id'],
                    youtube_service,
                    languages=['en', 'en-US']
                )
                
                if captions:
                    files_created = 0
                    
                    for lang, caption_data in captions.items():
                        # Create filename
                        safe_title = "".join(c for c in video['title'] if c.isalnum() or c in (' ', '-', '_')).rstrip()[:30]
                        base_filename = f"{video['video_id']}_{video['privacy_status']}_{safe_title}_{lang}"
                        
                        # Save TXT format
                        txt_file = output_dir / f"{base_filename}.txt"
                        self.storage_manager.save_transcript(
                            str(txt_file),
                            caption_data['transcript'],
                            'txt'
                        )
                        files_created += 1
                        
                        # Save SRT format if available
                        if 'srt_content' in caption_data:
                            srt_file = output_dir / f"{base_filename}.srt"
                            self.storage_manager.save_transcript(
                                str(srt_file),
                                caption_data['srt_content'],
                                'srt'
                            )
                            files_created += 1
                    
                    video['files_created'] = files_created
                    video['languages'] = list(captions.keys())
                    results['successful'].append(video)
                    results['total_files'] += files_created
                    
                    print(f"   ✅ Extracted: {', '.join(captions.keys())} ({files_created} files)")
                else:
                    results['no_captions'].append(video)
                    print(f"   ❌ No captions extracted")
                    
            except Exception as e:
                video['error'] = str(e)
                results['failed'].append(video)
                print(f"   ❌ Error: {e}")
        
        return results
    
    def generate_report(self, profile_name: str, results: Dict, video_ids_file: str):
        """Generate processing report"""
        report = {
            'profile_name': profile_name,
            'source_file': video_ids_file,
            'processing_date': datetime.now().isoformat(),
            'summary': {
                'total_videos_processed': len(results['successful']) + len(results['failed']) + len(results['no_captions']),
                'successful_extractions': len(results['successful']),
                'failed_extractions': len(results['failed']),
                'no_captions': len(results['no_captions']),
                'total_files_created': results['total_files']
            },
            'results': results
        }
        
        report_file = f"bulk_processing_report_{profile_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📋 Report saved: {report_file}")
        return report_file

def main():
    parser = argparse.ArgumentParser(description='Bulk Private Video Processor')
    parser.add_argument('profile_name', help='Channel owner profile name')
    parser.add_argument('video_ids_file', help='File containing video IDs (one per line)')
    parser.add_argument('--privacy-status', nargs='+', default=['private', 'unlisted'], 
                       help='Privacy statuses to process')
    parser.add_argument('--has-captions', type=bool, help='Filter by caption availability')
    parser.add_argument('--min-duration', type=int, help='Minimum duration in seconds')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be processed without extracting')
    
    args = parser.parse_args()
    
    processor = BulkPrivateVideoProcessor()
    
    print(f"🔍 Bulk Private Video Processing")
    print(f"Profile: {args.profile_name}")
    print(f"Source: {args.video_ids_file}")
    print("=" * 60)
    
    # Load video IDs
    print(f"\n📋 Loading video IDs from {args.video_ids_file}...")
    video_ids = processor.load_video_ids(args.video_ids_file)
    
    if not video_ids:
        print(f"❌ No valid video IDs found")
        return
    
    print(f"✅ Loaded {len(video_ids)} video IDs")
    
    # Get video details
    print(f"\n📊 Getting video details...")
    videos = processor.get_video_details(args.profile_name, video_ids)
    print(f"✅ Retrieved details for {len(videos)} videos")
    
    # Apply filters
    filters = {
        'privacy_status': args.privacy_status
    }
    if args.has_captions is not None:
        filters['has_captions'] = args.has_captions
    if args.min_duration:
        filters['min_duration'] = args.min_duration
    
    filtered_videos = processor.filter_videos(videos, filters)
    print(f"✅ {len(filtered_videos)} videos match the criteria")
    
    # Show summary
    privacy_counts = {}
    caption_counts = {'with_captions': 0, 'without_captions': 0}
    
    for video in filtered_videos:
        privacy = video['privacy_status']
        privacy_counts[privacy] = privacy_counts.get(privacy, 0) + 1
        
        if video['has_captions']:
            caption_counts['with_captions'] += 1
        else:
            caption_counts['without_captions'] += 1
    
    print(f"\n📊 Video Summary:")
    print(f"   Privacy status breakdown:")
    for privacy, count in privacy_counts.items():
        print(f"     {privacy}: {count}")
    print(f"   Caption availability:")
    print(f"     With captions: {caption_counts['with_captions']}")
    print(f"     Without captions: {caption_counts['without_captions']}")
    
    if args.dry_run:
        print(f"\n🔍 DRY RUN - No transcripts will be extracted")
        print(f"Videos that would be processed:")
        for i, video in enumerate(filtered_videos[:10], 1):
            print(f"  {i}. {video['title'][:50]}... ({video['privacy_status']}, Captions: {'Yes' if video['has_captions'] else 'No'})")
        if len(filtered_videos) > 10:
            print(f"  ... and {len(filtered_videos) - 10} more")
        return
    
    # Extract transcripts
    if filtered_videos:
        print(f"\n📥 Starting transcript extraction...")
        results = processor.extract_transcripts(args.profile_name, filtered_videos)
        
        # Generate report
        report_file = processor.generate_report(args.profile_name, results, args.video_ids_file)
        
        # Summary
        print(f"\n📊 Processing Complete:")
        print(f"   ✅ Successful: {len(results['successful'])}")
        print(f"   ❌ Failed: {len(results['failed'])}")
        print(f"   ⚠️ No captions: {len(results['no_captions'])}")
        print(f"   📁 Files created: {results['total_files']}")
        print(f"   📋 Report: {report_file}")
    else:
        print(f"\n⚠️ No videos to process")

if __name__ == "__main__":
    main()