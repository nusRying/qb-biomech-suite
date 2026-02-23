import React, { useState, useEffect } from 'react';
import Head from 'next/head';
import { 
  Activity, 
  Zap, 
  Target, 
  ArrowUpRight, 
  Play, 
  History, 
  TrendingUp, 
  Cpu,
  ShieldCheck
} from 'lucide-react';
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  AreaChart,
  Area
} from 'recharts';
import { motion, AnimatePresence } from 'framer-motion';

const MOCK_TIME_DATA = [
  { time: '0s', velocity: 45 },
  { time: '0.2s', velocity: 68 },
  { time: '0.4s', velocity: 92 },
  { time: '0.6s', velocity: 105 },
  { time: '0.8s', velocity: 98 },
  { time: '1.0s', velocity: 85 },
];

const MetricCard = ({ icon: Icon, title, value, unit, delta, deltaType }) => (
  <motion.div 
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    className="glass-card neon-border p-6"
  >
    <div className="flex justify-between items-start mb-4">
      <div className="p-2 bg-emerald-500/10 rounded-lg">
        <Icon className="text-emerald-400 w-5 h-5" />
      </div>
      <div className={`flex items-center text-xs font-medium ${deltaType === 'plus' ? 'text-emerald-400' : 'text-slate-400'}`}>
        <ArrowUpRight className="w-3 h-3 mr-1" />
        {delta}
      </div>
    </div>
    <div>
      <h3 className="text-slate-400 text-sm font-medium mb-1">{title}</h3>
      <div className="flex items-baseline space-x-1">
        <span className="metric-value">{value}</span>
        <span className="text-slate-500 text-sm">{unit}</span>
      </div>
    </div>
  </motion.div>
);

export default function Home() {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) return null;

  return (
    <div className="min-h-screen selection:bg-emerald-500/30">
      <Head>
        <title>ThrowSense Elite | Biomechanics Dashboard</title>
      </Head>

      <div className="max-w-[1400px] mx-auto px-6 py-8">
        {/* Header Section */}
        <header className="flex flex-col md:flex-row justify-between items-start md:items-center mb-12 gap-4">
          <div>
            <div className="flex items-center space-x-2 mb-2">
              <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              <span className="text-emerald-500 text-xs font-bold tracking-widest uppercase">Live Engine Active</span>
            </div>
            <h1 className="text-4xl font-extrabold tracking-tight text-white flex items-center">
              ThrowSense <span className="text-emerald-400 ml-3">Elite</span>
              <ShieldCheck className="w-6 h-6 ml-3 text-emerald-500/50" />
            </h1>
            <p className="text-slate-400 mt-2">Professional Biometrics & Kinematic Chain Analysis</p>
          </div>
          
          <div className="flex space-x-3">
            <button className="flex items-center space-x-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg transition-all text-sm font-medium">
              <History className="w-4 h-4" />
              <span>Session History</span>
            </button>
            <button className="flex items-center space-x-2 px-4 py-2 bg-emerald-500 hover:bg-emerald-600 text-slate-950 rounded-lg transition-all text-sm font-bold shadow-lg shadow-emerald-500/20">
              <Play className="w-4 h-4 fill-current" />
              <span>Start Analysis</span>
            </button>
          </div>
        </header>

        <main className="space-y-8">
          {/* Key Metrics Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <MetricCard 
              icon={Zap} 
              title="Arm Speed" 
              value="105.4" 
              unit="deg/s" 
              delta="+12.4%" 
              deltaType="plus" 
            />
            <MetricCard 
              icon={Target} 
              title="Hip-Shoulder Separation" 
              value="42.8" 
              unit="deg" 
              delta="+5.2%" 
              deltaType="plus" 
            />
            <MetricCard 
              icon={Activity} 
              title="Release Consistency" 
              value="94.2" 
              unit="%" 
              delta="Optimal" 
              deltaType="neutral" 
            />
            <MetricCard 
              icon={Cpu} 
              title="Processing Latency" 
              value="18" 
              unit="ms" 
              delta="Edge Active" 
              deltaType="neutral" 
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Live Feed Placeholder */}
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="lg:col-span-2 glass-card overflow-hidden group relative"
            >
              <div className="absolute top-4 left-4 z-10 flex items-center space-x-2 bg-black/40 backdrop-blur-md px-3 py-1.5 rounded-full border border-white/10">
                <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
                <span className="text-white text-[10px] font-bold uppercase tracking-wider">Viewport Alpha-1</span>
              </div>
              
              <div className="aspect-video bg-slate-900 flex items-center justify-center relative">
                <div className="absolute inset-0 opacity-20 pointer-events-none">
                  <div className="absolute top-0 left-1/4 bottom-0 w-[1px] bg-emerald-500" />
                  <div className="absolute top-0 right-1/4 bottom-0 w-[1px] bg-emerald-500" />
                  <div className="absolute left-0 top-1/4 right-0 h-[1px] bg-emerald-500" />
                  <div className="absolute left-0 bottom-1/4 right-0 h-[1px] bg-emerald-500" />
                </div>
                
                <div className="text-center group-hover:scale-110 transition-transform duration-500">
                  <Activity className="w-16 h-16 text-slate-700 mx-auto mb-4 animate-slow-spin" />
                  <p className="text-slate-500 text-sm font-medium">Capture Source: Awaiting Signal...</p>
                </div>
              </div>
              
              <div className="p-4 bg-slate-800/80 border-t border-slate-700 flex justify-between items-center">
                <div className="flex items-center space-x-4">
                  <div className="text-xs">
                    <span className="text-slate-500 uppercase tracking-tighter">Resolution:</span>
                    <span className="text-white ml-2 font-mono">1080p @ 60fps</span>
                  </div>
                </div>
                <div className="flex space-x-2">
                  <div className="w-1 h-1 rounded-full bg-emerald-400" />
                  <div className="w-1 h-1 rounded-full bg-emerald-400" />
                  <div className="w-1 h-1 rounded-full bg-slate-600" />
                </div>
              </div>
            </motion.div>

            {/* Performance Graph */}
            <motion.div 
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="glass-card p-6 flex flex-col"
            >
              <div className="flex items-center justify-between mb-8">
                <div className="flex items-center space-x-2">
                  <TrendingUp className="text-emerald-400 w-5 h-5" />
                  <h2 className="text-lg font-bold">Kinetic Delta</h2>
                </div>
                <span className="text-[10px] text-slate-500 bg-slate-900 px-2 py-1 rounded">Last 1.0s</span>
              </div>
              
              <div className="flex-grow min-h-[250px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={MOCK_TIME_DATA}>
                    <defs>
                      <linearGradient id="colorVel" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1e293b" />
                    <XAxis dataKey="time" axisLine={false} tickLine={false} tick={{fill: '#475569', fontSize: 10}} />
                    <Tooltip 
                      contentStyle={{backgroundColor: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px'}}
                      itemStyle={{color: '#10b981'}}
                    />
                    <Area type="monotone" dataKey="velocity" stroke="#10b981" strokeWidth={3} fillOpacity={1} fill="url(#colorVel)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
              
              <div className="mt-6 pt-6 border-t border-slate-700/50">
                <div className="flex justify-between items-center text-sm">
                  <span className="text-slate-400">Peak Velocity</span>
                  <span className="text-white font-bold font-mono text-emerald-400">105.4 deg/s</span>
                </div>
              </div>
            </motion.div>
          </div>
        </main>
      </div>
      
      <style jsx global>{`
        @keyframes slow-spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        .animate-slow-spin {
          animation: slow-spin 10s linear infinite;
        }
      `}</style>
    </div>
  );
}
