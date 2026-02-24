import React, { useState, useEffect, useRef } from 'react';
import { StyleSheet, Text, View, TouchableOpacity, SafeAreaView, Dimensions, ScrollView } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { Camera, StopCircle, RefreshCcw, LayoutDashboard, History, Settings } from 'lucide-react-native';
import * as MediaLibrary from 'expo-media-library';
import { Stack } from 'expo-router';

import { usePoseEstimator } from '@/hooks/usePoseEstimator';
import { AICoach } from '@/utils/aiCoach';
import { SessionPersistence, SessionResult } from '@/utils/persistence';
import { SyncEngine } from '@/utils/syncEngine';

const { width, height } = Dimensions.get('window');

/**
 * ThrowSense Elite Sideline View
 * Migrated from App.tsx into expo-router structure.
 */
export default function EliteSidelineScreen() {
  const [activeTab, setActiveTab] = useState('record');
  const [isRecording, setIsRecording] = useState(false);
  const [sessionStatus, setSessionStatus] = useState('idle'); // idle, edge_analysis, complete
  const [latency, setLatency] = useState(18); // Simulated edge latency in ms
  const [sessions, setSessions] = useState<SessionResult[]>([]);

  const [permission, requestPermission] = useCameraPermissions();
  const [mediaPermission, requestMediaPermission] = MediaLibrary.usePermissions();
  const cameraRef = useRef(null);
  const { isLoaded: isEdgeAiLoaded, error: edgeAiError } = usePoseEstimator();

  const [benchmarkingEnabled, setBenchmarkingEnabled] = useState(false);
  const [autoRecordEnabled, setAutoRecordEnabled] = useState(false);
  const [fps, setFps] = useState(60);
  const [npuLoad, setNpuLoad] = useState(12);

  useEffect(() => {
    if (!permission?.granted) requestPermission();
    if (!mediaPermission?.granted) requestMediaPermission();

    const loadSessions = async () => {
      const saved = await SessionPersistence.getAllSessions();
      setSessions(saved);
      // Background Sync Trigger
      SyncEngine.syncAll().then(async () => {
        const refreshed = await SessionPersistence.getAllSessions();
        setSessions(refreshed);
      });
    };
    loadSessions();

    // Benchmarking simulation loop
    let interval: any;
    if (benchmarkingEnabled) {
      interval = setInterval(() => {
        setFps(Math.floor(58 + Math.random() * 4));
        setLatency(Math.floor(16 + Math.random() * 4));
        setNpuLoad(Math.floor(10 + Math.random() * 5));
      }, 500);
    }
    // Automated Motion Hook Loop
    let triggerInterval: any;
    if (autoRecordEnabled && isEdgeAiLoaded) {
      triggerInterval = setInterval(async () => {
        const result = await usePoseEstimator().runInference({}, true);
        if (result?.triggerAction === 'start' && !isRecording) {
          toggleRecording();
        } else if (result?.triggerAction === 'stop' && isRecording) {
          toggleRecording();
        }
      }, 100); // Check every 100ms
    }

    return () => {
      clearInterval(interval);
      clearInterval(triggerInterval);
    };
  }, [benchmarkingEnabled, autoRecordEnabled, isEdgeAiLoaded, isRecording]);

  if (!permission || !mediaPermission) return <View style={styles.container} />;

  const toggleRecording = async () => {
    if (isRecording) {
      setIsRecording(false);
      setSessionStatus('edge_analysis');
      
      // Simulate Real-time Edge Processing (Phase 11 Logic)
      setTimeout(async () => {
        // 1. Run Offline Inference (Simulated for POC)
        const metrics = {
          shoulder_rotation_velocity: 1042 + Math.random() * 50,
          hip_shoulder_separation: 42.5 + Math.random() * 5
        };

        // 2. Perform Gap Analysis using ported AI Coach
        const coach = new AICoach(metrics);
        const report = coach.analyzePerformance();

        // 3. Persist Locally
        const newSession: SessionResult = {
          id: Date.now().toString(),
          timestamp: new Date().toISOString(),
          grade: report.grade,
          overallScore: report.overall_score,
          report: report
        };
        
        await SessionPersistence.saveSession(newSession);
        
        // 4. Trigger Sync
        SyncEngine.syncAll().catch(console.error);
        
        // 5. Update UI
        const refreshed = await SessionPersistence.getAllSessions();
        setSessions(refreshed);
        setSessionStatus('complete');
        setActiveTab('dash');
      }, 1500);

    } else {
      setIsRecording(true);
      setSessionStatus('idle');
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <Stack.Screen options={{ headerShown: false }} />
      
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.logo}>THROW<Text style={styles.logoAccent}>SENSE ELITE</Text></Text>
        <TouchableOpacity 
          style={styles.statusBadge}
          onPress={() => setBenchmarkingEnabled(!benchmarkingEnabled)}
        >
          <View style={[styles.statusDot, benchmarkingEnabled && {backgroundColor: '#FFD700'}, !isEdgeAiLoaded && {backgroundColor: '#f59e0b'}]} />
          <Text style={styles.statusText}>
            {edgeAiError ? 'ENGINE ERROR' : (!isEdgeAiLoaded ? 'EDGE ENGINE LOADING...' : (benchmarkingEnabled ? 'BENCHMARK ACTIVE' : 'LOCAL READY'))}
          </Text>
        </TouchableOpacity>
      </View>

      {/* Main View Area */}
      <View style={styles.mainContent}>
        {activeTab === 'record' ? (
          <View style={styles.cameraContainer}>
            <CameraView style={styles.camera} facing="back" ref={cameraRef}>
              <View style={styles.overlay}>
                {benchmarkingEnabled && (
                  <View style={styles.benchOverlay}>
                    <View style={styles.benchRow}>
                      <Text style={styles.benchLabel}>FPS</Text>
                      <Text style={styles.benchVal}>{fps}</Text>
                    </View>
                    <View style={styles.benchRow}>
                      <Text style={styles.benchLabel}>LATENCY</Text>
                      <Text style={styles.benchVal}>{latency}ms</Text>
                    </View>
                    <View style={styles.benchRow}>
                      <Text style={styles.benchLabel}>NPU LOAD</Text>
                      <Text style={styles.benchVal}>{npuLoad}%</Text>
                    </View>
                  </View>
                )}

                {sessionStatus === 'edge_analysis' ? (
                  <View style={styles.loadingOverlay}>
                    <RefreshCcw color="#10b981" size={48} />
                    <Text style={[styles.loadingText, {color: '#10b981'}]}>OPTIMIZED EDGE RECONSTRUCTION...</Text>
                    {benchmarkingEnabled && <Text style={{color: '#666', fontSize: 10, marginTop: 4}}>NPU ACCELERATION ACTIVE</Text>}
                  </View>
                ) : (
                  <View style={styles.guideLines}>
                    <View style={styles.vLine} />
                    <View style={styles.hLine} />
                  </View>
                )}
                
                {isRecording && (
                  <View style={styles.liveMetrics}>
                    <Text style={styles.metricLabel}>LIVE ARM SPEED</Text>
                    <Text style={styles.metricVal}>{(Math.random() * 20 + 85).toFixed(1)} <Text style={{fontSize: 10}}>deg/s</Text></Text>
                  </View>
                )}
              </View>
            </CameraView>
            
            <View style={styles.controls}>
              <TouchableOpacity
                style={[styles.recordBtn, isRecording && styles.recordBtnActive, {borderColor: '#10b981'}]}
                onPress={toggleRecording}
                disabled={sessionStatus === 'edge_analysis'}
              >
                {isRecording ? <StopCircle color="white" size={48} /> : <Camera color="white" size={32} />}
              </TouchableOpacity>
              
              <TouchableOpacity
                style={[styles.autoBtn, autoRecordEnabled && styles.autoBtnActive]}
                onPress={() => setAutoRecordEnabled(!autoRecordEnabled)}
              >
                <RefreshCcw color={autoRecordEnabled ? 'black' : 'white'} size={20} />
                <Text style={[styles.autoBtnText, autoRecordEnabled && {color: 'black'}]}>AUTO</Text>
              </TouchableOpacity>
            </View>
          </View>
        ) : (
          <ScrollView style={styles.dashboardView}>
            <Text style={styles.title}>Biomechanical Trends</Text>
            
            {sessions.map((session, index) => (
              <View key={session.id} style={[styles.card, index === 0 && styles.featuredCard]}>
                <View style={styles.cardHeader}>
                  <Text style={styles.cardDate}>{new Date(session.timestamp).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</Text>
                  <View style={{flexDirection: 'row', alignItems: 'center'}}>
                    {session.synced && <View style={[styles.statusDot, {backgroundColor: '#10b981', marginRight: 10}]} />}
                    <Text style={[styles.cardGrade, {color: '#10b981'}]}>{session.grade}</Text>
                  </View>
                </View>
                
                <View style={styles.cardBody}>
                  <View style={styles.mainScore}>
                    <Text style={styles.scoreVal}>{session.overallScore}</Text>
                    <Text style={styles.scoreLabel}>OVERALL BIOMECH SCORE</Text>
                  </View>
                  
                  <View style={styles.miniStats}>
                    <View style={styles.miniStat}>
                      <Text style={styles.miniLabel}>ROTATION SPEED</Text>
                      <Text style={styles.miniVal}>{session.report.overall_score > 90 ? 'ELITE' : 'COLLEGIATE'}</Text>
                    </View>
                    <View style={styles.miniStat}>
                      <Text style={styles.miniLabel}>ACTIONABLE NOTES</Text>
                      <Text style={styles.miniVal}>{session.report.coach_notes.length}</Text>
                    </View>
                  </View>
                </View>
                
                {index === 0 && (
                  <TouchableOpacity style={styles.reportBtn}>
                    <Text style={styles.reportBtnText}>VIEW FULL BIOMECH REPORT</Text>
                  </TouchableOpacity>
                )}
              </View>
            ))}
          </ScrollView>
        )}
      </View>

      {/* Custom Bottom Navigation (Overlaying Expo Tabs for better aesthetics) */}
      <View style={styles.navBar}>
        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('record')}>
          <Camera color={activeTab === 'record' ? '#FFD700' : '#888'} size={24} />
          <Text style={[styles.navText, activeTab === 'record' && styles.navTextActive]}>Record</Text>
        </TouchableOpacity>
        
        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('dash')}>
          <LayoutDashboard color={activeTab === 'dash' ? '#FFD700' : '#888'} size={24} />
          <Text style={[styles.navText, activeTab === 'dash' && styles.navTextActive]}>Analysis</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem}>
          <History color="#888" size={24} />
          <Text style={styles.navText}>History</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem}>
          <Settings color="#888" size={24} />
          <Text style={styles.navText}>Config</Text>
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0A0A0A',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 15,
    marginTop: 10,
  },
  logo: {
    color: 'white',
    fontSize: 18,
    fontWeight: '900',
    letterSpacing: 2,
  },
  logoAccent: {
    color: '#FFD700',
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1A1A1A',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
  },
  statusDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: '#10b981',
    marginRight: 8,
  },
  statusText: {
    color: '#A0A0A0',
    fontSize: 10,
    fontWeight: 'bold',
  },
  mainContent: {
    flex: 1,
  },
  cameraContainer: {
    flex: 1,
    marginHorizontal: 10,
    marginBottom: 20,
    borderRadius: 24,
    overflow: 'hidden',
    backgroundColor: '#111',
  },
  camera: {
    flex: 1,
  },
  overlay: {
    flex: 1,
    backgroundColor: 'transparent',
    justifyContent: 'center',
    alignItems: 'center',
  },
  guideLines: {
    flex: 1,
    width: '100%',
    justifyContent: 'center',
    alignItems: 'center',
  },
  vLine: {
    position: 'absolute',
    width: 1,
    height: '60%',
    backgroundColor: 'rgba(255, 215, 0, 0.4)',
  },
  hLine: {
    position: 'absolute',
    width: '60%',
    height: 1,
    backgroundColor: 'rgba(255, 215, 0, 0.4)',
  },
  liveMetrics: {
    position: 'absolute',
    top: 20,
    right: 20,
    backgroundColor: 'rgba(0,0,0,0.6)',
    padding: 10,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: 'rgba(255,215,0,0.3)',
  },
  metricLabel: {
    color: '#FFD700',
    fontSize: 8,
    fontWeight: 'bold',
  },
  metricVal: {
    color: 'white',
    fontSize: 18,
    fontWeight: '900',
  },
  controls: {
    position: 'absolute',
    bottom: 30,
    width: '100%',
    alignItems: 'center',
  },
  recordBtn: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: '#333',
    borderWidth: 4,
    borderColor: '#FFD700',
    justifyContent: 'center',
    alignItems: 'center',
  },
  recordBtnActive: {
    backgroundColor: '#D32F2F',
    borderColor: 'white',
  },
  dashboardView: {
    flex: 1,
    padding: 20,
  },
  title: {
    color: 'white',
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 20,
  },
  card: {
    backgroundColor: '#111',
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#222',
  },
  featuredCard: {
    backgroundColor: '#1A1A1A',
    borderColor: '#FFD700',
    borderWidth: 2,
    padding: 24,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 15,
  },
  cardDate: {
    color: '#888',
    fontSize: 12,
    fontWeight: '600',
  },
  cardGrade: {
    fontSize: 24,
    fontWeight: '900',
  },
  cardBody: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  mainScore: {
    flex: 1,
  },
  scoreVal: {
    color: 'white',
    fontSize: 48,
    fontWeight: '900',
  },
  scoreLabel: {
    color: '#888',
    fontSize: 10,
    letterSpacing: 1,
  },
  miniStats: {
    flex: 1,
    gap: 10,
  },
  miniStat: {
    alignItems: 'flex-end',
  },
  miniLabel: {
    color: '#555',
    fontSize: 8,
    fontWeight: 'bold',
  },
  miniVal: {
    color: 'white',
    fontSize: 16,
    fontWeight: 'bold',
  },
  reportBtn: {
    marginTop: 20,
    backgroundColor: '#FFD700',
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: 'center',
  },
  reportBtnText: {
    color: 'black',
    fontWeight: '900',
    fontSize: 12,
  },
  loadingOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.85)',
    justifyContent: 'center',
    alignItems: 'center',
    width: '100%',
  },
  loadingText: {
    marginTop: 20,
    fontWeight: 'bold',
    letterSpacing: 1,
  },
  spin: {
    // Note: React Native animation logic would be added here
  },
  unit: {
    fontSize: 10,
    color: '#888',
  },
  navBar: {
    flexDirection: 'row',
    height: 80,
    backgroundColor: '#000',
    paddingBottom: 20,
    borderTopWidth: 1,
    borderTopColor: '#1A1A1A',
  },
  navItem: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  navText: {
    color: '#888',
    fontSize: 10,
    marginTop: 4,
  },
  navTextActive: {
    color: '#FFD700',
  },
  benchOverlay: {
    position: 'absolute',
    top: 20,
    left: 20,
    backgroundColor: 'rgba(0,0,0,0.8)',
    padding: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#333',
    minWidth: 120,
  },
  benchRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
    backgroundColor: 'transparent',
  },
  benchLabel: {
    color: '#666',
    fontSize: 9,
    fontWeight: 'bold',
    marginRight: 10,
  },
  benchVal: {
    color: '#FFD700',
    fontSize: 12,
    fontWeight: 'bold',
    fontFamily: 'System', 
  },
  autoBtn: {
    marginTop: 20,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1A1A1A',
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: '#333',
    gap: 8,
  },
  autoBtnActive: {
    backgroundColor: '#FFD700',
    borderColor: '#FFD700',
  },
  autoBtnText: {
    color: 'white',
    fontSize: 10,
    fontWeight: 'bold',
    letterSpacing: 1,
  },
  autoStatus: {
    backgroundColor: 'rgba(255, 215, 0, 0.2)',
    paddingHorizontal: 15,
    paddingVertical: 8,
    borderRadius: 30,
    borderWidth: 1,
    borderColor: '#FFD700',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  autoText: {
    color: '#FFD700',
    fontSize: 10,
    fontWeight: 'bold',
  },
});
