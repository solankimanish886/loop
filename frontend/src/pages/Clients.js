import React, { useState, useEffect } from 'react';
import { Layout } from '../components/Layout';
import { Button } from '../components/ui/button';
import axios from 'axios';
import { toast } from 'sonner';
import { Plus, Pencil, Trash2, Calendar } from 'lucide-react';
import { ClientModal } from '../components/ClientModal';
import { format } from 'date-fns';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '../components/ui/alert-dialog';

const API_URL = process.env.REACT_APP_BACKEND_URL + '/api';

export default function Clients() {
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingClient, setEditingClient] = useState(null);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [clientToDelete, setClientToDelete] = useState(null);

  useEffect(() => {
    fetchClients();
  }, []);

  const fetchClients = async () => {
    try {
      const response = await axios.get(`${API_URL}/clients`, {
        withCredentials: true,
      });
      setClients(response.data);
    } catch (error) {
      toast.error('Failed to load clients');
    } finally {
      setLoading(false);
    }
  };

  const handleAddClient = () => {
    setEditingClient(null);
    setModalOpen(true);
  };

  const handleEditClient = (client) => {
    setEditingClient(client);
    setModalOpen(true);
  };

  const handleDeleteClick = (client) => {
    setClientToDelete(client);
    setDeleteDialogOpen(true);
  };

  const handleDeleteConfirm = async () => {
    if (!clientToDelete) return;

    try {
      await axios.delete(`${API_URL}/clients/${clientToDelete.id}`, {
        withCredentials: true,
      });
      toast.success('Client deleted');
      fetchClients();
    } catch (error) {
      toast.error('Failed to delete client');
    } finally {
      setDeleteDialogOpen(false);
      setClientToDelete(null);
    }
  };

  const handleModalClose = (refresh) => {
    setModalOpen(false);
    setEditingClient(null);
    if (refresh) {
      fetchClients();
    }
  };

  const getCadenceLabel = (cadence) => {
    const labels = {
      specific_day: 'Specific Date',
      weekly: 'Weekly',
      monthly: 'Monthly',
      quarterly: 'Quarterly',
    };
    return labels[cadence] || cadence;
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
    try {
      return format(new Date(dateStr), 'MMM d, yyyy');
    } catch (error) {
      return dateStr;
    }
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
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="font-heading text-4xl font-bold text-gray-900 mb-2">
              All Clients
            </h1>
            <p className="text-gray-600">
              {clients.length} {clients.length === 1 ? 'client' : 'clients'} total
            </p>
          </div>
          <Button
            onClick={handleAddClient}
            data-testid="add-client-button"
            className="rounded-full"
            size="lg"
          >
            <Plus className="w-5 h-5 mr-2" />
            Add Client
          </Button>
        </div>

        {/* Clients Grid */}
        {clients.length === 0 ? (
          <div className="text-center py-16" data-testid="empty-state">
            <div className="w-24 h-24 mx-auto mb-6 bg-secondary rounded-full flex items-center justify-center">
              <Plus className="w-12 h-12 text-primary" />
            </div>
            <h3 className="font-heading text-2xl font-semibold text-gray-900 mb-2">
              No clients yet
            </h3>
            <p className="text-gray-600 mb-6">
              Add your first client to start tracking follow-ups
            </p>
            <Button
              onClick={handleAddClient}
              data-testid="empty-add-client-button"
              className="rounded-full"
            >
              <Plus className="w-5 h-5 mr-2" />
              Add Your First Client
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="clients-grid">
            {clients.map((client) => (
              <div
                key={client.id}
                data-testid={`client-card-${client.id}`}
                className="bg-white rounded-2xl border border-gray-100 shadow-sm hover:shadow-md transition-all duration-300 p-6"
              >
                <div className="flex justify-between items-start mb-4">
                  <h3 className="font-heading text-lg font-semibold text-gray-900 flex-1">
                    {client.client_name}
                  </h3>
                  <div className="flex space-x-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleEditClient(client)}
                      data-testid={`edit-button-${client.id}`}
                      className="h-8 w-8 p-0 rounded-full"
                    >
                      <Pencil className="w-4 h-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDeleteClick(client)}
                      data-testid={`delete-button-${client.id}`}
                      className="h-8 w-8 p-0 rounded-full text-destructive hover:text-destructive"
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                </div>

                {client.notes && (
                  <p className="text-sm text-gray-600 mb-4 line-clamp-2">
                    {client.notes}
                  </p>
                )}

                <div className="space-y-2 text-sm">
                  <div className="flex items-center text-gray-600">
                    <Calendar className="w-4 h-4 mr-2" />
                    <span className="font-medium">Next:</span>
                    <span className="ml-1 text-primary font-medium">
                      {formatDate(client.next_followup_date)}
                    </span>
                  </div>
                  <div className="flex items-center text-gray-500">
                    <span className="inline-block px-2 py-1 bg-secondary text-primary text-xs rounded-full font-medium">
                      {getCadenceLabel(client.followup_cadence)}
                    </span>
                  </div>
                  {client.last_followup_date && (
                    <div className="text-xs text-gray-400">
                      Last: {formatDate(client.last_followup_date)}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Client Modal */}
      <ClientModal
        open={modalOpen}
        onClose={handleModalClose}
        client={editingClient}
      />

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Client?</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete <strong>{clientToDelete?.client_name}</strong>?
              This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel data-testid="delete-cancel-button">Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteConfirm}
              data-testid="delete-confirm-button"
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </Layout>
  );
}
