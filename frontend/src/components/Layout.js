import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from './ui/button';
import { CalendarDays, Users, LogOut } from 'lucide-react';

export const Layout = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const isActive = (path) => location.pathname === path;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-8">
              <Link to="/today" className="font-heading text-2xl font-bold text-primary">
                Loop
              </Link>
              
              <nav className="hidden md:flex space-x-1">
                <Link
                  to="/today"
                  data-testid="nav-today-link"
                  className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
                    isActive('/today')
                      ? 'bg-secondary text-primary'
                      : 'text-gray-600 hover:bg-gray-100'
                  }`}
                >
                  <CalendarDays className="inline-block w-4 h-4 mr-2" />
                  Today
                </Link>
                <Link
                  to="/clients"
                  data-testid="nav-clients-link"
                  className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
                    isActive('/clients')
                      ? 'bg-secondary text-primary'
                      : 'text-gray-600 hover:bg-gray-100'
                  }`}
                >
                  <Users className="inline-block w-4 h-4 mr-2" />
                  All Clients
                </Link>
              </nav>
            </div>

            <div className="flex items-center space-x-4">
              <span className="hidden sm:inline text-sm text-gray-600">{user?.email}</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleLogout}
                data-testid="logout-button"
                className="rounded-full"
              >
                <LogOut className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>
    </div>
  );
};
