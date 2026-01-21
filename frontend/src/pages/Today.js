import React, { useState, useEffect } from 'react';
import { Layout } from '../components/Layout';
import { Button } from '../components/ui/button';
import axios from 'axios';
import { toast } from 'sonner';
import { CheckCircle2, Leaf } from 'lucide-react';
import { format } from 'date-fns';

const API_URL = process.env.REACT_APP_BACKEND_URL + '/api';

export default function Today() {
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [followingUp, setFollowingUp] = useState({});

  useEffect(() => {
    fetchTodayClients();
  }, []);

  const fetchTodayClients = async () => {
    try {
      const response = await axios.get(`${API_URL}/clients/today`, {
        withCredentials: true,
      });
      setClients(response.data);
    } catch (error) {
      toast.error('Failed to load follow-ups');
    } finally {
      setLoading(false);
    }
  };

  const handleFollowUp = async (clientId) => {
    setFollowingUp((prev) => ({ ...prev, [clientId]: true }));

    try {
      const response = await axios.post(
        `${API_URL}/clients/${clientId}/followup`,
        {},
        { withCredentials: true }
      );

      const message = response.data.message;
      toast.success(message);

      // Remove client from list after a short delay
      setTimeout(() => {
        setClients((prev) => prev.filter((c) => c.id !== clientId));
        setFollowingUp((prev) => {
          const updated = { ...prev };
          delete updated[clientId];
          return updated;
        });
      }, 2000);
    } catch (error) {
      toast.error('Failed to log follow-up');
      setFollowingUp((prev) => {
        const updated = { ...prev };
        delete updated[clientId];
        return updated;
      });
    }
  };

  const getGreeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return 'Good Morning';
    if (hour < 18) return 'Good Afternoon';
    return 'Good Evening';
  };

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="font-heading text-4xl md:text-5xl font-bold text-gray-900 mb-2">
            {getGreeting()}
          </h1>
          <p className="text-gray-500 text-lg">
            {format(new Date(), 'EEEE, MMMM d')}
          </p>
        </div>

        {/* Client Cards */}
        {clients.length === 0 ? (
          <div
            className="text-center py-16"
            data-testid="empty-state"
          >
            <div
              className="w-full h-64 mb-6 rounded-2xl bg-cover bg-center"
              style={{
                backgroundImage: 'url(https://images.unsplash.com/photo-1733471754436-a7b293256c43?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1ODB8MHwxfHNlYXJjaHw0fHxtaW5pbWFsaXN0JTIwY2FsbSUyMHdvcmtzcGFjZSUyMHBsYW50JTIwc3VubGlnaHR8ZW58MHx8fHwxNzY5MDA0MzYzfDA&ixlib=rb-4.1.0&q=85)'
              }}
            />
            <Leaf className="w-12 h-12 mx-auto text-accent mb-4" />
            <h3 className="font-heading text-2xl font-semibold text-gray-900 mb-2">
              No follow-ups today!
            </h3>
            <p className="text-gray-600 text-lg">
              You're all caught up
            </p>
          </div>
        ) : (
          <div className="space-y-4" data-testid="clients-list">
            {clients.map((client) => (
              <div
                key={client.id}
                data-testid={`client-card-${client.id}`}
                className={`bg-white rounded-2xl border border-gray-100 shadow-sm hover:shadow-md transition-all duration-300 p-6 ${
                  followingUp[client.id] ? 'card-fade-out' : ''
                }`}
              >
                <div className="flex justify-between items-start mb-4">
                  <div className="flex-1">
                    <h3 className="font-heading text-xl font-semibold text-gray-900 mb-2">
                      {client.client_name}
                    </h3>
                    {client.notes && (
                      <p className="text-gray-600 text-sm leading-relaxed">
                        {client.notes.length > 150
                          ? client.notes.substring(0, 150) + '...'
                          : client.notes}
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-500">
                    Due: <span className="font-medium text-primary">Today</span>
                  </span>
                  <Button
                    onClick={() => handleFollowUp(client.id)}
                    disabled={followingUp[client.id]}
                    data-testid={`followup-button-${client.id}`}
                    className="rounded-full"
                  >
                    {followingUp[client.id] ? (
                      <>
                        <CheckCircle2 className="w-4 h-4 mr-2" />
                        Logged
                      </>
                    ) : (
                      'Followed Up'
                    )}
                  </Button>
                </div>

                {followingUp[client.id] && (
                  <div className="mt-4 pt-4 border-t border-gray-100">
                    <p className="text-sm text-accent font-medium success-message">
                      Follow-up logged successfully!
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
