#!/bin/bash
# Private Video System Setup Script
# Automates the setup of the owner authentication system for private video transcript extraction

set -e  # Exit on any error

echo "🚀 Private Video System Setup"
echo "================================"
echo

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Check if Python 3 is installed
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed. Please install Python 3.7 or higher."
        exit 1
    fi
    
    python_version=$(python3 --version 2>&1 | awk '{print $2}')
    print_status "Python 3 found: $python_version"
}

# Check if pip is installed
check_pip() {
    if ! command -v pip3 &> /dev/null; then
        print_error "pip3 is not installed. Please install pip3."
        exit 1
    fi
    
    print_status "pip3 is available"
}

# Install required Python packages
install_dependencies() {
    print_info "Installing Python dependencies..."
    
    # Create requirements file if it doesn't exist
    if [ ! -f requirements.txt ]; then
        print_info "Creating requirements.txt..."
        cat > requirements.txt << EOF
google-auth==2.23.4
google-auth-oauthlib==1.1.0
google-auth-httplib2==0.1.1
google-api-python-client==2.108.0
youtube-transcript-api==0.6.1
pyyaml>=6.0
tabulate>=0.9.0
requests>=2.31.0
urllib3>=2.0.7
EOF
    fi
    
    # Install dependencies
    pip3 install -r requirements.txt
    print_status "Dependencies installed successfully"
}

# Setup directory structure
setup_directories() {
    print_info "Setting up directory structure..."
    
    directories=(
        "credentials"
        "tokens"
        "private_transcripts"
        "logs"
        "qc_reports"
        "processing_logs"
        "profiles"
    )
    
    for dir in "${directories[@]}"; do
        if [ ! -d "$dir" ]; then
            mkdir -p "$dir"
            print_status "Created directory: $dir"
        else
            print_info "Directory already exists: $dir"
        fi
    done
}

# Create sample configuration if it doesn't exist
setup_config() {
    if [ ! -f "multi_channel_owner_config.yaml" ]; then
        print_warning "multi_channel_owner_config.yaml not found. It should already exist."
        print_info "Please ensure the configuration file is present."
    else
        print_status "Configuration file found: multi_channel_owner_config.yaml"
    fi
}

# Make scripts executable
make_executable() {
    print_info "Making scripts executable..."
    
    scripts=(
        "private_video_manager.py"
        "multi_channel_manager.py"
    )
    
    for script in "${scripts[@]}"; do
        if [ -f "$script" ]; then
            chmod +x "$script"
            print_status "Made executable: $script"
        else
            print_warning "Script not found: $script"
        fi
    done
}

# Test the setup
test_setup() {
    print_info "Testing the setup..."
    
    # Test private video manager
    if python3 private_video_manager.py --help > /dev/null 2>&1; then
        print_status "Private Video Manager is working"
    else
        print_error "Private Video Manager test failed"
        return 1
    fi
    
    # Test configuration loading
    if python3 -c "
import yaml
import sys
import os
sys.path.append('src')
from owner_auth_manager import OwnerAuthManager
try:
    auth_manager = OwnerAuthManager()
    print('Configuration loaded successfully')
except Exception as e:
    print(f'Configuration error: {e}')
    sys.exit(1)
" > /dev/null 2>&1; then
        print_status "Configuration system is working"
    else
        print_error "Configuration system test failed"
        return 1
    fi
}

# Display next steps
show_next_steps() {
    echo
    echo "🎉 Setup Complete!"
    echo "================="
    echo
    print_info "Next Steps:"
    echo
    echo "1. 🔑 Generate OAuth Credentials:"
    echo "   - Each channel owner must create OAuth credentials in Google Cloud Console"
    echo "   - Choose 'Desktop Application' type"
    echo "   - Download credentials.json file"
    echo
    echo "2. 📝 Add Channel Owner Profile:"
    echo "   python3 private_video_manager.py add-owner my_channel --interactive"
    echo
    echo "3. 🔐 Authenticate Channel Owner:"
    echo "   python3 private_video_manager.py auth my_channel"
    echo
    echo "4. 🔍 Search for Private Videos:"
    echo "   python3 private_video_manager.py search my_channel"
    echo
    echo "5. 📥 Extract Transcripts:"
    echo "   python3 private_video_manager.py extract my_channel"
    echo
    echo "6. 🔍 Quality Control Review:"
    echo "   python3 private_video_manager.py qc my_channel"
    echo
    print_info "📖 Read the complete guide: PRIVATE_VIDEO_OWNER_AUTH_GUIDE.md"
    echo
}

# Display usage examples
show_examples() {
    print_info "📚 Common Usage Examples:"
    echo
    echo "# List all channel owner profiles"
    echo "python3 private_video_manager.py list"
    echo
    echo "# Search with specific filters"
    echo "python3 private_video_manager.py search my_channel \\"
    echo "    --privacy-status private unlisted \\"
    echo "    --has-captions true \\"
    echo "    --min-duration 60"
    echo
    echo "# View help for any command"
    echo "python3 private_video_manager.py --help"
    echo "python3 private_video_manager.py search --help"
    echo
}

# Main execution
main() {
    print_info "Starting Private Video System Setup..."
    echo
    
    # Run setup steps
    check_python
    check_pip
    install_dependencies
    setup_directories
    setup_config
    make_executable
    
    echo
    print_info "Running system tests..."
    if test_setup; then
        print_status "All tests passed!"
    else
        print_error "Some tests failed. Please check the errors above."
        exit 1
    fi
    
    show_next_steps
    show_examples
    
    print_status "Setup completed successfully! 🎉"
}

# Run main function
main "$@"