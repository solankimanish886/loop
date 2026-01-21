#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta

class LoopAPITester:
    def __init__(self, base_url="https://loop-manager-1.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.session = requests.Session()
        self.tests_run = 0
        self.tests_passed = 0
        self.user_id = None
        self.test_clients = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        return success

    def make_request(self, method, endpoint, data=None, expected_status=200):
        """Make HTTP request and return response"""
        url = f"{self.base_url}/{endpoint}"
        
        try:
            if method == 'GET':
                response = self.session.get(url)
            elif method == 'POST':
                response = self.session.post(url, json=data)
            elif method == 'PUT':
                response = self.session.put(url, json=data)
            elif method == 'DELETE':
                response = self.session.delete(url)
            
            success = response.status_code == expected_status
            return success, response
        except Exception as e:
            return False, str(e)

    def test_signup(self):
        """Test user signup with password validation"""
        print("\n🔐 Testing Authentication...")
        
        # Test invalid passwords
        invalid_passwords = [
            ("short", "Password must be at least 8 characters"),
            ("nouppercase123!", "Password must include an uppercase letter"),
            ("NOLOWERCASE123!", "Password must include a lowercase letter"),
            ("NoNumbers!", "Password must include a number"),
            ("NoSpecialChar123", "Password must include a special character")
        ]
        
        for pwd, expected_error in invalid_passwords:
            success, response = self.make_request('POST', 'auth/signup', {
                'email': 'test@loop.com',
                'password': pwd
            }, expected_status=422)
            
            if success and 'Password must' in response.text:
                self.log_test(f"Password validation: {expected_error}", True)
            else:
                self.log_test(f"Password validation: {expected_error}", False, f"Got status {response.status_code}")

        # Test valid signup
        success, response = self.make_request('POST', 'auth/signup', {
            'email': 'test@loop.com',
            'password': 'SecurePass123!'
        }, expected_status=200)
        
        if success:
            data = response.json()
            self.user_id = data.get('id')
            self.log_test("Valid signup", True)
            return True
        else:
            # User might already exist, try login instead
            return self.test_login()

    def test_login(self):
        """Test user login"""
        success, response = self.make_request('POST', 'auth/login', {
            'email': 'test@loop.com',
            'password': 'SecurePass123!'
        }, expected_status=200)
        
        if success:
            data = response.json()
            self.user_id = data.get('id')
            self.log_test("Login with valid credentials", True)
            return True
        else:
            self.log_test("Login with valid credentials", False, f"Status: {response.status_code}")
            return False

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        success, response = self.make_request('POST', 'auth/login', {
            'email': 'test@loop.com',
            'password': 'WrongPassword123!'
        }, expected_status=401)
        
        self.log_test("Login with invalid credentials", success)

    def test_auth_me(self):
        """Test getting current user info"""
        success, response = self.make_request('GET', 'auth/me', expected_status=200)
        
        if success:
            data = response.json()
            has_required_fields = all(field in data for field in ['id', 'email', 'created_at'])
            self.log_test("Get current user info", has_required_fields)
            return has_required_fields
        else:
            self.log_test("Get current user info", False, f"Status: {response.status_code}")
            return False

    def test_protected_route_without_auth(self):
        """Test accessing protected route without authentication"""
        # Create new session without cookies
        temp_session = requests.Session()
        url = f"{self.base_url}/auth/me"
        
        try:
            response = temp_session.get(url)
            success = response.status_code == 401
            self.log_test("Protected route without auth returns 401", success)
        except Exception as e:
            self.log_test("Protected route without auth returns 401", False, str(e))

    def test_create_client(self, cadence, specific_date=None):
        """Test creating a client with different cadences"""
        client_data = {
            'client_name': f'Test Client {cadence}',
            'notes': f'Test notes for {cadence} client',
            'followup_cadence': cadence
        }
        
        if specific_date:
            client_data['specific_date'] = specific_date
        
        success, response = self.make_request('POST', 'clients', client_data, expected_status=200)
        
        if success:
            data = response.json()
            client_id = data.get('id')
            self.test_clients.append(client_id)
            
            # Verify next_followup_date calculation
            next_date = data.get('next_followup_date')
            expected_date = self.calculate_expected_date(cadence, specific_date)
            
            date_correct = next_date == expected_date
            self.log_test(f"Create {cadence} client", success and date_correct)
            
            if not date_correct:
                print(f"   Expected: {expected_date}, Got: {next_date}")
            
            return client_id
        else:
            self.log_test(f"Create {cadence} client", False, f"Status: {response.status_code}")
            return None

    def calculate_expected_date(self, cadence, specific_date=None):
        """Calculate expected next followup date"""
        today = date.today()
        
        if cadence == 'specific_day':
            return specific_date
        elif cadence == 'weekly':
            return (today + timedelta(days=7)).isoformat()
        elif cadence == 'monthly':
            return (today + relativedelta(months=1)).isoformat()
        elif cadence == 'quarterly':
            return (today + relativedelta(months=3)).isoformat()
        
        return None

    def test_get_clients(self):
        """Test getting all clients"""
        success, response = self.make_request('GET', 'clients', expected_status=200)
        
        if success:
            data = response.json()
            is_list = isinstance(data, list)
            self.log_test("Get all clients", is_list)
            return data
        else:
            self.log_test("Get all clients", False, f"Status: {response.status_code}")
            return []

    def test_get_today_clients(self):
        """Test getting today's clients"""
        success, response = self.make_request('GET', 'clients/today', expected_status=200)
        
        if success:
            data = response.json()
            is_list = isinstance(data, list)
            
            # Check if all returned clients have today's date
            today_str = date.today().isoformat()
            all_today = all(client.get('next_followup_date') == today_str for client in data)
            
            self.log_test("Get today's clients", is_list and all_today)
            return data
        else:
            self.log_test("Get today's clients", False, f"Status: {response.status_code}")
            return []

    def test_update_client(self, client_id):
        """Test updating a client"""
        if not client_id:
            return False
            
        update_data = {
            'client_name': 'Updated Client Name',
            'notes': 'Updated notes',
            'followup_cadence': 'weekly'
        }
        
        success, response = self.make_request('PUT', f'clients/{client_id}', update_data, expected_status=200)
        
        if success:
            data = response.json()
            name_updated = data.get('client_name') == 'Updated Client Name'
            self.log_test("Update client", name_updated)
            return True
        else:
            self.log_test("Update client", False, f"Status: {response.status_code}")
            return False

    def test_followup_logging(self, client_id, expected_cadence):
        """Test logging a follow-up"""
        if not client_id:
            return False
            
        success, response = self.make_request('POST', f'clients/{client_id}/followup', {
            'notes': 'Test follow-up notes'
        }, expected_status=200)
        
        if success:
            data = response.json()
            client_data = data.get('client', {})
            
            # Check if last_followup_date is set to today
            today_str = date.today().isoformat()
            last_followup_correct = client_data.get('last_followup_date') == today_str
            
            # Check next_followup_date calculation
            if expected_cadence == 'specific_day':
                # Should be inactive
                is_inactive = not client_data.get('is_active', True)
                self.log_test(f"Follow-up logging ({expected_cadence})", last_followup_correct and is_inactive)
            else:
                # Should have new next_followup_date
                has_next_date = client_data.get('next_followup_date') is not None
                self.log_test(f"Follow-up logging ({expected_cadence})", last_followup_correct and has_next_date)
            
            return True
        else:
            self.log_test(f"Follow-up logging ({expected_cadence})", False, f"Status: {response.status_code}")
            return False

    def test_delete_client(self, client_id):
        """Test deleting a client"""
        if not client_id:
            return False
            
        success, response = self.make_request('DELETE', f'clients/{client_id}', expected_status=200)
        self.log_test("Delete client", success)
        return success

    def test_logout(self):
        """Test user logout"""
        success, response = self.make_request('POST', 'auth/logout', expected_status=200)
        self.log_test("Logout", success)
        return success

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Loop API Tests...")
        print(f"Testing against: {self.base_url}")
        
        # Authentication tests
        if not self.test_signup():
            print("❌ Authentication failed, stopping tests")
            return False
            
        self.test_invalid_login()
        self.test_auth_me()
        self.test_protected_route_without_auth()
        
        # Client management tests
        print("\n📋 Testing Client Management...")
        
        # Test creating clients with different cadences
        weekly_client = self.test_create_client('weekly')
        monthly_client = self.test_create_client('monthly')
        quarterly_client = self.test_create_client('quarterly')
        
        # Create specific_day client with today's date for testing
        today_str = date.today().isoformat()
        specific_client = self.test_create_client('specific_day', today_str)
        
        # Test getting clients
        all_clients = self.test_get_clients()
        today_clients = self.test_get_today_clients()
        
        # Test updating client
        if weekly_client:
            self.test_update_client(weekly_client)
        
        # Test follow-up logging
        print("\n📝 Testing Follow-up Logging...")
        if weekly_client:
            self.test_followup_logging(weekly_client, 'weekly')
        if monthly_client:
            self.test_followup_logging(monthly_client, 'monthly')
        if quarterly_client:
            self.test_followup_logging(quarterly_client, 'quarterly')
        if specific_client:
            self.test_followup_logging(specific_client, 'specific_day')
        
        # Test deletion
        print("\n🗑️ Testing Client Deletion...")
        for client_id in self.test_clients:
            if client_id:
                self.test_delete_client(client_id)
        
        # Test logout
        self.test_logout()
        
        # Print results
        print(f"\n📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run) * 100 if self.tests_run > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")
        
        return self.tests_passed == self.tests_run

def main():
    tester = LoopAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())