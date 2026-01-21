import React, { useState, useEffect } from 'react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from './ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select';
import axios from 'axios';
import { toast } from 'sonner';
import { format } from 'date-fns';

const API_URL = process.env.REACT_APP_BACKEND_URL + '/api';

export const ClientModal = ({ open, onClose, client }) => {
  const [formData, setFormData] = useState({
    client_name: '',
    notes: '',
    followup_cadence: 'monthly',
    specific_date: '',
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (client) {
      setFormData({
        client_name: client.client_name || '',
        notes: client.notes || '',
        followup_cadence: client.followup_cadence || 'monthly',
        specific_date: client.specific_date || '',
      });
    } else {
      setFormData({
        client_name: '',
        notes: '',
        followup_cadence: 'monthly',
        specific_date: '',
      });
    }
  }, [client, open]);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.client_name.trim()) {
      toast.error('Client name is required');
      return;
    }

    if (formData.followup_cadence === 'specific_day' && !formData.specific_date) {
      toast.error('Please select a date for specific day follow-up');
      return;
    }

    setLoading(true);

    try {
      const payload = {
        ...formData,
        specific_date:
          formData.followup_cadence === 'specific_day' ? formData.specific_date : null,
      };

      if (client) {
        // Update existing client
        await axios.put(`${API_URL}/clients/${client.id}`, payload, {
          withCredentials: true,
        });
        toast.success('Client updated');
      } else {
        // Create new client
        await axios.post(`${API_URL}/clients`, payload, {
          withCredentials: true,
        });
        toast.success('Client added');
      }

      onClose(true);
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to save client';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (field, value) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  return (
    <Dialog open={open} onOpenChange={() => onClose(false)}>
      <DialogContent className="sm:max-w-[500px]" data-testid="client-modal">
        <DialogHeader>
          <DialogTitle className="font-heading text-2xl">
            {client ? 'Edit Client' : 'Add Client'}
          </DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-6 py-4">
          <div className="space-y-2">
            <Label htmlFor="client_name" data-testid="client-name-label">
              Client Name *
            </Label>
            <Input
              id="client_name"
              placeholder="Acme Corp"
              value={formData.client_name}
              onChange={(e) => handleChange('client_name', e.target.value)}
              disabled={loading}
              data-testid="client-name-input"
              className="rounded-xl"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="notes" data-testid="notes-label">
              Notes (optional)
            </Label>
            <Textarea
              id="notes"
              placeholder="Add context about this client..."
              value={formData.notes}
              onChange={(e) => handleChange('notes', e.target.value)}
              disabled={loading}
              data-testid="notes-input"
              className="rounded-xl min-h-[100px]"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="followup_cadence" data-testid="cadence-label">
              Follow-up Cadence *
            </Label>
            <Select
              value={formData.followup_cadence}
              onValueChange={(value) => handleChange('followup_cadence', value)}
              disabled={loading}
            >
              <SelectTrigger
                id="followup_cadence"
                data-testid="cadence-select"
                className="rounded-xl"
              >
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="weekly" data-testid="cadence-weekly">
                  Weekly
                </SelectItem>
                <SelectItem value="monthly" data-testid="cadence-monthly">
                  Monthly
                </SelectItem>
                <SelectItem value="quarterly" data-testid="cadence-quarterly">
                  Quarterly
                </SelectItem>
                <SelectItem value="specific_day" data-testid="cadence-specific">
                  Specific Date
                </SelectItem>
              </SelectContent>
            </Select>
          </div>

          {formData.followup_cadence === 'specific_day' && (
            <div className="space-y-2">
              <Label htmlFor="specific_date" data-testid="specific-date-label">
                Specific Date *
              </Label>
              <Input
                id="specific_date"
                type="date"
                value={formData.specific_date}
                onChange={(e) => handleChange('specific_date', e.target.value)}
                disabled={loading}
                data-testid="specific-date-input"
                className="rounded-xl"
              />
            </div>
          )}

          <DialogFooter className="gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => onClose(false)}
              disabled={loading}
              data-testid="modal-cancel-button"
              className="rounded-full"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={loading}
              data-testid="modal-save-button"
              className="rounded-full"
            >
              {loading ? 'Saving...' : client ? 'Update' : 'Add Client'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};
