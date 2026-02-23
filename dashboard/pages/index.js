import React from 'react';

export default function Home() {
  return (
    <div className="min-h-screen bg-slate-900 text-white p-8">
      <h1 className="text-4xl font-bold text-emerald-400 mb-4">ThrowSense Dashboard</h1>
      <p className="text-slate-400">Elite QB Biomechanics Analysis Platform</p>
      <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-slate-800 p-6 rounded-xl border border-slate-700">
          <h2 className="text-xl font-semibold mb-2">Live Session</h2>
          <div className="aspect-video bg-black rounded-lg flex items-center justify-center">
            <span className="text-slate-600">Video Stream Placeholder</span>
          </div>
        </div>
        <div className="bg-slate-800 p-6 rounded-xl border border-slate-700">
          <h2 className="text-xl font-semibold mb-2">Metric Deltas</h2>
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <span>Elbow Angular Velocity</span>
              <span className="text-emerald-400">+12.4%</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
