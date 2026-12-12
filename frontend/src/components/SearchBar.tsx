import React, { useState } from 'react';

interface SearchParams {
  name: string;
  category: string;
  price_min: string;
  price_max: string;
  date_from: string;
  date_to: string;
}

interface Props {
  onSearch: (params: SearchParams) => void;
  onClear: () => void;
}

const CATEGORIES = ['concert', 'conference', 'sports', 'theatre'];

export default function SearchBar({ onSearch, onClear }: Props) {
  const [params, setParams] = useState<SearchParams>({
    name: '', category: '', price_min: '', price_max: '', date_from: '', date_to: '',
  });

  const set = (key: keyof SearchParams, val: string) => setParams(p => ({ ...p, [key]: val }));

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    onSearch(params);
  };

  const handleClear = () => {
    setParams({ name: '', category: '', price_min: '', price_max: '', date_from: '', date_to: '' });
    onClear();
  };

  return (
    <form onSubmit={handleSearch} className="bg-white rounded-xl border border-gray-200 shadow-sm p-4 mb-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        <input
          type="text"
          placeholder="Search by name or venue..."
          value={params.name}
          onChange={e => set('name', e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        />
        <select
          value={params.category}
          onChange={e => set('category', e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <option value="">All Categories</option>
          {CATEGORIES.map(c => (
            <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
          ))}
        </select>
        <div className="flex gap-2">
          <input
            type="number"
            placeholder="Min price"
            value={params.price_min}
            onChange={e => set('price_min', e.target.value)}
            className="w-1/2 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
          <input
            type="number"
            placeholder="Max price"
            value={params.price_max}
            onChange={e => set('price_max', e.target.value)}
            className="w-1/2 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
        </div>
        <input
          type="date"
          value={params.date_from}
          onChange={e => set('date_from', e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        />
        <input
          type="date"
          value={params.date_to}
          onChange={e => set('date_to', e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        />
        <div className="flex gap-2">
          <button
            type="submit"
            className="flex-1 bg-primary-600 text-white rounded-lg py-2 text-sm font-medium hover:bg-primary-700 transition-colors"
          >
            Search
          </button>
          <button
            type="button"
            onClick={handleClear}
            className="flex-1 border border-gray-300 text-gray-600 rounded-lg py-2 text-sm font-medium hover:bg-gray-50 transition-colors"
          >
            Clear
          </button>
        </div>
      </div>
    </form>
  );
}
