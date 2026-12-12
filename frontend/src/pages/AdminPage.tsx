import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';
import EditEventModal from '../components/EditEventModal';

interface Event {
  id: string;
  event_code: string;
  name: string;
  venue: string;
  category: string;
  event_datetime: string;
  ticket_price: number;
  seats_available: number;
}

const CATEGORIES = ['concert', 'conference', 'sports', 'theatre'];
const EMPTY_FORM = {
  event_code: '', name: '', venue: '', category: 'concert',
  event_datetime: '', ticket_price: '', seats_available: '',
};

export default function AdminPage() {
  const { isAdmin } = useAuth();
  const navigate = useNavigate();
  const [events, setEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState('');
  const [editEvent, setEditEvent] = useState<Event | null>(null);
  const [addSeatsModal, setAddSeatsModal] = useState<{ id: string; name: string } | null>(null);
  const [seatsToAdd, setSeatsToAdd] = useState('');

  useEffect(() => {
    if (!isAdmin) { navigate('/events'); return; }
    fetchAll();
  }, []);

  const fetchAll = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/events');
      setEvents(data);
    } finally {
      setLoading(false);
    }
  };

  const set = (k: string, v: string) => setForm(f => ({ ...f, [k]: v }));

  const handleAddEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    try {
      await api.post('/events', {
        ...form,
        ticket_price: parseFloat(form.ticket_price),
        seats_available: parseInt(form.seats_available),
      });
      setForm(EMPTY_FORM);
      setShowAddForm(false);
      fetchAll();
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Failed to create event.');
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`Delete "${name}"? This cannot be undone.`)) return;
    try {
      await api.delete(`/events/${id}`);
      fetchAll();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Delete failed.');
    }
  };

  const handleAddSeats = async () => {
    if (!addSeatsModal) return;
    try {
      await api.post(`/events/${addSeatsModal.id}/add-seats`, { seats: parseInt(seatsToAdd) });
      setAddSeatsModal(null);
      setSeatsToAdd('');
      fetchAll();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to add seats.');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Event Management</h1>
          <p className="text-gray-500 text-sm mt-1">Create, edit, and manage all events</p>
        </div>
        <button
          onClick={() => setShowAddForm(v => !v)}
          className="bg-primary-600 text-white px-4 py-2 rounded-lg font-medium hover:bg-primary-700 transition-colors text-sm"
        >
          {showAddForm ? 'Cancel' : '+ Add Event'}
        </button>
      </div>

      {/* Add Event Form */}
      {showAddForm && (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 mb-6">
          <h2 className="font-semibold text-gray-800 mb-4">New Event</h2>
          {formError && <div className="mb-3 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">{formError}</div>}
          <form onSubmit={handleAddEvent} className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {[
              { label: 'Event Code', key: 'event_code', type: 'text', placeholder: 'EVT-001' },
              { label: 'Name', key: 'name', type: 'text', placeholder: 'Event name' },
              { label: 'Venue', key: 'venue', type: 'text', placeholder: 'Venue name' },
              { label: 'Date & Time', key: 'event_datetime', type: 'datetime-local', placeholder: '' },
              { label: 'Ticket Price (₹)', key: 'ticket_price', type: 'number', placeholder: '500' },
              { label: 'Seats Available', key: 'seats_available', type: 'number', placeholder: '100' },
            ].map(({ label, key, type, placeholder }) => (
              <div key={key}>
                <label className="block text-xs font-medium text-gray-600 mb-1">{label}</label>
                <input
                  type={type}
                  required
                  placeholder={placeholder}
                  value={form[key as keyof typeof form]}
                  onChange={e => set(key, e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>
            ))}
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Category</label>
              <select
                value={form.category}
                onChange={e => set('category', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                {CATEGORIES.map(c => <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>)}
              </select>
            </div>
            <div className="sm:col-span-2 flex justify-end gap-3 pt-2">
              <button type="button" onClick={() => setShowAddForm(false)} className="border border-gray-300 text-gray-600 px-4 py-2 rounded-lg text-sm hover:bg-gray-50">
                Cancel
              </button>
              <button type="submit" className="bg-primary-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-primary-700">
                Create Event
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Events Table */}
      {loading ? (
        <div className="bg-white rounded-xl border border-gray-100 h-64 animate-pulse" />
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  {['Code', 'Name', 'Venue', 'Category', 'Date', 'Price', 'Seats', 'Actions'].map(h => (
                    <th key={h} className="text-left px-4 py-3 font-medium text-gray-600">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {events.length === 0 ? (
                  <tr><td colSpan={8} className="px-4 py-8 text-center text-gray-400">No events found</td></tr>
                ) : events.map(event => (
                  <tr key={event.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-mono text-xs text-gray-600">{event.event_code}</td>
                    <td className="px-4 py-3 font-medium text-gray-900 max-w-xs truncate">{event.name}</td>
                    <td className="px-4 py-3 text-gray-600 max-w-xs truncate">{event.venue}</td>
                    <td className="px-4 py-3">
                      <span className="capitalize text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
                        {event.category}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-gray-600 whitespace-nowrap">
                      {new Date(event.event_datetime).toLocaleDateString('en-IN', { dateStyle: 'medium' })}
                    </td>
                    <td className="px-4 py-3 text-gray-900">₹{Number(event.ticket_price).toLocaleString()}</td>
                    <td className="px-4 py-3 text-gray-900">{event.seats_available}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2 whitespace-nowrap">
                        <button
                          onClick={() => setEditEvent(event)}
                          className="text-xs text-primary-600 hover:text-primary-700 font-medium"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => setAddSeatsModal({ id: event.id, name: event.name })}
                          className="text-xs text-green-600 hover:text-green-700 font-medium"
                        >
                          + Seats
                        </button>
                        <button
                          onClick={() => handleDelete(event.id, event.name)}
                          className="text-xs text-red-600 hover:text-red-700 font-medium"
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Edit Modal */}
      {editEvent && (
        <EditEventModal
          event={editEvent}
          onClose={() => setEditEvent(null)}
          onSuccess={fetchAll}
        />
      )}

      {/* Add Seats Modal */}
      {addSeatsModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 px-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-sm p-6">
            <h2 className="text-lg font-bold text-gray-900 mb-1">Add Seats</h2>
            <p className="text-sm text-gray-500 mb-4">{addSeatsModal.name}</p>
            <input
              type="number"
              min={1}
              value={seatsToAdd}
              onChange={e => setSeatsToAdd(e.target.value)}
              placeholder="Number of seats to add"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 mb-4"
            />
            <div className="flex gap-3">
              <button
                onClick={() => { setAddSeatsModal(null); setSeatsToAdd(''); }}
                className="flex-1 border border-gray-300 text-gray-600 py-2.5 rounded-lg font-medium hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={handleAddSeats}
                disabled={!seatsToAdd || parseInt(seatsToAdd) < 1}
                className="flex-1 bg-green-600 text-white py-2.5 rounded-lg font-medium hover:bg-green-700 disabled:opacity-60"
              >
                Add Seats
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
