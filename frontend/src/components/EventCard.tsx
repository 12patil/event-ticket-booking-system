import React, { useState } from 'react';
import BookingModal from './BookingModal';
import { useAuth } from '../context/AuthContext';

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

interface Props {
  event: Event;
  onBooked: () => void;
}

const CATEGORY_STYLES: Record<string, string> = {
  concert:    'bg-purple-100 text-purple-700',
  conference: 'bg-blue-100 text-blue-700',
  sports:     'bg-green-100 text-green-700',
  theatre:    'bg-amber-100 text-amber-700',
};

export default function EventCard({ event, onBooked }: Props) {
  const { isAuthenticated } = useAuth();
  const [showModal, setShowModal] = useState(false);

  const isPast = new Date(event.event_datetime) <= new Date();
  const isSoldOut = event.seats_available === 0;
  const isDisabled = isPast || isSoldOut;

  const dateStr = new Date(event.event_datetime).toLocaleString('en-IN', {
    dateStyle: 'medium', timeStyle: 'short',
  });

  return (
    <>
      <div className="bg-white rounded-xl border border-gray-100 shadow-sm hover:shadow-md transition-shadow flex flex-col">
        {/* Category banner */}
        <div className={`px-4 py-2 rounded-t-xl text-xs font-semibold uppercase tracking-wide ${CATEGORY_STYLES[event.category] ?? 'bg-gray-100 text-gray-600'}`}>
          {event.category}
        </div>

        <div className="p-5 flex flex-col flex-1">
          <h3 className="font-bold text-gray-900 text-lg leading-tight mb-1">{event.name}</h3>

          <div className="space-y-1.5 mb-4 text-sm text-gray-500">
            <div className="flex items-center gap-1.5">
              <svg className="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
              {event.venue}
            </div>
            <div className="flex items-center gap-1.5">
              <svg className="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              {dateStr}
            </div>
          </div>

          <div className="flex items-center justify-between mt-auto pt-4 border-t border-gray-100">
            <div>
              <p className="text-xs text-gray-400">From</p>
              <p className="font-bold text-gray-900">₹{Number(event.ticket_price).toLocaleString()}</p>
            </div>
            <div className="text-right">
              <p className="text-xs text-gray-400">Available</p>
              <p className={`font-semibold ${isSoldOut ? 'text-red-500' : 'text-green-600'}`}>
                {isSoldOut ? 'Sold Out' : `${event.seats_available} seats`}
              </p>
            </div>
          </div>

          <button
            disabled={isDisabled || !isAuthenticated}
            onClick={() => setShowModal(true)}
            className={`mt-4 w-full py-2.5 rounded-lg font-medium text-sm transition-colors ${
              isDisabled
                ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                : 'bg-primary-600 text-white hover:bg-primary-700'
            }`}
          >
            {isPast ? 'Event Ended' : isSoldOut ? 'Sold Out' : 'Book Now'}
          </button>
        </div>
      </div>

      {showModal && (
        <BookingModal
          event={event}
          onClose={() => setShowModal(false)}
          onSuccess={() => { setShowModal(false); onBooked(); }}
        />
      )}
    </>
  );
}
