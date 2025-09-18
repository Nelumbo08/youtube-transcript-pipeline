#!/usr/bin/env python3
"""
Private Video Manager - CLI for Owner Authentication and Private Video Processing
Handles transcript extraction from private/draft YouTube videos with QC workflow
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import yaml
from tabulate import tabulate

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from owner_auth_manager import OwnerAuthManager
from caption_manager import CaptionManager
from storage_manager import StorageManager

class PrivateVideoManager:
    """Main CLI manager for private video processing"""
    
    def __init__(self):
        self.auth_manager = OwnerAuthManager()
        self.storage_manager = StorageManager()
        self._setup_directories()
    
    def _setup_directories(self):
        """Create necessary directories"""
        directories = ['qc_reports', 'processing_logs', 'private_transcripts']
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
    
    def add_channel_owner(self, args):
        """Add a new channel owner profile"""
        print(f"\n🔧 Adding Channel Owner Profile: {args.profile_name}")
        print("=" * 60)
        
        # Interactive mode for required details
        owner_details = {}
        
        if args.interactive:
            owner_details['owner_name'] = input("Channel Owner Name: ")
            owner_details['owner_email'] = input("Channel Owner Email: ")
            owner_details['channel_name'] = input("Channel Name: ")
            
            # Prompt for credentials file
            while True:
                creds_file = input("Path to credentials.json file: ")
                if os.path.exists(creds_file):
                    owner_details['credentials_file'] = creds_file
                    break
                print("❌ File not found. Please provide a valid path.")
            
            # Optional settings
            content_types = input("Content types to process (private,unlisted,draft) [default: private,unlisted]: ")
            owner_details['content_types'] = content_types.split(',') if content_types else ['private', 'unlisted']
            
        else:
            # Use provided arguments
            owner_details = {
                'owner_name': args.owner_name,
                'owner_email': args.owner_email,
                'channel_name': args.channel_name,
                'credentials_file': args.credentials_file,
                'content_types': args.content_types or ['private', 'unlisted']
            }
        
        # Add the profile
        success = self.auth_manager.add_channel_owner(args.profile_name, owner_details)
        
        if success:
            print(f"✅ Successfully added profile '{args.profile_name}'")
            print(f"📁 Output directory: private_transcripts/{args.profile_name}")
            print(f"\n🔑 Next step: Run authentication")
            print(f"   python3 private_video_manager.py auth {args.profile_name}")
        else:
            print(f"❌ Failed to add profile '{args.profile_name}'")
    
    def authenticate_owner(self, args):
        """Authenticate a channel owner"""
        print(f"\n🔐 Authenticating Channel Owner: {args.profile_name}")
        print("=" * 60)
        
        success = self.auth_manager.authenticate_owner(args.profile_name)
        
        if success:
            print(f"✅ Successfully authenticated '{args.profile_name}'")
            print(f"\n📊 Next step: Search for private videos")
            print(f"   python3 private_video_manager.py search {args.profile_name}")
        else:
            print(f"❌ Authentication failed for '{args.profile_name}'")
    
    def list_owners(self, args):
        """List all channel owner profiles"""
        print("\n👥 Channel Owner Profiles")
        print("=" * 80)
        
        owners = self.auth_manager.list_authenticated_owners()
        
        if not owners:
            print("No channel owner profiles found.")
            print("\n🔧 Add a profile:")
            print("   python3 private_video_manager.py add-owner <profile_name> --interactive")
            return
        
        # Prepare table data
        table_data = []
        for owner in owners:
            auth_status = "✅ Active" if owner['is_authenticated'] else "❌ Not Auth"
            last_auth = owner.get('last_authenticated', 'Never')
            if last_auth and last_auth != 'Never':
                last_auth = last_auth.split('T')[0]  # Just the date
            
            table_data.append([
                owner['profile_name'],
                owner['owner_name'],
                owner['channel_name'],
                owner['video_count'],
                auth_status,
                last_auth,
                ', '.join(owner.get('content_types', []))
            ])
        
        headers = ['Profile', 'Owner', 'Channel', 'Videos', 'Status', 'Last Auth', 'Content Types']
        print(tabulate(table_data, headers=headers, tablefmt='grid'))
    
    def search_private_videos(self, args):
        """Search for private/draft videos"""
        print(f"\n🔍 Searching Private Videos: {args.profile_name}")
        print("=" * 60)
        
        # Get filters from config or args
        filters = {}
        if args.privacy_status:
            filters['privacy_status'] = args.privacy_status
        if args.max_results:
            filters['max_results'] = args.max_results
        if args.has_captions is not None:
            filters['has_captions'] = args.has_captions
        if args.min_duration:
            filters['min_duration'] = args.min_duration
        
        candidates = self.auth_manager.get_private_video_candidates(args.profile_name, filters)
        
        if not candidates:
            print("❌ No private/draft videos found matching criteria")
            return
        
        print(f"📹 Found {len(candidates)} private/draft videos:")
        print("-" * 60)
        
        # Display results
        for i, video in enumerate(candidates, 1):
            print(f"{i:2d}. {video['title'][:50]}...")
            print(f"    📺 Video ID: {video['video_id']}")
            print(f"    🔒 Privacy: {video['privacy_status']}")
            print(f"    📅 Published: {video['published_at'][:10]}")
            print(f"    ⏱️  Duration: {video['duration']}")
            print(f"    💬 Captions: {'Yes' if video['has_captions'] else 'No'}")
            print()
        
        # Save search results
        results_file = f"private_video_candidates_{args.profile_name}.json"
        with open(results_file, 'w') as f:
            json.dump(candidates, f, indent=2)
        
        print(f"💾 Results saved to: {results_file}")
        print(f"\n📥 Next step: Extract transcripts")
        print(f"   python3 private_video_manager.py extract {args.profile_name}")
    
    def extract_transcripts(self, args):
        """Extract transcripts from private videos"""
        print(f"\n📥 Extracting Transcripts: {args.profile_name}")
        print("=" * 60)
        
        # Load candidates from previous search
        results_file = f"private_video_candidates_{args.profile_name}.json"
        if not os.path.exists(results_file):
            print("❌ No search results found. Run search first.")
            print(f"   python3 private_video_manager.py search {args.profile_name}")
            return
        
        with open(results_file, 'r') as f:
            candidates = json.load(f)
        
        # Filter candidates with captions only
        videos_with_captions = [v for v in candidates if v['has_captions']]
        
        if not videos_with_captions:
            print("❌ No videos with captions found")
            return
        
        print(f"📹 Processing {len(videos_with_captions)} videos with captions...")
        
        # Get YouTube service
        youtube_service = self.auth_manager.get_youtube_service(args.profile_name)
        
        # Create caption manager with youtube service
        caption_manager = CaptionManager(youtube_service)
        
        # Process each video
        extraction_results = []
        for i, video in enumerate(videos_with_captions, 1):
            print(f"\n📥 [{i}/{len(videos_with_captions)}] {video['title'][:40]}...")
            
            try:
                # Extract captions
                captions = caption_manager.get_video_captions(
                    video['video_id'], 
                    youtube_service,
                    languages=['en', 'en-US']
                )
                
                if captions:
                    # Save transcript
                    profile_config = self.auth_manager.config['channel_owners'][args.profile_name]
                    output_dir = Path(profile_config['output_dir'])
                    
                    for lang, caption_data in captions.items():
                        # Save in multiple formats
                        base_filename = f"{video['video_id']}_{video['privacy_status']}_{lang}"
                        
                        # TXT format
                        txt_file = output_dir / f"{base_filename}.txt"
                        self.storage_manager.save_transcript(
                            str(txt_file), 
                            caption_data['transcript'], 
                            'txt'
                        )
                        
                        # SRT format
                        if 'srt_content' in caption_data:
                            srt_file = output_dir / f"{base_filename}.srt"
                            self.storage_manager.save_transcript(
                                str(srt_file), 
                                caption_data['srt_content'], 
                                'srt'
                            )
                    
                    extraction_results.append({
                        'video_id': video['video_id'],
                        'title': video['title'],
                        'privacy_status': video['privacy_status'],
                        'status': 'success',
                        'languages': list(captions.keys()),
                        'files_created': len(captions) * 2  # txt + srt per language
                    })
                    
                    print(f"   ✅ Extracted: {', '.join(captions.keys())}")
                else:
                    extraction_results.append({
                        'video_id': video['video_id'],
                        'title': video['title'],
                        'privacy_status': video['privacy_status'],
                        'status': 'no_captions',
                        'languages': [],
                        'files_created': 0
                    })
                    print(f"   ❌ No captions available")
                    
            except Exception as e:
                extraction_results.append({
                    'video_id': video['video_id'],
                    'title': video['title'],
                    'privacy_status': video['privacy_status'],
                    'status': 'error',
                    'error': str(e),
                    'languages': [],
                    'files_created': 0
                })
                print(f"   ❌ Error: {e}")
        
        # Generate extraction report
        self._generate_extraction_report(args.profile_name, extraction_results)
        
        # Summary
        successful = len([r for r in extraction_results if r['status'] == 'success'])
        total_files = sum(r['files_created'] for r in extraction_results)
        
        print(f"\n📊 Extraction Summary:")
        print(f"   ✅ Successful: {successful}/{len(videos_with_captions)}")
        print(f"   📁 Files created: {total_files}")
        print(f"   📋 Report: extraction_report_{args.profile_name}.json")
        
        if successful > 0:
            print(f"\n🔍 Next step: Quality Control review")
            print(f"   python3 private_video_manager.py qc {args.profile_name}")
    
    def quality_control_review(self, args):
        """Perform quality control on extracted transcripts"""
        print(f"\n🔍 Quality Control Review: {args.profile_name}")
        print("=" * 60)
        
        profile_config = self.auth_manager.config['channel_owners'][args.profile_name]
        output_dir = Path(profile_config['output_dir'])
        
        if not output_dir.exists():
            print("❌ No transcripts found for review")
            return
        
        # Find all transcript files
        transcript_files = list(output_dir.glob("*.txt"))
        
        if not transcript_files:
            print("❌ No transcript files found")
            return
        
        print(f"📝 Reviewing {len(transcript_files)} transcript files...")
        
        qc_results = []
        qc_config = self.auth_manager.config.get('private_video_settings', {}).get('transcript_qc', {})
        min_confidence = qc_config.get('min_confidence', 0.7)
        
        for transcript_file in transcript_files:
            print(f"\n📄 Reviewing: {transcript_file.name}")
            
            try:
                with open(transcript_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Basic quality checks
                word_count = len(content.split())
                char_count = len(content)
                line_count = len(content.splitlines())
                
                # Quality scoring (simplified)
                quality_score = self._calculate_quality_score(content)
                
                qc_result = {
                    'file': transcript_file.name,
                    'word_count': word_count,
                    'char_count': char_count,
                    'line_count': line_count,
                    'quality_score': quality_score,
                    'needs_review': quality_score < min_confidence,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Check for common issues
                issues = []
                if word_count < 50:
                    issues.append("Very short transcript")
                if quality_score < 0.5:
                    issues.append("Low quality score")
                if '[Music]' in content or '[Applause]' in content:
                    issues.append("Contains audio descriptions")
                
                qc_result['issues'] = issues
                qc_results.append(qc_result)
                
                # Display result
                status = "❌ REVIEW NEEDED" if qc_result['needs_review'] else "✅ PASSED"
                print(f"   {status} - Quality: {quality_score:.2f}")
                print(f"   Words: {word_count}, Lines: {line_count}")
                if issues:
                    print(f"   Issues: {', '.join(issues)}")
                    
            except Exception as e:
                print(f"   ❌ Error reading file: {e}")
        
        # Generate QC report
        qc_report_file = f"qc_reports/qc_report_{args.profile_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(qc_report_file, 'w') as f:
            json.dump(qc_results, f, indent=2)
        
        # Summary
        needs_review = len([r for r in qc_results if r['needs_review']])
        passed = len(qc_results) - needs_review
        
        print(f"\n📊 QC Summary:")
        print(f"   ✅ Passed: {passed}")
        print(f"   ❌ Needs Review: {needs_review}")
        print(f"   📋 QC Report: {qc_report_file}")
        
        if needs_review > 0:
            print(f"\n📝 Files needing review:")
            for result in qc_results:
                if result['needs_review']:
                    print(f"   - {result['file']}")
    
    def _calculate_quality_score(self, content: str) -> float:
        """Calculate a basic quality score for transcript content"""
        if not content:
            return 0.0
        
        # Basic quality indicators
        word_count = len(content.split())
        char_count = len(content)
        
        # Check for reasonable word/character ratio
        if word_count == 0:
            return 0.0
        
        avg_word_length = char_count / word_count
        
        # Scoring factors
        score = 0.5  # Base score
        
        # Good average word length (3-8 characters)
        if 3 <= avg_word_length <= 8:
            score += 0.2
        
        # Sufficient content length
        if word_count >= 100:
            score += 0.2
        
        # Check for proper sentence structure (basic)
        sentence_endings = content.count('.') + content.count('!') + content.count('?')
        if sentence_endings > 0:
            score += 0.1
        
        return min(score, 1.0)
    
    def _generate_extraction_report(self, profile_name: str, results: List[Dict]):
        """Generate detailed extraction report"""
        report = {
            'profile_name': profile_name,
            'extraction_date': datetime.now().isoformat(),
            'total_videos': len(results),
            'successful_extractions': len([r for r in results if r['status'] == 'success']),
            'failed_extractions': len([r for r in results if r['status'] != 'success']),
            'total_files_created': sum(r['files_created'] for r in results),
            'results': results
        }
        
        report_file = f"extraction_report_{profile_name}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
    
    def revoke_authentication(self, args):
        """Revoke authentication for a channel owner"""
        print(f"\n🔐 Revoking Authentication: {args.profile_name}")
        print("=" * 60)
        
        success = self.auth_manager.revoke_owner_authentication(args.profile_name)
        
        if success:
            print(f"✅ Successfully revoked authentication for '{args.profile_name}'")
        else:
            print(f"❌ Failed to revoke authentication for '{args.profile_name}'")

def main():
    parser = argparse.ArgumentParser(description='Private Video Manager - Owner Authentication & Transcript Extraction')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Add channel owner
    add_parser = subparsers.add_parser('add-owner', help='Add a new channel owner profile')
    add_parser.add_argument('profile_name', help='Profile name for the channel owner')
    add_parser.add_argument('--interactive', '-i', action='store_true', help='Interactive mode')
    add_parser.add_argument('--owner-name', help='Channel owner name')
    add_parser.add_argument('--owner-email', help='Channel owner email')
    add_parser.add_argument('--channel-name', help='Channel name')
    add_parser.add_argument('--credentials-file', help='Path to credentials.json')
    add_parser.add_argument('--content-types', nargs='+', help='Content types to process')
    
    # Authenticate owner
    auth_parser = subparsers.add_parser('auth', help='Authenticate a channel owner')
    auth_parser.add_argument('profile_name', help='Profile name to authenticate')
    
    # List owners
    list_parser = subparsers.add_parser('list', help='List all channel owner profiles')
    
    # Search private videos
    search_parser = subparsers.add_parser('search', help='Search for private/draft videos')
    search_parser.add_argument('profile_name', help='Profile name to search')
    search_parser.add_argument('--privacy-status', nargs='+', default=['private', 'unlisted'], help='Privacy statuses to search')
    search_parser.add_argument('--max-results', type=int, default=50, help='Maximum results')
    search_parser.add_argument('--has-captions', type=bool, help='Filter videos with captions')
    search_parser.add_argument('--min-duration', type=int, help='Minimum duration in seconds')
    
    # Extract transcripts
    extract_parser = subparsers.add_parser('extract', help='Extract transcripts from private videos')
    extract_parser.add_argument('profile_name', help='Profile name to process')
    
    # Quality control
    qc_parser = subparsers.add_parser('qc', help='Perform quality control on transcripts')
    qc_parser.add_argument('profile_name', help='Profile name to review')
    
    # Revoke authentication
    revoke_parser = subparsers.add_parser('revoke', help='Revoke authentication for a channel owner')
    revoke_parser.add_argument('profile_name', help='Profile name to revoke')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    manager = PrivateVideoManager()
    
    # Command dispatch
    if args.command == 'add-owner':
        manager.add_channel_owner(args)
    elif args.command == 'auth':
        manager.authenticate_owner(args)
    elif args.command == 'list':
        manager.list_owners(args)
    elif args.command == 'search':
        manager.search_private_videos(args)
    elif args.command == 'extract':
        manager.extract_transcripts(args)
    elif args.command == 'qc':
        manager.quality_control_review(args)
    elif args.command == 'revoke':
        manager.revoke_authentication(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()