import React, { useState, useEffect, useRef } from 'react';
import { StyleSheet, Text, View, TouchableOpacity, SafeAreaView, Dimensions } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { Camera, StopCircle, RefreshCcw, LayoutDashboard, History, Settings } from 'lucide-react-native';
import * as MediaLibrary from 'expo-media-library';

const { width, height } = Dimensions.get('window');

/**
 * Main Elite Sideline App Entry
 * High-performance UI for on-field biomechanics.
 */
export default function App() {
  const [activeTab, setActiveTab] = useState('record');
  const [isRecording, setIsRecording] = useState(false);
  const [sessionStatus, setSessionStatus] = useState('idle'); // idle, edge_analysis, complete
  const [latency, setLatency] = useState(18); // Simulated edge latency in ms
  const [sessions, setSessions] = useState([
    { id: '1', date: 'Feb 23, 1:45 PM', score: 'A-', val: 88.3, speed: 105, consistency: 94 },
    { id: '2', date: 'Feb 22, 10:20 AM', score: 'B+', val: 82.1, speed: 98, consistency: 88 },
  ]);

  const [permission, requestPermission] = useCameraPermissions();
  const [mediaPermission, requestMediaPermission] = MediaLibrary.usePermissions();
  const cameraRef = useRef(null);

  if (!permission || !mediaPermission) return <View />;

  const toggleRecording = async () => {
    if (isRecording) {
      setIsRecording(false);
      setSessionStatus('edge_analysis');
      
      // Simulate Real-time Edge Processing (Phase 11)
      setTimeout(() => {
        const newSession = {
          id: Date.now().toString(),
          date: new Date().toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }),
          score: 'A',
          val: 91.5,
          speed: 108,
          consistency: 96
        };
        setSessions([newSession, ...sessions]);
        setSessionStatus('complete');
        setActiveTab('dash');
      }, 1500); // Shorter processing time for Edge

    } else {
      setIsRecording(true);
      setSessionStatus('idle');
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.logo}>THROW<Text style={styles.logoAccent}>SENSE ELITE</Text></Text>
        <View style={styles.statusBadge}>
          <View style={styles.statusDot} />
          <Text style={styles.statusText}>{sessionStatus === 'edge_analysis' ? 'EDGE ACTIVE (GPU)' : 'LOCAL READY'}</Text>
        </View>
      </View>

      {/* Main View Area */}
      <View style={styles.mainContent}>
        {activeTab === 'record' ? (
          <View style={styles.cameraContainer}>
            <CameraView style={styles.camera} facing="back" ref={cameraRef}>
              <View style={styles.overlay}>
                {sessionStatus === 'edge_analysis' ? (
                  <View style={styles.loadingOverlay}>
                    <RefreshCcw color="#10b981" size={48} style={styles.spin} />
                    <Text style={[styles.loadingText, {color: '#10b981'}]}>OPTIMIZED EDGE RECONSTRUCTION...</Text>
                    <Text style={{color: '#666', fontSize: 10, marginTop: 4}}>{latency}ms INFERENCE LATENCY</Text>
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
            </View>
          </View>
        ) : (
          <View style={styles.dashboardView}>
            <Text style={styles.title}>Biomechanical Trends</Text>
            
            {sessions.map((session, index) => (
              <View key={session.id} style={[styles.card, index === 0 && styles.featuredCard]}>
                <View style={styles.cardHeader}>
                  <Text style={styles.cardDate}>{session.date}</Text>
                  <Text style={[styles.cardGrade, {color: '#10b981'}]}>{session.score}</Text>
                </View>
                
                <View style={styles.cardBody}>
                  <View style={styles.mainScore}>
                    <Text style={styles.scoreVal}>{session.val}</Text>
                    <Text style={styles.scoreLabel}>OVERALL BIOMECH SCORE</Text>
                  </View>
                  
                  <View style={styles.miniStats}>
                    <View style={styles.miniStat}>
                      <Text style={styles.miniLabel}>ROTATION SPEED</Text>
                      <Text style={styles.miniVal}>{session.speed} <Text style={styles.unit}>deg/s</Text></Text>
                    </View>
                    <View style={styles.miniStat}>
                      <Text style={styles.miniLabel}>CONSISTENCY</Text>
                      <Text style={styles.miniVal}>{session.consistency}%</Text>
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
          </View>
        )}
      </View>

      {/* Bottom Navigation */}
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
    backgroundColor: '#4CAF50',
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
    color: '#FFD700',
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
    color: '#FFD700',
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
  message: {
    color: 'white',
    textAlign: 'center',
    marginBottom: 20,
  },
  btn: {
    backgroundColor: '#FFD700',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
    alignSelf: 'center',
  },
  btnText: {
    color: 'black',
    fontWeight: 'bold',
  },
});
