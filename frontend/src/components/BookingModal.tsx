import React, { useState } from 'react';
import api from '../api/client';

interface Event {
  id: string;
  name: string;
  venue: string;
  event_datetime: string;
  ticket_price: number;
  seats_available: number;
}

interface Props {
  event: Event;
  onClose: () => void;
  onSuccess: () => void;
}

export default function BookingModal({ event, onClose, onSuccess }: Props) {
  const [tickets, setTickets] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  const totalPrice = (Number(event.ticket_price) * tickets).toFixed(2);

  const handleBook = async () => {
    setError('');
    setLoading(true);
    try {
      await api.post(`/events/${event.id}/book`, { tickets });
      setSuccess(true);
      setTimeout(() => {
        onSuccess();
        onClose();
      }, 1500);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Booking failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const dateStr = new Date(event.event_datetime).toLocaleString('en-IN', {
    dateStyle: 'medium', timeStyle: 'short',
  });

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 px-4">
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-md p-6">
        <div className="flex items-start justify-between mb-4">
          <div>
            <h2 className="text-xl font-bold text-gray-900">{event.name}</h2>
            <p className="text-sm text-gray-500 mt-0.5">{event.venue} · {dateStr}</p>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 ml-4">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {success ? (
          <div className="text-center py-6">
            <div className="w-14 h-14 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-3">
              <svg className="w-7 h-7 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <p className="text-lg font-semibold text-gray-900">Booking confirmed!</p>
            <p className="text-sm text-gray-500 mt-1">Your tickets have been booked successfully.</p>
          </div>
        ) : (
          <>
            <div className="bg-gray-50 rounded-lg p-3 mb-4 text-sm text-gray-600">
              <p>Price per ticket: <span className="font-semibold text-gray-900">₹{Number(event.ticket_price).toLocaleString()}</span></p>
              <p className="mt-0.5">Seats available: <span className="font-semibold text-gray-900">{event.seats_available}</span></p>
            </div>

            {error && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                {error}
              </div>
            )}

            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Number of Tickets</label>
              <input
                type="number"
                min={1}
                max={event.seats_available}
                value={tickets}
                onChange={e => setTickets(Math.max(1, Math.min(event.seats_available, parseInt(e.target.value) || 1)))}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>

            <div className="flex items-center justify-between mb-5 p-3 bg-primary-50 rounded-lg">
              <span className="text-sm font-medium text-primary-700">Total Amount</span>
              <span className="text-lg font-bold text-primary-700">₹{Number(totalPrice).toLocaleString()}</span>
            </div>

            <div className="flex gap-3">
              <button
                onClick={onClose}
                className="flex-1 border border-gray-300 text-gray-600 py-2.5 rounded-lg font-medium hover:bg-gray-50 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleBook}
                disabled={loading}
                className="flex-1 bg-primary-600 text-white py-2.5 rounded-lg font-medium hover:bg-primary-700 transition-colors disabled:opacity-60"
              >
                {loading ? 'Booking...' : 'Confirm Booking'}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
