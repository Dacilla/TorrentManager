"""
QBittorrent Manager
Handles communication with qBittorrent Web API
"""

import requests
import logging
from typing import Dict, List, Optional, Any
import time
from urllib.parse import urljoin

class QBittorrentManager:
    def __init__(self, config: Dict[str, str]):
        """
        Initialize qBittorrent manager
        
        Args:
            config: Dictionary containing connection details
                   - host: qBittorrent host/IP
                   - port: qBittorrent port  
                   - username: Username for authentication
                   - password: Password for authentication
                   - use_https: Whether to use HTTPS (default: False)
        """
        self.host = config['host']
        self.port = config['port']
        self.username = config['username']
        self.password = config['password']
        self.use_https = config.get('use_https', False)
        
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.timeout = 30
        
        # Build base URL
        protocol = 'https' if self.use_https else 'http'
        self.base_url = f"{protocol}://{self.host}:{self.port}"
        
        self._authenticated = False
        self._auth_time = 0
        
    def _get_url(self, endpoint: str) -> str:
        """Build full URL for API endpoint"""
        return urljoin(f"{self.base_url}/api/v2/", endpoint.lstrip('/'))
        
    def _authenticate(self) -> bool:
        """Authenticate with qBittorrent"""
        try:
            url = self._get_url('auth/login')
            data = {
                'username': self.username,
                'password': self.password
            }
            
            response = self.session.post(url, data=data)
            response.raise_for_status()
            
            if response.text == "Ok.":
                self._authenticated = True
                self._auth_time = time.time()
                self.logger.info(f"Successfully authenticated with {self.host}:{self.port}")
                return True
            else:
                self.logger.error(f"Authentication failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Authentication request failed: {e}")
            return False
            
    def _ensure_authenticated(self) -> bool:
        """Ensure we have valid authentication"""
        # Re-authenticate if not authenticated or session is old (1 hour)
        if not self._authenticated or (time.time() - self._auth_time) > 3600:
            return self._authenticate()
        return True
        
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[requests.Response]:
        """Make authenticated request to qBittorrent API"""
        if not self._ensure_authenticated():
            return None
            
        try:
            url = self._get_url(endpoint)
            response = self.session.request(method, url, **kwargs)
            
            # Check if we need to re-authenticate
            if response.status_code == 403:
                self.logger.warning("Got 403, attempting re-authentication")
                self._authenticated = False
                if self._ensure_authenticated():
                    response = self.session.request(method, url, **kwargs)
                else:
                    return None
                    
            response.raise_for_status()
            return response
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request to {endpoint} failed: {e}")
            return None
            
    def test_connection(self) -> bool:
        """Test connection to qBittorrent"""
        try:
            response = self._make_request('GET', 'app/version')
            if response:
                version = response.text.strip('"')
                self.logger.info(f"Connected to qBittorrent {version} at {self.host}:{self.port}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False
            
    def get_torrents(self, filter_state: Optional[str] = None, 
                    category: Optional[str] = None) -> Optional[List[Dict[str, Any]]]:
        """
        Get list of torrents
        
        Args:
            filter_state: Filter by state (downloading, uploading, completed, paused, etc.)
            category: Filter by category
            
        Returns:
            List of torrent dictionaries or None if failed
        """
        params = {}
        if filter_state:
            params['filter'] = filter_state
        if category:
            params['category'] = category
            
        response = self._make_request('GET', 'torrents/info', params=params)
        if response:
            return response.json()
        return None
        
    def get_torrent_properties(self, torrent_hash: str) -> Optional[Dict[str, Any]]:
        """Get detailed properties for a specific torrent"""
        params = {'hash': torrent_hash}
        response = self._make_request('GET', 'torrents/properties', params=params)
        if response:
            return response.json()
        return None
        
    def get_torrent_files(self, torrent_hash: str) -> Optional[List[Dict[str, Any]]]:
        """Get file list for a specific torrent"""
        params = {'hash': torrent_hash}
        response = self._make_request('GET', 'torrents/files', params=params)
        if response:
            return response.json()
        return None
        
    def get_torrent_trackers(self, torrent_hash: str) -> Optional[List[Dict[str, Any]]]:
        """Get tracker information for a specific torrent"""
        params = {'hash': torrent_hash}
        response = self._make_request('GET', 'torrents/trackers', params=params)
        if response:
            return response.json()
        return None
        
    def delete_torrent(self, torrent_hashes: List[str], delete_files: bool = False) -> bool:
        """
        Delete torrents
        
        Args:
            torrent_hashes: List of torrent hashes to delete
            delete_files: Whether to delete associated files
            
        Returns:
            True if successful, False otherwise
        """
        data = {
            'hashes': '|'.join(torrent_hashes),
            'deleteFiles': 'true' if delete_files else 'false'
        }
        
        response = self._make_request('POST', 'torrents/delete', data=data)
        return response is not None
        
    def pause_torrents(self, torrent_hashes: List[str]) -> bool:
        """Pause torrents"""
        data = {'hashes': '|'.join(torrent_hashes)}
        response = self._make_request('POST', 'torrents/pause', data=data)
        return response is not None
        
    def resume_torrents(self, torrent_hashes: List[str]) -> bool:
        """Resume torrents"""
        data = {'hashes': '|'.join(torrent_hashes)}
        response = self._make_request('POST', 'torrents/resume', data=data)
        return response is not None
        
    def recheck_torrents(self, torrent_hashes: List[str]) -> bool:
        """Recheck torrents"""
        data = {'hashes': '|'.join(torrent_hashes)}
        response = self._make_request('POST', 'torrents/recheck', data=data)
        return response is not None
        
    def add_torrent_tags(self, torrent_hashes: List[str], tags: List[str]) -> bool:
        """Add tags to torrents"""
        data = {
            'hashes': '|'.join(torrent_hashes),
            'tags': ','.join(tags)
        }
        response = self._make_request('POST', 'torrents/addTags', data=data)
        return response is not None
        
    def remove_torrent_tags(self, torrent_hashes: List[str], tags: List[str]) -> bool:
        """Remove tags from torrents"""
        data = {
            'hashes': '|'.join(torrent_hashes),
            'tags': ','.join(tags)
        }
        response = self._make_request('POST', 'torrents/removeTags', data=data)
        return response is not None
        
    def get_preferences(self) -> Optional[Dict[str, Any]]:
        """Get qBittorrent preferences/settings"""
        response = self._make_request('GET', 'app/preferences')
        if response:
            return response.json()
        return None
        
    def get_main_data(self, rid: int = 0) -> Optional[Dict[str, Any]]:
        """
        Get main data (sync API)
        
        Args:
            rid: Response ID for incremental updates
            
        Returns:
            Main data dictionary or None if failed
        """
        params = {'rid': rid}
        response = self._make_request('GET', 'sync/maindata', params=params)
        if response:
            return response.json()
        return None
        
    def close(self):
        """Clean up resources"""
        if hasattr(self.session, 'close'):
            self.session.close()
            
    def is_torrent_unregistered(self, torrent_hash: str) -> bool:
        """
        Check if torrent appears to be unregistered based on tracker messages
        
        Args:
            torrent_hash: Hash of the torrent to check
            
        Returns:
            True if torrent appears unregistered, False otherwise
        """
        trackers = self.get_torrent_trackers(torrent_hash)
        if not trackers:
            return False
            
        # Common error messages indicating unregistered torrent
        unregistered_indicators = [
            'unregistered',
            'not registered', 
            'not found',
            'torrent not found',
            'invalid torrent',
            'unauthorized',
            'passkey not found',
            'access denied'
        ]
        
        for tracker in trackers:
            message = tracker.get('msg', '').lower()
            status = tracker.get('status', 0)
            
            # Status 4 typically indicates tracker error
            if status == 4:
                for indicator in unregistered_indicators:
                    if indicator in message:
                        self.logger.info(f"Torrent {torrent_hash} appears unregistered: {message}")
                        return True
                        
        return False